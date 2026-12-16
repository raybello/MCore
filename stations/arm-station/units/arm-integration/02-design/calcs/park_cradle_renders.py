#!/usr/bin/env python3
"""Renders and GIFs of the park cradle (MCORE-240), from the CAD export and the calc data (tools/render.py renderer).

    python3 park_cradle_renders.py            # writes ../img/park_cradle_*.png / *.gif

Inputs: ../cad/export/ARM-INT.step (riser + cradle parts), the old export at git HEAD~ (P04 park rest) for the
before/after, data/park.json + data/park_sag.json (calcs/park_cradle.py), data/park_brep.json (cad/park_cradle_brep.py),
the SW-ORC twin (arm link meshes: vendor B601-DM collision meshes as decimated in the twin; tool envelopes).
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, os.environ.get("MCORE_ORC", str(ROOT / "platform/software/units/orchestrator/02-design/orc")))
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402
from mcore_orc.twin.selfcol import DATA, LINKS, link_poses_mm  # noqa: E402
from mcore_orc.twin.validator import Twin, sample_path  # noqa: E402

IMG = HERE.parent / "img"
PK = json.loads((HERE / "data" / "park.json").read_text())
SAG = json.loads((HERE / "data" / "park_sag.json").read_text())
BREP = json.loads((HERE / "data" / "park_brep.json").read_text()) if (HERE / "data" / "park_brep.json").exists() else []
PARK, PRE = PK["q_deg"], PK["preseat_deg"]
OLD = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]
VIA = [-75.0, -82.0, -20.0, 40.0, -4.0, -45.0]
S = PK["summary"]
MAT = R.Materials()
Z = np.load(DATA)
tw = Twin()
ARM_LOOK = MAT.resolve("ARM-INT", "B601-DM link")
TOOL_LOOK = R.Look(material="tool envelope", colour=(0.30, 0.32, 0.36), roughness=0.5)
WAFER_LOOK = MAT._look("wafer-au", "wafer")
DECK = 186.18


def placement(uid):
    import yaml
    e = yaml.safe_load((ROOT / "00-program/layout/placements.yaml").read_text())["units"][uid]
    return R.transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))


def static_meshes(step, keys):
    out = []
    m = placement("ARM-INT")
    for p in R.read_step(step):
        nm = p.name.split("/")[-1]
        if any(k in nm for k in keys):
            v, f = R.tessellate(p.shape, 0.1)
            out.append(R.Mesh(name=f"ARM-INT/{nm}", vertices=R.apply(m, v), faces=f, look=MAT.resolve("ARM-INT", nm)))
    ped = [p for p in R.read_step(ROOT / "platform/frame-enclosure/units/base-frame/02-design/cad/export/FRM-BAS.step")
           if p.name.split("/")[-1] == "arm_pedestal"]
    for p in ped:
        v, f = R.tessellate(p.shape, 0.2)
        out.append(R.Mesh(name="FRM-BAS/arm_pedestal", vertices=R.apply(placement("FRM-BAS"), v), faces=f,
                          look=MAT.resolve("FRM-BAS", "arm_pedestal")))
    return out


def deck_patch(lo, hi):
    v, f = R.box_mesh((lo[0], lo[1], DECK - 6), (hi[0], hi[1], DECK))
    return R.Mesh(name="FRM-BAS/deck", vertices=v, faces=f, look=R.Look(material="deck", colour=(0.80, 0.81, 0.83), roughness=0.8))


def arm_meshes(q, tool, wafer, tint=None):
    P = link_poses_mm(q)
    out = []
    for ln in LINKS:
        v = Z[f"{ln}::v"].astype(float) @ P[ln][:3, :3].T + P[ln][:3, 3]
        lk = ARM_LOOK if tint is None else R.Look(colour=tint, roughness=0.6)
        out.append(R.Mesh(name=f"ARM-INT/B601-DM {ln}", vertices=v, faces=Z[f"{ln}::f"], look=lk))
    for body, m in tw.placed_moving(q, tool, wafer):
        if body.kind == "link":
            continue
        h = trimesh.convex.convex_hull(body.local_verts)
        out.append(R.Mesh(name=body.name, vertices=np.asarray(h.vertices) @ m[:3, :3].T + m[:3, 3],
                          faces=np.asarray(h.faces), look=WAFER_LOOK if body.name == "wafer" else TOOL_LOOK))
    return out


def label(im, text, xy=(16, 16)):
    d = ImageDraw.Draw(im)
    d.rectangle([xy[0] - 6, xy[1] - 4, xy[0] + 9 * len(text) + 6, xy[1] + 22], fill=(255, 255, 255))
    d.text(xy, text, fill=(20, 20, 24), font=R._font(18))
    return im


NEW = static_meshes(ROOT / "stations/arm-station/units/arm-integration/02-design/cad/export/ARM-INT.step",
                    ("riser", "park cradle"))
seat_xy = np.array([s["apex_deck"][:2] for s in PK["seats"]])
WIDE = (np.array([360.0, 80.0, DECK - 6]), np.array([760.0, 520.0, 880.0]))
CLOSE = (np.array([500.0, 130.0, DECK - 6]), np.array([690.0, 330.0, 640.0]))
seat_min = S["seat_clearance"]
cap_new = (f"park {PARK} · seat: every joint carried (residual {S['resid_max']:.3f} N m), pad {S['flank_force_max']} N, "
           f"TPU {S['pad_stress']} MPa (x{S['pad_margin']}) · non-contact >= {seat_min[0]} mm ({seat_min[1]} -> "
           f"{seat_min[2]}) · self >= {S['self_min']} mm · cell +{S['cell_margin'][0]} mm")

# 1. the park on the cradle, four views (fork + wafer)
scene = NEW + arm_meshes(PARK, "fork", True) + [deck_patch(WIDE[0], WIDE[1])]
ims = [R.render(scene, R.Camera.named(v, WIDE), size=(1000, 820), title=f"ARM-INT park on the cradle · {v}",
                caption=cap_new if v == "iso" else None) for v in ("iso", "front", "right", "top")]
R.sheet(ims, cols=2).save(IMG / "park_cradle_park.png")
print("park_cradle_park.png")

# 2. before / after (same camera)
old_step = R._git_step("HEAD", "stations/arm-station/units/arm-integration/02-design/cad/export/ARM-INT.step",
                       Path(os.environ.get("TMPDIR", "/tmp")))
OLDM = static_meshes(old_step, ("riser", "park rest")) if old_step else []
b = R.render(OLDM + arm_meshes(OLD, "fork", False) + [deck_patch(WIDE[0], WIDE[1])], R.Camera.named("iso", WIDE),
             size=(1000, 820), title=f"Before: park {OLD} on the P04 rest",
             caption="vendor meshes: 8 self-collision pairs (e.g. base_link-link6 contact); P04 rest does not carry J2")
a = R.render(scene, R.Camera.named("iso", WIDE), size=(1000, 820), title=f"After: park {PARK} on the two-vee cradle",
             caption=f"self >= {S['self_min']} mm; all joints carried; top {S['top']} mm (FFU margin {S['ffu_margin']} mm); "
                     f"radius {S['envelope_r']} mm")
R.sheet([b, a], cols=2).save(IMG / "park_cradle_before_after.png")
print("park_cradle_before_after.png")

# 3. close-up of the seats (docking tool, the heaviest)
sc = NEW + arm_meshes(PARK, "docking", False) + [deck_patch(CLOSE[0], CLOSE[1])]
ims = [R.render(sc, R.Camera.named(v, CLOSE), size=(900, 820), title=f"Cradle seats, docking tool · {v}")
       for v in ("iso", "iso-left", "front", "right")]
R.sheet(ims, cols=2).save(IMG / "park_cradle_seats.png")
print("park_cradle_seats.png")


# 4. GIF: the fixed final leg, power off at the seat, and power lost 15 mm above the seat (worst sag path)
def frames_for(path_q, tool, wafer, text, bounds, cam="iso", every=1, size=(900, 760)):
    out = []
    for q in path_q[::every]:
        im = R.render(NEW + arm_meshes(q, tool, wafer) + [deck_patch(bounds[0], bounds[1])], R.Camera.named(cam, bounds),
                      size=size, ssaa=1)
        out.append(label(im, text))
    return out


worst = min(SAG, key=lambda s: s["min"][0])
from15 = min((s for s in SAG if s["from_mm"] == 15.0 and s["tool"] == worst["tool"]), key=lambda s: s["min"][0])
at0 = [s for s in SAG if s["from_mm"] == 0.0]
leg = sample_path([PRE, PARK], "docking", 1.0)
fr = frames_for(leg, "docking", False, f"final leg 15 mm at {PK['v_final_mm_s']:.0f} mm/s (fixed), docking tool", CLOSE)
fr += frames_for([PARK] * 6, "docking", False,
                 f"power off on the seat: {max(s['end_dq_deg'] for s in at0):.2f} deg motion (all tools)", CLOSE)
fr += frames_for(sample_path([PARK, PRE], "docking", 2.0), "docking", False, "lift back to the pre-seat", CLOSE)
sp = from15["path"]
fr += frames_for(sp[:: max(1, len(sp) // 20)] + [sp[-1]] * 4, from15["tool"], from15["wafer"],
                 f"power lost 15 mm above the seat ({from15['tool']}): sags into both vees, "
                 f"non-contact >= {from15['min'][0]:.2f} mm", CLOSE)
fr[0].save(IMG / "park_cradle_settle.gif", save_all=True, append_images=fr[1:], duration=120, loop=0)
print("park_cradle_settle.gif", len(fr), "frames")

# 5. GIF: the checked move into the park (data/park_move.json: start = the RCK:5 fork pick start, a cell pose; the
# old park self-collides on the vendor meshes and is not a valid start)
SKIP = set(os.environ.get("RENDER_SKIP", "").split(","))
MV = json.loads((HERE / "data" / "park_move.json").read_text())
wp = ([MV["start"]] if MV.get("start") else []) + ([MV["via"]] if MV.get("via") else []) + [MV["lift"], MV["pre"], PARK]
mv = sample_path(wp, "fork", 8.0) if "move" not in SKIP else []
fr = [] if "move" in SKIP else frames_for(mv, "fork", False, "rack -> lift -> pre-seat -> seat (fork); riser and cradle >= 10 mm off the final leg", WIDE,
                size=(900, 760))
if fr:
    fr += [fr[-1]] * 6
    fr[0].save(IMG / "park_cradle_move.gif", save_all=True, append_images=fr[1:], duration=110, loop=0)
    print("park_cradle_move.gif", len(fr), "frames")

# 6. the link4 J4 housing (review.md item 27): faces that count as link3 at the link3 head in a power-off sag
VEND = Path(os.environ.get("VENDOR_MESHES", str(HERE / ".rebot_cache/Rebot_Arm_description/DM/meshes/collision")))
if (VEND / "link4.STL").exists():
    m4 = trimesh.load(VEND / "link4.STL", force="mesh")
    m4.apply_scale(1000.0)
    hub = np.load(HERE / "data" / "link4_j4_housing_faces.npy")
    rest = np.setdiff1d(np.arange(len(m4.faces)), hub)
    v4 = np.asarray(m4.vertices)
    hi_ = S.get("j4_housing", {})
    meshes = [R.Mesh(name="link4 rest", vertices=v4, faces=np.asarray(m4.faces)[rest], look=R.Look(colour=(0.78, 0.80, 0.83))),
              R.Mesh(name="link4 J4 housing", vertices=v4, faces=np.asarray(m4.faces)[hub],
                     look=R.Look(colour=(0.88, 0.45, 0.12)))]
    cap = (f"orange: J4 housing, {hi_.get('share_area', 0) * 100:.1f} % of the link4 area ({hi_.get('faces', 0)} faces), within "
           f"{hi_.get('excess', 0):.3f} mm of link4 over J4 park +-{hi_.get('sweep_deg', 20):.0f} deg (limit 0.35)")
    ims = [R.render(meshes, R.Camera.named(v), size=(900, 760), title=f"link4 J4 housing (link4 frame, J4 = z) · {v}",
                    caption=cap if v == "iso" else None) for v in ("iso", "top", "front", "iso-back")]
    R.sheet(ims, cols=2).save(IMG / "park_cradle_j4_housing.png")
    print("park_cradle_j4_housing.png")
