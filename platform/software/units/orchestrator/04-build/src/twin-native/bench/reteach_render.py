"""Before / after renders of every re-taught hand-off (MCORE-266, SW-ORC Q18; AGENTS.md 6a).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

For each station in ``bench/reteach.json`` with a non-zero teach, the arm is drawn at the pose of the plan's worst
clearance miss before the re-teach, and at the same plan point after it (``poses.TEACH``). Both views come from the
SW-ORC twin with the shared headless renderer (``tools/render.py``). The part of the miss is amber; the caption gives
the distance against the need (rule + 0.5 mm + the tracking D) before and after.

    PYTHONPATH=<orc> python bench/reteach_render.py [--json bench/reteach.json] [--out ../../img/reteach_handoffs.png]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ORCH = HERE.parents[3]
REPO = ORCH.parents[3]
sys.path.insert(0, str(ORCH / "02-design" / "orc"))
sys.path.insert(0, str(REPO / "tools"))
GREY, FORK, AMBER, WAFER = (0.55, 0.60, 0.68), (0.85, 0.80, 0.30), (0.96, 0.62, 0.10), (0.30, 0.30, 0.34)
HIDE = ("FRM-ENC", "ELC-", "FRM-BAS")


def meshes(R, tw, q, wafer, amber_key):
    from mcore_orc.twin.selfcol import DATA, LINKS, link_poses_mm
    Z = np.load(DATA)
    mats = R.Materials()
    out = []
    for b in tw.static:
        if b.unit.startswith(HIDE) or b.unit in tw.absent or b.lo[0] > 3000:
            continue
        if b.unit == "ARM-INT" and "B601" in "".join(set(b.part_of_face)):
            continue
        m = tw.articulation_matrix(b.articulation, tw.articulation_values[b.articulation], b) \
            if b.articulation in tw.articulation_values else None
        v = b.verts if m is None else b.verts @ m[:3, :3].T + m[:3, 3]
        look = R.Look(colour=AMBER) if b.key == amber_key else mats.resolve(b.unit, b.key)
        out.append(R.Mesh(name=b.key, vertices=v, faces=b.faces, look=look))
    pz = link_poses_mm(q)
    for ln in LINKS:
        v = Z[f"{ln}::v"] @ pz[ln][:3, :3].T + pz[ln][:3, 3]
        out.append(R.Mesh(name=ln, vertices=v, faces=Z[f"{ln}::f"], look=R.Look(colour=GREY)))
    for body, m in tw.placed_moving(q, "fork", wafer):
        if body.kind == "link" or body.local_faces is None:
            continue
        out.append(R.Mesh(name=body.name, vertices=body.local_verts @ m[:3, :3].T + m[:3, 3], faces=body.local_faces,
                          look=R.Look(colour=WAFER if body.name == "wafer" else FORK)))
    return out


def worst_point(tw, plan, lids, st):
    """The plan sample with the smallest clearance-minus-need (plan mode), its pair and values."""
    from mcore_orc import poses as P
    from mcore_orc.devices.arm import SLOW_ZONE_CLASSES
    from mcore_orc.twin.validator import sample_path
    best = None
    prev = None
    tw._tilt_plan += 1
    try:
        for seg in plan.segments:
            tw.plan_slow_zone = seg.speed in SLOW_ZONE_CLASSES
            for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0):
                r = tw.check_pose(q, "fork", seg.wafer, P.twin_station(st), "seat")
                for p in r.min_by_pair:
                    if p.rule_mm <= -1e8:
                        continue
                    need = tw.clearance_need_mm(p, None)
                    slack = p.distance_mm - p.rule_mm - need
                    if best is None or slack < best[0]:
                        best = (slack, list(q), seg.wafer, p, need)
            prev = seg.q[-1]
    finally:
        tw._tilt_plan -= 1
        tw.plan_slow_zone = False
    return best


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, default=HERE / "reteach.json")
    ap.add_argument("--out", type=Path, default=ORCH / "04-build" / "img" / "reteach_handoffs.png")
    a = ap.parse_args()
    import render as R
    from mcore_orc import poses as P
    from mcore_orc.cli import SIM_EXCLUSIONS
    from mcore_orc.twin.validator import Twin
    tw = Twin(exclusions=SIM_EXCLUSIONS, checker="python")
    assert tw.plan_clearance() is not None, "no clearance table (config/plan_clearance.yaml)"
    for k in tw.articulation_values:
        tw.set_articulation(k, 1.0)
    res = json.loads(a.json.read_text())
    imgs = []
    for st, v in res.items():
        t = v["teach"]
        if not any(abs(x) > 1e-9 for vals in t.values() for x in vals):
            continue
        kind = "place"
        slot = 1 if st == "WIO-CAS" else None
        P.TEACH.pop(st, None)
        P.wafer_path.cache_clear()
        before = worst_point(tw, P.wafer_path(st, kind, slot), None, st)
        P.TEACH[st] = t
        P.wafer_path.cache_clear()
        after = worst_point(tw, P.wafer_path(st, kind, slot), None, st)
        P.TEACH.pop(st, None)
        P.wafer_path.cache_clear()
        def summary(rows):   # the authoritative misses of bench/reteach.py (plan mode, the search's own scene)
            ms = [m for r in rows for m in r.get("misses", [])]
            if not ms:
                return "no clearance miss"
            m = min(ms, key=lambda m: m["distance_mm"] - m.get("need_mm", m.get("rule_mm", 0.0)))
            return (f"worst {m['a']} -> {m['b'].split('|')[0]} {m['part'][:26]}: {m['distance_mm']:.2f} mm, need "
                    f"{m.get('need_mm', m.get('rule_mm')):.2f}; {len(ms)} misses")
        for tag, w, rows in (("before", before, v["before"]), ("after", after, v["after"])):
            _slack, q, wafer, p, _need = w
            M = meshes(R, tw, q, wafer, p.b)
            tines = [b_ for b_, m_ in tw.placed_moving(q, "fork", wafer) if b_.name == "fork-tines"]
            c = np.mean([m_[:3, 3] for b_, m_ in tw.placed_moving(q, "fork", wafer) if b_.name == "fork-tines"],
                        axis=0) if tines else np.array([500.0, 400.0, 400.0])
            near = (c - 220.0, c + 220.0)
            cap = (f"{summary(rows)} (shortfall {v['shortfall_' + tag + '_mm']} mm). Teach: first {t['first']}, "
                   f"approach {t['approach']}, seat {t['seat']} mm")
            imgs.append(R.render(M, R.Camera.named("iso", near), size=(820, 620),
                                 title=f"{st} {kind}, worst point {tag} the re-teach", caption=cap))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    R.sheet(imgs, cols=2).save(a.out)
    print("wrote", a.out, len(imgs), "panels")


if __name__ == "__main__":
    main()
