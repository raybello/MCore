"""Visuals for the SW-ORC intake PR: detector keep-out, hand-off whole-path check, ARM-ATC at the seated park.

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC), for
[MCORE-246](https://plane.raybello.com/voltpak/browse/MCORE-246/),
[MCORE-150](https://plane.raybello.com/voltpak/browse/MCORE-150/),
[MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/).

All from live sources: the twin's moving bodies posed by `mcore_orc.kinematics` (B601-DM vendor collision meshes for
the links, the ARM-WEE fork export), the keep-out boxes of `config/twin.yaml`, the cell CAD the twin loads
(placements.yaml + unit exports), the jog refusals of `twin/keepout.py` and SW-ORC's own hand-off path builder.

    TMPDIR=$PWD/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python \
        platform/software/units/orchestrator/02-design/calcs/intake_visuals.py [keepout|retreat|park]

Writes 04-build/img/keepout_detectors.png, handoff_retreat_check.gif, arm_atc_park_twin.png.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE.parent / "orc"))
sys.path.insert(0, str(HERE.parent / "orc" / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

import render as R  # noqa: E402

from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin.selfcol import DATA as VENDOR  # noqa: E402

OUT = HERE.parents[1] / "04-build" / "img"
GREY, RED, GREEN, AMBER = (0.62, 0.64, 0.68), (0.86, 0.18, 0.16), (0.10, 0.62, 0.30), (0.95, 0.62, 0.10)


def mesh(name, v, f, colour, opacity=1.0, outline=False, label=None):
    return R.Mesh(name, np.asarray(v, float), np.asarray(f, np.int64),
                  R.Look(colour=colour, opacity=opacity), outline=outline, label=label)


def arm_meshes(q_deg, tool="fork", colour=GREY, colours: dict | None = None):
    """The B601-DM vendor collision meshes and the tool bodies of the twin, posed at q (bench mm)."""
    from mcore_orc.twin.keepout import _bodies
    B = _bodies()
    z = np.load(VENDOR, allow_pickle=False)
    out = []
    for body, m in B._placed_with_frames(q_deg, tool, tool == "fork")[1]:
        if body.kind == "link":
            v, f = z[f"{body.name}::v"].astype(float), z[f"{body.name}::f"].astype(np.int64)
        else:
            v, f = body.local_verts, body.local_faces
        w = v @ m[:3, :3].T + m[:3, 3]
        out.append(mesh(f"arm/{body.name}", w, f, (colours or {}).get(body.name, colour)))
    return out


def static_meshes(twin, keep, colour=GREY, opacity=1.0):
    out = []
    for p in twin.geo.parts:
        if any(k in f"{p.unit}/{p.name}" for k in keep):
            out.append(mesh(f"{p.unit}/{p.name}", p.verts, p.faces, colour, opacity))
    return out


def box_mesh(lo, hi, colour, opacity, label=None):
    v, f = R.box_mesh(lo, hi)
    return mesh("box", v, f, colour, opacity, outline=True, label=label)


# ------------------------------------------------------------------------------------------- MCORE-168 keep-out
def keepout() -> Path:
    from test_keepout import TOWARD

    from mcore_orc.twin.keepout import KeepOut
    from mcore_orc.twin.validator import Twin
    tw = Twin()
    ko = KeepOut.from_config()
    ims = []
    for name, target in TOWARD.items():
        a, b = np.array(K.PARK_DEG), np.array(target)
        n = int(np.ceil(np.abs(b - a).max()))
        last = list(a)
        for k in range(1, n + 1):
            q = list(a + (b - a) * k / n)
            if ko.check_path([last, q], "fork") is not None:
                refused = q
                break
            last = q
        gap = ko.min_gap_mm(last, "fork")[name]
        bx = next(x for x in ko.boxes if x.name == name)
        scene = arm_meshes(last, colours={"link4": AMBER})
        scene += arm_meshes(refused, colour=RED)
        for m in scene[len(scene) // 2:]:
            m.look.opacity = 0.25
        scene += static_meshes(tw, ["det_SF13", "ARM-INT-P01", "arm_pedestal"])
        for other in ko.boxes:
            scene.append(box_mesh(other.lo, other.hi, RED if other.name == name else (0.9, 0.5, 0.5), 0.18,
                                  label=f"{other.name} + 30 mm"))
        lo = np.minimum(np.array(bx.lo), np.array([300.0, 150.0, 186.0]))
        hi = np.maximum(np.array(bx.hi), np.array([900.0, 650.0, 1010.0]))
        ims.append(R.render(scene, R.Camera.named("iso", (lo, hi)), size=(1000, 760),
                            title=f"Free jog toward {name}: refused (ARM_E05)",
                            caption=f"last accepted pose (solid, elbow amber) {gap:.1f} mm outside the box; "
                                    f"refused step translucent red; box = detector + 30 mm"))
    out = R.sheet(ims, cols=2)
    p = OUT / "keepout_detectors.png"
    out.save(p)
    return p


# ------------------------------------------------------------------------------------- MCORE-150 retreat check
def retreat() -> Path:
    from test_handoff_path_check import _segments, _wet_twin
    frames = []
    for title, x_max, args in (("ARM-INT allocation (510, 775), heading 70.4 deg, straight 130 mm retreat", 300.0,
                                ((510.0, 775.0, 120.0), 40.0, 130.0, 70.4, 0.0)),
                               ("coater as designed (535, 728), heading 68 deg, 60 mm retreat turned 4 deg", 285.0,
                                ((535.0, 728.0, 125.0), 20.0, 60.0, 68.0, 4.0))):
        tw = _wet_twin(x_max)
        seg = _segments(*args)["retreat"]
        wall = box_mesh((0.0, 550.0, 186.18), (x_max, 850.0, 586.18), (0.55, 0.6, 0.75), 0.30,
                        label=f"WET sub-enclosure x <= {x_max:.0f}")
        lo, hi = np.array([0.0, 380.0, 186.0]), np.array([760.0, 860.0, 720.0])
        worst = math.inf
        for i in range(0, len(seg), 2):
            r = tw.check_pose(seg[i], tool="fork")
            d = min(p.distance_mm for p in r.min_by_pair if p.b == "WET-OLD")
            worst = min(worst, d)
            col = RED if d < 0 else (AMBER if d < 20.0 else GREEN)
            scene = arm_meshes(seg[i], colour=col) + [wall]
            done = i * 4.0
            frames.append(R.render(scene, R.Camera.named("iso", (lo, hi)), size=(900, 640), title=title,
                                   caption=f"retreat {done:5.0f} mm: arm to WET wall {d:6.1f} mm (rule 20); "
                                           f"worst so far {worst:6.1f} mm"))
        frames += [frames[-1]] * 6
    p = OUT / "handoff_retreat_check.gif"
    frames[0].save(p, save_all=True, append_images=frames[1:], duration=180, loop=0, optimize=True)
    return p


# --------------------------------------------------------------------------------------- MCORE-246 park pose
def park() -> Path:
    sys.path.insert(0, str(ROOT / "00-program/layout/calcs"))
    import arm_atc_park_placement as AP
    parts = R.read_step(AP.ATC_DIR / "cad/export/ARM-ATC.step")
    mats = R.Materials()
    ims = []
    new_pos, new_rot, _ = AP.placement(list(K.PARK_DEG))
    for label, pos, rot, col in (("BEFORE: entry at the retired park", *AP.OLD_ENTRY, RED),
                                 ("AFTER: entry at the seated park", new_pos, new_rot, GREEN)):
        scene = arm_meshes(list(K.PARK_DEG), tool="fork")
        for m in scene:
            m.look.opacity = 0.35
        atc = R.meshes_from_parts(parts, "ARM-ATC", mats, R.transform(pos, rot))
        for m in atc:
            m.look.colour = col
        twin_chg = [m for m in scene if m.name == "arm/tool-fork"]
        d = float(np.linalg.norm(np.mean(np.vstack([m.vertices for m in atc]), 0)
                                 - np.mean(twin_chg[0].vertices, 0))) if twin_chg else float("nan")
        lo = np.array([560.0, 60.0, 380.0])
        hi = np.array([720.0, 420.0, 620.0])
        ims.append(R.render(scene + atc, R.Camera.named("iso", (lo, hi)), size=(900, 700), title=label,
                            caption=f"twin arm at park {list(K.PARK_DEG)} (translucent); ARM-ATC.step at "
                                    f"({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}); centroid to the twin changer "
                                    f"{d:.1f} mm"))
    out = R.sheet(ims, cols=2)
    p = OUT / "arm_atc_park_twin.png"
    out.save(p)
    return p


if __name__ == "__main__":
    which = sys.argv[1:] or ["keepout", "retreat", "park"]
    OUT.mkdir(parents=True, exist_ok=True)
    for w in which:
        print("wrote", {"keepout": keepout, "retreat": retreat, "park": park}[w]().relative_to(ROOT))
