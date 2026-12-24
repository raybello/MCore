// three.js view of the cell twin (SW-UI-R05, R08, R26). Geometry = exactly what the SW-ORC twin checks: each unit's
// parts from /twin/mesh/{UNIT}.glb (bench mm, Z up, already placed, one node per part) and the arm's moving bodies from
// /twin/arm, posed by `arm.bodies` in every /ws/state frame. Colours come from the token set; red / amber highlights
// come from the SW-ORC dry run. Display only.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { ArmModel, StateFrameData, Status3, TwinScene } from "@/types/api";
import type { Highlights } from "@/lib/plan";
import { COLORS, STATUS_3D, hexToInt, type ThemeName } from "@/lib/tokens";
import {
  baseFromLink1,
  flangePose,
  followerPose,
  toolPlacement,
  articulationIndex,
  articulationMatrix,
  articulationValues,
  type Mat4,
  type ViewName,
  viewDirection,
  waferPose,
} from "./math";

function setRowMajor(obj: THREE.Object3D, m: Mat4): void {
  obj.matrix.set(m[0]!, m[1]!, m[2]!, m[3]!, m[4]!, m[5]!, m[6]!, m[7]!, m[8]!, m[9]!, m[10]!, m[11]!, m[12]!, m[13]!, m[14]!, m[15]!);
  obj.matrixWorldNeedsUpdate = true;
}

interface PartMesh {
  mesh: THREE.Mesh;
  unit: string;
  key: string; // "UNIT/part"
  base: "part" | "partAlt" | "envelope";
  articulation: string | undefined;
  cad: THREE.Material | THREE.Material[]; // the material of the unit export (materials.yaml colour and finish)
  follower: { body: string; ref: Mat4 } | undefined; // modelled in the park pose, follows a moving body
}

export type BinaryLoader = (path: string) => Promise<ArrayBuffer>;

const STATION_ALT = new Set(["CTS-SPN", "WET-BNC", "CUR-HOT", "WIO-CAS", "WIO-PAL", "PRS-CHK", "PRS-FST", "ARM-RCK", "PRS-DCK"]);
const HIDDEN_BY_DEFAULT = new Set(["FRM-ENC"]); // enclosure panels hide the cell; toggled from the view toolbar
const WAFER = "#D4AF37"; // materials.yaml wafer-au (Si wafer, Cr/Au film)
const ROOF_Z = 900; // bench mm; the enclosure roof is at deck + 793.8 (ICD-10)

/** Longest time between two draws when nothing changed (late meshes, anything not routed through invalidate). */
export const IDLE_REDRAW_MS = 500;

export class CellView {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera: THREE.PerspectiveCamera;
  readonly controls: OrbitControls;
  private readonly root = new THREE.Group();
  private readonly armGroup = new THREE.Group();
  private readonly waferGroup = new THREE.Group();
  private readonly parts: PartMesh[] = [];
  private readonly bodies = new Map<string, THREE.Mesh>();
  private readonly wafers = new Map<string, THREE.Mesh>();
  private readonly unitGroups = new Map<string, THREE.Group>();
  private readonly roofGroups: THREE.Group[] = [];
  /** high-fidelity B601-DM (vendor visual meshes): one group per URDF link, posed from the link bodies */
  private readonly armLinks = new Map<string, { group: THREE.Group; meshes: Array<{ mesh: THREE.Mesh; cad: THREE.Material | THREE.Material[] }> }>();
  private materials = new Map<string, THREE.MeshStandardMaterial>();
  private twin: TwinScene | null = null;
  private theme: ThemeName = "light";
  private highlights: Highlights = { parts: new Map(), bodies: new Map() };
  private raf = 0;
  private frames = 0;
  private fpsT0 = performance.now();
  fps = 0;
  stale = false;
  showEnclosure = false;
  showBodies = false;
  triangles = 0;
  private readonly latencies: number[] = [];
  private grid: THREE.GridHelper | null = null;
  private resizeObs: ResizeObserver | null = null;
  private lastFrame: StateFrameData | null = null;
  /** draw on demand: a changed frame, highlight, theme, view, size or camera drag; at least every IDLE_REDRAW_MS */
  private dirty = true;
  private lastDraw = 0;
  private frameKey = "";
  draws = 0;

  constructor(private readonly container: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    container.appendChild(this.renderer.domElement);
    this.renderer.domElement.dataset.testid = "cell-canvas";
    this.camera = new THREE.PerspectiveCamera(40, 1, 5, 20000);
    this.camera.up.set(0, 0, 1);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = false;
    this.controls.target.set(500, 450, 250);
    this.scene.add(this.root);
    this.root.add(this.armGroup, this.waferGroup);
    const hemi = new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.6);
    hemi.position.set(0, 0, 1);
    const key = new THREE.DirectionalLight(0xffffff, 1.3);
    key.position.set(600, -900, 1400);
    const fill = new THREE.DirectionalLight(0xffffff, 0.5);
    fill.position.set(-800, 600, 500);
    this.scene.add(hemi, key, fill);
    this.setView("iso");
    this.resize();
    this.resizeObs = new ResizeObserver(() => this.resize());
    this.resizeObs.observe(container);
    this.setTheme("light");
    this.controls.addEventListener("change", () => this.invalidate());
    const loop = () => {
      this.raf = requestAnimationFrame(loop);
      // Draw only when something changed (or every IDLE_REDRAW_MS): an idle cell no longer redraws the 558k-triangle
      // scene 60 times a second. On a software-GL renderer (CI) that load had delayed the page's own timers by
      // seconds (the take-over e2e flake, main @ 6ac393d). `fps` stays the display loop rate (SW-UI-R26).
      const t = performance.now();
      if (this.dirty || t - this.lastDraw >= IDLE_REDRAW_MS) {
        this.renderer.render(this.scene, this.camera);
        this.dirty = false;
        this.lastDraw = t;
        this.draws += 1;
      }
      this.frames += 1;
      const now = performance.now();
      if (now - this.fpsT0 >= 1000) {
        this.fps = (this.frames * 1000) / (now - this.fpsT0);
        this.frames = 0;
        this.fpsT0 = now;
      }
    };
    loop();
  }

  dispose(): void {
    cancelAnimationFrame(this.raf);
    this.resizeObs?.disconnect();
    this.controls.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  /** Ask for a draw on the next animation frame. */
  invalidate(): void {
    this.dirty = true;
  }

  resize(): void {
    this.dirty = true;
    const w = Math.max(1, this.container.clientWidth);
    const h = Math.max(1, this.container.clientHeight);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private material(key: string, color: string, opts: Partial<THREE.MeshStandardMaterialParameters> = {}): THREE.MeshStandardMaterial {
    let m = this.materials.get(key);
    if (!m) {
      m = new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0.0, flatShading: false, ...opts });
      this.materials.set(key, m);
    }
    m.color.setHex(hexToInt(color));
    return m;
  }

  setTheme(theme: ThemeName): void {
    this.dirty = true;
    this.theme = theme;
    const c = COLORS[theme];
    this.scene.background = new THREE.Color(hexToInt(c.viewport));
    if (this.grid) this.root.remove(this.grid);
    this.grid = new THREE.GridHelper(1200, 24, hexToInt(c.grid), hexToInt(c.grid));
    this.grid.rotation.x = Math.PI / 2;
    this.grid.position.set(500, 420, 186.2);
    this.root.add(this.grid);
    this.recolor();
  }

  async load(twin: TwinScene, arm: ArmModel, loadBinary: BinaryLoader, armUrl = "/models/rebot-b601-dm.glb"): Promise<void> {
    this.twin = twin;
    const loader = new GLTFLoader();
    const artIdx = articulationIndex(twin.articulations_resolved);
    const followIdx = new Map<string, { body: string; ref: Mat4 }>();
    for (const f of twin.rigid_followers?.follow ?? []) for (const n of f.parts) followIdx.set(`${f.unit}/${n}`, { body: f.body, ref: f.ref });
    const hiddenKeys = new Set((twin.rigid_followers?.hidden ?? []).flatMap((h) => h.parts.map((n) => `${h.unit}/${n}`)));
    const toolUnits = new Set(Object.values(twin.tool_units).map((t) => t.unit));
    let tris = 0;
    await Promise.all(
      twin.units.map(async (u) => {
        const path = u.mesh ?? null;
        if (!path) return;
        let buf: ArrayBuffer;
        try {
          buf = await loadBinary(path);
        } catch {
          return;
        }
        const gltf = await loader.parseAsync(buf, "");
        const group = new THREE.Group();
        group.name = u.id;
        group.visible = !HIDDEN_BY_DEFAULT.has(u.id);
        gltf.scene.traverse((o) => {
          if (!(o instanceof THREE.Mesh)) return;
          const mesh = o as THREE.Mesh;
          const name = (o.userData.name as string | undefined) ?? o.name;
          const key = `${u.id}/${name}`;
          const envelope = name.endsWith(" envelope");
          const pm: PartMesh = {
            mesh,
            unit: u.id,
            key,
            base: envelope ? "envelope" : STATION_ALT.has(u.id) ? "partAlt" : "part",
            articulation: artIdx.get(key),
            cad: mesh.material,
            follower: followIdx.get(key),
          };
          if (hiddenKeys.has(key)) mesh.visible = false;
          o.matrixAutoUpdate = false;
          o.updateMatrix();
          o.userData.partKey = key;
          const g = o.geometry as THREE.BufferGeometry;
          if (!g.attributes.normal) g.computeVertexNormals();
          tris += (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;
          this.parts.push(pm);
        });
        // flatten: parts are in bench coordinates already (identity placement)
        const meshes: THREE.Mesh[] = [];
        gltf.scene.traverse((o) => {
          if (o instanceof THREE.Mesh) meshes.push(o as THREE.Mesh);
        });
        for (const m of meshes) {
          m.removeFromParent();
          m.matrix.identity();
          group.add(m);
        }
        if (toolUnits.has(u.id)) group.matrixAutoUpdate = false; // posed on the flange while the tool is coupled
        this.unitGroups.set(u.id, group);
        this.root.add(group);
        // roof-mounted parts of other units (smoke / heat detectors) hide with the enclosure
        const roof = new THREE.Group();
        roof.name = `${u.id}|roof`;
        for (const m of toolUnits.has(u.id) ? [] : [...group.children]) {
          const bb = new THREE.Box3().setFromObject(m);
          if (u.id !== "FRM-ENC" && bb.min.z >= ROOF_Z) roof.add(m);
        }
        if (roof.children.length) {
          roof.visible = this.showEnclosure;
          this.roofGroups.push(roof);
          this.root.add(roof);
        }
      }),
    );
    for (const [name, b] of Object.entries(arm.bodies)) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(b.vertices, 3));
      g.setIndex(b.faces);
      g.computeVertexNormals();
      tris += b.faces.length / 3;
      const mesh = new THREE.Mesh(g, this.material(`body:${name}`, COLORS[this.theme].arm));
      mesh.name = name;
      mesh.matrixAutoUpdate = false;
      mesh.visible = false; // shown when the frame says it is placed
      mesh.userData.bodyKind = b.kind;
      this.bodies.set(name, mesh);
      this.armGroup.add(mesh);
    }
    tris += await this.loadArmModel(armUrl);
    this.triangles = Math.round(tris);
    this.recolor();
  }

  /** The reBot B601-DM visual model (calcs/arm_visual.py); replaces ARM-INT's simplified link boxes when it loads. */
  private async loadArmModel(url: string): Promise<number> {
    let gltf;
    try {
      gltf = await new GLTFLoader().loadAsync(url);
    } catch {
      return 0; // keep the ARM-INT boxes
    }
    let tris = 0;
    const meshes: THREE.Mesh[] = [];
    gltf.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) meshes.push(o as THREE.Mesh);
    });
    for (const m of meshes) {
      const name = (m.userData.name as string | undefined) ?? m.name;
      const link = name.split("/")[0] ?? "";
      let entry = this.armLinks.get(link);
      if (!entry) {
        const group = new THREE.Group();
        group.name = `B601-DM ${link}`;
        group.matrixAutoUpdate = false;
        entry = { group, meshes: [] };
        this.armLinks.set(link, entry);
        this.armGroup.add(group);
      }
      m.removeFromParent();
      m.matrixAutoUpdate = false;
      m.matrix.identity();
      entry.group.add(m);
      entry.meshes.push({ mesh: m, cad: m.material });
      const g = m.geometry;
      tris += (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;
    }
    for (const p of this.parts) if (p.unit === "ARM-INT" && p.key.startsWith("ARM-INT/B601-DM ")) p.mesh.visible = false;
    return tris;
  }

  setEnclosure(show: boolean): void {
    this.dirty = true;
    this.showEnclosure = show;
    const g = this.unitGroups.get("FRM-ENC");
    if (g) g.visible = show;
    for (const r of this.roofGroups) r.visible = show;
  }

  setHighlights(h: Highlights): void {
    this.dirty = true;
    this.highlights = h;
    this.recolor();
  }

  private statusColor(s: Status3 | undefined): string | null {
    if (s === "red") return STATUS_3D[this.theme].red;
    if (s === "amber") return STATUS_3D[this.theme].amber;
    return null;
  }

  /** Show the twin's simplified collision bodies (arm hulls, changer, tines) over the CAD models. */
  setCollisionBodies(show: boolean): void {
    this.dirty = true;
    this.showBodies = show;
    this.recolor();
    if (this.lastFrame) this.applyFrame(this.lastFrame);
  }

  private recolor(): void {
    const c = COLORS[this.theme];
    for (const p of this.parts) {
      const st = this.highlights.parts.get(p.key);
      const hc = this.statusColor(st);
      // CAD colours and finish from the unit export (materials.yaml); red / amber from the dry run override them
      p.mesh.material = hc ? this.material(`hl:${st}`, hc) : p.cad;
      p.mesh.userData.status = st ?? "ok";
    }
    for (const [name, m] of this.bodies) {
      const st = this.highlights.bodies.get(name);
      const hc = this.statusColor(st);
      m.material = hc ? this.material(`hl:${st}`, hc) : this.material("body", c.arm, { transparent: true, opacity: 0.45, depthWrite: false });
      m.userData.status = st ?? "ok";
    }
    for (const w of this.wafers.values()) w.material = this.material("wafer", WAFER);
    for (const [link, e] of this.armLinks) {
      const st = this.highlights.bodies.get(link);
      const hc = this.statusColor(st);
      for (const m of e.meshes) m.mesh.material = hc ? this.material(`hl:${st}`, hc) : m.cad;
    }
  }

  /** Mirror one state frame (live or replayed). */
  applyFrame(f: StateFrameData): void {
    if (f.seq !== this.lastFrame?.seq && f.rx_ms !== undefined) {
      this.latencies.push(performance.now() - f.rx_ms);
      if (this.latencies.length > 600) this.latencies.shift();
    }
    if (f !== this.lastFrame) {
      const key = `${f.arm.joints_deg.join(",")}|${f.arm.tool}|${JSON.stringify(f.tools)}|${JSON.stringify(f.wafers)}|${JSON.stringify(f.stations)}`;
      if (key !== this.frameKey) {
        this.frameKey = key;
        this.dirty = true;
      }
    }
    this.lastFrame = f;
    const bodies = f.arm.bodies ?? {};
    for (const [name, mesh] of this.bodies) {
      const m = bodies[name];
      // the CAD models are drawn; a collision body shows on request, or when the dry run flags it
      const flagged = this.highlights.bodies.has(name);
      mesh.visible = m !== undefined && name !== "wafer" && (this.showBodies || flagged);
      if (m) setRowMajor(mesh, m);
    }
    for (const [link, e] of this.armLinks) {
      const pose = link === "base_link" ? (bodies.link1 ? baseFromLink1(bodies.link1, f.arm.joints_deg[0] ?? 0) : null) : bodies[link];
      e.group.visible = pose !== undefined && pose !== null;
      if (pose) setRowMajor(e.group, pose);
    }
    const flange = flangePose(bodies);
    for (const p of this.parts) {
      if (!p.follower) continue;
      const b = p.follower.body === "flange" ? flange : (bodies[p.follower.body] ?? null);
      if (b) setRowMajor(p.mesh, followerPose(b, p.follower.ref));
    }
    const twin = this.twin;
    if (!twin) return;
    const arts = twin.articulations_resolved ?? {};
    const vals = articulationValues(f.stations, Object.keys(arts));
    for (const p of this.parts) {
      if (!p.articulation) continue;
      const a = arts[p.articulation];
      if (a) setRowMajor(p.mesh, articulationMatrix(a, vals[p.articulation] ?? 0));
    }
    for (const [tool, tu] of Object.entries(twin.tool_units)) {
      const g = this.unitGroups.get(tu.unit);
      if (!g) continue;
      const place = toolPlacement(f.tools[tool], twin.tool_mounts?.[tool], bodies);
      g.visible = place.visible;
      setRowMajor(g, place.matrix);
    }
    const seen = new Set<string>();
    for (const [wid, loc] of Object.entries(f.wafers)) {
      const pose = waferPose(loc, twin.seats, bodies);
      let mesh = this.wafers.get(wid);
      if (!mesh) {
        const geo = new THREE.CylinderGeometry(50, 50, 0.8, 64);
        geo.rotateX(Math.PI / 2); // cylinder axis Y -> Z
        geo.translate(0, 0, 0.4);
        mesh = new THREE.Mesh(geo, this.material("wafer", WAFER));
        mesh.name = `wafer ${wid}`;
        mesh.matrixAutoUpdate = false;
        this.wafers.set(wid, mesh);
        this.waferGroup.add(mesh);
      }
      mesh.visible = pose !== null;
      if (pose) setRowMajor(mesh, pose);
      seen.add(wid);
    }
    for (const [wid, m] of this.wafers) if (!seen.has(wid)) m.visible = false;
  }

  setView(v: ViewName): void {
    const [dx, dy, dz] = viewDirection(v);
    const t = this.controls.target;
    const dist = 2300;
    const n = Math.hypot(dx, dy, dz);
    this.camera.position.set(t.x + (dx / n) * dist, t.y + (dy / n) * dist, t.z + (dz / n) * dist);
    this.camera.lookAt(t);
    this.controls.update();
    this.dirty = true;
  }

  fit(): void {
    const box = new THREE.Box3();
    for (const [id, g] of this.unitGroups) if (id !== "FRM-ENC" && g.visible) box.expandByObject(g);
    if (box.isEmpty()) return;
    const c = box.getCenter(new THREE.Vector3());
    this.controls.target.copy(c);
    this.setView("iso");
  }

  /** Test hook / R26 evidence: what is drawn and how fast. */
  stats(): { fps: number; triangles: number; parts: number; bodies: number; red: string[]; amber: string[]; latencyP95Ms: number | null; latencySamples: number } {
    const red: string[] = [];
    const amber: string[] = [];
    for (const p of this.parts) {
      if (p.mesh.userData.status === "red") red.push(p.key);
      if (p.mesh.userData.status === "amber") amber.push(p.key);
    }
    for (const [n, m] of this.bodies) {
      if (m.userData.status === "red") red.push(n);
      if (m.userData.status === "amber") amber.push(n);
    }
    const lat = [...this.latencies].sort((a, b) => a - b);
    const p95 = lat.length ? lat[Math.min(lat.length - 1, Math.floor(lat.length * 0.95))]! : null;
    return { fps: Math.round(this.fps), triangles: this.triangles, parts: this.parts.length, bodies: this.bodies.size, red, amber, latencyP95Ms: p95 === null ? null : Math.round(p95 * 10) / 10, latencySamples: lat.length };
  }
}
