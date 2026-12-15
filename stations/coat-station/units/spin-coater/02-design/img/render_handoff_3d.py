#!/usr/bin/env python3
"""CTS-SPN hand-off cycle in 3D with exact clearances (AGENTS.md 6a), from the CAD, never drawn by hand.

    /Users/raybello/.venvs/mcore-cad/bin/python render_handoff_3d.py            # ~10 min; CadQuery/OCP + tools/render.py
    ... render_handoff_3d.py --no-gif                                         # check + plot only

Replaces the 2D side-section GIF (render_handoff.py), whose projected tines looked as if they ran through the chuck.

Scene: export/CTS-SPN.step (lid closed, ADR-0018 local frame Fc) + the reference wafer + the ARM-WEE fork as designed
(PR #61: wafer-end-effector/02-design/cad/ARM-WEE_handoff.step in the paddle frame Fp: 2.5 mm paddle + 0.5 mm PEEK
pads, tines x 43-53 with full-round tips to y +28, neck, fittings and tool plate; the arm itself is not drawn).
Cycle (ICD-03 3.4 CTS row, cts_params.py): lid opens 55 mm -> fork + wafer in at Z_s + A (A 20) on heading 68 deg ->
hover Z_s + 2 -> place (pad top Z_s) -> release (pad top Z_s - 3) -> retreat 60 mm turned 4 deg toward deck +X -> lift
to Z_s + A -> leave -> lid closes and locks -> short spin -> stop and index -> unlock, lid opens -> pick (the same path
reversed) -> leave -> lid closes.

Every sample (<= 1 mm of motion, 0.25 mm near the seat) computes the exact distance (OpenCascade BRepExtrema) between
each moving body (fork, wafer, lid M07 + nozzle tubes C15, lid arm M08 + rods C02b) and every other body; pairs whose
bounding boxes are farther apart than PRUNE mm are skipped (their distance is larger than PRUNE). Planned contacts are
not clearances: wafer on the paddle pads while carried, wafer on the chuck while seated, the lid group's own parts and
the rods in their cylinder body.

Rules (amber below, red at contact/overlap):
  fork <-> M05 chuck            2.28 mm  calcs D9: DR-03 capture 1.5 + ARM-INT worst placement error 0.78
  fork <-> any other CTS body   2.0 mm   ICD-03 3.4 release-depth row: tine >= 2 mm above station structure
  fork, wafer <-> lid group     10 mm    calcs D4/D5: raised skirt and nozzles >= 10 mm over the wafer
  wafer (carried) <-> CTS body  2.0 mm   ICD-03 3.4 (vs the chuck M05: 0, it is the seat it lands on)
  wafer (seated) <-> fork       0        tines pass 3 mm under the wafer at release depth; round tips clear its edge (D7)
  lid group <-> CTS body, wafer 0        designed gaps (skirt 2 mm inside the bowl wall, lid arm 2 mm to the lock)
Arm-link clearances (ARM-INT-R02, ICD-03 3.4 path rule) are not in this scene: cts_arm_check.py checks them along the
same path (own station 107.8 mm >= 10, WET wall 20.5 mm >= 20).

Outputs (this folder): handoff.gif (3D cycle, two views, HUD with the smallest clearance and its pair),
handoff_clearance.png (clearance vs time with the rule lines), handoff_clearance.csv (every sample).
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE.parent / "calcs"))
sys.path.insert(0, str(REPO / "tools"))
import cts_params as P  # noqa: E402
import render as R  # noqa: E402
import cadquery as cq  # noqa: E402
from OCP.Bnd import Bnd_Box  # noqa: E402
from OCP.BRepBndLib import BRepBndLib  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common  # noqa: E402
from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402

ZS, A = P.Z_S, P.A_APPROACH
PRUNE = 40.0                     # mm: pairs farther apart (bounding boxes) are not computed exactly
HEAD = math.radians(P.HEADING)
U = np.array([math.cos(HEAD), math.sin(HEAD), 0.0])                     # +Y_p in Fc (insertion)
RET = math.radians(180 + P.HEADING + P.RETREAT_TH)                      # -Y_p turned toward deck +X
D_RET = np.array([math.cos(RET), math.sin(RET), 0.0])
FAR = 200.0                      # mm along -U: fork fully outside the lid footprint (r 76 + tine tip 30 + margin)
V_FREE, V_COR, V_FIN = 250.0, 20.0, 5.0    # ICD-03 3.4 free space, corridor, final approach (mm/s)
T_LID = 1.5                      # calcs J1: lid up / down 1.5 s
LID_GROUP = ("M07", "C15", "M08", "C02b")
RED, AMBER = (0.86, 0.15, 0.15), (0.98, 0.66, 0.10)


# ------------------------------------------------------------------ geometry
WEE_STEP = REPO / "stations/arm-station/units/wafer-end-effector/02-design/cad/ARM-WEE_handoff.step"


def fork_parts():
    """The ARM-WEE fork as designed (PR #61): ARM-WEE_handoff.step is in Fp (paddle frame, ICD-03 3.2: origin = TCP
    in the pad-top plane, +Y_p toward the tine tips), paddle + pads + neck + fittings + tool plate; wafer dropped."""
    return [p for p in R.read_step(WEE_STEP) if "wafer" not in p.name]


def fork_shape():
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound
    bld, c = BRep_Builder(), TopoDS_Compound()
    bld.MakeCompound(c)
    for p in fork_parts():
        bld.Add(c, p.shape)
    return c


def wafer_shape():
    """Ø100 x 0.525 wafer in Fp, underside at z 0, flat toward +Y_p (ICD-03 3.2)."""
    w = cq.Workplane("XY").circle(P.WAFER_D / 2).extrude(P.WAFER_T)
    w = w.cut(cq.Workplane("XY").box(120, 60, 2).translate((0, P.FLAT_DIST + 30, 0)))
    return w.val().wrapped


def pose(xyz, extra_rot_deg=0.0):
    """Fp -> Fc: rotate +Y_p onto the heading (plus an extra spin angle), then translate."""
    return R.transform(tuple(xyz), (0, 0, P.HEADING - 90 + extra_rot_deg))


# ------------------------------------------------------------------ cycle
@dataclass
class S:                          # one sample of the cycle
    t: float
    phase: str
    tcp: np.ndarray               # fork TCP in Fc (pad-top plane)
    lid: float                    # lid lift (mm)
    wafer: str                    # "fork" | "chuck"
    spin: float = 0.0             # chuck/wafer angle (deg)
    locked: bool = False
    rpm: float = 0.0
    contact: bool = False         # pad top at Z_s with the wafer: planned contact


def build_cycle():
    out: list[S] = []
    st = dict(t=0.0, tcp=-FAR * U + [0, 0, ZS + A], lid=0.0, wafer="fork", spin=0.0, locked=False, rpm=0.0)

    def emit(phase, **kw):
        out.append(S(t=st["t"], phase=phase, tcp=np.array(st["tcp"], float), lid=st["lid"], wafer=st["wafer"],
                     spin=st["spin"], locked=st["locked"], rpm=st["rpm"], contact=kw.get("contact", False)))

    def move(phase, to, v, step=1.0):
        a, b = np.array(st["tcp"], float), np.array(to, float)
        L = float(np.linalg.norm(b - a))
        n = max(1, math.ceil(L / step))
        for i in range(1, n + 1):
            st["tcp"] = a + (b - a) * i / n
            st["t"] += L / n / v
            emit(phase, contact=abs(st["tcp"][2] - ZS) < 1e-6 and np.linalg.norm(st["tcp"][:2]) < 1e-6)

    def lid(phase, to):
        a = st["lid"]
        n = max(1, math.ceil(abs(to - a)))
        for i in range(1, n + 1):
            st["lid"] = a + (to - a) * i / n
            st["t"] += T_LID / n
            emit(phase)

    def wait(phase, dt, n=1, **kw):
        for _ in range(n):
            st["t"] += dt / n
            st.update(kw)
            emit(phase)

    seat = np.array([0, 0, ZS])
    up = np.array([0, 0, 1.0])
    rp = P.RETREAT_L * D_RET
    in_r = 120.0                  # inside this radius the paddle is over the station: corridor speed
    emit("start: lid closed, fork + wafer outside")
    lid("lid opens 55 mm", P.LID_STROKE)
    move("approach at Z_s + A (free space)", -in_r * U + seat + A * up, V_FREE, 2.0)
    move("approach at Z_s + A over the rim", seat + A * up, V_COR, 1.0)
    move("descend to hover Z_s + 2", seat + 2 * up, V_COR, 0.5)
    move("place: pad top Z_s", seat, V_FIN, 0.25)
    out[-1].contact = True
    wait("place: vacuum to the chuck", 0.5, wafer="chuck")
    out[-1].contact = True
    move("release: pad top Z_s - 3", seat - P.RELEASE_DEPTH * up, V_FIN, 0.25)
    move(f"retreat {P.RETREAT_L:.0f} mm turned {P.RETREAT_TH:.0f}°", seat - P.RELEASE_DEPTH * up + rp, V_COR, 0.5)
    move("lift to Z_s + A", seat + A * up + rp, V_COR, 0.5)
    move("leave", -FAR * U + seat + A * up, V_FREE, 2.0)
    lid("lid closes", 0.0)
    wait("lid locked", 0.2, locked=True)
    for i in range(1, 25):        # short spin: ramp to 1000 rpm, hold, stop (shortened; recipe 104 s, design 3.3)
        rpm = 1000 * min(1, i / 6, (24 - i) / 6)
        st["spin"] = (st["spin"] + 47.0) % 360 if i < 24 else 0.0   # drawn slowed; index puts the flat back
        wait("spin (shortened)" if i < 24 else "spindle stopped, indexed", 0.25, rpm=rpm)
    wait("lid unlocked", 0.2, locked=False, rpm=0.0)
    lid("lid opens 55 mm", P.LID_STROKE)
    move("pick: approach at Z_s + A (free space)", -in_r * U + seat + A * up, V_FREE, 2.0)
    move("pick: to the retreat point at Z_s + A", seat + A * up + rp, V_COR, 1.0)
    move("pick: descend to Z_s - 3", seat - P.RELEASE_DEPTH * up + rp, V_COR, 0.5)
    move(f"pick: advance {P.RETREAT_L:.0f} mm under the wafer", seat - P.RELEASE_DEPTH * up, V_COR, 0.5)
    move("pick: rise to pad top Z_s", seat, V_FIN, 0.25)
    out[-1].contact = True
    wait("pick: vacuum to the paddle", 0.5, wafer="fork")
    out[-1].contact = True
    move("pick: lift to Z_s + 2", seat + 2 * up, V_FIN, 0.25)
    move("pick: lift to Z_s + A", seat + A * up, V_COR, 0.5)
    move("pick: leave over the rim", -in_r * U + seat + A * up, V_COR, 1.0)
    move("pick: leave (free space)", -FAR * U + seat + A * up, V_FREE, 2.0)
    lid("lid closes", 0.0)
    return out


# ------------------------------------------------------------------ clearance check
def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return np.array(b.Get()[:3]), np.array(b.Get()[3:])


def box_gap(a, b):
    d = np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))
    return float(np.linalg.norm(d))


def exact(sa, sb):
    """(distance, overlap volume); distance 0 means touching or overlapping."""
    e = BRepExtrema_DistShapeShape(sa, sb)
    e.Perform()
    d = e.Value()
    if d > 1e-6:
        return d, 0.0
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(BRepAlgoAPI_Common(sa, sb).Shape(), g)
    return 0.0, abs(g.Mass())


def rule_for(mov, other, s: S):
    """Rule (mm) for a moving body against another body, or None if the pair is a planned contact / attached."""
    lidg = lambda n: n.split()[0] in LID_GROUP
    if mov == "fork":
        if other == "wafer":
            return None if (s.wafer == "fork" or s.contact) else 0.0
        if lidg(other):
            return 10.0
        return 2.28 if other.startswith("M05") else 2.0
    if mov == "wafer":
        if other == "fork":
            return None
        if lidg(other):
            return 10.0 if s.wafer == "fork" else 0.0
        if other.startswith("M05"):
            return None if s.wafer == "chuck" or s.contact else 0.0
        return 2.0 if s.wafer == "fork" else None   # seated wafer vs fixed parts: it is on the chuck
    # lid group
    if lidg(other):
        return None
    if mov.startswith("C02b") and other.startswith("C02 "):
        return None
    if other in ("fork", "wafer"):
        return None               # counted once, from the fork / wafer side
    return 0.0



def load_parts():
    parts = R.read_step(HERE.parent / "cad" / "export" / "CTS-SPN.step")
    fixed = [p for p in parts if p.name.split()[0] not in LID_GROUP]
    lidp = [p for p in parts if p.name.split()[0] in LID_GROUP]
    return parts, fixed, lidp


_W: dict = {}


def _init():
    parts, fixed, lidp = load_parts()
    _W.update(fixed=fixed, lidp=lidp, fork=fork_shape(), wafer=wafer_shape(), cyc=build_cycle(), cache={},
              fixed_bb={p.name: bbox(p.shape) for p in fixed})


def _check(k):
    """Exact distances of the moving bodies at sample k: [(d, rule, mover, other, overlap)]."""
    s = _W["cyc"][k]
    lm = R.transform((0, 0, s.lid))
    fm = pose(s.tcp)
    wm = pose(s.tcp) if s.wafer == "fork" else pose((0, 0, ZS), s.spin)
    mov = {"fork": R.move_shape(_W["fork"], fm), "wafer": R.move_shape(_W["wafer"], wm)}
    for p in _W["lidp"]:
        mov[p.name] = R.move_shape(p.shape, lm)
    mbb = {n: bbox(sh) for n, sh in mov.items()}
    res = []
    for mn, msh in mov.items():
        cands = {p.name: (p.shape, _W["fixed_bb"][p.name]) for p in _W["fixed"]}
        for on in mov:
            if on != mn:
                cands[on] = (mov[on], mbb[on])
        for on, (osh, obb) in cands.items():
            rule = rule_for(mn, on, s)
            if rule is None or box_gap(mbb[mn], obb) > PRUNE:
                continue
            key = None
            if mn.split()[0] in LID_GROUP and on not in mov:        # lid vs fixed: depends on the lift only
                key = (mn, on, round(s.lid, 3))
            elif mn.split()[0] in LID_GROUP and on == "wafer" and s.wafer == "chuck":
                key = (mn, on, round(s.lid, 3), round(s.spin, 3))
            if key is not None and key in _W["cache"]:
                d, ov = _W["cache"][key]
            else:
                d, ov = exact(msh, osh)
                if key is not None:
                    _W["cache"][key] = (d, ov)
            res.append((d, rule, mn, on, ov))
    return res


def short(n):
    return {"fork": "fork", "wafer": "wafer"}.get(n, n.split(" (")[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-gif", action="store_true")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", default="", help="comma-separated sample indices to render (test)")
    ap.add_argument("--out", default="handoff.gif")
    ap.add_argument("--cache", default="", help="pickle of the distance results (reused if present)")
    ap.add_argument("--every", type=int, default=0, help="render every n-th sample (default: auto, ~150 frames)")
    a = ap.parse_args()

    parts, fixed, lidp = load_parts()
    cyc = build_cycle()
    print(f"{len(cyc)} samples, cycle {cyc[-1].t:.1f} s; exact distances on {a.jobs} processes")
    import multiprocessing as mp
    import pickle
    cache = Path(a.cache) if a.cache else None
    if cache and cache.exists():
        all_res = pickle.loads(cache.read_bytes())
    else:
        with mp.get_context("spawn").Pool(a.jobs, initializer=_init) as pool:
            all_res = pool.map(_check, range(len(cyc)), chunksize=4)
        if cache:
            cache.write_bytes(pickle.dumps(all_res))

    FORK = fork_shape()
    WAF = wafer_shape()

    def placed(s: S):
        lm = R.transform((0, 0, s.lid))
        fm = pose(s.tcp)
        wm = pose(s.tcp) if s.wafer == "fork" else pose((0, 0, ZS), s.spin)
        mov = {"fork": R.move_shape(FORK, fm), "wafer": R.move_shape(WAF, wm)}
        for p in lidp:
            mov[p.name] = R.move_shape(p.shape, lm)
        return mov, dict(fork=fm, wafer=wm, lid=lm)

    rows, frames_info = [], []
    for k, s in enumerate(cyc):
        res = all_res[k]
        lidg = lambda n: n.split()[0] in LID_GROUP
        groups = {
            "fork–chuck M05": [r for r in res if r[2] == "fork" and r[3].startswith("M05")],
            "fork–bowl M06": [r for r in res if r[2] == "fork" and r[3].startswith("M06")],
            "fork–other CTS": [r for r in res if r[2] == "fork" and not r[3].startswith(("M05", "M06"))
                               and r[3] != "wafer" and not lidg(r[3])],
            "fork, carried wafer–lid": [r for r in res if (r[2] == "fork" or (r[2] == "wafer" and s.wafer == "fork"))
                                        and lidg(r[3])],
            "carried wafer–other CTS": [r for r in res if r[2] == "wafer" and s.wafer == "fork" and not lidg(r[3])
                                        and not r[3].startswith("M05")],
            "seated wafer–fork": [r for r in res if r[2] == "fork" and r[3] == "wafer"],
            "seated wafer–lid": [r for r in res if r[2] == "wafer" and s.wafer == "chuck" and lidg(r[3])],
            "lid, lid arm–CTS": [r for r in res if lidg(r[2])],
        }
        gmin = {g: (min(v)[0] if v else float("nan")) for g, v in groups.items()}
        gpair = {g: (f"{short(min(v)[2])} <-> {short(min(v)[3])}" if v else "") for g, v in groups.items()}
        best = min(res) if res else None
        tight = min(res, key=lambda r: r[0] - r[1]) if res else None
        frames_info.append((res, best, tight))
        rows.append(dict(i=k, t=round(s.t, 3), phase=s.phase, tcp_x=round(s.tcp[0], 2), tcp_y=round(s.tcp[1], 2),
                         tcp_z=round(s.tcp[2], 2), lid=round(s.lid, 2), wafer_on=s.wafer,
                         min_mm=round(best[0], 3) if best else "", min_pair=f"{short(best[2])} <-> {short(best[3])}" if best else "",
                         tightest_margin=round(tight[0] - tight[1], 3) if tight else "",
                         tightest_pair=f"{short(tight[2])} <-> {short(tight[3])} (rule {tight[1]:g})" if tight else "",
                         overlap_mm3=round(max((r[4] for r in res), default=0.0), 3),
                         **{g: ("" if math.isnan(v) else round(v, 3)) for g, v in gmin.items()},
                         **{g + " pair": gpair[g] for g in gmin}))
        if k % 50 == 0:
            print(f"  {k:4d}/{len(cyc)} t {s.t:6.2f} {s.phase:40s} min {rows[-1]['min_mm']} {rows[-1]['min_pair']}")

    with open(HERE / "handoff_clearance.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # summary per group
    print("\nminimum clearance per pair group over the cycle (exact, BRepExtrema):")
    rules = {"fork–chuck M05": 2.28, "fork–bowl M06": 2.0, "fork–other CTS": 2.0, "fork, carried wafer–lid": 10.0,
             "carried wafer–other CTS": 2.0, "seated wafer–fork": 0.0, "seated wafer–lid": 0.0, "lid, lid arm–CTS": 0.0}
    summary = {}
    for g in rules:
        vals = [(r[g], r["t"], r["phase"], r[g + " pair"]) for r in rows if r[g] != ""]
        if not vals:
            print(f"  {g:22s} never within {PRUNE:.0f} mm")
            continue
        v = min(vals)
        summary[g] = v
        flag = "COLLISION" if v[0] <= 0 else ("BELOW RULE" if v[0] < rules[g] - 1e-6 else "ok")
        print(f"  {g:22s} {v[0]:7.2f} mm  (rule {rules[g]:5.2f})  {flag:10s} at t {v[1]:6.2f} s, {v[2]}: {v[3]}")
    coll = [r for r in rows if r["min_mm"] != "" and r["min_mm"] <= 0]
    print(f"collision samples: {len(coll)}" + (f" ({coll[0]['phase']} ... {coll[-1]['phase']}; "
                                                  f"max overlap {max(r['overlap_mm3'] for r in coll):.3f} mm3)" if coll else ""))
    below = [r for r in rows if r["tightest_margin"] != "" and r["tightest_margin"] < -1e-6]
    print(f"samples below a rule: {len(below)}")
    plot(rows, rules, summary)
    if not a.no_gif:
        gif(cyc, frames_info, placed, parts, lidp, fixed, a.every, a.only, a.out)


# ------------------------------------------------------------------ plot
def plot(rows, rules, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = np.array([r["t"] for r in rows])
    fig, ax = plt.subplots(figsize=(13, 5.6))
    cols = {"fork–chuck M05": "#c0392b", "fork–bowl M06": "#2c6fbb", "fork–other CTS": "#7f8c8d",
            "fork, carried wafer–lid": "#8e44ad", "carried wafer–other CTS": "#d4a017", "seated wafer–fork": "#16a085",
            "seated wafer–lid": "#b07aa1", "lid, lid arm–CTS": "#555555"}
    for g, c in cols.items():
        y = np.array([np.nan if r[g] == "" else r[g] for r in rows], float)
        if np.all(np.isnan(y)):
            continue
        lab = g + (f"  (min {summary[g][0]:.1f} mm)" if g in summary else "")
        ax.plot(t, y, color=c, lw=1.6, label=lab)
    for g, rv in rules.items():
        if rv > 0 and g in ("fork–chuck M05", "fork–bowl M06", "fork, carried wafer–lid"):
            ax.axhline(rv, color=cols[g], lw=0.9, ls="--")
            ax.text(t[-1] + 0.3, rv, f"rule {rv:g}", color=cols[g], fontsize=8, va="center")
    ax.axhline(0, color="k", lw=0.8)
    # phase bands
    last, t0 = None, 0.0
    marks = []
    for r in rows:
        key = r["phase"].split(":")[0] if r["phase"].startswith("pick") else r["phase"]
        if key != last:
            marks.append((r["t"], r["phase"]))
            last = key
    for i, (tt, ph) in enumerate(marks):
        if any(w in ph for w in ("lid opens", "lid closes", "spin (", "release", "retreat", "lift to", "place: pad",
                                 "advance", "rise to", "descend")):
            ax.axvline(tt, color="#bbb", lw=0.5)
            ax.text(tt, 41.5, ph.replace("pick: ", "pick · "), rotation=90, fontsize=6.5, va="top", ha="right", color="#555")
    ax.set_ylim(-2, 42)
    ax.set_xlim(0, t[-1] + 2)
    ax.set_xlabel("cycle time (s) at ICD-03 3.4 speed limits (free space 250, corridor 20, final 5 mm/s; lid 1.5 s; spin shortened)")
    ax.set_ylabel(f"exact clearance (mm), BRepExtrema; > {PRUNE:.0f} mm not drawn")
    ax.set_title("CTS-SPN hand-off cycle: smallest distance per pair group vs time (dashed: rules)", fontsize=11)
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4, frameon=False)
    fig.tight_layout()
    fig.savefig(HERE / "handoff_clearance.png", dpi=110)
    plt.close(fig)
    print("wrote handoff_clearance.png, handoff_clearance.csv")


# ------------------------------------------------------------------ GIF
def gif(cyc, frames_info, placed, parts, lidp, fixed, every, only="", out="handoff.gif"):
    from PIL import Image, ImageDraw
    mats = R.Materials()
    base_fixed = {p.name: R.meshes_from_parts([p], "CTS-SPN", mats, tol=0.4) for p in fixed}
    base_lid = {p.name: R.meshes_from_parts([p], "CTS-SPN", mats, tol=0.4) for p in lidp}
    fork_ms = R.meshes_from_parts(fork_parts(), "ARM-WEE", mats, tol=0.15)
    wv, wf = R.tessellate(wafer_shape(), 0.2)
    waf_look = mats.resolve("CTS-SPN", "wafer (reference)")
    see_through = ("M07", "M06", "C15", "S02")              # lid, bowl, tubes, belt guard drawn translucent
    for ms in list(base_fixed.values()) + list(base_lid.values()):
        for m in ms:
            if m.name.split("/")[1].split()[0] in see_through:
                m.look = R.Look(**{**m.look.__dict__, "opacity": 0.38})

    # pick the frames: every n-th sample plus every phase change and the minima
    n = every or max(1, len(cyc) // 110)
    keep = set(range(0, len(cyc), n)) | {len(cyc) - 1}
    for k in range(1, len(cyc)):
        if cyc[k].phase != cyc[k - 1].phase:
            keep |= {k - 1, k}
    for k, (res, best, tight) in enumerate(frames_info):
        if tight and tight[0] - tight[1] < 0:
            keep.add(k)
    # local minima of the fork-chuck / bowl distances
    keep = sorted(keep) if not only else [int(x) for x in only.split(",")]
    print(f"rendering {len(keep)} frames")
    big = (-110, -110, 0), (110, 110, 215)
    # left: overview from the front-left; right: close-up looking across the insertion heading (the fork moves left-right),
    # from 34 deg up, so the gaps (tines over the rim, wafer under the raised skirt, tines beside the chuck) read directly
    cams = [R.Camera(azimuth=-28, elevation=24, bounds=(np.array([-150, -200, 0]), np.array([100, 90, 215])), margin=0.02),
            R.Camera(azimuth=P.HEADING, elevation=34, bounds=(np.array([-95, -95, 100]), np.array([95, 95, 165])),
                     margin=0.02)]
    ims = []
    for k in keep:
        s = cyc[k]
        res, best, tight = frames_info[k]
        _, M = placed(s)
        state = {}                                       # body -> colour override
        for d, rule, mn, on, ov in res:
            c = RED if d <= 0 else (AMBER if d < rule - 1e-6 else None)
            if c is None:
                continue
            for b in (mn, on):
                if state.get(b) != RED:
                    state[b] = c
        meshes = []

        def col(ms, name):
            if name in state:
                return [R.Mesh(m.name, m.vertices, m.faces, R.Look(material="flag", colour=state[name], opacity=1.0))
                        for m in ms]
            return ms
        for nme, ms in base_fixed.items():
            if nme.startswith("M05") or nme.startswith("J01"):
                rz = R.transform((0, 0, 0), (0, 0, s.spin))
                ms = [R.Mesh(m.name, R.apply(rz, m.vertices), m.faces, m.look) for m in ms]
            if nme.startswith("C03") and s.locked:
                ms = [R.Mesh(m.name, m.vertices, m.faces, R.Look(material="locked", colour=(0.2, 0.65, 0.3))) for m in ms]
            meshes += col(ms, nme)
        for nme, ms in base_lid.items():
            meshes += col([R.Mesh(m.name, R.apply(M["lid"], m.vertices), m.faces, m.look) for m in ms], nme)
        meshes += col([R.Mesh(m.name, R.apply(M["fork"], m.vertices), m.faces, m.look) for m in fork_ms], "fork")
        meshes += col([R.Mesh("wafer", R.apply(M["wafer"], wv), wf, waf_look)], "wafer")
        views = [R.render(meshes, c, size=(550, 420), ssaa=2) for c in cams]
        im = Image.new("RGB", (1100, 540), (246, 247, 249))
        im.paste(views[0], (0, 58))
        im.paste(views[1], (550, 58))
        dr = ImageDraw.Draw(im)
        f1, f2, f3 = R._font(18), R._font(15), R._font(12)
        dr.text((12, 8), f"CTS-SPN hand-off cycle · t {s.t:6.2f} s · {s.phase}", fill=(25, 28, 34), font=f1)
        info = (f"lid {s.lid:4.1f} mm{' · LOCKED' if s.locked else ''}"
                f"{f' · {s.rpm:.0f} rpm' if s.rpm else ''} · TCP z {s.tcp[2] - ZS:+5.1f} mm vs Z_s · wafer on {s.wafer}")
        dr.text((12, 36), info, fill=(70, 74, 80), font=f2)
        if best:
            d, rule, mn, on, ov = best
            c = (200, 30, 30) if d <= 0 else ((200, 120, 0) if d < rule - 1e-6 else (20, 110, 50))
            txt = f"smallest clearance {d:6.2f} mm: {short(mn)} <-> {short(on)} (rule {rule:g})"
            if d <= 0:
                txt = f"COLLISION {short(mn)} <-> {short(on)}, overlap {ov:.2f} mm3"
            dr.text((12, 482), txt, fill=c, font=f2)
        if tight and tight is not best:
            d, rule, mn, on, ov = tight
            c = (200, 30, 30) if d <= 0 else ((200, 120, 0) if d < rule - 1e-6 else (20, 110, 50))
            dr.text((12, 506), f"tightest vs its rule: {short(mn)} <-> {short(on)} {d:.2f} mm (rule {rule:g}, margin {d - rule:+.2f})",
                    fill=c, font=f3)
        if not best:
            dr.text((12, 482), f"no pair within {PRUNE:.0f} mm", fill=(20, 110, 50), font=f2)
        dr.text((12, 524), "red = contact/overlap · amber = below its rule · lid, bowl, guard translucent",
                fill=(90, 94, 100), font=f3)
        dr.text((560, 524), "fork: ARM-WEE as designed (PR #61), arm not drawn · right: across the heading",
                fill=(90, 94, 100), font=f3)
        ims.append(im)
        if len(ims) % 20 == 0:
            print(f"  {len(ims)}/{len(keep)}")
    pal = [i.convert("P", palette=Image.ADAPTIVE, colors=128) for i in ims]
    dur = [90] * len(pal)
    for i, k in enumerate(keep):                       # hold the key poses
        if k + 1 < len(cyc) and cyc[k + 1].phase != cyc[k].phase:
            dur[i] = 600
    pal[0].save(HERE / out, save_all=True, append_images=pal[1:], duration=dur, loop=0, optimize=True)
    import shutil
    import subprocess
    if shutil.which("ffmpeg"):                       # one global 96-colour palette: ~40 % smaller, same frames/timing
        tmp = (HERE / out).with_suffix(".tmp.gif")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(HERE / out), "-vf",
                        "split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:"
                        "diff_mode=rectangle", str(tmp)], check=True)
        tmp.replace(HERE / out)
    print(f"wrote {out} ({len(pal)} frames)")


if __name__ == "__main__":
    main()
