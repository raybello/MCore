"use client";
import { Boxes, Expand, PanelLeftClose, PanelLeftOpen, PanelRightClose, PanelRightOpen, Shrink, Camera, Eye, EyeOff, Maximize, OctagonX, TriangleAlert, Unplug } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { CellView } from "@/twin/CellView";
import type { ViewName } from "@/twin/math";
import { useActions, useApp, useAppStore } from "./context";
import { StreamMeter, frameToRgba, parseCameraFrame } from "@/lib/camstream";
import { wsUrl } from "@/lib/socket";

const VIEWS: Array<{ v: ViewName; label: string }> = [
  { v: "iso", label: "Iso" },
  { v: "front", label: "Front" },
  { v: "top", label: "Top" },
  { v: "right", label: "Right" },
];

export function Viewport() {
  const host = useRef<HTMLDivElement>(null);
  const viewRef = useRef<CellView | null>(null);
  const store = useAppStore();
  const a = useActions();
  const twin = useApp((s) => s.twin);
  const arm = useApp((s) => s.arm);
  const theme = useApp((s) => s.theme);
  const highlights = useApp((s) => s.highlights);
  const link = useApp((s) => s.link);
  const panels = useApp((s) => s.panels);
  const [ready, setReady] = useState(false);
  const [enclosure, setEnclosure] = useState(false);
  const [bodiesOn, setBodiesOn] = useState(false);
  const [loading, setLoading] = useState("Loading the cell model");

  useEffect(() => {
    if (!host.current) return;
    const v = new CellView(host.current);
    viewRef.current = v;
    window.__mcore = { ...(window.__mcore ?? {}), view: v };
    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      a.cursor.tick(1 / 60);
      const f = a.cursor.frame();
      if (f) v.applyFrame(f);
    };
    loop();
    return () => {
      cancelAnimationFrame(raf);
      v.dispose();
      viewRef.current = null;
    };
  }, [a]);

  useEffect(() => {
    if (!twin || !arm) {
      void a.loadTwin();
      return;
    }
    const v = viewRef.current;
    if (!v) return;
    setLoading("Loading unit meshes");
    void v.load(twin, arm, (p) => a.api.binary(p)).then(() => {
      v.setTheme(store.getState().theme);
      v.setHighlights(store.getState().highlights);
      setReady(true);
      setLoading("");
    });
  }, [twin, arm, a, store]);

  useEffect(() => viewRef.current?.setTheme(theme), [theme]);
  useEffect(() => viewRef.current?.setHighlights(highlights), [highlights]);

  const red = [...highlights.parts.entries()].filter(([, s]) => s === "red").length + [...highlights.bodies.values()].filter((s) => s === "red").length;
  const amber = [...highlights.parts.values()].filter((s) => s === "amber").length + [...highlights.bodies.values()].filter((s) => s === "amber").length;

  return (
    <div className="viewport" data-testid="viewport" data-ready={ready ? "1" : "0"}>
      <div ref={host} style={{ position: "absolute", inset: 0 }} />
      <div className="legend" aria-label="3D legend">
        {red > 0 && (
          <span className="txt tone-red" data-testid="legend-red">
            <OctagonX /> {red} collision / contact
          </span>
        )}
        {amber > 0 && (
          <span className="txt tone-amber" data-testid="legend-amber">
            <TriangleAlert /> {amber} below rule
          </span>
        )}
        {loading && <span className="txt tone-info">{loading}</span>}
      </div>
      <div className="vtools" role="toolbar" aria-label="View">
        <div className="vgroup" role="group" aria-label="Panels">
          <button className="btn icon" data-testid="toggle-left" title={`${panels.left ? "Hide" : "Show"} the left panels ([)`} aria-label={panels.left ? "Hide left panels" : "Show left panels"} onClick={() => a.setPanels({ left: !panels.left })}>
            {panels.left ? <PanelLeftClose /> : <PanelLeftOpen />}
          </button>
          <button
            className={`btn icon ${!panels.left && !panels.right ? "active" : ""}`}
            data-testid="toggle-3d-only"
            title={panels.left || panels.right ? "3D only: hide both side panels (\\)" : "Show both side panels (\\)"}
            aria-label={panels.left || panels.right ? "3D only" : "Show side panels"}
            onClick={() => a.setPanels(panels.left || panels.right ? { left: false, right: false } : { left: true, right: true })}
          >
            {panels.left || panels.right ? <Expand /> : <Shrink />}
          </button>
          <button className="btn icon" data-testid="toggle-right" title={`${panels.right ? "Hide" : "Show"} the right panels (])`} aria-label={panels.right ? "Hide right panels" : "Show right panels"} onClick={() => a.setPanels({ right: !panels.right })}>
            {panels.right ? <PanelRightClose /> : <PanelRightOpen />}
          </button>
        </div>
        {VIEWS.map((x) => (
          <button key={x.v} className="btn" title={`${x.label} view`} onClick={() => viewRef.current?.setView(x.v)}>
            {x.label}
          </button>
        ))}
        <button className="btn icon" title="Fit all" aria-label="Fit all" onClick={() => viewRef.current?.fit()}>
          <Maximize />
        </button>
        <button
          className={`btn icon ${enclosure ? "active" : ""}`}
          title="Show the enclosure (FRM-ENC)"
          aria-label="Toggle enclosure"
          onClick={() => {
            setEnclosure(!enclosure);
            viewRef.current?.setEnclosure(!enclosure);
          }}
        >
          {enclosure ? <Eye /> : <EyeOff />}
        </button>
        <button
          className={`btn icon ${bodiesOn ? "active" : ""}`}
          data-testid="toggle-bodies"
          title="Show the twin's collision bodies (arm hulls, changer, tines) over the CAD models"
          aria-label="Toggle collision bodies"
          onClick={() => {
            setBodiesOn(!bodiesOn);
            viewRef.current?.setCollisionBodies(!bodiesOn);
          }}
        >
          <Boxes />
        </button>
      </div>
      {(link === "stale" || link === "down") && (
        <div className="overlay-stale" data-testid="stale-overlay">
          <span className="txt tone-warn">
            <Unplug /> {link === "stale" ? "Stale: no state frame for more than 0.5 s" : "Disconnected: reconnecting"}
          </span>
        </div>
      )}
      <CameraInset />
      <div className="axes">X right · Y back · Z up · mm</div>
    </div>
  );
}

const CAMERAS = ["cam-scope", "cam-up", "cam-spare"]; // SW-ORC camera roles

function CameraInset() {
  const a = useActions();
  const token = useApp((s) => s.token);
  const origin = useApp((s) => s.cellOrigin);
  const [role, setRole] = useState(CAMERAS[0]!);
  const [src, setSrc] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState(true);
  const [live, setLive] = useState(false);
  const [stat, setStat] = useState({ label: "", fps: 0, latency: Number.NaN });
  const canvas = useRef<HTMLCanvasElement>(null);
  // Live stream: SW-ORC /ws/camera/{role} pushes every frame (Isaac Sim bridge, MCORE-270); drawn on a canvas and
  // timed glass-to-UI. If the socket fails before its first frame, fall back to polling the PNG at 2 Hz.
  useEffect(() => {
    if (!open || !token || typeof WebSocket === "undefined") return;
    const meter = new StreamMeter(60);
    let rgba: Uint8ClampedArray | undefined;
    let got = false;
    const ws = new WebSocket(wsUrl(origin, `/ws/camera/${role}`, token));
    ws.binaryType = "arraybuffer";
    ws.onmessage = (ev) => {
      try {
        const f = parseCameraFrame(ev.data as ArrayBuffer);
        const c = canvas.current;
        if (!c) return;
        if (c.width !== f.header.w || c.height !== f.header.h) {
          c.width = f.header.w;
          c.height = f.header.h;
        }
        rgba = frameToRgba(f, rgba);
        c.getContext("2d")?.putImageData(new ImageData(rgba as Uint8ClampedArray<ArrayBuffer>, f.header.w, f.header.h), 0, 0);
        meter.add(Date.now(), f.header.t_glass_ns);
        if (!got) {
          got = true;
          setLive(true);
          setErr(null);
        }
        if (meter.frames % 10 === 0) setStat({ label: f.header.synthetic ? "synthetic" : meter.label(), fps: meter.fps(), latency: meter.latencyMs(50) });
      } catch (e) {
        setErr(e instanceof Error ? e.message : String(e));
      }
    };
    ws.onerror = () => {
      if (!got) setLive(false);
    };
    ws.onclose = () => setLive(false);
    return () => ws.close();
  }, [token, origin, role, open]);
  useEffect(() => {
    if (!open || live) return;
    let alive = true;
    let url: string | null = null;
    let busy = false; // one frame request at a time
    const tick = async () => {
      if (busy) return;
      busy = true;
      try {
        const buf = await a.api.binary(`/api/v1/cameras/${role}/frame`);
        if (!alive) return;
        const next = URL.createObjectURL(new Blob([buf], { type: "image/png" }));
        if (url) URL.revokeObjectURL(url);
        url = next;
        setSrc(next);
        setErr(null);
      } catch (e) {
        if (alive) setErr(e instanceof Error ? e.message : String(e));
      } finally {
        busy = false;
      }
    };
    void tick();
    const t = setInterval(() => void tick(), 500); // 2 Hz poll while no stream is open
    return () => {
      alive = false;
      clearInterval(t);
      if (url) URL.revokeObjectURL(url);
    };
  }, [a, role, open, live]);
  return (
    <div className="inset" data-testid="camera-inset" data-live={live ? "1" : "0"} data-fps={stat.fps.toFixed(2)} data-latency-ms={Number.isNaN(stat.latency) ? "" : stat.latency.toFixed(1)}>
      <div className="panel-h">
        <Camera aria-hidden /> Camera
        <select className="field" style={{ width: 110, minHeight: 20, padding: "0 4px", marginLeft: 6 }} value={role} onChange={(e) => setRole(e.target.value)} aria-label="Camera">
          {CAMERAS.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        {live && stat.label && (
          <span className="muted" style={{ fontSize: 10, marginLeft: 6, whiteSpace: "nowrap" }} data-testid="camera-rate">
            {stat.label}
          </span>
        )}
        <div className="actions">
          <button className="btn ghost icon" style={{ minHeight: 20, minWidth: 20 }} aria-label={open ? "Hide camera" : "Show camera"} onClick={() => setOpen(!open)}>
            {open ? <EyeOff /> : <Eye />}
          </button>
        </div>
      </div>
      {open && <canvas ref={canvas} aria-label={`Live ${role} stream`} style={{ display: live ? "block" : "none", width: "100%" }} />}
      {open && !live && (src && !err ? <img src={src} alt={`Latest ${role} frame`} /> : <div className="muted" style={{ padding: 8, fontSize: 12 }}>{err ?? "waiting for a frame"}</div>)}
    </div>
  );
}
