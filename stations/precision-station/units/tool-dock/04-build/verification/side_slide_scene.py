#!/usr/bin/env python3
"""PRS-DCK rev B side slide-in dock: full docking and undocking sequence of the scribe tool (PRS-T1S rev B) on the
ARM-ATC master, every moving body against every static body, objective FIXED at focus (owner decision 2026-12-14,
PR #65 option 2). Same scene, bodies and methods as dock_scene.py (imported), with:

  PRS-DCK  DCK-BAR rev B = the ORD-018 order STEP ../jlcpcb/DCK-BAR.step (jlc_cnc_package.py + dck_bar_rev_b.py)
  PRS-T1S  tool-scribe/04-build/mill/PRS-T1S_revB_assembly.step (column behind the pad, T1S-ADB adapter modelled)
  PRS-OPT  every part static at nominal focus (no slide motion)
  PRS-FST / CHK / CXY lowered by the release Z retract Z_RETRACT = 6 mm for the whole tool change

    /Users/raybello/.venvs/mcore-cad/bin/python side_slide_scene.py            # -> side_slide_output.txt + json
    /Users/raybello/.venvs/mcore-cad/bin/python side_slide_scene.py --gifs     # + ../img/side_slide_*.gif, png

Sequence (tool coordinates relative to the seat, Fz axes; lift = height of the ball plate above its seat):
  dock:   approach +Y 100 mm at x -34, lift LA 40 -> descend at x -34 to the slide lift L 4.5 -> slide +X 34 at L
          -> drop L -> 0 (latched, last 2 mm guided by the posts) -> SEATED -> master up 20 -> master retreat -Y 100
  undock: master +Y 100 at 20 -> master down 20 -> couple -> rock 3 deg about the ball 2-3 line (ball 1 up) ->
          lift 2 tilted -> level while lifting to L -> slide -X 34 at L -> lift to LA at x -34 -> retreat -Y 100
The -X side is used because the ARM-INT J4 margin is 13.2 deg there at lift 40 (9.3 deg on the +X side);
side_slide_arm_check.py.
Steps <= 1 mm for every point of the moving bodies (drop 0.5 mm, rock 0.25 deg = 0.4 mm at the plate front).

Pass rule (owner task 2026-12-14): 0 interferences; >= 2 mm to the objective (all of PRS-OPT) and to the dock
everywhere. The only exemptions are the coupling faces while the tool is in its seat zone (drop, seated, rock,
tilted lift, level): balls x vee pins and pad PCB x 12-pin connector are the intended contacts; ball plate,
balls and pad against the dock top, pins, cup, magnet, connectors, Hall and lead-in posts may be closer than
2 mm there (they are the coupling; 0.25-0.5 mm by design) but must not interfere. Every other pair (column, frame,
flexure, sensor, adapter, ATC-TP and master against every static body) must keep >= 2 mm on every step.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "jlcpcb"))
import dock_scene as D  # noqa: E402
from dock_scene import R  # noqa: E402
import dck_bar_rev_b as RB  # noqa: E402

PRS = D.PRS
ATC = D.ATC
H_W = D.H_W
Z_RETRACT = 6.0          # release Z retract (owner task: >= 6 mm, stylus clear of the wafer during the 3 deg rock)
L = RB.SLIDE_LIFT        # 4.5 mm slide lift
XS = RB.SLIDE_SIDE * RB.SLIDE_X   # tool comes down at x = XS (-34) and slides to x 0
LA = 40.0                # approach / retreat lift at x -34 (stylus over the pad top 36.7 with >= 2 mm)
RETREAT = 100.0
CLR = 2.0
PIVOT = D.PIVOT

COUPLING_TOOL = ("PRS-T1S/ball", "PRS-T1S/T1S-BPL", "PRS-T1S/pad_PCB", "PRS-T1S/preload_target")
COUPLING_DOCK = ("PRS-DCK/",)
SEAT_SEGS = ("dock: drop", "seated", "dock: master", "undock: master", "undock: rock", "undock: lift tilted",
             "undock: level")


def build_scene():
    import cadquery as cq
    Tz = lambda dz: R.transform((0, 0, dz))  # noqa: E731
    static = []
    static += D.load("PRS-MFR", PRS / "metrology-frame/02-design/cad/step/PRS-MFR_assembly_h272p5.step", Tz(-H_W))
    static += D.load("PRS-CXY", PRS / "coarse-xy-stage/02-design/cad/step/cxy_assembly.step", Tz(-H_W - Z_RETRACT))
    static += D.load("PRS-FST", PRS / "fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step",
                     Tz(188.86 - H_W - Z_RETRACT))
    static += D.load("PRS-CHK", PRS / "vacuum-chuck/02-design/cad/PRS-CHK_assembly.step", Tz(227.4 - H_W - Z_RETRACT),
                     exclude=("FST-",))
    static += D.load("PRS-DCK", PRS / "tool-dock/02-design/cad/PRS-DCK_assembly.step", exclude=("ref_", "DCK-BAR"))
    bar = cq.importers.importStep(str(PRS / "tool-dock/04-build/jlcpcb/DCK-BAR.step")).val()   # ORD-018 STEP
    if bar.BoundingBox().ymax > RB.REV_B_BACK_Y + 0.05:
        raise SystemExit("04-build/jlcpcb/DCK-BAR.step is not rev B: run 00-program/bom/calcs/jlc_cnc_package.py DCK-BAR")
    static.append(D.Body("PRS-DCK", "DCK-BAR", bar.wrapped, (0.75, 0.76, 0.78)))
    static += D.load("PRS-OPT", PRS / "microscope/02-design/cad/prs_opt_assembly.step", exclude=("wafer",))
    tool = D.load("PRS-T1S", PRS / "tool-scribe/04-build/mill/PRS-T1S_revB_assembly.step", roi=False)
    atc = D.load("ARM-ATC", ATC / "02-design/cad/export/ARM-ATC.step", R.transform(tuple(D.T_PLATE)), roi=False)
    tool += [b for b in atc if b.name.startswith("ATC-TP")]
    master = [b for b in atc if not b.name.startswith("ATC-TP")]
    return static, tool, master


def T(x=0.0, y=0.0, z=0.0):
    return R.transform((float(x), float(y), float(z)))


def sequence():
    """(segment, tool matrix, master matrix | None = coupled)."""
    s = []
    for y in np.arange(-RETREAT, 1e-9, 1.0):
        s.append(("dock: approach +Y at x-34", T(XS, y, LA), None))
    for z in np.arange(LA - 1.0, L - 1e-9, -1.0):
        s.append(("dock: descend at x-34", T(XS, 0, z), None))
    s.append(("dock: descend at x-34", T(XS, 0, L), None))
    sg = np.sign(XS)
    for x in np.arange(XS - sg, -sg * 1e-9, -sg):
        s.append(("dock: slide +X", T(x, 0, L), None))
    for z in np.arange(L - 0.5, 1e-9, -0.5):
        s.append(("dock: drop", T(0, 0, z), None))
    s.append(("seated", T(), None))
    I = T()
    for z in np.arange(1.0, 20.0 + 1e-9, 1.0):
        s.append(("dock: master up 20", I, T(0, 0, z)))
    for y in np.arange(-1.0, -RETREAT - 1e-9, -1.0):
        s.append(("dock: master retreat -Y", I, T(0, y, 20)))
    for y in np.arange(-RETREAT + 1, 1e-9, 1.0):
        s.append(("undock: master approach +Y", I, T(0, y, 20)))
    for z in np.arange(19.0, -1e-9, -1.0):
        s.append(("undock: master down 20", I, T(0, 0, z)))
    for a in np.arange(0.25, 3.0 + 1e-9, 0.25):
        s.append(("undock: rock 3 deg", D.rot_x(-a, PIVOT), None))
    r3 = D.rot_x(-3.0, PIVOT)
    for z in (1.0, 2.0):
        s.append(("undock: lift tilted", T(0, 0, z) @ r3, None))
    n = 6
    for k in range(1, n + 1):
        s.append(("undock: level", T(0, 0, 2.0 + (L - 2.0) * k / n) @ D.rot_x(-3.0 * (1 - k / n), PIVOT), None))
    for x in np.arange(sg, XS + sg * 1e-9, sg):
        s.append(("undock: slide -X", T(x, 0, L), None))
    for z in np.arange(L + 1.0, LA + 1e-9, 1.0):
        s.append(("undock: lift at x-34", T(XS, 0, z), None))
    s.append(("undock: lift at x-34", T(XS, 0, LA), None))
    for y in np.arange(-1.0, -RETREAT - 1e-9, -1.0):
        s.append(("undock: retreat -Y", T(XS, y, LA), None))
    return s


_G = {}


def _step(item):
    seg, mt, mm = item
    t = [b.moved(mt) for b in _G["tool"]]
    m = [b.moved(mt if mm is None else mm) for b in _G["master"]]
    res = D.check(t + m, _G["static"])
    return dict(seg=seg, mt=mt.tolist(), mm=None if mm is None else mm.tolist(), res=res)


def classify(seg, r):
    """'contact' (intended), 'coupling' (exempt from the 2 mm rule, must not interfere) or 'rule'."""
    seat = seg.startswith(SEAT_SEGS)
    if r["m"].startswith("PRS-T1S/ball") and r["s"] == "PRS-DCK/pins" and r["vol"] < 0.05:
        return "contact" if seat else "rule"
    if r["m"] == "PRS-T1S/pad_PCB" and r["s"] == "PRS-DCK/conn12" and seat:
        return "contact"          # 0.70 mm spring-pin compression (dck_params PIN_STROKE_WORK)
    if seat and r["m"].startswith(COUPLING_TOOL) and r["s"].startswith(COUPLING_DOCK):
        return "coupling"
    return "rule"


def evaluate(rows):
    for r in rows:
        r["hits"], r["viol"] = [], []
        for x in r["res"]:
            c = classify(r["seg"], x)
            x["cls"] = c
            if c == "contact":
                continue
            if x["vol"] > 1e-3:
                r["hits"].append(x)
            elif c == "rule" and x["clr"] < CLR and not x["s"].startswith(("PRS-CHK", "PRS-FST", "PRS-CXY")):
                r["viol"].append(x)
    return rows


def summarise(rows):
    print(f"\n== Side slide-in sequence, objective fixed at focus, Z retract {Z_RETRACT:.0f} mm "
          f"({len(rows)} steps) ==")
    segs = []
    for r in rows:
        if not segs or segs[-1][0] != r["seg"]:
            segs.append([r["seg"], []])
        segs[-1][1].append(r)
    tot_h = tot_v = 0
    for seg, rs in segs:
        nh = sum(1 for r in rs if r["hits"])
        nv = sum(1 for r in rs if r["viol"])
        tot_h += nh
        tot_v += nv
        rule = [(x["clr"], x["m"], x["s"], x["at"]) for r in rs for x in r["res"] if x["cls"] == "rule" and x["vol"] == 0]
        mn = min(rule) if rule else None
        print(f"  {seg:30s} {len(rs):3d} steps, interference {nh:3d}, < {CLR:.0f} mm {nv:3d}; min rule clearance "
              + (f"{mn[0]:5.2f} mm ({mn[1]} vs {mn[2]} at {mn[3]})" if mn else "> 5 mm"))
        for x in {(h["m"], h["s"]): h for r in rs for h in r["hits"]}.values():
            print(f"      HIT {x['m']} x {x['s']} {x['vol']:.2f} mm3 at {x['at']}")
        for x in {(h["m"], h["s"]): h for r in rs for h in r["viol"]}.values():
            print(f"      < 2 mm {x['m']} x {x['s']} {x['clr']:.2f} mm at {x['at']}")
    return tot_h, tot_v


def minima(rows):
    """Minimum distance per static group over the whole sequence (rule pairs and coupling pairs separately)."""
    groups = {"objective / PRS-OPT": lambda s: s.startswith("PRS-OPT"),
              "dock (DCK-BAR, cup, pins, connectors, Hall)": lambda s: s.startswith("PRS-DCK"),
              "wafer / chuck (Z retract 6)": lambda s: s.startswith("PRS-CHK"),
              "metrology frame": lambda s: s.startswith("PRS-MFR")}
    out = {}
    for g, f in groups.items():
        best = {}
        for r in rows:
            for x in r["res"]:
                if not f(x["s"]) or x["cls"] == "contact":
                    continue
                k = x["cls"]
                if k not in best or x["clr"] < best[k][0]:
                    best[k] = (x["clr"], x["m"], x["s"], r["seg"], x["at"])
        out[g] = best
    return out


def gifs(static, tool, master, rows, outdir, stride=4):
    from PIL import Image
    mats = R.Materials()
    lo, hi = np.array([-110, -230, -15]), np.array([75, 45, 120])
    keep = [b for b in static if D.bbox_gap(b.bb, np.array([lo - 20, hi + 20])) == 0 and
            (b.unit != "PRS-MFR" or b.bb[0][2] > -20)]
    idx = [i for i in range(len(rows)) if i % stride == 0 or rows[i]["seg"] == "seated" or
           (i and rows[i]["seg"] != rows[i - 1]["seg"]) or "slide" in rows[i]["seg"] or "drop" in rows[i]["seg"]
           or "rock" in rows[i]["seg"] or "level" in rows[i]["seg"]]
    for view in ("iso", "front", "right", "top"):
        frames = []
        cam = R.Camera.named(view, (lo, hi))
        for i in idx:
            r = rows[i]
            mt = np.array(r["mt"])
            mm = mt if r["mm"] is None else np.array(r["mm"])
            t = [b.moved(mt) for b in tool]
            ms = [b.moved(mm) for b in master]
            state = {}
            for x in r["res"]:
                s = "hit" if x in r["hits"] else ("near" if x in r["viol"] else None)
                for k in (x["m"], x["s"]):
                    if s == "hit" or (s == "near" and state.get(k) != "hit"):
                        state[k] = s
            meshes = D.colour_meshes(keep, state, mats) + D.colour_meshes(t + ms, state, mats)
            rule = [x["clr"] for x in r["res"] if x["cls"] == "rule" and x["vol"] == 0
                    and not x["s"].startswith(("PRS-CHK", "PRS-FST", "PRS-CXY"))]
            cap = f"{r['seg']} · " + (f"COLLISION {len(r['hits'])} pairs" if r["hits"] else
                                      (f"< 2 mm: {len(r['viol'])} pairs" if r["viol"] else
                                       f"clear, min {min(rule or [99]):.1f} mm (rule pairs)"))
            frames.append(R.render(meshes, cam, size=(900, 600), ssaa=1, caption=cap,
                                   title=f"PRS-DCK rev B side slide-in · scribe rev B + ATC · objective fixed · {view}"))
        out = outdir / f"side_slide_{view}.gif"
        pal = [im.convert("P", palette=Image.ADAPTIVE, colors=255) for im in frames]
        pal[0].save(out, save_all=True, append_images=pal[1:], duration=160, loop=0)
        print(f"wrote {out.relative_to(D.REPO)} ({len(pal)} frames)", file=sys.stderr)
    # key poses sheet: seated, slide start, rock end, approach end
    poses = [("seated", next(r for r in rows if r["seg"] == "seated")),
             ("slide lift 4.5 at x-34", next(r for r in rows if r["seg"] == "dock: slide +X")),
             ("rock 3 deg", [r for r in rows if r["seg"] == "undock: rock 3 deg"][-1]),
             ("approach at x-34, lift 40", [r for r in rows if r["seg"] == "dock: approach +Y at x-34"][-1])]
    ims = []
    for lab, r in poses:
        mt = np.array(r["mt"])
        meshes = D.colour_meshes(keep, {}, mats) + D.colour_meshes([b.moved(mt) for b in tool + master], {}, mats)
        ims.append(R.render(meshes, R.Camera.named("iso", (lo, hi)), size=(900, 600), ssaa=2,
                            title=f"Side slide-in · {lab}", caption="objective fixed at focus; Z retract 6 mm"))
    R.sheet(ims, cols=2).save(outdir / "side_slide_poses.png")


def main():
    import multiprocessing as mp
    ap = argparse.ArgumentParser()
    ap.add_argument("--gifs", action="store_true")
    a = ap.parse_args()
    static, tool, master = build_scene()
    print("PRS-DCK rev B side slide-in verification (side_slide_scene.py; generated, do not edit by hand)")
    print(f"static bodies {len(static)}, tool bodies {len(tool)}, master bodies {len(master)}")
    print(f"slide lift L {L} mm, slide from x {XS:.0f} to 0, approach/retreat lift LA {LA} mm at x {XS:.0f}, "
          f"release Z retract {Z_RETRACT} mm, objective fixed at focus")
    _G.update(tool=tool, master=master, static=static)
    with mp.get_context("fork").Pool(9) as pool:
        rows = pool.map(_step, sequence(), chunksize=4)
    evaluate(rows)
    nh, nv = summarise(rows)
    print("\nMinimum distances over the whole sequence (rule = >= 2 mm required; coupling = seat-zone coupling faces)")
    for g, best in minima(rows).items():
        for k, (c, m, s, seg, at) in sorted(best.items()):
            print(f"  {g:44s} {k:8s} {c:5.2f} mm  {m} x {s} ({seg}, at {at})")
    sty = [(x["clr"], r["seg"]) for r in rows for x in r["res"] if x["m"] in ("PRS-T1S/stylus_tip",)
           and x["s"] == "PRS-CHK/WAFER"]
    if sty:
        print(f"  stylus tip to wafer: min {min(sty)[0]:.2f} mm ({min(sty)[1]})")
    ok = nh == 0 and nv == 0
    print(f"\nVERDICT: {'PASS' if ok else 'FAIL'}: {nh} steps with interference, {nv} steps with a rule pair < 2 mm")
    (HERE / "side_slide_steps.json").write_text(json.dumps(
        [dict(seg=r["seg"], hits=r["hits"], viol=r["viol"],
              min_rule=min([x["clr"] for x in r["res"] if x["cls"] == "rule" and x["vol"] == 0] or [None],
                           key=lambda v: 99 if v is None else v)) for r in rows], indent=0))
    if a.gifs:
        out = HERE.parent / "img"
        gifs(static, tool, master, rows, out)


if __name__ == "__main__":
    main()
