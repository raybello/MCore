#!/usr/bin/env python3
"""Visuals of the layout-E placement PR (MCORE-38; AGENTS.md 6a), from the SW-ORC strict twin as placed (tools/render.py,
headless, deterministic). The arm is the vendor B601-DM meshes, the fork the ARM-WEE fork mesh (the twin's fork body).

    ./run.sh placement_renders.py deck       before/after deck, top and iso   -> img/layout_E_deck.png
    ./run.sh placement_renders.py poses      CTS place / pick and RCK:3 couple poses -> img/layout_E_handoff_poses.png
    ./run.sh placement_renders.py gifs       CTS place + pick GIF, slot 3 dock GIF (study GIF refreshed)
    ./run.sh placement_renders.py study      cts_spn_E.png refreshed (today vs E on main after the park cradle)
    ./run.sh placement_renders.py retaught   CUR-HOT, WET-BNC, WIO-CAS re-taught hand-offs, before / after

"Before" = this branch's twin with CTS-SPN, ARM-RCK plate C and PRS-T3D moved back to their main positions (the same
parts), the old WET heading / WIO exit / CUR-HOT plate from origin/main where stated.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

import lib
from mcore_orc import kinematics as K
from mcore_orc import paths
from mcore_orc import poses as P
from mcore_orc.twin import geometry as G
from mcore_orc.twin.selfcol import DATA, LINKS, link_poses_mm
from mcore_orc.twin.validator import sample_path

sys.path.insert(0, str(paths.repo_root() / "tools"))
import render as R  # noqa: E402

ROOT = paths.repo_root()
IMG = lib.HERE.parents[1] / "img"
Z = np.load(DATA)
MATS = R.Materials()
GREY, FORK, BLUE, AMBER, RED, WAFER = ((0.55, 0.60, 0.68), (0.85, 0.80, 0.30), (0.20, 0.45, 0.85), (0.96, 0.62, 0.10),
                                       (0.86, 0.15, 0.15), (0.30, 0.30, 0.34))
HIDE = ("FRM-ENC", "ELC-", "FRM-BAS")
PLATE_C = ["RCK-S01 base plate C*", "RCK-C08 shim-ring pads C*", "* s3*", "RCK-C04 accessory column*",
           "RCK-M04 accessory block", "RCK-C09 purge cup*", "RCK-C10 nozzle brush*", "RCK-C11 scribe tip target*"]
DECK_B = (np.array([30.0, 30.0, 186.0]), np.array([970.0, 820.0, 700.0]))
UNITS = {"CTS-SPN": "stations/coat-station/units/spin-coater", "ARM-RCK": "stations/arm-station/units/tool-rack",
         "SW-ORC": "platform/software/units/orchestrator", "CUR-HOT": "stations/cure-station/units/cure-hotplate",
         "WET-BNC": "stations/wet-station/units/wet-bench", "WIO-CAS": "stations/wafer-io-station/units/cassette-load-port"}


def save(img, name, units=()):
    IMG.mkdir(parents=True, exist_ok=True)
    img.save(IMG / name)
    for u in units:
        d = ROOT / UNITS[u] / "04-build" / "img"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(IMG / name, d / name)
    print("wrote", name, units, flush=True)


def twin_after():
    return lib.make_twin()


def twin_before():
    """Layout as on main: CTS-SPN back to (535, 728) heading 68 (rotation 0), plate C and PRS-T3D back by -125, -475."""
    tw = lib.make_twin({"part_moves": {"ARM-RCK": {"patterns": PLATE_C, "move": [-125, -475, 0, [0, 0]]}}})
    lib.place_unit(tw, "CTS-SPN", lib.rigid(535 - 528, 728 - 140, 90.0, (528, 140)))
    lib.place_unit(tw, "PRS-T3D", lib.rigid(-125, -475, 0, (0, 0)))
    return tw


def statics(tw, colour=None):
    colour = colour or {}
    out = []
    for b in tw.static:
        if b.unit.startswith(HIDE) or b.unit in tw.absent or b.lo[0] > 3000:
            continue
        if b.unit == "ARM-INT" and "B601" in "".join(set(b.part_of_face)):
            continue
        m = tw.articulation_matrix(b.articulation, tw.articulation_values[b.articulation], b) \
            if b.articulation in tw.articulation_values else None
        v = b.verts if m is None else b.verts @ m[:3, :3].T + m[:3, 3]
        look = R.Look(colour=colour[b.unit]) if b.unit in colour else MATS.resolve(b.unit, b.key)
        out.append(R.Mesh(name=b.key, vertices=v, faces=b.faces, look=look))
    v, f = R.box_mesh((30, 30, 183.0), (970, 820, 186.18))
    out.append(R.Mesh(name="deck", vertices=v, faces=f, look=R.Look(colour=(0.82, 0.83, 0.85))))
    return out


def arm(tw, q, tool="fork", wafer=False, red=()):
    pz = link_poses_mm(q)
    out = []
    for ln in LINKS:
        v = Z[f"{ln}::v"] @ pz[ln][:3, :3].T + pz[ln][:3, 3]
        out.append(R.Mesh(name=ln, vertices=v, faces=Z[f"{ln}::f"], look=R.Look(colour=RED if ln in red else GREY)))
    for body, m in tw.placed_moving(q, tool, wafer):
        if body.kind == "link" or body.local_faces is None:
            continue
        col = RED if body.name in red else (WAFER if body.name == "wafer" else FORK)
        out.append(R.Mesh(name=body.name, vertices=body.local_verts @ m[:3, :3].T + m[:3, 3],
                          faces=body.local_faces, look=R.Look(colour=col)))
    return out


def scene(tw, st):
    tw.sync_tools(lib.TOOLS)
    for k in tw.articulation_values:
        tw.set_articulation(k, lib.LIDS.get(st, {}).get(k, 0.0))


def deck():
    imgs = []
    for label, tw in (("before (main)", twin_before()), ("after: layout E", twin_after())):
        scene(tw, None)
        M = statics(tw, {"CTS-SPN": BLUE, "PRS-T3D": AMBER}) + arm(tw, list(K.PARK_DEG), None)
        for v in ("top", "iso"):
            cap = ("CTS-SPN (blue) at (535, 728), heading 68; RCK slot 3 (amber tool) at (360, 200)" if "before" in label
                   else "CTS-SPN (blue) at (528, 140), turned -90, heading -22, 28 mm to the front door; "
                        "plate C +125/+475: slot 3 (amber tool) at (485, 675)")
            imgs.append(R.render(M, R.Camera.named(v, DECK_B), size=(900, 680), title=f"Deck {label} · {v}", caption=cap))
    save(R.sheet(imgs, cols=2), "layout_E_deck.png", ("CTS-SPN", "ARM-RCK"))


def path_samples(tw, st, kind, slot=None, step=4.0):
    pl = lib.plans(st, kind, slot, [lib.SEEDS0[st]])[0]
    out, prev = [], None
    for seg in pl.segments:
        for q in sample_path(([prev] if prev else []) + seg.q, "fork", step):
            out.append((q, seg.wafer, seg.label))
        prev = seg.q[-1]
    return pl, out


def worst(tw, q, wafer, own, contact="seat", tool="fork"):
    c = tw.check_pose(q, tool, wafer, own, contact)
    ps = [p for p in c.min_by_pair if p.rule_mm > -1e8]
    p = min(ps, key=lambda p: p.distance_mm - p.rule_mm)
    s = [x for x in c.min_by_pair if x.b == "SELF" and x.rule_mm > 0]
    return p, (min(s, key=lambda x: x.distance_mm) if s else None)


def poses():
    tw = twin_after()
    imgs = []
    near = (np.array([380.0, 30.0, 186.0]), np.array([700.0, 330.0, 560.0]))
    for kind in ("place", "pick"):
        scene(tw, "CTS-SPN")
        pl, ss = path_samples(tw, "CTS-SPN", kind)
        q = pl.segments[3].q[-1] if kind == "place" else pl.segments[4].q[-1]   # at the seat
        p, s = worst(tw, q, kind == "pick", "CTS-SPN")
        M = statics(tw, {"CTS-SPN": BLUE}) + arm(tw, q, "fork", kind == "pick")
        cap = (f"q {[round(v, 1) for v in q]}; worst here {p.a} -> {p.b.split('|')[0]} {p.distance_mm:.1f} mm "
               f"(rule {p.rule_mm:.0f}); self {s.distance_mm:.1f} (5)")
        for v in ("iso", "top"):
            imgs.append(R.render(M, R.Camera.named(v, near), size=(820, 620),
                                 title=f"CTS-SPN {kind} at the seat (528, 140, Z_s 125), lid raised · {v}", caption=cap))
    scene(tw, None)
    P.tool_path.cache_clear()
    pl = P.tool_path("RCK:3", "couple")
    q = pl.segments[-2].q[-1]
    locs = dict(lib.TOOLS, fork="RCK:5")
    tw.sync_tools(locs)
    M = statics(tw, {"PRS-T3D": AMBER}) + arm(tw, q, "none")
    near3 = (np.array([380.0, 520.0, 186.0]), np.array([700.0, 820.0, 560.0]))
    for v in ("iso", "top"):
        imgs.append(R.render(M, R.Camera.named(v, near3), size=(820, 620),
                             title=f"RCK slot 3 couple at (485, 675), plate top z 120, yaw -120 · {v}",
                             caption=f"q {[round(x, 1) for x in q]}; joint margin 29.5 deg; own 26.2 mm (10), other 95.0 (20)"))
    save(R.sheet(imgs, cols=2), "layout_E_handoff_poses.png", ("CTS-SPN", "ARM-RCK", "SW-ORC"))


def gif_cts(name="cts_spn_E_handoff.gif", every=4):
    tw = twin_after()
    frames = []
    b = (np.array([330.0, 30.0, 186.0]), np.array([780.0, 480.0, 760.0]))
    for kind in ("place", "pick"):
        scene(tw, "CTS-SPN")
        _pl, ss = path_samples(tw, "CTS-SPN", kind)
        for q, w, lab in ss[::every] + [ss[-1]]:
            p, s = worst(tw, q, w, "CTS-SPN")
            cap = (f"{kind} · {lab[:26]} · worst margin {p.distance_mm - p.rule_mm:+.1f} mm ({p.a} -> "
                   f"{p.b.split('|')[0]}, rule {p.rule_mm:.0f}) · self {s.distance_mm:.1f} mm (rule 5)")
            M = statics(tw, {"CTS-SPN": BLUE}) + arm(tw, q, "fork", w)
            frames.append(R.render(M, R.Camera.named("iso", b), size=(760, 540),
                                   title="Layout E: CTS-SPN place and pick, strict twin, ARM-WEE fork", caption=cap))
    out = IMG / name
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=120, loop=0, optimize=True)
    print("wrote", out, len(frames))
    for u in ("CTS-SPN",):
        shutil.copy(out, ROOT / UNITS[u] / "04-build" / "img" / name)


def gif_rck3(name="layout_E_rck3_dock.gif"):
    tw = twin_after()
    frames = []
    b = (np.array([360.0, 480.0, 186.0]), np.array([720.0, 820.0, 640.0]))
    P.tool_path.cache_clear()
    for kind in ("couple", "release"):
        pl = P.tool_path("RCK:3", kind)
        locs = dict(lib.TOOLS, fork="RCK:5")
        if kind == "couple":
            locs["dispense"] = "RCK:3"
            tool = None
        else:
            locs["dispense"] = "FLANGE"
            tool = "docking"
        tw.sync_tools(locs)
        qs = sample_path(pl.all_q(), tool, 6.0)
        if kind == "release":
            qs = qs[::-1]
        for q in qs:
            p, s = worst(tw, q, False, "RCK", "tool", tool)
            cap = (f"{kind} dispense tool at slot 3 (485, 675) · worst margin {p.distance_mm - p.rule_mm:+.1f} mm "
                   f"({p.a} -> {p.b.split('|')[0]}, rule {p.rule_mm:.0f})")
            M = statics(tw, {"PRS-T3D": AMBER}) + arm(tw, q, tool)
            frames.append(R.render(M, R.Camera.named("iso", b), size=(760, 540),
                                   title="Layout E: RCK slot 3 dock / undock, strict twin", caption=cap))
    out = IMG / name
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=120, loop=0, optimize=True)
    print("wrote", out, len(frames))
    for u in ("ARM-RCK",):
        shutil.copy(out, ROOT / UNITS[u] / "04-build" / "img" / name)


def study():
    """cts_spn_E.png: before (main, CTS place at the main seat on the strict twin = F9/F11 contact) vs E, top and iso,
    on main after the park cradle (PR #84), with the ARM-WEE fork."""
    imgs = []
    for label, tw, seat in (("today (main)", twin_before(), {"xy": [535, 728], "heading": 68}),
                            ("E (as placed)", twin_after(), None)):
        if seat:
            lib.set_handoffs({"CTS-SPN": seat})
            P.SEEDS["CTS-SPN"] = [91.2, -133.9, -26.3, 36.7, 31.2, 159.5]
        else:
            lib.set_handoffs({})
            P.SEEDS["CTS-SPN"] = list(lib.SEEDS0["CTS-SPN"])
        scene(tw, "CTS-SPN")
        pl = P.wafer_path("CTS-SPN", "place", None)
        best = None
        prev = None
        for seg in pl.segments:
            for q in sample_path(([prev] if prev else []) + seg.q, "fork", 8.0):
                p, s = worst(tw, q, seg.wafer, "CTS-SPN")
                if best is None or p.distance_mm - p.rule_mm < best[0]:
                    best = (p.distance_mm - p.rule_mm, q, seg.wafer, p)
            prev = seg.q[-1]
        m, q, w, p = best
        red = {p.a} if m < 0 else set()
        cap = (f"{'FAIL' if m < 0 else 'PASS'}: worst {p.a} -> {p.b.split('|')[0]} {p.b_part[:22]} {p.distance_mm:.1f} mm "
               f"(rule {p.rule_mm:.0f})")
        M = statics(tw, {"CTS-SPN": BLUE}) + arm(tw, q, "fork", w, red)
        for v in ("top", "iso"):
            imgs.append(R.render(M, R.Camera.named(v, (np.array([30.0, 30.0, 186.0]), np.array([970.0, 820.0, 760.0]))),
                                 size=(820, 640), title=f"{label} · CTS place, governing sample · {v}", caption=cap))
    lib.set_handoffs({})
    P.SEEDS["CTS-SPN"] = list(lib.SEEDS0["CTS-SPN"])
    save(R.sheet(imgs, cols=2), "cts_spn_E.png")


# ---------------------------------------------------------------- re-taught hand-offs (real fork), before / after
def old_cur_twin():
    """this branch's twin with CUR-HOT replaced by its main export (root cut at y_p -45.5)."""
    tmp = ROOT / ".work" / "cur_main.glb"
    tmp.write_bytes(subprocess.run(["git", "show", "origin/main:" + UNITS["CUR-HOT"] + "/02-design/cad/export/CUR-HOT.glb"],
                                   cwd=ROOT, capture_output=True, check=True).stdout)
    geo = G.load_cell()
    e = geo.placements["CUR-HOT"]
    m = G.transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))
    geo.parts = [p for p in geo.parts if p.unit != "CUR-HOT"]
    for n, v, f in G.load_glb(tmp):
        geo.parts.append(G.Part("CUR-HOT", n.split("/", 1)[-1], G._apply(m, v), f, G.tess_deviation(v), "glb"))
    from mcore_orc.twin.validator import Twin
    return Twin(geo=geo)


def handoff_panel(tw, st, kind, slot, title, focus_key, near, pick_label=None):
    scene(tw, st)
    _pl, ss = path_samples(tw, st, kind, slot, 2.0)
    best = None
    for q, w, lab in ss:
        c = tw.check_pose(q, "fork", w, P.twin_station(st), "seat")
        ps = [x for x in c.min_by_pair if (x.b == focus_key or x.b.startswith(focus_key)) and x.rule_mm > -1e8
              and x.a != "wafer"]   # the fork and the arm, not the designed wafer-on-seat fit
        if ps:
            x = min(ps, key=lambda x: x.distance_mm)
            if best is None or x.distance_mm < best[0].distance_mm:
                best = (x, q, w, lab)
    x, q, w, lab = best
    red = {x.a} if x.distance_mm < x.rule_mm else set()
    M = statics(tw, {st.split("-")[0] + "-" + st.split("-")[1]: BLUE}) + arm(tw, q, "fork", w, red)
    cap = f"{lab[:30]}: {x.a} -> {x.b.split('|')[-1]} {x.b_part[:24]} {x.distance_mm:.2f} mm (rule {x.rule_mm:.0f})"
    return [R.render(M, R.Camera.named(v, near), size=(760, 560), title=f"{title} · {v}", caption=cap)
            for v in ("iso", "top")]


def retaught():
    after = twin_after()
    # CUR-HOT pick: paddle root over the plate (exact pair from seat_parts_check.py in the caption)
    sp = json.loads((lib.OUT / "seat_parts_E.json").read_text())
    cur_b = (np.array([60.0, 380.0, 300.0]), np.array([230.0, 540.0, 380.0]))
    d = sp["pick CUR-HOT -> CUR-HOT M02 hotplate"]["fork-neck"][0]
    h = sp["pick CUR-HOT -> CUR-HOT C01 cartridge heater*"]["fork-neck"][0]
    before = old_cur_twin()
    imgs = handoff_panel(before, "CUR-HOT", "pick", None, "CUR-HOT pick, main plate (root cut y_p < -45.5): fork into M02 "
                         "and heater C01", "CUR-HOT", cur_b) + \
        handoff_panel(after, "CUR-HOT", "pick", None, f"CUR-HOT pick, corrected plate (y_p < -42.5): fork to M02 {d} mm, "
                      f"C01 {h} mm", "CUR-HOT", cur_b)
    sheet = R.sheet(imgs, cols=2)
    save(sheet, "retaught_cur_hot_pick.png", ("CUR-HOT",))
    print(f"  CUR-HOT after: fork to M02 {d} mm, to heater C01 {h} mm (no excuse)")
    subprocess.run([sys.executable, str(ROOT / "tools/render.py"), "diff",
                    UNITS["CUR-HOT"] + "/02-design/cad/CUR-HOT-M02.step", "--before", "origin/main", "--unit", "CUR-HOT",
                    "--views", "top,iso", "-o", str(ROOT / UNITS["CUR-HOT"] / "04-build/img/m02_root_cut_diff.png")],
                   cwd=ROOT, check=True)
    # WET-BNC: heading 166 (main) vs 169
    wet_b = (np.array([150.0, 560.0, 300.0]), np.array([420.0, 800.0, 620.0]))
    lib.set_handoffs({"WET-BNC": {"heading": 166}})
    imgs = handoff_panel(after, "WET-BNC", "place", None, "WET-BNC place, heading 166 (main)", "WET-EXH|WET-EXH.shutter", wet_b)
    lib.set_handoffs({})
    imgs += handoff_panel(after, "WET-BNC", "place", None, "WET-BNC place, heading 169", "WET-EXH|WET-EXH.shutter", wet_b)
    save(R.sheet(imgs, cols=2), "retaught_wet_bnc_heading.png", ("WET-BNC",))
    # WIO-CAS slot 1 pick: straight 125 mm exit (main) vs the raised exit
    wio_b = (np.array([40.0, 40.0, 330.0]), np.array([330.0, 560.0, 620.0]))
    save_at = P.WIO_PICK_RISE_AT
    P.WIO_PICK_RISE_AT = P.WIO_PICK_EXIT
    P.wafer_path.cache_clear()
    imgs = handoff_panel(after, "WIO-CAS", "pick", 1, "WIO-CAS slot 1 pick, straight 125 mm exit (main)",
                         "CUR-HOT|CUR-HOT.lid", wio_b)
    P.WIO_PICK_RISE_AT = save_at
    P.wafer_path.cache_clear()
    imgs += handoff_panel(after, "WIO-CAS", "pick", 1, "WIO-CAS slot 1 pick, exit rising 10 mm from 70 mm out",
                          "CUR-HOT|CUR-HOT.lid", wio_b)
    save(R.sheet(imgs, cols=2), "retaught_wio_cas_slot1.png", ("WIO-CAS",))


if __name__ == "__main__":
    what = sys.argv[1:] or ["deck", "poses", "gifs", "study", "retaught"]
    for w in what:
        if w == "gifs":
            gif_cts()
            gif_rck3()
        else:
            globals()[w]()
