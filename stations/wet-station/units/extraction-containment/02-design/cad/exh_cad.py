#!/usr/bin/env python3
"""WET-EXH CAD (CadQuery 2.8): wet sub-enclosure, arm shutter, exhaust plenum, under-deck chemical cabinet.

Run from the repo root (venv with tools/requirements.txt):
    python3 stations/wet-station/units/extraction-containment/02-design/cad/exh_cad.py
Writes (this folder):
    export/WET-EXH.step            ADR-0018 export. Unit frame = bench frame (origin front-left on the bench top), so
                                   placements.yaml puts it at [0, 0, 0]. Everything inside the cell outline.
    export/WET-EXH.glb             via tools/render.py glb
    step/WET-EXH_cutaway.step      same without roof, front wall and cabinet top (renders only)
    step/WET-EXH_exterior.step     duct assembly outside the left panel: orifice holder, dp switch, wye, branch,
                                   blast gate, riser to the site duct (renders only; site part, not in the cell STEP)
    step/WET-EXH_scene.step        cutaway + context + exterior in one file (renders only)
    step/WET-EXH_context.step      references for renders only: WET-BNC bowl envelope (Ø157 at the hand-off), wafer
                                   and paddle at the hand-off, the deck section and the cell left panel (not WET-EXH parts)
    exh_cad_output.txt             part list, bounding box, volumes and masses
All dimensions come from ../calcs/exh_params.py.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import exh_params as P  # noqa: E402

Z0 = P.Z_DECK
T, TT = P.T_WALL, P.T_THIN


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(cx, cy, z0, z1, d, d_in=0.0):
    w = cq.Workplane("XY").circle(d / 2)
    if d_in:
        w = w.circle(d_in / 2)
    return w.extrude(z1 - z0).translate((cx, cy, z0))


def cyl_x(x0, x1, cy, cz, d, d_in=0.0):
    w = cq.Workplane("YZ").circle(d / 2)
    if d_in:
        w = w.circle(d_in / 2)
    return w.extrude(x1 - x0).translate((x0, cy, cz))


def open_box(x0, x1, y0, y1, z0, z1, t):
    """tray: closed bottom, open top."""
    return box(x0, x1, y0, y1, z0, z1).cut(box(x0 + t, x1 - t, y0 + t, y1 - t, z0 + t, z1 + 1))


parts: dict[str, cq.Workplane] = {}
xa_in = P.X_ARM_OUT + T
xc_in = P.X_COLLAR - T
yf_in = P.Y_FRONT_OUT + T
yb_in = P.Y_BACK_OUT - TT
zt = Z0 + P.H_SUB

# ---- sub-enclosure walls (HDPE, MCORE-257 top-right corner: arm-side wall on -X, collar on +X)
arm = box(P.X_ARM_OUT, xa_in, P.Y_FRONT_OUT, P.Y_BACK_OUT, Z0, zt)
arm = arm.cut(box(P.X_ARM_OUT - 1, xa_in + 1, P.OPEN_Y[0], P.OPEN_Y[1], Z0 + P.OPEN_Z[0], Z0 + P.OPEN_Z[1]))
parts["wall_arm_side"] = arm
parts["wall_front"] = box(xa_in, xc_in, P.Y_FRONT_OUT, yf_in, Z0, zt)
parts["wall_back"] = box(xa_in, xc_in, yb_in, P.Y_BACK_OUT, Z0, zt)
parts["roof"] = box(xa_in, xc_in, yf_in, yb_in, zt - TT, zt)
collar = box(xc_in, P.X_COLLAR, P.Y_FRONT_OUT, P.Y_BACK_OUT, Z0, zt)
collar = collar.cut(box(xc_in - 1, P.X_COLLAR + 1, P.Y_FRONT_OUT + 20, P.Y_BACK_OUT - 20, Z0 + 20, zt - 20))
parts["collar_frame"] = collar

# ---- exhaust plenum (HDPE 3.18) on +X side with low slot, bowl port (on -X inner face) and spigot hole (on +X outer face)
pl = P.PLENUM
plen = box(pl["x0"], pl["x1"], pl["y0"], pl["y1"], Z0 + pl["z0"], Z0 + pl["z1"])
plen = plen.cut(box(pl["x0"] + TT, pl["x1"] - TT, pl["y0"] + TT, pl["y1"] - TT, Z0 + pl["z0"] + TT, Z0 + pl["z1"] - TT))
plen = plen.cut(box(pl["x0"] - 1, pl["x0"] + TT + 1, P.SLOT["y0"], P.SLOT["y1"], Z0 + P.SLOT["z0"], Z0 + P.SLOT["z1"]))
plen = plen.cut(cyl_x(pl["x0"] - 1, pl["x0"] + TT + 1, P.BOWL_PORT_YZ[0], Z0 + P.BOWL_PORT_YZ[1], P.BOWL_PORT_D))
plen = plen.cut(cyl_x(pl["x1"] - TT - 1, pl["x1"] + 1, P.SPIGOT_YZ[0], Z0 + P.SPIGOT_YZ[1], P.SPIGOT_OD))
parts["plenum"] = plen
parts["spigot_DN100"] = cyl_x(pl["x1"] - 12, 998.0, P.SPIGOT_YZ[0], Z0 + P.SPIGOT_YZ[1], P.SPIGOT_OD, P.SPIGOT_OD - 6.4)

# ---- floor tray (COTS PP)
ut = P.UP_TRAY
parts["floor_tray"] = open_box(ut["x0"], ut["x1"], ut["y0"], ut["y1"], Z0, Z0 + ut["h"], 3.0)
parts["leak_sensor_L1a"] = cyl_z(ut["x0"] + 15, ut["y0"] + 15, Z0 + 3, Z0 + 33, 16)

# ---- shutter, guides, cylinder (outside the vapour space, on the -X cell side of the arm-side wall)
sh = P.SHUTTER
z_sh = Z0 + sh["z_closed"]
parts["shutter"] = box(sh["x0"], sh["x0"] + sh["t"], sh["y0"], sh["y0"] + sh["w"], z_sh, z_sh + sh["h"])
y_r = 778.0
parts["shutter_bracket"] = box(P.X_ARM_OUT - 13, sh["x0"] + sh["t"], sh["y0"] + sh["w"], y_r + 4, z_sh - 2, z_sh + 8)
parts["shutter_rod"] = cyl_z(P.X_ARM_OUT - 11, y_r, z_sh + 8, z_sh + 140, 4.0)
parts["guide_front"] = box(P.X_ARM_OUT - 2.5, P.X_ARM_OUT, sh["y0"] - 9, sh["y0"] - 1, Z0, Z0 + 262)
parts["guide_back"] = box(P.X_ARM_OUT - 2.5, P.X_ARM_OUT, sh["y0"] + sh["w"] + 1, sh["y0"] + sh["w"] + 9, Z0, Z0 + 262)
parts["cyl_body"] = cyl_z(P.X_ARM_OUT - 11, y_r, z_sh + 20, z_sh + 192, 16.0, 6.0)
parts["cyl_mount"] = box(P.X_ARM_OUT - 3, P.X_ARM_OUT, y_r - 10, y_r + 10, z_sh + 150, z_sh + 192)

# ---- under-deck chemical cabinet (HDPE 3.18) with drawer door on +X and branch port on +X
c = P.CAB
cab = box(c["x0"], c["x1"], c["y0"], c["y1"], c["z0"], c["z1"])
cab = cab.cut(box(c["x0"] + TT, c["x1"] - TT, c["y0"] + TT, c["y1"] - TT, c["z0"] + TT, c["z1"] + 1))
cab = cab.cut(box(c["x1"] - TT - 1, c["x1"] + 1, c["y0"] + 8, c["y1"] - 8, c["z0"] + TT, c["z1"] - 8))   # door opening
cab = cab.cut(cyl_x(c["x1"] - TT - 1, c["x1"] + 1, P.CAB_PORT[1], P.CAB_PORT[2], P.CAB_BRANCH_D))
parts["cabinet"] = cab
parts["cabinet_top"] = box(c["x0"], c["x1"], c["y0"], c["y1"], c["z1"] - TT, c["z1"]).cut(
    box(840, 860, 560, 595, c["z1"] - TT - 1, c["z1"] + 1))                    # drain gland under the pass-through (850, 575)
door = box(c["x1"], c["x1"] + TT, c["y0"] + 4, c["y1"] - 4, c["z0"] + 2, c["z1"] - 4)
door = door.cut(box(c["x1"] - 1, c["x1"] + TT + 1, 600, 700, 20, 50))                                        # vent louvre 100 x 30
door = door.cut(cyl_x(c["x1"] - 1, c["x1"] + TT + 1, P.CAB_PORT[1], P.CAB_PORT[2], P.CAB_BRANCH_D + 2))
parts["cabinet_door"] = door
parts["branch_DN50"] = cyl_x(c["x1"] - 10, 998.0, P.CAB_PORT[1], P.CAB_PORT[2], P.CAB_BRANCH_D, P.CAB_BRANCH_D - 4)

# drawers (COTS PP trays) and bottles
y = c["y0"] + TT + 1.5
x0d = c["x0"] + TT + 2
zf = c["z0"] + TT
colours = {"OX": "OX", "IOD": "IOD", "SOL": "SOL"}
for s in ("OX", "IOD", "SOL"):
    wi = P.DRAWER_W[s]
    wo = wi + 2 * P.DRAWER_T
    parts[f"drawer_{s}"] = open_box(x0d, x0d + P.DRAWER_L + 2 * P.DRAWER_T, y, y + wo, zf, zf + P.DRAWER_WALL_H + P.DRAWER_T,
                                    P.DRAWER_T)
    bottles = P.INV[s]["supply"] + P.INV[s]["waste"]
    xb = x0d + P.DRAWER_T + 5
    for i, vol in enumerate(bottles):
        a = vol * 1000 / (P.BOTTLE_H_MAX * 0.85)
        bw = min(math.sqrt(a), wi - 4)
        bl = a / bw
        yc = y + wo / 2
        kind = "supply" if i < len(P.INV[s]["supply"]) else "waste"
        if s == "SOL" and kind == "waste":   # 237 ml round HDPE jar, owner decision 2026-12-21 (exh_params.SOL_WASTE_JAR)
            j = P.SOL_WASTE_JAR
            xc, zb = xb + j["d"] / 2, zf + P.DRAWER_T
            parts[f"bottle_{s}_{kind}_{i}"] = cyl_z(xc, yc, zb, zb + j["h"] - 8, j["d"])
            parts[f"cap_{s}_{kind}_{i}"] = cyl_z(xc, yc, zb + j["h"] - 8, zb + j["h"] + 4, 76.0)
            parts[f"level_switch_{s}"] = cyl_z(xc + 8, yc, zb + j["h"] + 4, zb + j["h"] + 16, 8)
            xb += j["d"] + 5
            continue
        parts[f"bottle_{s}_{kind}_{i}"] = box(xb, xb + bl, yc - bw / 2, yc + bw / 2, zf + P.DRAWER_T,
                                              zf + P.DRAWER_T + P.BOTTLE_H_MAX - 12)
        parts[f"cap_{s}_{kind}_{i}"] = cyl_z(xb + bl / 2, yc, zf + P.DRAWER_T + P.BOTTLE_H_MAX - 12,
                                             zf + P.DRAWER_T + P.BOTTLE_H_MAX + 2, min(bw, 38) - 2)
        if kind == "waste":
            parts[f"level_switch_{s}"] = cyl_z(xb + bl / 2 + 8, yc, zf + P.DRAWER_T + P.BOTTLE_H_MAX + 2,
                                               zf + P.DRAWER_T + P.BOTTLE_H_MAX + 14, 8)
        xb += bl + 5
    parts[f"leak_sensor_L2_{s}"] = cyl_z(x0d + P.DRAWER_L - 10, y + wo / 2, zf + P.DRAWER_T, zf + P.DRAWER_T + 25, 12)
    y += wo + 1.0

# ---------------------------------------------------------------- assemble and export
COL = {"wall": (0.93, 0.93, 0.91), "pp": (0.90, 0.88, 0.82), "pipe": (0.62, 0.64, 0.66), "steel": (0.7, 0.7, 0.72),
       "OX": (0.91, 0.47, 0.18), "IOD": (0.48, 0.29, 0.16), "SOL": (0.18, 0.44, 0.84), "sensor": (0.15, 0.15, 0.17)}


def colour(name):
    if name.startswith("cap_"):
        return COL[name.split("_")[1]]
    if name.startswith(("drawer", "floor_tray", "bottle")):
        return COL["pp"]
    if name.startswith(("spigot", "branch")):
        return COL["pipe"]
    if name.startswith(("shutter_rod", "cyl_")):
        return COL["steel"]
    if name.startswith(("leak", "level", "dp_")):
        return COL["sensor"]
    return COL["wall"]


def assembly(name, names):
    asm = cq.Assembly(name=name)
    for n in names:
        asm.add(parts[n], name=n, color=cq.Color(*colour(n)))
    return asm


(HERE / "export").mkdir(exist_ok=True)
(HERE / "step").mkdir(exist_ok=True)
assembly("WET-EXH", list(parts)).save(str(HERE / "export" / "WET-EXH.step"))
cut = [n for n in parts if n not in ("roof", "wall_front", "cabinet_top", "cabinet_door")]
assembly("WET-EXH_cutaway", cut).save(str(HERE / "step" / "WET-EXH_cutaway.step"))

# exterior duct (site side, +X right of cell; renders only)
ext: dict[str, cq.Workplane] = {}
ys, zs = P.SPIGOT_YZ[0], Z0 + P.SPIGOT_YZ[1]
ext["ext_duct_out"] = cyl_x(998.0, 1060.0, ys, zs, P.SPIGOT_OD, P.SPIGOT_OD - 6.4)
ext["ext_elbow"] = cyl_x(1060.0, 1190.0, ys, zs, P.SPIGOT_OD, P.SPIGOT_OD - 6.4)
ext["ext_riser"] = cyl_z(1190.0 - 55, ys, zs - 55, zs + 650, P.SPIGOT_OD, P.SPIGOT_OD - 6.4)
ext["ext_orifice_holder"] = cyl_z(1190.0 - 55, ys, zs + 120, zs + 135, 150)    # downstream of the branch wye: total flow
ext["ext_branch"] = cyl_x(998.0, 1110.0, P.CAB_PORT[1], P.CAB_PORT[2], P.CAB_BRANCH_D, P.CAB_BRANCH_D - 4)
ext["ext_branch_riser"] = cyl_z(1135.0, P.CAB_PORT[1], P.CAB_PORT[2] - 25, zs + 60, P.CAB_BRANCH_D, P.CAB_BRANCH_D - 4)
ext["ext_wye"] = box(1110.0, 1160.0, P.CAB_PORT[1] - 25, ys + 40, zs + 60, zs + 90)
ext["ext_dp_switch"] = box(1010.0, 1070.0, ys + 20, ys + 90, zs + 90, zs + 170)
ext["ext_dp_transmitter"] = box(1010.0, 1040.0, ys - 120, ys - 80, zs + 90, zs + 120)   # SDP810, outside the cell (calc M)
ext["ext_blast_gate"] = box(1065.0, 1205.0, ys - 70, ys + 70, zs + 250, zs + 270)
easm = cq.Assembly(name="WET-EXH_exterior")
for n, s_ in ext.items():
    easm.add(s_, name=n, color=cq.Color(*(COL["sensor"] if "switch" in n else COL["pipe"])))
easm.save(str(HERE / "step" / "WET-EXH_exterior.step"))

# context references (renders only)
ctx = cq.Assembly(name="context")
hx, hy, hz = P.HANDOFF
bowl_d = P.BOWL_D_MAX - 10
ctx.add(cyl_z(hx, hy, Z0 + ut["h"], Z0 + hz - 5, bowl_d, bowl_d - 6), name="ref_WET-BNC_bowl", color=cq.Color(0.3, 0.55, 0.85, 0.5))
ctx.add(cyl_z(hx, hy, Z0 + hz, Z0 + hz + 0.6, P.WAFER_D), name="ref_wafer", color=cq.Color(0.83, 0.69, 0.22))
hd = math.radians(P.PADDLE_HEADING_DEG)
pad = (cq.Workplane("XY").box(200, 30, 5).translate((100 + 30, 0, -4)).rotate((0, 0, 0), (0, 0, 1), P.PADDLE_HEADING_DEG + 180)
       .translate((hx, hy, Z0 + hz)))
ctx.add(pad, name="ref_ARM-WEE_paddle", color=cq.Color(0.2, 0.2, 0.22))
ctx.add(box(660, 1000, 545, 850, Z0 - 6.35, Z0), name="ref_deck", color=cq.Color(0.72, 0.73, 0.76))
ctx.add(box(994, 1000, 545, 850, Z0, Z0 + 700), name="ref_right_panel_PC", color=cq.Color(0.85, 0.9, 0.95, 0.25))
ctx.save(str(HERE / "step" / "WET-EXH_context.step"))

# one scene for renders: cutaway + context + exterior duct
scene = assembly("WET-EXH_scene", cut)
for ch in ctx.children:
    scene.add(ch.obj, name=ch.name, color=ch.color)
for ch in easm.children:
    scene.add(ch.obj, name=ch.name, color=ch.color)
scene.save(str(HERE / "step" / "WET-EXH_scene.step"))

# report
lines = ["# WET-EXH CAD output (exh_cad.py)", "", "part, bbox min, bbox max (bench frame, mm), volume cm3, mass g"]
lo = [1e9] * 3
hi = [-1e9] * 3
tot = 0.0
for n, s_ in parts.items():
    bb = s_.val().BoundingBox()
    vol = s_.val().Volume() / 1000
    rho = 0.95 if not n.startswith(("drawer", "floor_tray", "spigot", "branch")) else 0.905
    if n.startswith(("bottle", "cap_", "leak", "level", "cyl_", "shutter_rod", "dp_")):
        rho = None
    m = vol * rho if rho else float("nan")
    if rho and not n.startswith(("drawer", "floor_tray")):
        tot += m
    lo = [min(lo[0], bb.xmin), min(lo[1], bb.ymin), min(lo[2], bb.zmin)]
    hi = [max(hi[0], bb.xmax), max(hi[1], bb.ymax), max(hi[2], bb.zmax)]
    lines.append(f"{n}, ({bb.xmin:.1f}, {bb.ymin:.1f}, {bb.zmin:.1f}), ({bb.xmax:.1f}, {bb.ymax:.1f}, {bb.zmax:.1f}), "
                 f"{vol:.1f}, {m:.0f}")
lines += ["", f"assembly bbox min ({lo[0]:.1f}, {lo[1]:.1f}, {lo[2]:.1f}) max ({hi[0]:.1f}, {hi[1]:.1f}, {hi[2]:.1f})",
          f"made HDPE/PP sheet and pipe parts (solid models, no fasteners): {tot/1000:.2f} kg (calc J books 6.13 kg incl. COTS)",
          f"checks: arm-side wall outer face x {P.X_ARM_OUT:.1f} >= 715; roof top {zt - Z0:.1f} above deck <= 400; "
          f"shutter mechanism min x {min(parts[n].val().BoundingBox().xmin for n in parts if n.startswith(('shutter', 'guide', 'cyl_'))):.1f} >= {P.X_MECH_MIN:.0f}; all parts inside x 0..1000, y 0..850: "
          f"{'OK' if lo[0] >= 0 and hi[0] <= 1000 and hi[1] <= 850 else 'NO'}"]
(HERE / "exh_cad_output.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines[-3:]))
