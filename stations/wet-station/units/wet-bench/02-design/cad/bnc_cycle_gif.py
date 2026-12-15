#!/usr/bin/env python3
"""WET-BNC full operating cycle as a GIF with one caption per phase (owner request 2026-12-14, MCORE-40).

    /Users/raybello/.venvs/mcore-cad/bin/python bnc_cycle_gif.py ../img/cycle.gif [frames]

Geometry from bnc_cad.py (the reused CTS lid cylinder and lid arm, the lock pin, the PP chuck and bowl, the WET-EXH
arm-side wall, tray and plenum as reference) and the ARM-WEE paddle outline (wee_params) on the checked hand-off path
(heading 166, A 20, release to Z_s - 3, 60 mm retreat, lift; calcs/bnc_arm_check.py). Rendered with tools/render.py
(same renderer, materials.yaml colours); the caption of each frame names the phase and its key numbers from the calcs.
"""
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "tools"))
import bnc_cad as B  # noqa: E402
import render as R  # noqa: E402

P, C = B.P, B.C
zs, A, L = P.Z_S, P.A_APPROACH, P.RETREAT_L
U = (math.cos(math.radians(P.HEADING)), math.sin(math.radians(P.HEADING)))
ENTRY = 143.0                       # mm of straight entry: the wafer front edge is at the wall outer face (bnc_arm_check)
STROKE = P.LID_STROKE
LOCK_TRAVEL = 10.0

# phase table: (t0, t1, name, caption)
PH = [
    (0.00, 0.08, "lid", "1 Lid opens: lock pin retracts (only at 0 rpm, driver off), lid lifts 65 mm"),
    (0.08, 0.22, "in", "2 Wafer in at A = 25, heading 166 deg: 143 mm straight entry through the opening"),
    (0.22, 0.28, "down", "3 Place: down to Z_s, paddle vacuum off, chuck vacuum on, release to Z_s - 3"),
    (0.28, 0.36, "out", "4 Retreat 60 mm at Z_s - 3, lift 25 (whole path incl. entry: all rules met)"),
    (0.36, 0.42, "close", "5 Lid closes 65 mm, spring lock pin engages: lid closed + locked"),
    (0.42, 0.56, "process", "6 Dispense (WET PERMIT, own drain open); solvent steps <= 100 rpm, bowl flow >= 24 m3/h; dry 3000 rpm"),
    (0.56, 0.62, "open2", "7 Spindle 0 rpm + driver off -> lock releases, lid lifts 65 mm"),
    (0.62, 0.76, "pick_in", "8 Pick: paddle in at Z_s - 3 under the wafer (60 mm), vacuum transfer"),
    (0.76, 0.92, "pick_out", "9 Lift to Z_s + 25 with the wafer, out under the raised skirt"),
    (0.92, 1.00, "close2", "10 Lid closes and locks: ready for the next wafer"),
]


def phase(t):
    for t0, t1, n, cap in PH:
        if t <= t1 + 1e-9:
            return n, (t - t0) / (t1 - t0), cap
    return PH[-1][2], 1.0, PH[-1][3]


def state(t):
    """lid lift, lock pin retraction, paddle Fp origin (Fw) or None, wafer on the paddle, chuck angle, puddle?"""
    n, f, cap = phase(t)
    f = min(max(f, 0.0), 1.0)
    lid, pin, pad, on_pad, ang, puddle = 0.0, 0.0, None, False, 0.0, False
    out = (-U[0] * ENTRY, -U[1] * ENTRY)
    ret = (-U[0] * L, -U[1] * L)
    if n == "lid":
        pin = LOCK_TRAVEL * min(1.0, f * 3)
        lid = STROKE * max(0.0, (f - 0.33) / 0.67)
    elif n == "in":
        lid, pin = STROKE, LOCK_TRAVEL
        pad, on_pad = (out[0] * (1 - f), out[1] * (1 - f), zs + A), True
    elif n == "down":
        lid, pin = STROKE, LOCK_TRAVEL
        z = zs + A - f * (A + C.RELEASE_DEPTH)
        pad, on_pad = (0.0, 0.0, z), z > zs
    elif n == "out":
        lid, pin = STROKE, LOCK_TRAVEL
        if f < 0.75:
            g = f / 0.75
            pad = (ret[0] * g, ret[1] * g, zs - C.RELEASE_DEPTH)
        else:
            g = (f - 0.75) / 0.25
            pad = (ret[0], ret[1], zs - C.RELEASE_DEPTH + g * A)
    elif n == "close":
        lid = STROKE * (1 - min(1.0, f * 1.5))
        pin = LOCK_TRAVEL * (1 - max(0.0, (f - 0.67) / 0.33))
    elif n == "process":
        puddle = f < 0.4
        ang = 0.0 if f < 0.4 else (f - 0.4) / 0.6 * 720.0
    elif n == "open2":
        pin = LOCK_TRAVEL * min(1.0, f * 3)
        lid = STROKE * max(0.0, (f - 0.33) / 0.67)
    elif n == "pick_in":
        lid, pin = STROKE, LOCK_TRAVEL
        if f < 0.25:
            g = f / 0.25
            pad = (ret[0], ret[1], zs - C.RELEASE_DEPTH + (1 - g) * A)
        else:
            g = (f - 0.25) / 0.75
            pad = (ret[0] * (1 - g), ret[1] * (1 - g), zs - C.RELEASE_DEPTH)
    elif n == "pick_out":
        lid, pin = STROKE, LOCK_TRAVEL
        if f < 0.35:
            z = zs - C.RELEASE_DEPTH + f / 0.35 * (A + C.RELEASE_DEPTH)
            pad, on_pad = (0.0, 0.0, z), z > zs
        else:
            g = (f - 0.35) / 0.65
            pad, on_pad = (out[0] * g, out[1] * g, zs + A), True
    elif n == "close2":
        lid = STROKE * (1 - min(1.0, f * 1.5))
        pin = LOCK_TRAVEL * (1 - max(0.0, (f - 0.67) / 0.33))
        pad = None
    wafer_gone = n in ("pick_out",) and on_pad or n == "close2"
    return lid, pin, pad, on_pad, ang, puddle, wafer_gone, cap


def scene(t):
    lid, pin, pad, on_pad, ang, puddle, gone, cap = state(t)
    out = []
    for nm, (w, m) in B.parts.items():
        v = w.val() if hasattr(w, "val") else w
        key = nm.split()[0]
        if key in ("W07", "W08", "C30", "C31", "R-M08", "C02b"):
            v = v.translate(cq.Vector(0, 0, lid))
        if key == "C03W":
            v = v.translate(cq.Vector(0, 0, -pin))
        if key == "W05" and ang:
            v = v.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        out.append((nm, v))
    out += [(n, (w.val() if hasattr(w, "val") else w)) for n, w in B.exh_context()]
    wafer = B.WAFER.val().rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), P.HEADING + 90)   # flat toward +Y of Fp
    if pad is not None:
        out.append(("ARM-WEE paddle (reference)", B.fork_at(pad, False).val()))
        if on_pad:
            wafer = wafer.translate(cq.Vector(pad[0], pad[1], pad[2] - zs))
    if not (gone and not on_pad):
        if ang:
            wafer = wafer.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        out.append(("ref wafer", wafer))
    if puddle:
        out.append(("ref liquid puddle 4 ml", B.cyl(80, zs + 0.53, zs + 1.2).val()))
    return out, cap


# ================================================================= exact clearances per frame (owner request 2)
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
import json  # noqa: E402

LIDG = ("W07", "W08", "C30", "C31", "R-M08", "C02b")
CYLG = ("C02", "C03W", "C04")
FORK = ("ARM-WEE",)


def key(n):
    return n.split()[0]


def is_fork(n):
    return n.startswith("ARM-WEE") or (n == "ref wafer moving")


def rule(m, o):
    """(rule mm, label) for moving body m against body o, or None to skip (designed contact / same rigid group)."""
    km, ko = key(m), key(o)
    if is_fork(m):
        if is_fork(o) or (m == "ref wafer moving" and ko == "W05") or ko == "ref":
            return None                                   # paddle<->wafer, wafer<->chuck: the hand-off contact
        if ko in LIDG:
            return 10.0, "fork/wafer to raised lid >= 10"
        if ko in CYLG:
            return 3.0, "fork/wafer to cylinder, lock, switch >= 3"
        if o.startswith("WET-EXH"):
            return 3.0, "fork/wafer to WET-EXH wall/opening, tray, plenum >= 3"
        return 3.0, "fork/wafer to WET-BNC bodies >= 3"
    # moving lid group and lock pin: no collision; designed fits excluded
    pair = {km, ko}
    if (km in LIDG and ko in LIDG) or pair in ({"C03W", "C02"}, {"C03W", "R-M08"}, {"C02b", "C02"}):   # designed fits
        return None
    if ko == "ref" or o.startswith("ref"):
        return 0.5, "lid/pin to wafer > 0.5"
    return 0.5, "lid/pin to fixed parts > 0.5"


def dist(a, b):
    ba, bb = a.BoundingBox(), b.BoundingBox()
    gap = max(ba.xmin - bb.xmax, bb.xmin - ba.xmax, ba.ymin - bb.ymax, bb.ymin - ba.ymax, ba.zmin - bb.zmax,
              bb.zmin - ba.zmax, 0.0)
    if gap > 40.0:
        return gap
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    if not d.IsDone():
        return gap
    v = d.Value()
    if v < 1e-6:
        try:
            if a.intersect(b).Volume() > 0.01:
                return -1.0                                   # interference
        except Exception:
            pass
    return v


def clearances(sc, moving):
    res = []
    names = [n for n, _ in sc]
    shp = dict(sc)
    for m in moving:
        for o in names:
            if o == m:
                continue
            r = rule(m, o)
            if r is None:
                continue
            res.append((dist(shp[m], shp[o]), m, o, r[0], r[1]))
    return res


TR = json.loads((HERE.parent / "calcs" / "bnc_arm_check_traces.json").read_text())


def tr_pos(e):
    s, seg = e["s_mm"], e["seg"]
    top = zs + A
    if seg.startswith("approach"):
        return (0.0, 0.0, zs + s), True
    if seg.startswith("entry"):
        d = s - A
        return (-U[0] * d, -U[1] * d, top), True
    if seg.startswith("release"):
        return (0.0, 0.0, zs - (s - A - ENTRY)), False
    if seg.startswith("retreat"):
        d = s - A - ENTRY - C.RELEASE_DEPTH
        return (-U[0] * d, -U[1] * d, zs - C.RELEASE_DEPTH), False
    d = s - A - ENTRY - C.RELEASE_DEPTH - L
    return (-U[0] * L, -U[1] * L, zs - C.RELEASE_DEPTH + d), False


TRP = [(tr_pos(e), e) for e in TR]


def arm_at(pad, loaded):
    """ARM-INT model clearances (bnc_arm_check traces) at the nearest traced point of the same load state."""
    if pad is None or not TRP:
        return None
    best = min((((p[0] - pad[0]) ** 2 + (p[1] - pad[1]) ** 2 + (p[2] - pad[2]) ** 2, e) for (p, ld), e in TRP
                if ld == loaded or not any(l2 == loaded for (_, l2), _ in TRP)), key=lambda x: x[0])
    return best[1]


if __name__ == "__main__":
    dst = Path(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    mats = R.Materials()
    frames, titles, caps, rows = [], [], [], []
    for i in range(n):
        t = i / (n - 1)
        sc, cap = scene(t)
        lid, pin, pad, on_pad, ang, puddle, gone, _ = state(t)
        sc = [("ref wafer moving" if (nm == "ref wafer" and on_pad) else nm, sh) for nm, sh in sc]
        moving = [nm for nm, _ in sc if nm.startswith("ARM-WEE") or nm == "ref wafer moving"]
        if lid > 0 or pin > 0:
            moving += [nm for nm, _ in sc if key(nm) in LIDG + ("C03W",)]
        cl = clearances(sc, moving)
        red = {x for c in cl if c[0] < 0 for x in (c[1], c[2])}
        amber = {x for c in cl if 0 <= c[0] < c[3] for x in (c[1], c[2])} - red
        worst = min(cl, key=lambda c: c[0] - c[3]) if cl else None
        fw = [c for c in cl if is_fork(c[1])]
        arm = arm_at(pad, on_pad)
        row = dict(t=round(t, 4), phase=cap.split(" ")[0])
        for lab in sorted({c[4] for c in cl}):
            row[lab] = round(min(c[0] for c in cl if c[4] == lab), 2)
        if arm:
            row["arm to other stations >= 20"] = arm["other_mm"]
            row["arm to walls >= 30"] = arm["wall_mm"]
            row["arm joint margin >= 10 deg"] = arm["jm_deg"]
        rows.append(row)
        ms = R.meshes_from_parts([R.Part(nm, sh.wrapped) for nm, sh in sc], "WET-BNC", mats)
        for mh in ms:
            if mh.name in red:
                mh.look = R.Look(material="collision", colour=(0.86, 0.15, 0.15))
            elif mh.name in amber:
                mh.look = R.Look(material="below rule", colour=(0.98, 0.65, 0.10))
        frames.append(ms)
        titles.append(cap)
        if worst is None:
            c2 = "nothing moving near another body"
        else:
            c2 = (f"min clearance {worst[0]:.1f} mm: {worst[1].split(' (')[0]} <-> {worst[2].split(' (')[0]} "
                  f"(rule {worst[3]:g})" + ("  COLLISION" if worst[0] < 0 else "  BELOW RULE" if worst[0] < worst[3] else ""))
        if arm:
            c2 += f" | arm: other stations {arm['other_mm']:.0f} mm (>= 20), walls {arm['wall_mm']:.0f} (>= 30)"
            if arm["other_mm"] < 20 or arm["wall_mm"] < 30 or arm["jm_deg"] < 10:
                c2 += "  ARM BELOW RULE"
        caps.append(c2)
        print(f"{i:3d} t {t:.3f} {c2}" + (f"  RED {sorted(red)}" if red else "") + (f"  AMBER {sorted(amber)}" if amber else ""))
    cam = R.Camera.named("iso", R._bbox_of([m for f in frames for m in f]))
    ims = [R.render(f, cam, size=(1200, 820), title=tt, caption=c) for f, tt, c in zip(frames, titles, caps)]
    ims = [im.convert("P", palette=R.Image.ADAPTIVE, colors=255) for im in ims]
    durs = [280] * len(ims)
    durs[0] = durs[-1] = 1200
    ims[0].save(dst, save_all=True, append_images=ims[1:], duration=durs, loop=0, optimize=False)
    print(f"wrote {dst} ({len(ims)} frames)")
    (HERE / "cycle_clearances.json").write_text(json.dumps(rows, indent=0))
    # clearance vs time plot with the rule lines
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    series = [("fork/wafer to raised lid >= 10", 10.0, "#d62728"), ("fork/wafer to cylinder, lock, switch >= 3", 3.0, "#ff7f0e"),
              ("fork/wafer to WET-BNC bodies >= 3", 3.0, "#2ca02c"), ("fork/wafer to WET-EXH wall/opening, tray, plenum >= 3", 3.0, "#1f77b4"),
              ("lid/pin to fixed parts > 0.5", 0.5, "#9467bd"), ("arm to other stations >= 20", 20.0, "#8c564b"),
              ("arm to walls >= 30", 30.0, "#7f7f7f")]
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=110)
    for lab, lim, col in series:
        xs = [r["t"] for r in rows if lab in r]
        ys = [min(r[lab], 120.0) for r in rows if lab in r]
        if not xs:
            continue
        ax.plot(xs, ys, "o-", ms=3, lw=1.4, color=col, label=f"{lab} (min {min(r[lab] for r in rows if lab in r):.1f} mm)")
        ax.axhline(lim, color=col, ls="--", lw=0.9)
    for t0, t1, nm, cap in PH:
        ax.axvspan(t0, t1, color="#000000", alpha=0.03 if PH.index((t0, t1, nm, cap)) % 2 else 0.0)
        ax.text((t0 + t1) / 2, 118, cap.split(" ")[0], ha="center", va="top", fontsize=8)
    ax.set_xlim(0, 1)
    ax.set_ylim(-5, 120)
    ax.set_xlabel("cycle time (normalised): 1 open, 2-4 place, 5 close + lock, 6 process, 7 open, 8-9 pick, 10 close")
    ax.set_ylabel("clearance (mm, clipped at 120)")
    ax.set_title("WET-BNC full cycle: smallest clearance per pair class vs time (dashed: rule)")
    ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout()
    fig.savefig(HERE.parent / "img" / "cycle_clearance.png")
    print("wrote img/cycle_clearance.png")
