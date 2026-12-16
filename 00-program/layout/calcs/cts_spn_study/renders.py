#!/usr/bin/env python3
"""Study renders (tools/render.py, headless, deterministic): for each layout candidate a before/after sheet (today vs
the candidate; top and iso-back views of the deck) with the arm at the governing sample of the CTS-SPN place path
(vendor B601-DM meshes, the twin's tool bodies; bodies in a failing pair red, the CTS-SPN unit blue); and a GIF of the
recommended layout's CTS-SPN place and pick. Writes ../../img/cts_spn_<name>.png and cts_spn_E_handoff.gif.

    python renders.py [names...]        (default: A B C D E, then the GIF)
"""
import sys
from pathlib import Path

import numpy as np
import trimesh

import candidates as C
import lib
from mcore_orc import paths
from mcore_orc.twin.selfcol import DATA, LINKS, link_poses_mm
from mcore_orc.twin.validator import sample_path

sys.path.insert(0, str(paths.repo_root() / "tools"))
import render as R  # noqa: E402

IMG = lib.HERE.parents[1] / "img"
Z = np.load(DATA)
MATS = R.Materials()
RED, GREY, FORK, BLUE, AMBER = (0.86, 0.15, 0.15), (0.55, 0.60, 0.68), (0.85, 0.80, 0.30), (0.20, 0.45, 0.85), (0.96, 0.62, 0.10)
HIDE = ("FRM-ENC", "ELC-", "FRM-BAS")   # walls and under-deck parts hidden so the deck reads


def statics(tw, highlight=()):
    out = []
    for b in tw.static:
        if b.unit.startswith(HIDE) or b.unit in tw.absent or b.lo[0] > 3000:
            continue
        if b.unit == "ARM-INT" and "B601" in "".join(set(b.part_of_face)):
            continue
        m = tw.articulation_matrix(b.articulation, tw.articulation_values[b.articulation], b) if b.articulation in tw.articulation_values else None
        v = b.verts if m is None else b.verts @ m[:3, :3].T + m[:3, 3]
        look = MATS.resolve(b.unit, b.key)
        if b.unit == "CTS-SPN":
            look = R.Look(colour=BLUE)
        if b.unit in highlight:
            look = R.Look(colour=AMBER)
        out.append(R.Mesh(name=b.key, vertices=v, faces=b.faces, look=look))
    # deck plane
    v, f = R.box_mesh((30, 30, 183.0), (970, 820, 186.18))
    out.append(R.Mesh(name="deck", vertices=v, faces=f, look=R.Look(colour=(0.82, 0.83, 0.85))))
    return out


def arm(tw, q, wafer, red=()):
    P_ = link_poses_mm(q)
    out = []
    for ln in LINKS:
        v = Z[f"{ln}::v"] @ P_[ln][:3, :3].T + P_[ln][:3, 3]
        out.append(R.Mesh(name=ln, vertices=v, faces=Z[f"{ln}::f"], look=R.Look(colour=RED if ln in red else GREY)))
    for body, m in tw.placed_moving(q, "fork", wafer):
        if body.kind == "link":
            continue
        h = trimesh.convex.convex_hull(body.local_verts)
        col = RED if body.name in red else ((0.30, 0.30, 0.34) if body.name == "wafer" else FORK)
        out.append(R.Mesh(name=body.name, vertices=np.asarray(h.vertices) @ m[:3, :3].T + m[:3, 3],
                          faces=np.asarray(h.faces), look=R.Look(colour=col)))
    return out


def governing(tw, st="CTS-SPN", kind="place"):
    """The CTS-SPN path sample with the smallest margin to any rule (F3 neck-to-lid pair left out: not a layout item)."""
    r = lib.eval_station(tw, st, kind, None)
    pl = r["plan"]
    own = lib.P.twin_station(st)
    tw.sync_tools(lib.TOOLS)
    for k in tw.articulation_values:
        tw.set_articulation(k, lib.LIDS.get(st, {}).get(k, 0.0))
    best, prev = None, None
    for seg in pl.segments:
        for q in sample_path(([prev] if prev else []) + seg.q, "fork", 8.0):
            c = tw.check_pose(q, "fork", seg.wafer, own, "seat")
            ps = [p for p in c.min_by_pair if p.rule_mm > -1e8 and not (p.a == "fork-neck" and "lid" in p.b)]
            p = min(ps, key=lambda p: p.distance_mm - p.rule_mm)
            if best is None or p.distance_mm - p.rule_mm < best[0]:
                best = (p.distance_mm - p.rule_mm, q, seg.wafer, p)
        prev = seg.q[-1]
    return best, r


def frame_set(tw, title, q, wafer, red, cap, bounds):
    M = statics(tw) + arm(tw, q, wafer, red)
    return [R.render(M, R.Camera.named(v, bounds), size=(820, 640), title=f"{title} · {v}", caption=cap)
            for v in ("top", "iso")]


def panel(name):
    lay = C.LAYOUTS[name]
    tw = C.build(lay)
    best, r = governing(tw)
    m, q, w, p = best
    red = {p.a} if m < 0 else set()
    if p.b == "SELF" and m < 0:
        red.add(p.b_part)
    cap = (f"{'PASS' if r['ok'] or m >= 0 else 'FAIL'}: worst {p.a} -> {p.b.split('|')[0]} {p.b_part[:22]} "
           f"{p.distance_mm:.1f} mm (rule {p.rule_mm:.0f}); self {r['classes'].get('self', {}).get('d', '-')}; jm {r['jm']}")
    bounds = (np.array([30.0, 30.0, 186.0]), np.array([970.0, 820.0, 760.0]))
    return frame_set(tw, f"{name}", q, w, red, cap, bounds), cap


def main(names):
    IMG.mkdir(parents=True, exist_ok=True)
    before, cap0 = panel("today")
    for n in names:
        after, cap = panel(n)
        sheet = R.sheet(before + after, cols=2)
        sheet.save(IMG / f"cts_spn_{n}.png")
        print(n, cap, flush=True)
    if "E" in names:
        gif("E")


def gif(name, every=5):
    lay = C.LAYOUTS[name]
    tw = C.build(lay)
    frames = []
    bounds = (np.array([300.0, 30.0, 186.0]), np.array([800.0, 520.0, 760.0]))
    for kind in ("place", "pick"):
        r = lib.eval_station(tw, "CTS-SPN", kind, None)
        pl = r["plan"]
        tw.sync_tools(lib.TOOLS)
        for k in tw.articulation_values:
            tw.set_articulation(k, lib.LIDS["CTS-SPN"].get(k, 0.0))
        prev = None
        for seg in pl.segments:
            qs = sample_path(([prev] if prev else []) + seg.q, "fork", 4.0)
            for i, q in enumerate(qs[::every] + [qs[-1]]):
                c = tw.check_pose(q, "fork", seg.wafer, "CTS-SPN", "seat")
                ps = [p for p in c.min_by_pair if p.rule_mm > -1e8 and not (p.a == "fork-neck" and "lid" in p.b)]
                p = min(ps, key=lambda p: p.distance_mm - p.rule_mm)
                s = min((x for x in c.min_by_pair if x.b == "SELF" and x.rule_mm > 0), key=lambda x: x.distance_mm)
                cap = (f"{kind} · {seg.label[:28]} · worst margin {p.distance_mm - p.rule_mm:+.1f} mm ({p.a} -> "
                       f"{p.b.split('|')[0]}, rule {p.rule_mm:.0f}) · self {s.distance_mm:.1f} mm (rule 5)")
                M = statics(tw) + arm(tw, q, seg.wafer, {p.a} if p.distance_mm < p.rule_mm else set())
                frames.append(R.render(M, R.Camera.named("iso", bounds), size=(760, 540),
                                       title="Layout E: CTS-SPN hand-off on the strict twin", caption=cap))
            prev = seg.q[-1]
    out = IMG / f"cts_spn_{name}_handoff.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=120, loop=0, optimize=True)
    print("wrote", out, len(frames), "frames")


if __name__ == "__main__":
    args = sys.argv[1:] or ["A", "B", "C", "D", "E"]
    if args == ["gif"]:
        gif("E")
    else:
        main(args)
