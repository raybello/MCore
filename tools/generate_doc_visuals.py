#!/usr/bin/env python3
"""Auto-generate MCore documentation visuals from live CAD, placements.yaml, and SW-ORC.

Never hard-code doc visuals: every cell/station/unit render, recipe path diagram, and motion GIF
is generated deterministically from:
  - 00-program/units.yaml
  - 00-program/layout/placements.yaml & materials.yaml
  - Each unit's CAD STEP export (<unit>/02-design/cad/export/<UNIT>.step or placements.yaml `step:`)
  - SW-ORC recipes (mcore_orc/recipes/*.yaml), kinematics, poses, and arm link meshes

Usage:
  /Users/raybello/.venvs/mcore-cad/bin/python tools/generate_doc_visuals.py
  python3 tools/generate_doc_visuals.py --only deck,stations,units,recipes,gifs
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc"))

import assemble_cell as AC  # noqa: E402
import render as R  # noqa: E402

LAYOUT = ROOT / "00-program" / "layout"
RECIPES_DIR = ROOT / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc" / "mcore_orc" / "recipes"
OUT_DEFAULT = ROOT / "docs" / "generated"

STATION_GROUPS = {
    "precision-station": ("Precision station", ["PRS-"]),
    "arm-station": ("Arm station", ["ARM-"]),
    "wafer-io-station": ("Wafer I/O station", ["WIO-"]),
    "coat-station": ("Coat station", ["CTS-"]),
    "wet-station": ("Wet station", ["WET-"]),
    "cure-station": ("Cure station", ["CUR-"]),
    "feeder-station": ("Feeder station", ["FDR-"]),
    "frame-enclosure": ("Frame & enclosure", ["FRM-"]),
    "electronics": ("Electronics", ["ELC-"]),
}

HIDE_FOR_DECK = ("FRM-ENC", "FRM-STD", "ELC-")
DECK_BOX = (np.array([20.0, 20.0, 180.0]), np.array([980.0, 830.0, 760.0]))
WAFER_RADIUS_MM = 50.0


def _font(size: int):
    for p in (
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else ""


def _git_sha() -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "--short=12", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return "worktree"


def load_all_unit_meshes():
    """Load and tessellate every hardware/electronics unit once in bench coordinates."""
    registry = yaml.safe_load((ROOT / "00-program" / "units.yaml").read_text())
    layout = yaml.safe_load((LAYOUT / "placements.yaml").read_text())
    mats = R.Materials(LAYOUT / "materials.yaml")
    frames = layout.get("frames") or {}
    entries = layout.get("units") or {}
    bench = layout["bench"]["size"]
    hw_units = [u for u in registry["units"] if u["kind"] in AC.HW_KINDS]

    unit_data: dict[str, dict] = {}
    for unit in hw_units:
        uid = unit["id"]
        e = entries.get(uid)
        if e is None:
            continue
        m = AC.frame_matrix(e.get("frame"), frames) @ R.transform(
            e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0])
        )
        exp = AC.export_path(unit)
        step = exp if exp.exists() else (ROOT / e["step"] if e.get("step") else None)
        if step is not None and not step.exists():
            step = None

        meshes: list[R.Mesh] = []
        source = "envelope"
        if step is not None:
            parts = R.read_step(step)
            skip = e.get("exclude") or []
            parts = [p for p in parts if not any(fnmatch.fnmatchcase(p.name, s) for s in skip)]
            meshes = R.meshes_from_parts(parts, uid, mats, m)
            source = "cad" if meshes else "envelope"

        if not meshes:
            env = e.get("envelope")
            if not env:
                continue
            lo, hi = np.array(env["min"], float), np.array(env["max"], float)
            v, f = R.box_mesh(lo, hi)
            look = mats.resolve(uid, "envelope")
            if look.source == "default":
                look = mats.envelope_look()
            meshes = [R.Mesh(name=f"{uid}/envelope", vertices=v, faces=f, look=look, outline=True, label=uid)]
        else:
            lo = np.min([x.vertices.min(0) for x in meshes], axis=0)
            hi = np.max([x.vertices.max(0) for x in meshes], axis=0)

        unit_data[uid] = {
            "unit": unit,
            "entry": e,
            "source": source,
            "step": str(step.relative_to(ROOT)) if step else None,
            "meshes": meshes,
            "bounds": (np.asarray(lo, float), np.asarray(hi, float)),
        }
    return layout, bench, unit_data


def _deck_slab_mesh() -> R.Mesh:
    v, f = R.box_mesh((30.0, 30.0, 180.0), (970.0, 820.0, 186.18))
    return R.Mesh(name="deck_slab", vertices=v, faces=f, look=R.Look(colour=(0.82, 0.84, 0.86)))


def _bounds_of(meshes: list[R.Mesh]) -> tuple[np.ndarray, np.ndarray]:
    lo = np.min([m.vertices.min(0) for m in meshes], axis=0)
    hi = np.max([m.vertices.max(0) for m in meshes], axis=0)
    return lo, hi


def generate_deck_overview(out_dir: Path, unit_data: dict[str, dict]) -> list[str]:
    """Generate top + isometric overview of the full cell deck (enclosure hidden)."""
    deck_meshes = [_deck_slab_mesh()]
    for uid, d in unit_data.items():
        if uid.startswith(HIDE_FOR_DECK):
            continue
        deck_meshes.extend(d["meshes"])

    imgs = []
    for view, title in (("top", "Cell Deck · Top View"), ("iso", "Cell Deck · Isometric")):
        cam = R.Camera.named(view, DECK_BOX)
        cam.margin = 0.04
        imgs.append(
            R.render(
                deck_meshes, cam, size=(680, 540), title=title,
                caption="Auto-generated from placements.yaml + unit CAD (enclosure hidden)",
            )
        )
    out_path = out_dir / "cell_deck_overview.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    R.sheet(imgs, cols=2).save(out_path, optimize=True)
    print(f"wrote {out_path.relative_to(ROOT)}", flush=True)
    return [str(out_path.relative_to(ROOT))]


def generate_station_renders(out_dir: Path, unit_data: dict[str, dict]) -> list[str]:
    """Generate 2-view renders (iso + top) for each station / physical subsystem."""
    st_dir = out_dir / "stations"
    st_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    for slug, (label, prefixes) in STATION_GROUPS.items():
        meshes: list[R.Mesh] = []
        included: list[str] = []
        for uid, d in unit_data.items():
            if any(uid.startswith(p) for p in prefixes):
                meshes.extend(d["meshes"])
                included.append(uid)
        if not meshes:
            continue
        bounds = _bounds_of(meshes)
        dims = bounds[1] - bounds[0]
        imgs = []
        for view, vlabel in (("iso", "Isometric"), ("top", "Top")):
            cam = R.Camera.named(view, bounds)
            cam.margin = 0.08
            imgs.append(
                R.render(
                    meshes, cam, size=(520, 420),
                    title=f"{label} · {vlabel}",
                    caption=f"Units: {', '.join(included)} · {dims[0]:.0f}×{dims[1]:.0f}×{dims[2]:.0f} mm",
                )
            )
        out_path = st_dir / f"{slug}.png"
        R.sheet(imgs, cols=2).save(out_path, optimize=True)
        written.append(str(out_path.relative_to(ROOT)))
        print(f"wrote {out_path.relative_to(ROOT)}", flush=True)
    return written


def generate_unit_renders(out_dir: Path, unit_data: dict[str, dict]) -> list[str]:
    """Generate 2-view CAD renders (iso + top) for every hardware/electronics unit."""
    u_dir = out_dir / "units"
    u_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    for uid, d in sorted(unit_data.items()):
        meshes = d["meshes"]
        bounds = d["bounds"]
        dims = bounds[1] - bounds[0]
        src_tag = "CAD" if d["source"] == "cad" else "Envelope"
        imgs = []
        for view, vlabel in (("iso", "Isometric"), ("top", "Top")):
            cam = R.Camera.named(view, bounds)
            cam.margin = 0.10
            imgs.append(
                R.render(
                    meshes, cam, size=(460, 380),
                    title=f"{uid} ({src_tag}) · {vlabel}",
                    caption=f"{dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm · bench frame",
                )
            )
        out_path = u_dir / f"{uid}.png"
        R.sheet(imgs, cols=2).save(out_path, optimize=True)
        written.append(str(out_path.relative_to(ROOT)))
        print(f"wrote {out_path.relative_to(ROOT)}", flush=True)
    return written


def _station_xy_map(layout: dict) -> dict[str, tuple[float, float]]:
    """Return bench (x, y) coordinates for every handoff station and tool rack slot."""
    from mcore_orc import poses as P

    pts: dict[str, tuple[float, float]] = {}
    for st, h in (layout.get("handoffs") or {}).items():
        xy = h.get("xy")
        if xy and len(xy) >= 2:
            pts[st] = (float(xy[0]), float(xy[1]))
    for slot, (xy, _z, _yaw) in P.RACK.items():
        pts[f"RCK:{slot}"] = (float(xy[0]), float(xy[1]))
    pts["PRS-DCK"] = (float(P.DOCK[0][0]), float(P.DOCK[0][1]))
    pts["ARM-INT"] = (480.0, 400.0)
    return pts


def _draw_arrow(draw: ImageDraw.ImageDraw, p0, p1, color, width=3):
    draw.line([p0, p1], fill=color, width=width)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    ux, uy = dx / L, dy / L
    # Place arrowhead slightly before endpoint so it doesn't obscure the node circle
    tip = (p1[0] - ux * 14, p1[1] - uy * 14)
    left = (tip[0] - ux * 11 - uy * 6, tip[1] - uy * 11 + ux * 6)
    right = (tip[0] - ux * 11 + uy * 6, tip[1] - uy * 11 - ux * 6)
    draw.polygon([tip, left, right], fill=color)


def generate_recipe_path_visuals(out_dir: Path, layout: dict, unit_data: dict[str, dict]) -> list[str]:
    """Generate live top-down path overlays for every SW-ORC recipe YAML."""
    r_dir = out_dir / "recipes"
    r_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    deck_meshes = [_deck_slab_mesh()]
    for uid, d in unit_data.items():
        if uid.startswith(HIDE_FOR_DECK):
            continue
        deck_meshes.extend(d["meshes"])

    size = (960, 760)
    cam = R.Camera.named("top", DECK_BOX)
    cam.margin = 0.06
    base_img = R.render(deck_meshes, cam, size=size, title="", caption="")

    # Compute exact world-to-pixel projection matching render.render()
    right, up, _d = cam.basis()
    lo, hi = DECK_BOX
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    cu, cv = corners @ right, corners @ up
    w, h = size
    usable_w = w * (1 - 2 * cam.margin)
    usable_h = h * (1 - 2 * cam.margin)
    scale = min(usable_w / max(float(np.ptp(cu)), 1e-9), usable_h / max(float(np.ptp(cv)), 1e-9))
    u_mid, v_mid = (cu.max() + cu.min()) / 2, (cv.max() + cv.min()) / 2
    y_mid = h * cam.margin + usable_h / 2

    def to_px(xy: tuple[float, float]) -> tuple[float, float]:
        pt = np.array([xy[0], xy[1], 300.0])
        px = w / 2 + (float(pt @ right) - u_mid) * scale
        py = y_mid - (float(pt @ up) - v_mid) * scale
        return (float(px), float(py))

    station_xy = _station_xy_map(layout)
    seg_colors = {
        "front": (37, 99, 235),     # blue
        "mid": (217, 119, 6),       # amber
        "back1": (5, 150, 105),     # emerald
        "back2": (147, 51, 234),    # purple
        "default": (37, 99, 235),
    }
    tool_slot = {"scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}

    f_title = _font(20)
    f_label = _font(13)
    f_badge = _font(11)

    for rpath in sorted(RECIPES_DIR.glob("*.yaml")):
        rec = yaml.safe_load(rpath.read_text())
        name = rec["name"]
        title = rec.get("title", name)
        flow = rec.get("flow") or []

        # Create canvas with header and legend footer
        canvas = Image.new("RGB", (w, h + 110), (248, 250, 252))
        canvas.paste(base_img, (0, 44))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, w, 44], fill=(15, 23, 42))
        draw.text((16, 11), f"Recipe Path: {name} — {title}", fill=(248, 250, 252), font=f_title)

        def shift(pt):
            return (pt[0], pt[1] + 44)

        # Trace transfers & tool docks
        current = "WIO-CAS"
        transfers: list[tuple[int, str, str, str]] = []
        tool_moves: list[tuple[str, str]] = []
        step_num = 0
        for step in flow:
            act = step.get("action")
            args = step.get("args") or {}
            seg = step.get("segment", "default")
            if act == "transfer":
                src = current if args.get("from") == "@current" else args.get("from", current)
                dst = args.get("to")
                if src in station_xy and dst in station_xy:
                    step_num += 1
                    transfers.append((step_num, src, dst, seg))
                if dst:
                    current = dst
            elif act == "dock_tool":
                tname = args.get("tool")
                if tname in tool_slot:
                    tool_moves.append((tname, tool_slot[tname]))

        # Draw dashed tool-change links (Rack -> PRS-DCK)
        dock_px = shift(to_px(station_xy["PRS-DCK"]))
        for tname, rkey in tool_moves:
            if rkey in station_xy:
                rp = shift(to_px(station_xy[rkey]))
                draw.line([rp, dock_px], fill=(220, 38, 38), width=2)
                draw.ellipse([rp[0] - 6, rp[1] - 6, rp[0] + 6, rp[1] + 6], fill=(220, 38, 38), outline=(255, 255, 255))
                draw.text((rp[0] + 9, rp[1] - 7), f"{tname}", fill=(185, 28, 28), font=f_badge)

        # Draw wafer transfers with slight perpendicular offset for bidirectional edges
        pair_count: dict[tuple[str, str], int] = {}
        for idx, src, dst, seg in transfers:
            p0 = shift(to_px(station_xy[src]))
            p1 = shift(to_px(station_xy[dst]))
            key = tuple(sorted((src, dst)))
            k = pair_count.get(key, 0)
            pair_count[key] = k + 1
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = max(math.hypot(dx, dy), 1.0)
            nx, ny = -dy / L, dx / L
            off = (k - 0.5) * 10.0 if k > 0 else 0.0
            q0 = (p0[0] + nx * off, p0[1] + ny * off)
            q1 = (p1[0] + nx * off, p1[1] + ny * off)
            col = seg_colors.get(seg, seg_colors["default"])
            _draw_arrow(draw, q0, q1, col, width=3)
            # Number badge near midpoint
            mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
            draw.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=col, outline=(255, 255, 255))
            draw.text((mx - (6 if idx >= 10 else 3), my - 6), str(idx), fill=(255, 255, 255), font=f_badge)

        # Draw station nodes
        visited = sorted({s for _, a, b, _ in transfers for s in (a, b)})
        for st in visited:
            px, py = shift(to_px(station_xy[st]))
            draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=(15, 23, 42), outline=(255, 255, 255), width=2)
            # Pill label
            tw = len(st) * 7 + 10
            draw.rectangle([px + 12, py - 9, px + 12 + tw, py + 9], fill=(15, 23, 42))
            draw.text((px + 16, py - 7), st, fill=(248, 250, 252), font=f_badge)

        # Footer legend
        fy = h + 44
        draw.rectangle([0, fy, w, fy + 66], fill=(241, 245, 249))
        draw.line([(0, fy), (w, fy)], fill=(203, 213, 225), width=1)
        leg_x = 16
        for label, col in (
            ("Front / Transfer", seg_colors["front"]),
            ("Mid (Scribe/Wet)", seg_colors["mid"]),
            ("Back 1 (Dispense/Place/Cure)", seg_colors["back1"]),
            ("Back 2 (Probe/Unload)", seg_colors["back2"]),
            ("Tool Dock (RCK↔PRS-DCK)", (220, 38, 38)),
        ):
            draw.rectangle([leg_x, fy + 12, leg_x + 14, fy + 26], fill=col)
            draw.text((leg_x + 20, fy + 12), label, fill=(30, 41, 59), font=f_label)
            leg_x += len(label) * 7 + 36
        draw.text(
            (16, fy + 40),
            f"Auto-generated from live placements.yaml + {rpath.name} ({len(transfers)} wafer transfers, "
            f"{len(tool_moves)} tool dockings) · commit {_git_sha()}",
            fill=(71, 85, 105), font=f_badge,
        )

        out_path = r_dir / f"{name}_path.png"
        canvas.save(out_path, optimize=True)
        written.append(str(out_path.relative_to(ROOT)))
        print(f"wrote {out_path.relative_to(ROOT)}", flush=True)
    return written


ARM_COLLISION_NPZ = (
    ROOT / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc"
    / "mcore_orc" / "twin" / "data" / "b601dm_collision.npz"
)
ARM_LINKS = ("base_link", "link1", "link2", "link3", "link4", "link5", "link6")
_ARM_NPZ_CACHE = None


def _arm_meshes(q_deg: list[float], wafer: bool = False):
    """Build B601-DM arm link meshes + fork + optional wafer at joint pose q_deg."""
    global _ARM_NPZ_CACHE
    from mcore_orc import kinematics as K

    if _ARM_NPZ_CACHE is None:
        _ARM_NPZ_CACHE = np.load(ARM_COLLISION_NPZ, allow_pickle=False)
    z = _ARM_NPZ_CACHE

    fr = K.fk_frames(K.rad(q_deg))
    off = np.eye(4)
    off[2, 3] = K.DECK_TOP_Z
    arm_col = (0.35, 0.42, 0.52)
    fork_col = (0.88, 0.72, 0.18)
    wafer_col = (0.18, 0.22, 0.28)
    out = []
    for ln, mat in zip(ARM_LINKS, fr):
        mm = off @ mat
        mm[:3, 3] *= 1000.0
        v = z[f"{ln}::v"] @ mm[:3, :3].T + mm[:3, 3]
        out.append(R.Mesh(name=ln, vertices=v, faces=z[f"{ln}::f"], look=R.Look(colour=arm_col)))

    # Add simple fork paddle + wafer at TCP using live kinematics.tcp
    p_m, rot = K.tcp(K.rad(q_deg), K.tool_model("fork"))
    p_mm = np.array([p_m[0] * 1000.0, p_m[1] * 1000.0, p_m[2] * 1000.0 + 186.18])
    m = np.eye(4)
    m[:3, :3] = rot
    m[:3, 3] = p_mm
    fv, ff = R.box_mesh((-18.0, -45.0, -2.0), (18.0, 55.0, 2.0))
    out.append(R.Mesh(name="fork_paddle", vertices=R.apply(m, fv), faces=ff, look=R.Look(colour=fork_col)))
    if wafer:
        # Octagonal wafer disc at TCP
        angles = np.linspace(0, 2 * np.pi, 17)[:-1]
        top = np.column_stack([WAFER_RADIUS_MM * np.cos(angles), WAFER_RADIUS_MM * np.sin(angles), np.full(16, 3.0)])
        bot = np.column_stack([WAFER_RADIUS_MM * np.cos(angles), WAFER_RADIUS_MM * np.sin(angles), np.full(16, 2.2)])
        c_top = np.array([[0.0, 0.0, 3.0]])
        c_bot = np.array([[0.0, 0.0, 2.2]])
        wv = np.vstack([c_top, c_bot, top, bot])
        wf = []
        for i in range(16):
            j = (i + 1) % 16
            wf.append([0, 2 + i, 2 + j])
            wf.append([1, 18 + j, 18 + i])
            wf.append([2 + i, 18 + i, 2 + j])
            wf.append([2 + j, 18 + i, 18 + j])
        out.append(
            R.Mesh(name="wafer", vertices=R.apply(m, wv), faces=np.array(wf), look=R.Look(colour=wafer_col))
        )
    return out


def _save_gif(frames: list[Image.Image], path: Path, duration_ms: int = 180):
    path.parent.mkdir(parents=True, exist_ok=True)
    pal = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=128) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=duration_ms, loop=0, optimize=True)
    kb = path.stat().st_size / 1024
    print(f"wrote {path.relative_to(ROOT)} ({len(frames)} frames, {kb:.0f} KB)", flush=True)


def generate_motion_gifs(out_dir: Path, unit_data: dict[str, dict]) -> list[str]:
    """Generate animated motion GIFs from live SW-ORC poses + placements.yaml."""
    from mcore_orc import kinematics as K
    from mcore_orc import poses as P

    written: list[str] = []
    deck_meshes = [_deck_slab_mesh()]
    for uid, d in unit_data.items():
        if uid.startswith(HIDE_FOR_DECK) or uid == "ARM-INT":
            continue
        deck_meshes.extend(d["meshes"])

    # 1. Recipe motion GIFs (e2e-smoke and tv1)
    r_dir = out_dir / "recipes"
    r_dir.mkdir(parents=True, exist_ok=True)
    cam_deck = R.Camera.named("iso", DECK_BOX)
    cam_deck.margin = 0.04

    for rpath in sorted(RECIPES_DIR.glob("*.yaml")):
        rec = yaml.safe_load(rpath.read_text())
        name = rec["name"]
        flow = rec.get("flow") or []

        # Collect key transfer waypoints (pick seat -> transit -> place seat)
        keyframes: list[tuple[list[float], bool, str]] = [(list(K.PARK_DEG), False, "Park")]
        current = "WIO-CAS"
        for step in flow:
            if step.get("action") != "transfer":
                continue
            args = step.get("args") or {}
            src = current if args.get("from") == "@current" else args.get("from", current)
            dst = args.get("to")
            if not dst:
                continue
            try:
                pk = P.wafer_path(src, "pick", slot=1 if src == "WIO-CAS" else None)
                pl = P.wafer_path(dst, "place", slot=1 if dst == "WIO-CAS" else None)
                q_pk_app = pk.segments[0].q[0]
                q_pk_seat = pk.segments[min(3, len(pk.segments) - 1)].q[-1]
                q_pl_app = pl.segments[0].q[0]
                q_pl_seat = pl.segments[min(3, len(pl.segments) - 1)].q[-1]
                keyframes.append((q_pk_app, False, f"Approach {src}"))
                keyframes.append((q_pk_seat, True, f"Pick @ {src}"))
                keyframes.append((q_pl_app, True, f"Transfer {src} → {dst}"))
                keyframes.append((q_pl_seat, False, f"Place @ {dst}"))
            except Exception as exc:
                print(f"  WARN recipe {name} transfer {src}->{dst}: {exc}", flush=True)
            current = dst
        keyframes.append((list(K.PARK_DEG), False, "Return to Park"))

        # Downsample evenly if recipe is long (e.g. tv1) so GIF stays crisp and compact (~32 frames max)
        max_frames = 34
        if len(keyframes) > max_frames:
            idxs = np.linspace(0, len(keyframes) - 1, max_frames, dtype=int)
            keyframes = [keyframes[i] for i in idxs]

        frames: list[Image.Image] = []
        for idx, (q, has_wafer, label) in enumerate(keyframes, 1):
            scene_meshes = deck_meshes + _arm_meshes(q, wafer=has_wafer)
            frames.append(
                R.render(
                    scene_meshes, cam_deck, size=(560, 440), ssaa=1,
                    title=f"{name} · {label} ({idx}/{len(keyframes)})",
                    caption="Live SW-ORC kinematics + placements.yaml · B601-DM + fork + wafer",
                )
            )
        out_path = r_dir / f"{name}_motion.gif"
        _save_gif(frames, out_path, duration_ms=260)
        written.append(str(out_path.relative_to(ROOT)))

    # 2. Close-up station hand-off GIFs (CTS-SPN layout E & PRS-CHK)
    h_dir = out_dir / "handoffs"
    h_dir.mkdir(parents=True, exist_ok=True)
    handoff_specs = [
        ("cts_spn_handoff.gif", "CTS-SPN", (np.array([340.0, 20.0, 180.0]), np.array([720.0, 360.0, 560.0]))),
        ("prs_chk_handoff.gif", "PRS-CHK", (np.array([560.0, 380.0, 186.0]), np.array([960.0, 810.0, 720.0]))),
    ]
    for fname, station, box in handoff_specs:
        try:
            pl = P.wafer_path(station, "place")
            pk = P.wafer_path(station, "pick")
            pts: list[tuple[list[float], bool, str]] = []
            for seg in pl.segments:
                pts.append((seg.q[0], seg.wafer, f"Place · {seg.label}"))
                if len(seg.q) > 1:
                    pts.append((seg.q[-1], seg.wafer, f"Place · {seg.label}"))
            for seg in pk.segments:
                pts.append((seg.q[0], seg.wafer, f"Pick · {seg.label}"))
                if len(seg.q) > 1:
                    pts.append((seg.q[-1], seg.wafer, f"Pick · {seg.label}"))
            # Keep ~24 frames max
            if len(pts) > 24:
                idxs = np.linspace(0, len(pts) - 1, 24, dtype=int)
                pts = [pts[i] for i in idxs]
            cam = R.Camera.named("iso", box)
            cam.margin = 0.06
            frames = []
            for q, has_wafer, label in pts:
                frames.append(
                    R.render(
                        deck_meshes + _arm_meshes(q, wafer=has_wafer), cam, size=(540, 420), ssaa=1,
                        title=f"{station} Hand-off · {label}",
                        caption="Auto-generated from SW-ORC wafer_path() + placements.yaml",
                    )
                )
            out_path = h_dir / fname
            _save_gif(frames, out_path, duration_ms=220)
            written.append(str(out_path.relative_to(ROOT)))
        except Exception as exc:
            print(f"  WARN handoff GIF {station}: {exc}", flush=True)

    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument(
        "--only", default="deck,stations,units,recipes,gifs",
        help="Comma-separated subsets to generate: deck,stations,units,recipes,gifs",
    )
    ap.add_argument("--out", default=str(OUT_DEFAULT), help="Output directory (default: docs/generated)")
    args = ap.parse_args(argv)

    want = {s.strip().lower() for s in args.only.split(",") if s.strip()}
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Loading unit CAD and placements.yaml ...", flush=True)
    layout, _bench, unit_data = load_all_unit_meshes()
    print(f"Loaded {len(unit_data)} hardware/electronics units.", flush=True)

    written: list[str] = []
    if "deck" in want:
        written.extend(generate_deck_overview(out_dir, unit_data))
    if "stations" in want:
        written.extend(generate_station_renders(out_dir, unit_data))
    if "units" in want:
        written.extend(generate_unit_renders(out_dir, unit_data))
    if "recipes" in want:
        written.extend(generate_recipe_path_visuals(out_dir, layout, unit_data))
    if "gifs" in want:
        written.extend(generate_motion_gifs(out_dir, unit_data))

    all_files = sorted(
        str(p.relative_to(ROOT))
        for p in out_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in (".png", ".gif")
    )
    manifest = {
        "commit": _git_sha(),
        "inputs": {
            "placements_yaml": _sha256(LAYOUT / "placements.yaml"),
            "materials_yaml": _sha256(LAYOUT / "materials.yaml"),
            "units_yaml": _sha256(ROOT / "00-program" / "units.yaml"),
            "recipes": {p.name: _sha256(p) for p in sorted(RECIPES_DIR.glob("*.yaml"))},
        },
        "files": all_files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Done: {len(manifest['files'])} visuals generated into {out_dir.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
