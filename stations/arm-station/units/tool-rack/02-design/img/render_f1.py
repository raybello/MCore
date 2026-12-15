#!/usr/bin/env python3
"""ARM-RCK PM round 3 (SW-ORC finding F1, MCORE-226) visuals, on the shared renderer (tools/render.py) and the SW-ORC
digital twin (platform/software/units/orchestrator/02-design/orc: geometry from placements.yaml + the CAD exports,
moving bodies and pair rules exactly as the engine checks them).

    python3 img/render_f1.py          # writes img/f1_top_before_after.png, img/f1_handoffs.gif

* f1_top_before_after.png: top view of the rack and the arm corridor, slot 5 fork cradle at (440, 580) (before) and
  (720, 410) (after), each with the arm at the CTS-SPN hand-off sample nearest to the rack.
* f1_handoffs.gif: CTS-SPN place, WET-BNC place (lids and shutter open) with the cradle where it was (first part) and
  where it is now, then the fork placed into slot 5. Arm, fork and wafer bodies are red in a frame with contact,
  amber below the rule (20 mm to another station, 10 mm links to their own station), grey otherwise.
"""
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "platform/software/units/orchestrator/02-design/orc"))
import render as R  # noqa: E402
from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc import poses as P  # noqa: E402
from mcore_orc.twin.geometry import load_cell  # noqa: E402
from mcore_orc.twin.validator import Twin  # noqa: E402

OLD = ((440.0, 580.0), -120.0)
FORK_TOOLS = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
FORK_PARKED = {"fork": "RCK:5", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LIDS = {"CTS-SPN": ("CTS-SPN.lid",), "WET-BNC": ("WET-BNC.lid", "WET-EXH.shutter")}
SKIP = ("FRM-ENC", "ELC-")
COL = {"red": (0.86, 0.15, 0.15), "amber": (0.96, 0.62, 0.10), "ok": (0.55, 0.60, 0.68)}
HILITE = R.Look(material="slot 5 cradle", colour=(0.10, 0.45, 0.85))
MATS = R.Materials()


def is_s5(p):
    return (p.unit == "ARM-RCK" and (" s5" in p.name or ((" base plate E" in p.name) or (" pads E" in p.name)))) \
        or p.unit == "ARM-WEE"


def moved(geo, xy, yaw):
    """the slot 5 cradle and the parked fork moved rigidly from the current slot 5 pose to (xy, yaw)."""
    (x0, y0), _, yaw0 = P.RACK[5]
    a = math.radians(yaw - yaw0)
    c, s = math.cos(a), math.sin(a)
    for p in geo.parts:
        if is_s5(p):
            q = p.verts - [x0, y0, 0]
            p.verts = np.column_stack([c * q[:, 0] - s * q[:, 1] + xy[0], s * q[:, 0] + c * q[:, 1] + xy[1], q[:, 2]])
    return geo


def scene(geo, absent=()):
    out = []
    for p in geo.parts:
        if p.unit.startswith(SKIP) or p.unit in absent:
            continue
        look = HILITE if is_s5(p) and p.unit == "ARM-RCK" else MATS.resolve(p.unit, p.name)
        out.append(R.Mesh(name=f"{p.unit}/{p.name}", vertices=p.verts, faces=p.faces, look=look))
    return out


_HULL = {}


def arm_meshes(tw, q, tool, wafer, status_of):
    out = []
    for body, m in tw.placed_moving(q, tool, wafer):
        if body.name not in _HULL:
            h = trimesh.convex.convex_hull(body.local_verts)
            _HULL[body.name] = (np.asarray(h.vertices), np.asarray(h.faces))
        v, f = _HULL[body.name]
        st = status_of.get(body.name, "ok")
        out.append(R.Mesh(name=f"ARM/{body.name}", vertices=v @ m[:3, :3].T + m[:3, 3], faces=f,
                          look=R.Look(material=st, colour=COL[st])))
    return out


def check(tw, q, tool, wafer, own, contact):
    r = tw.check_pose(q, tool, wafer, own, contact)
    st = {}
    for v in r.violations:
        if v.a in ("joints",):
            continue
        if {"ok": 0, "amber": 1, "red": 2}[v.status] > {"ok": 0, "amber": 1, "red": 2}[st.get(v.a, "ok")]:
            st[v.a] = v.status
    rck = [p for p in r.min_by_pair if p.b == "ARM-RCK" and not (contact == "tool" and p.a.startswith(("tool", "fork")))]
    d = min((p.distance_mm for p in rck), default=float("nan"))
    part = min(rck, key=lambda p: p.distance_mm).b_part if rck else ""
    return r, st, d, part


def twin_for(xy_yaw):
    geo = load_cell()
    if xy_yaw is not None:
        moved(geo, *xy_yaw)
    return Twin(geo=geo), geo


def set_scene(tw, locs, station):
    tw.sync_tools(locs)
    for k in tw.articulation_values:
        tw.set_articulation(k, 1.0 if k in LIDS.get(station, ()) else 0.0)


def lid_geo(tw, geo):
    """static meshes with the articulations as currently set in the twin (open lids drawn open)."""
    meshes = []
    for b in tw.static:
        if b.unit.startswith(SKIP) or b.unit in tw.absent:
            continue
        m = tw.articulation_matrix(b.articulation, tw.articulation_values[b.articulation], b) if b.articulation else None
        v = b.verts if m is None else b.verts @ m[:3, :3].T + m[:3, 3]
        s5 = np.array([" s5" in n or " base plate E" in n or " pads E" in n for n in b.part_of_face]) \
            if b.unit == "ARM-RCK" else np.zeros(len(b.faces), bool)
        if s5.any():
            meshes.append(R.Mesh(name="ARM-RCK/slot 5 cradle", vertices=v, faces=b.faces[s5], look=HILITE))
        rest = b.faces[~s5]
        if len(rest):
            meshes.append(R.Mesh(name=f"{b.unit}/{b.key}", vertices=v, faces=rest, look=MATS.resolve(b.unit, b.key)))
    return meshes


def nearest_sample(tw, plan, station):
    """the CTS sample with the smallest clearance between the arm and ARM-RCK."""
    best = None
    for seg in plan.segments:
        for q in seg.q:
            _, st, d, part = check(tw, q, "fork", seg.wafer, station, "seat")
            if best is None or d < best[1]:
                best = (q, d, part, seg.wafer, st)
    return best


BOUNDS = (np.array([60.0, 60.0, 186.0]), np.array([960.0, 830.0, 760.0]))


def top_before_after():
    ims = []
    for label, xy_yaw in (("before: fork cradle (440, 580), yaw -120", OLD), ("after: fork cradle (720, 410), yaw -120", None)):
        tw, geo = twin_for(xy_yaw)
        set_scene(tw, FORK_TOOLS, "CTS-SPN")
        plan = P.wafer_path("CTS-SPN", "place")
        q, d, part, w, st = nearest_sample(tw, plan, "CTS-SPN")
        meshes = lid_geo(tw, geo) + arm_meshes(tw, q, "fork", w, st)
        cap = (f"CTS-SPN place, sample nearest the rack: {d:.1f} mm to {part} "
               f"({'CONTACT' if d <= 0 else ('below 20 mm' if d < 20 else 'meets 20 mm')}); blue = slot 5 cradle")
        ims.append(R.render(meshes, R.Camera.named("top", BOUNDS), size=(1100, 980), title=label, caption=cap))
        print(f"{label}: CTS nearest {d:.2f} mm ({part})", flush=True)
    sheet = R.sheet(ims, cols=2)
    sheet.save(HERE / "f1_top_before_after.png")
    print("wrote img/f1_top_before_after.png")


def frames_for(tw, geo, plan, tool, wafer_flags, station, contact, title, every):
    ims = []
    qs = [(q, seg.wafer) for seg in plan.segments for q in seg.q]
    qs = qs[::every] + [qs[-1]]
    cam = R.Camera.named("iso", BOUNDS)
    statics = lid_geo(tw, geo)
    for i, (q, w) in enumerate(qs):
        r, st, d, part = check(tw, q, tool, w if wafer_flags else False, station, contact)
        worst = "red" if "red" in st.values() else ("amber" if "amber" in st.values() else "ok")
        cap = (f"{title} · {i + 1}/{len(qs)} · nearest rack part {d:5.1f} mm ({part[:34] or "box gap"}) · "
               f"{ {'red': 'CONTACT', 'amber': 'below rule', 'ok': 'clear'}[worst]}")
        ims.append(R.render(statics + arm_meshes(tw, q, tool, w if wafer_flags else False, st), cam, size=(1000, 640),
                            title="ARM-RCK slot 5 fork cradle · SW-ORC twin (F1, MCORE-226)", caption=cap))
    return ims


def gif():
    ims = []
    tw, geo = twin_for(OLD)
    set_scene(tw, FORK_TOOLS, "CTS-SPN")
    ims += frames_for(tw, geo, P.wafer_path("CTS-SPN", "place"), "fork", True, "CTS-SPN", "seat",
                      "BEFORE (440, 580): CTS-SPN place", 6)
    tw, geo = twin_for(None)
    set_scene(tw, FORK_TOOLS, "CTS-SPN")
    ims += frames_for(tw, geo, P.wafer_path("CTS-SPN", "place"), "fork", True, "CTS-SPN", "seat",
                      "AFTER (720, 410): CTS-SPN place", 6)
    set_scene(tw, FORK_TOOLS, "WET-BNC")
    ims += frames_for(tw, geo, P.wafer_path("WET-BNC", "place"), "fork", True, "WET-BNC", "seat",
                      "AFTER (720, 410): WET-BNC place", 6)
    set_scene(tw, FORK_TOOLS, "RCK")
    ims += frames_for(tw, geo, P.tool_path("RCK:5", "release"), "fork", False, "RCK", "tool",
                      "AFTER: fork placed into slot 5 (own cradle = designed fit)", 2)
    pal = [im.convert("P", palette=Image.ADAPTIVE, colors=255) for im in ims]
    pal[0].save(HERE / "f1_handoffs.gif", save_all=True, append_images=pal[1:], duration=220, loop=0)
    print(f"wrote img/f1_handoffs.gif ({len(ims)} frames)")


if __name__ == "__main__":
    top_before_after()
    gif()
