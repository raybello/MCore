"""CUR-HOT hand-off: the two clearance shortfalls left at the ICD-03 teach, rendered for the owner (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Under the closed seat rule (ADR-0025, SW-ORC design 8.3), the CUR place / pick at heading 75 deg misses the plan
clearance in two places. Neither can be re-taught away within ICD-03 (``bench/reteach_cur_closed.json``,
``bench/reteach_alt.json``):

1. **The fork in the M02 hotplate tine channels.** The tines run centred in the 13 mm channels (CUR-HOT design: |x_p|
   41.5-54.5), with a raw mesh gap of about 1.49 mm to each wall. The twin subtracts the CUR-HOT mesh deviation bound
   (0.873 mm, the 0.003 x bbox-diagonal chord bound of the GLB export) and the fork's 0.1 mm, so it reports 0.52 mm
   (neck) / 0.62 mm (tines) against a need of 1.20 / 1.16 mm.
2. **link2 to the ARM-INT P08 park cradle head** on the way in / out (10.4 mm against 10.82 mm).

Each panel shows the arm at the plan point of the worst miss, with the part amber. The caption gives the numbers and
the CAD change that would close the miss.

    PYTHONPATH=<orc> python bench/cur_options_render.py [--out ../../img/cur_options.png]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from reteach_render import ORCH, meshes  # noqa: E402


def worst(tw, plan, st, want):
    """The plan sample with the smallest slack (distance - rule - need) over the pairs `want(p)` accepts."""
    from mcore_orc import poses as P
    from mcore_orc.devices.arm import SLOW_ZONE_CLASSES
    from mcore_orc.twin.validator import sample_path
    best, prev = None, None
    tw._tilt_plan += 1
    try:
        for seg in plan.segments:
            tw.plan_slow_zone = seg.speed in SLOW_ZONE_CLASSES
            for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0):
                r = tw.check_pose(q, "fork", seg.wafer, P.twin_station(st), "seat")
                for p in r.min_by_pair:
                    if p.rule_mm <= -1e8 or not want(p):
                        continue
                    need = tw.clearance_need_mm(p, None)
                    slack = p.distance_mm - p.rule_mm - need
                    if best is None or slack < best[0]:
                        best = (slack, list(q), seg.wafer, p, need, seg.label)
            prev = seg.q[-1]
    finally:
        tw._tilt_plan -= 1
        tw.plan_slow_zone = False
    return best


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ORCH / "04-build" / "img" / "cur_options.png")
    a = ap.parse_args()
    sys.path.insert(0, str(ORCH.parents[3] / "tools"))
    import render as R
    from mcore_orc import poses as P
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    tw = Twin(exclusions=SIM_EXCLUSIONS, checker="python")
    assert tw.plan_clearance() is not None, "no clearance table (config/plan_clearance.yaml)"
    for k in tw.articulation_values:
        tw.set_articulation(k, 1.0)
    P.TEACH.pop("CUR-HOT", None)
    P.wafer_path.cache_clear()
    plan = P.wafer_path("CUR-HOT", "place")
    sb = next(s for s in tw.static if s.key == "CUR-HOT")
    fork = worst(tw, plan, "CUR-HOT", lambda p: p.a in ("fork-neck", "fork-tines") and p.b == "CUR-HOT")
    link = worst(tw, plan, "CUR-HOT", lambda p: p.a == "link2" and "P08" in p.b)
    imgs = []
    raw = fork[3].distance_mm + sb.deviation + 0.1
    fp, lp = fork[3], link[3]
    fshort, lshort = max(0.0, -fork[0]), max(0.0, -link[0])
    panels = (
        ("fork", fork, "iso", "CUR-HOT place: fork in the M02 tine channels (worst point)",
         f"{fp.a} -> M02: {fp.distance_mm:.2f} mm (twin), need {fp.rule_mm + fork[4]:.2f}; raw gap {raw:.2f}, "
         f"CUR-HOT bound {sb.deviation:.3f} + fork 0.1"),
        ("fork", fork, "top", "same, top view, wafer hidden (channels along 75 deg)",
         f"A: CUR-HOT mesh tol <= 0.19 mm -> ~{raw - 0.19 - 0.1:.2f} mm, no hardware. "
         f"B: M02 channels 13 -> {13 + 2 * (fshort + 0.02):.1f} mm"),
        ("link", link, "iso", "CUR-HOT place: link2 to the ARM-INT P08 park cradle head",
         f"link2 -> P08: {lp.distance_mm:.2f} mm, need {lp.rule_mm + link[4]:.2f} (short {lshort:.2f}) at the ICD teach"),
        ("link", link, "front", "same, front view (P08 amber)",
         f"Option: trim P08 >= {lshort:.2f} mm on the link2 side (ARM-INT, Carvera); re-check seating"))
    for tag, w, view, title, cap in panels:
        slack, q, wafer, p, need, label = w
        M = meshes(R, tw, q, wafer and view != "top", p.b)
        if tag == "fork":
            c = np.mean([m_[:3, 3] for b_, m_ in tw.placed_moving(q, "fork", wafer) if b_.name == "fork-tines"], axis=0)
            near = (c - 70.0, c + 70.0)
        else:
            from mcore_orc.twin.selfcol import link_poses_mm
            c = link_poses_mm(q)["link2"][:3, 3]
            near = (c - 160.0, c + 160.0)
        imgs.append(R.render(M, R.Camera.named(view, near), size=(820, 620), title=title, caption=cap))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    R.sheet(imgs, cols=2).save(a.out)
    print("wrote", a.out, len(imgs), "panels")
    for w in (fork, link):
        print(w_txt(w), w[5])


def w_txt(w) -> str:
    slack, q, wafer, p, need, label = w
    return (f"{p.a} -> {p.b.split('|')[-1].replace('part:', '')[:34]} {p.b_part[:20]}: {p.distance_mm:.2f} mm, "
            f"need {p.rule_mm + need:.2f} mm (short {max(0.0, -slack):.2f})")


if __name__ == "__main__":
    main()
