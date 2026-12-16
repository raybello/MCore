"""Arm self-collision at rest: root-cause numbers (owner direction 2026-12-15, SW-UI / SW-ORC).

For a joint vector (default: park [0, -75, -10, 70, 0, 0] deg, ARM-INT-R06) this prints the minimum distance of every
link pair and of the changer / fork / wafer bodies against the links, for three geometry sources posed by the same
SW-ORC kinematics (`mcore_orc.kinematics.fk_frames`, URDF joints from Seeed-Projects/reBot-DevArm @ 99255f66):

  A. the SW-ORC twin bodies (`Twin.placed_moving`: link hulls grown by the ARM-INT voxel radius, changer cylinder,
     fork neck spheres, tines, wafer prism) - what the twin checks;
  B. the vendor collision meshes `Rebot_Arm_description/DM/meshes/collision/<link>.STL` (exact CAD tessellation);
  C. the ARM-INT export's simplified per-link boxes ("B601-DM linkN (simplified)", modelled in the park pose).

Distances with python-fcl (exact mesh-mesh). Adjacent links (sharing a joint) touch by construction and are listed
separately. Run: /Users/raybello/.venvs/mcore-cad/bin/python calcs/self_collision.py [q1 .. q6]
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ORC = HERE.parents[2] / "orchestrator" / "02-design" / "orc"
sys.path.insert(0, str(ORC))

import fcl  # noqa: E402
import trimesh  # noqa: E402

from mcore_orc import kinematics as K  # noqa: E402
from mcore_orc.twin import export  # noqa: E402
from mcore_orc.twin.validator import Twin  # noqa: E402

sys.path.insert(0, str(HERE))
from arm_visual import fetch  # noqa: E402

LINKS = ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]


def bvh(v, f):
    m = fcl.BVHModel()
    m.beginModel(len(v), len(f))
    m.addSubModel(np.asarray(v, float), np.asarray(f, np.int64))
    m.endModel()
    return m


def dist(a, b) -> float:
    req = fcl.DistanceRequest(enable_nearest_points=False)
    res = fcl.DistanceResult()
    d = fcl.distance(a, b, req, res)
    if d <= 0:  # penetration: report a negative-ish contact
        cr = fcl.CollisionRequest(num_max_contacts=1, enable_contact=True)
        cres = fcl.CollisionResult()
        fcl.collide(a, b, cr, cres)
        if cres.is_collision:
            return -max((c.penetration_depth for c in cres.contacts), default=0.0)
    return float(d)


def obj(v, f, m=None):
    o = fcl.CollisionObject(bvh(v, f), fcl.Transform())
    if m is not None:
        o.setTransform(fcl.Transform(m[:3, :3], m[:3, 3]))
    return o


def link_frames_mm(q_deg):
    fr = K.fk_frames(K.rad(q_deg))
    off = np.eye(4)
    off[2, 3] = K.DECK_TOP_Z
    out = {}
    for name, m in zip(LINKS, fr):
        mm = off @ m
        mm[:3, 3] *= 1000.0
        out[name] = mm
    return out


def report(title, objs, adjacent):
    print(f"\n## {title}")
    rows = []
    for (a, oa), (b, ob) in itertools.combinations(objs.items(), 2):
        rows.append((a, b, dist(oa, ob), (a, b) in adjacent or (b, a) in adjacent))
    print("| pair | adjacent | min distance mm |\n|---|---|---|")
    for a, b, d, adj in sorted(rows, key=lambda r: r[2]):
        print(f"| {a} - {b} | {'yes' if adj else 'no'} | {d:.2f} |")
    return rows


def main(q):
    print(f"# Arm self-collision, q = {q} deg")
    adjacent = {(LINKS[i], LINKS[i + 1]) for i in range(len(LINKS) - 1)}
    fr = link_frames_mm(q)
    twin = Twin()
    placed = {b.name: (b, m) for b, m in twin.placed_moving(q, "fork", True)}
    a_objs = {n: obj(b.local_verts, b.local_faces, m) for n, (b, m) in placed.items() if n != "tool-fork" or True}
    adjacent_a = adjacent | {("link6", "tool-fork"), ("tool-fork", "fork-neck"), ("fork-neck", "fork-tines"),
                             ("fork-tines", "wafer"), ("link6", "fork-neck")}
    rows_a = report("A. SW-ORC twin bodies (what the twin checks)", a_objs, adjacent_a)
    b_objs = {}
    for n in LINKS:
        msh = trimesh.load(fetch(f"Rebot_Arm_description/DM/meshes/collision/{n}.STL"), force="mesh")
        v = np.asarray(msh.vertices) * 1000.0
        b_objs[n] = obj(v, msh.faces, fr[n])
    rows_b = report("B. vendor collision meshes (exact CAD), same kinematics", b_objs, adjacent)
    geo = export.display_geometry()
    c_objs = {}
    for p in geo.parts:
        if p.unit == "ARM-INT" and p.name.startswith("B601-DM "):
            ln = p.name.split()[1]
            pose = fr[ln] @ np.linalg.inv(link_frames_mm(list(K.PARK_DEG))[ln])  # modelled at park
            c_objs[ln] = obj(p.verts, p.faces, pose)
    rows_c = report("C. ARM-INT simplified boxes (unit export, modelled at park)", c_objs, adjacent)
    worst = {k: min((r[2] for r in rows if not r[3]), default=None) for k, rows in
             (("A", rows_a), ("B", rows_b), ("C", rows_c))}
    print(f"\nworst non-adjacent: {worst}")


if __name__ == "__main__":
    q = [float(x) for x in sys.argv[1:7]] if len(sys.argv) >= 7 else list(K.PARK_DEG)
    main(q)
