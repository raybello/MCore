"use client";
import { Box, Camera, Eye, EyeOff, Maximize, OctagonX, TriangleAlert, Unplug } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { CellView } from "@/twin/CellView";
import type { ViewName } from "@/twin/math";
import { useActions, useApp, useAppStore } from "./context";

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
  const [ready, setReady] = useState(false);
  const [enclosure, setEnclosure] = useState(false);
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
        <span className="chip">
          <Box /> Cell twin (SW-ORC geometry)
        </span>
        {red > 0 && (
          <span className="chip tone-red" data-testid="legend-red">
            <OctagonX /> {red} collision / contact
          </span>
        )}
        {amber > 0 && (
          <span className="chip tone-amber" data-testid="legend-amber">
            <TriangleAlert /> {amber} below rule
          </span>
        )}
        {loading && <span className="chip tone-info">{loading}</span>}
      </div>
      <div className="vtools" role="toolbar" aria-label="View">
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
      </div>
      {(link === "stale" || link === "down") && (
        <div className="overlay-stale" data-testid="stale-overlay">
          <span className="chip tone-warn">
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
  const [role, setRole] = useState(CAMERAS[0]!);
  const [src, setSrc] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState(true);
  useEffect(() => {
    if (!open) return;
    let alive = true;
    let url: string | null = null;
    const tick = async () => {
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
      }
    };
    void tick();
    const t = setInterval(() => void tick(), 500); // 2 Hz poll until SW-ORC streams (C2, MCORE-234)
    return () => {
      alive = false;
      clearInterval(t);
      if (url) URL.revokeObjectURL(url);
    };
  }, [a, role, open]);
  return (
    <div className="inset" data-testid="camera-inset">
      <div className="panel-h">
        <Camera aria-hidden /> Camera
        <select className="field" style={{ width: 110, minHeight: 20, padding: "0 4px", marginLeft: 6 }} value={role} onChange={(e) => setRole(e.target.value)} aria-label="Camera">
          {CAMERAS.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <div className="actions">
          <button className="btn ghost icon" style={{ minHeight: 20, minWidth: 20 }} aria-label={open ? "Hide camera" : "Show camera"} onClick={() => setOpen(!open)}>
            {open ? <EyeOff /> : <Eye />}
          </button>
        </div>
      </div>
      {open && (src && !err ? <img src={src} alt={`Latest ${role} frame`} /> : <div className="muted" style={{ padding: 8, fontSize: 12 }}>{err ?? "waiting for a frame"}</div>)}
    </div>
  );
}
