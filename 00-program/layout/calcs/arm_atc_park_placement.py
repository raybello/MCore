#!/usr/bin/env python3
"""ARM-ATC placement on the parked B601-DM flange (00-program/layout/placements.yaml entry ARM-ATC).

Plane: [MCORE-246](https://plane.raybello.com/voltpak/browse/MCORE-246/) (ARM-ATC), filed by ARM-INT (MCORE-240).
The ARM-INT park pose moved to [-147.5, -80, -30, -8, -8, -90] deg (seated on the park cradle,
stations/arm-station/units/arm-integration/02-design/calcs/data/park.json). The old park [0, -75, -10, 70, 0, 0] deg
self-collides on the vendor meshes and is retired (ARM-INT design R06).

Method (no new model): the ARM-INT forward kinematics (`arm_model.flange`, B601-DM URDF, 200 mm riser, mount at
deck (480, 400) on the 6.35 mm pedestal, base yaw 90 deg) gives the flange frame. ARM-ATC's wedge frame
(`atc_arm_check.wedge_frame`, 5 deg wedge in ATC-M01, `atc_params.WEDGE_DEG`) tilts the master axis a; interface T
sits L_ATC = 35 mm along a (`atc_params.L_ATC`). The ARM-ATC export frame has its origin at T with local axes
(tool x, -tool y, -a), i.e. +Z from T toward the flange. Check: the old pose must give back the old placements.yaml
entry [480.0, 366.22, 452.99] / [0, 40, 90] exactly, otherwise the script stops.

The envelope is the ARM-ATC export (02-design/cad/export/ARM-ATC.step) tessellated and transformed into the bench
frame (deck top z = 186.18, plan.md 3.1).

Status 2026-12-23 (SW-ORC PR for MCORE-246): the computed entry is in placements.yaml. An edit to that file
changes the SW-ORC transit geometry hash (mcore_orc/cell.py geometry_hash), so it landed with the SW-ORC PR that
re-plans the stored transits (Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC)).

    /Users/raybello/.venvs/mcore-cad/bin/python 00-program/layout/calcs/arm_atc_park_placement.py \
        > 00-program/layout/calcs/arm_atc_park_placement_output.txt
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
ARM_CALCS = ROOT / "stations/arm-station/units/arm-integration/02-design/calcs"
ATC_DIR = ROOT / "stations/arm-station/units/tool-changer/02-design"
sys.path.insert(0, str(ARM_CALCS))
sys.path.insert(0, str(ATC_DIR / "calcs"))
import arm_model as AM  # noqa: E402
import atc_params as AP  # noqa: E402

DECK_Z = 186.18              # bench z of the deck top (plan.md 3.1, placements.yaml)
RISER = 0.200                # m, ARM-INT riser (arm_int_cad.RISER_H, calcs A5)
OLD_PARK = [0.0, -75.0, -10.0, 70.0, 0.0, 0.0]
OLD_ENTRY = ([480.0, 366.22, 452.99], [0.0, 40.0, 90.0])


def wedge_frame(deg: float):
    """Same as atc_arm_check.wedge_frame (that module runs its study on import, so it is restated here)."""
    t = math.radians(deg)
    a = np.array([math.sin(t), 0.0, math.cos(t)])
    x0 = np.cross([0, 1.0, 0], a)
    x0 /= np.linalg.norm(x0)
    return a, np.column_stack([x0, np.cross(a, x0), a])


def euler_xyz(R: np.ndarray) -> list[float]:
    """Inverse of tools/render.py transform(): R = Rz @ Ry @ Rx, fixed axes, degrees."""
    ry = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    rx = math.atan2(R[2, 1], R[2, 2])
    rz = math.atan2(R[1, 0], R[0, 0])
    return [round(math.degrees(v), 2) + 0.0 for v in (rx, ry, rz)]


def placement(q_deg):
    fl = AM.flange(np.array(q_deg) * AM.D2R, AM.Mount(riser=RISER))
    a, Rft = wedge_frame(AP.WEDGE_DEG)
    t = fl[:3, :3] @ (AP.L_ATC / 1000.0 * a) + fl[:3, 3]
    R = fl[:3, :3] @ np.column_stack([Rft[:, 0], -Rft[:, 1], -a])
    pos = [round(float(v), 2) + 0.0 for v in (t * 1000 + np.array([0, 0, DECK_Z]))]
    return pos, euler_xyz(R), R


def envelope(pos, R):
    import cadquery as cq
    shape = cq.importers.importStep(str(ATC_DIR / "cad/export/ARM-ATC.step")).val()
    verts, _ = shape.tessellate(0.2)
    P = np.array([[v.x, v.y, v.z] for v in verts])
    W = P @ R.T + np.array(pos)
    return [round(float(v), 1) for v in W.min(0)], [round(float(v), 1) for v in W.max(0)]


def main() -> int:
    old_pos, old_rot, _ = placement(OLD_PARK)
    ok = np.allclose(old_pos, OLD_ENTRY[0], atol=0.01) and np.allclose(old_rot, OLD_ENTRY[1], atol=0.01)
    print(f"check: old park {OLD_PARK} -> position {old_pos}, rotation {old_rot}; "
          f"placements.yaml had {OLD_ENTRY[0]} / {OLD_ENTRY[1]} -> {'REPRODUCED' if ok else 'MISMATCH'}")
    if not ok:
        return 1
    park = json.loads((ARM_CALCS / "data/park.json").read_text())["q_deg"]
    pos, rot, R = placement(park)
    lo, hi = envelope(pos, R)
    print(f"new park {park} (ARM-INT calcs/data/park.json)")
    print(f"  ARM-ATC position {pos} mm (bench), rotation {rot} deg (X, Y, Z fixed axes, tools/render.py)")
    print(f"  envelope min {lo} max {hi} (ARM-ATC.step tessellated, bench frame)")
    print(f"  master axis in the bench frame (T -> tool): {np.round(-R[:, 2], 4).tolist()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
