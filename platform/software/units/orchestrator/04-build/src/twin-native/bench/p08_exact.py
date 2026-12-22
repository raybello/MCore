"""link2 vs the ARM-INT P08 park cradle head on the CUR hand-off: the twin's hull distance vs its exact value.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The base check reports a link's check-hull distance and refines it with ``Twin.link_value`` only when the hull fails
the rule. On the CUR place the hull gave 10.14 mm (plan need 10.82), so the P08 trim was proposed. The exact value at
that point (P08 is a cradle part: the vendor mesh decides, SW-ORC-R37) is 18.40 mm, but the exact minimum over
the plans is lower (the retreat at Z_s - 3). Plan mode now refines such
pairs (``Twin._refine_link_pairs``). This prints the hull minimum, the exact value at that pose, and the exact minimum over the
plans (base mode). On the ICD teach the exact minimum is 10.23 mm: the P08 shortfall is real (0.59 mm).

    PYTHONPATH=<native build>:<orc> python bench/p08_exact.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "02-design" / "orc"))
from mcore_orc import poses as P  # noqa: E402
from mcore_orc.twin.validator import Twin, _rot, sample_path  # noqa: E402

t = Twin(checker="python") if "checker" in Twin.__init__.__code__.co_varnames else Twin()
t.sync_tools({"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"})
for k in t.articulation_values:
    t.set_articulation(k, 1.0)
sb = next(s for s in t.static if "P08" in s.key)
P.TEACH.pop("CUR-HOT", None)
worst = None
for kind in ("place", "pick"):
    for seg in P.wafer_path("CUR-HOT", kind).segments:
        for q in sample_path(seg.q, "fork"):
            r = t.check_pose(q, "fork", seg.wafer, "CUR-HOT", "seat")
            for p in r.min_by_pair:
                if p.a == "link2" and "P08" in p.b and (worst is None or p.distance_mm < worst[0]):
                    worst = (p.distance_mm, list(q), kind, seg.label)
print("twin reported link2-P08 (lowest over the plans): %.2f mm at %s %s" % (worst[0], worst[2], worst[3]))
q = worst[1]
for body, m in t.placed_moving(q, "fork", False):
    if body.name == "link2":
        val, _ = t.link_value(body, m, sb, _rot(m[:3, :3], m[:3, 3]), 0.0, t._is_cradle(sb))
        print("  exact at that pose: %.2f mm" % val)
# the exact minimum over every sample of both plans (what plan mode now uses)
ex = None
for kind in ("place", "pick"):
    for seg in P.wafer_path("CUR-HOT", kind).segments:
        v = t.exact_link_min("link2", sb, sample_path(seg.q, "fork"), "fork", seg.wafer)
        if ex is None or v < ex[0]:
            ex = (v, kind, seg.label)
print("exact minimum over the plans: %.2f mm at %s %s (need 10.82 with the clearance table)" % ex)
