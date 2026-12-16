"""Fixture for the SW-UI unit test `tests/unit/fk.test.ts`: SW-ORC forward kinematics for park and random poses.

For each q: the `arm.bodies` poses SW-ORC streams (`twin.export.body_poses`), and for each URDF link (base_link..
link6) three local points (mm, link frame: the frame the vendor meshes are modelled in) with their bench-frame
positions from `kinematics.fk_frames`. The UI must map local -> bench through the streamed poses (base_link through
link1 and J1) within 0.1 mm. Run: /Users/raybello/.venvs/mcore-cad/bin/python calcs/fk_fixture.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "orchestrator" / "02-design" / "orc"))

from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin import export  # noqa: E402
from mcore_orc.twin.selfcol import link_poses_mm  # noqa: E402
from mcore_orc.twin.validator import Twin  # noqa: E402

OUT = HERE.parent / "app" / "tests" / "fixtures" / "fk_poses.json"


def main() -> None:
    twin = Twin()
    rng = np.random.default_rng(42)
    qs = [list(K.PARK_DEG)]
    lo, hi = np.degrees(K.Q_LO) + 10, np.degrees(K.Q_HI) - 10
    qs += [list(np.round(rng.uniform(lo, hi), 2)) for _ in range(5)]
    local = [[0.0, 0.0, 0.0], [50.0, -20.0, 30.0], [-120.0, 40.0, 10.0]]
    cases = []
    for q in qs:
        frames = link_poses_mm(q)
        links = {ln: [{"local": p, "bench": np.round(m[:3, :3] @ np.array(p) + m[:3, 3], 4).tolist()} for p in local]
                 for ln, m in frames.items()}
        cases.append({"q_deg": [float(v) for v in q], "bodies": export.body_poses(twin, q, "fork", False),
                      "links": links})
    OUT.write_text(json.dumps({"source": "SW-ORC kinematics.fk_frames (vendor URDF @ 99255f66)", "cases": cases}))
    print(f"wrote {OUT} ({len(cases)} poses)")


if __name__ == "__main__":
    main()
