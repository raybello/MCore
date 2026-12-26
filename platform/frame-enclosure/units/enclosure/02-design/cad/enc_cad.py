#!/usr/bin/env python3
"""FRM-ENC CAD (ADR-0018): builds the enclosure from calcs/enc_params.py and writes

    export/FRM-ENC.step        ADR-0018 export. Unit frame = bench frame (placement [0, 0, 0]); part instances named
    export/FRM-ENC.glb         via tools/render.py glb (run separately, see README.md)
    step/FRM-ENC_closed.step   same parts (alias used by the renders)
    step/FRM-ENC_context.step  reference copies of the neighbours for renders (deck, WET-EXH collar box, CUR, PRS box)
    enc_parts.json             per-part mass basis and mass (read by calcs/enc_calcs.py section M)
    enc_cad_output.txt         part list, bounding box, height stack

Extrusions are drawn as plain 20 x 20 bars (slot detail omitted); panels as flat sheets with their cut-outs.
Run from this folder with the venv of tools/requirements.txt:  python3 enc_cad.py > enc_cad_output.txt
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "calcs"))
import enc_params as E  # noqa: E402

Z0 = E.DECK_Z
parts: dict[str, cq.Workplane] = {}
mass: dict[str, dict] = {}


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(axis, c, l0, l1, d):
    """cylinder along axis 'x'/'y'/'z' with centre c = (a, b) in the other two axes, from l0 to l1."""
    if axis == "z":
        return cq.Workplane("XY").circle(d / 2).extrude(l1 - l0).translate((c[0], c[1], l0))
    if axis == "x":
        return cq.Workplane("YZ").circle(d / 2).extrude(l1 - l0).translate((l0, c[0], c[1]))
    return cq.Workplane("XZ").circle(d / 2).extrude(-(l1 - l0)).translate((c[0], l0, c[1]))


def add(name, shape, basis, kg):
    parts[name] = shape
    mass[name] = dict(basis=basis, kg=round(kg, 4))


def rail(name, x0, x1, y0, y1, z0, z1):
    L = max(x1 - x0, y1 - y0, z1 - z0)
    add(name, box(x0, x1, y0, y1, z0, z1), f"2020 {L:.0f} mm x {E.PROFILE_KG_M} kg/m", L / 1e3 * E.PROFILE_KG_M)


def tube(name, x0, x1, y0, y1, z0, z1):
    L = max(x1 - x0, y1 - y0, z1 - z0)
    add(name, box(x0, x1, y0, y1, z0, z1), f"square tube 20x20x1.5 {L:.0f} mm x {E.TUBE_KG_M} kg/m", L / 1e3 * E.TUBE_KG_M)


def twin(name, shape, area_m2):
    add(name, shape, f"two-wall PC 6 mm {area_m2:.3f} m2 x {E.TWIN_KG_M2} kg/m2", area_m2 * E.TWIN_KG_M2)


def solid(name, shape, t=E.T_SOLID):
    v = shape.val().Volume()
    add(name, shape, f"solid PC {t} mm, CAD volume x {E.PC_DENSITY:.0f} kg/m3", v * 1e-9 * E.PC_DENSITY)


def sheet_al(name, shape):
    v = shape.val().Volume()
    add(name, shape, f"5052, CAD volume x {E.AL_DENSITY:.0f} kg/m3", v * 1e-9 * E.AL_DENSITY)


C0, C1 = E.C0, E.C1
XR0, XR1 = 1000 - C1, 1000 - C0          # right rail x 970-990
YB0, YB1 = 850 - C1, 850 - C0            # back rail y 820-840
zb0, zb1, zt0, zt1 = E.Z_BOT0, E.Z_BOT1, E.Z_TOP0, E.Z_ROOF

# ---------------------------------------------------------------- cage
for nm, (x0, x1, y0, y1) in {"cage_bot_front": (C0, XR1, C0, C1), "cage_bot_back": (C0, XR1, YB0, YB1),
                             "cage_bot_left": (C0, C1, C1, YB0), "cage_bot_right": (XR0, XR1, C1, YB0)}.items():
    rail(nm, x0, x1, y0, y1, zb0, zb1)
for nm, (x0, x1, y0, y1) in {"cage_top_front": (C0, XR1, C0, C1), "cage_top_back": (C0, XR1, YB0, YB1),
                             "cage_top_left": (C0, C1, C1, YB0), "cage_top_right": (XR0, XR1, C1, YB0)}.items():
    rail(nm, x0, x1, y0, y1, zt0, zt1)
for nm, (x0, y0) in E.POSTS.items():
    rail(f"cage_{nm}", x0, x0 + E.P, y0, y0 + E.P, zb1, zt0)
fx, fy = E.FFU_C
hw = E.FILTER["w"] / 2
rail("cage_ffu_rail_L", fx - hw - 20, fx - hw, C1, YB0, zt0, zt1)
rail("cage_ffu_rail_R", fx + hw, fx + hw + 20, C1, YB0, zt0, zt1)
rail("cage_ffu_rail_F", fx - hw, fx + hw, fy - hw - 20, fy - hw, zt0, zt1)
rail("cage_ffu_rail_B", fx - hw, fx + hw, fy + hw, fy + hw + 20, zt0, zt1)
wl, wt = E.WET_RAIL_LOW_Z, E.WET_RAIL_TOP_Z
rail("cage_wet_rail_low", XR0, XR1, 552.0, 808.0, wl, wl + 20)
rail("cage_wet_rail_top", XR0, XR1, 552.0, 808.0, wt, wt + 20)
rail("cage_back_rail_mid", 370.0, XR0, YB0, YB1, E.BACK_RAIL_Z, E.BACK_RAIL_Z + 20)

# ---------------------------------------------------------------- panels (outer planes, MCORE-257 wet on RIGHT wall)
po = E.PANEL_OUT
zp0, zp1 = Z0, zt1                         # side/back panels from the deck top to the roof-rail top
# left wall: full-height twin-wall PC (PRS side)
twin("panel_left_twin", box(po, po + 6, po, 850 - po, zp0, zp1), (850 - 2 * po) * (zp1 - zp0) / 1e6)
# right wall: front part (y 4-542) twin-wall full height with ES2 notch; wet column: lower solid, door, upper twin
es = E.ES2
rf = box(1000 - po - 6, 1000 - po, po, 542.0, zp0, zp1).cut(box(980, 1000, es["y0"] - 2, es["y1"] + 2, Z0 + es["z0"] - 2, Z0 + es["z1"] + 2))
twin("panel_right_front_twin", rf, ((542 - po) * (zp1 - zp0) - (es["y1"] - es["y0"] + 4) * (es["z1"] - es["z0"] + 4)) / 1e6)
lower = box(1000 - po - E.T_SOLID, 1000 - po, 542.0, 818.0, Z0, Z0 + 155.0)
lower = lower.cut(cyl("x", (E.SPIGOT["y"], Z0 + E.SPIGOT["z"]), 980, 1000, E.SPIGOT["d"]))
for b in E.BULKHEADS:
    lower = lower.cut(cyl("x", (b["y"], Z0 + b["z"]), 980, 1000, b["d"]))
solid("panel_wet_lower_solid", lower)
wd = E.WET_DOOR
door = box(1000 - po - E.T_SOLID, 1000 - po, wd["y0"], wd["y1"], Z0 + wd["z0"], Z0 + wd["z1"])
gr = E.GRILLE
door = door.cut(box(980, 1000, gr["y0"], gr["y1"], Z0 + gr["z0"], Z0 + gr["z1"]))
solid("wet_door_pc", door)
add("wet_door_grille_pad_holder", box(1000 - po - E.T_SOLID - 8, 1000 - po - E.T_SOLID, gr["y0"] - 8, gr["y1"] + 8,
                                      Z0 + gr["z0"] - 8, Z0 + gr["z1"] + 8),
    "perforated 5052 0.8 mm + ISO coarse pad (allowance)", 0.20)
twin("panel_right_wet_upper_twin", box(1000 - po - 6, 1000 - po, 542.0, 846.0, Z0 + 410.0, zp1), (846 - 542) * (zp1 - Z0 - 410) / 1e6)
twin("panel_right_back_strip_twin", box(1000 - po - 6, 1000 - po, 818.0, 846.0, Z0, Z0 + 410.0), (846 - 818) * 410 / 1e6)
# wet sealing frame (HDPE 3/8 in) at x 960.0-969.53 with the collar aperture (WET-EXH Q4, MCORE-257)
ap = E.COLLAR_AP
seal = box(E.SEAL_FACE_X, E.SEAL_FACE_X + E.SEAL_T, 532.0, 828.0, Z0, Z0 + 420.0)
seal = seal.cut(box(950, 980, ap["y0"], ap["y1"], Z0 + ap["z0"], Z0 + ap["z1"]))
add("seal_frame_wet_hdpe", seal, "HDPE 9.53 mm, CAD volume x 950", seal.val().Volume() * 1e-9 * E.HDPE_DENSITY)
# back wall: solid lower-right behind WET (R12, MCORE-257), twin elsewhere
solid("panel_back_lower_solid", box(E.BACK_SOLID_X0, 1000 - po, 850 - po - E.T_SOLID, 850 - po, Z0, Z0 + 310.0))
twin("panel_back_upper_right_twin", box(E.BACK_SOLID_X0, 1000 - po, 850 - po - 6, 850 - po, Z0 + 310.0, zp1),
     (1000 - po - E.BACK_SOLID_X0) * (zp1 - Z0 - 310) / 1e6)
twin("panel_back_left_twin", box(po, E.BACK_SOLID_X0, 850 - po - 6, 850 - po, zp0, zp1),
     (E.BACK_SOLID_X0 - po) * (zp1 - zp0) / 1e6)
# roof with the FFU opening and the relief vent
roof = box(po, 1000 - po, po, 850 - po, zt1, zt1 + E.ROOF_T)
roof = roof.cut(box(fx - hw, fx + hw, fy - hw, fy + hw, zt1 - 1, zt1 + 10))
roof = roof.cut(cyl("z", E.VENT_C, zt1 - 1, zt1 + 10, E.VENT_D))
roof_area = ((1000 - 2 * po) * (850 - 2 * po) - E.FILTER["w"] ** 2 - math.pi * E.VENT_D ** 2 / 4) / 1e6
twin("panel_roof_twin", roof, roof_area)

# ---------------------------------------------------------------- front doors (2020 frame + 4.5 mm PC outside)
fo = E.FRONT_OUT
for s, (xa, xb) in {"L": (C1, E.DOOR_SPLIT_X - 10.0), "R": (E.DOOR_SPLIT_X + 10.0, 1000 - C1)}.items():
    g = E.DOOR_GAP
    x0, x1, z0, z1 = xa + g, xb - g, E.DOOR_Z0 + g, E.DOOR_Z1 - g
    tube(f"door_{s}_frame_bottom", x0, x1, C0, C1, z0, z0 + 20)
    tube(f"door_{s}_frame_top", x0, x1, C0, C1, z1 - 20, z1)
    tube(f"door_{s}_frame_hinge", x0, x0 + 20, C0, C1, z0 + 20, z1 - 20)
    tube(f"door_{s}_frame_free", x1 - 20, x1, C0, C1, z0 + 20, z1 - 20)
    solid(f"door_{s}_pc", box(x0 - 10 + g, x1 + 10 - g, fo, C0, z0 - 10, z1 + 10))
    hx = x0 - 8 if s == "L" else x1 + 8
    hx0, hx1 = (hx - 12, hx + 8) if s == "L" else (hx - 8, hx + 12)
    for k, zc in enumerate((z0 + 120, z1 - 120)):
        add(f"door_{s}_hinge_{k + 1}", box(hx0, hx1, 0.5, fo, zc - 30, zc + 30), "zinc profile hinge (catalogue ~0.05 kg)", 0.05)
    hxh = x1 - 40 if s == "L" else x0 + 20
    add(f"door_{s}_handle", box(hxh, hxh + 20, 0.5, fo, Z0 + 380, Z0 + 500), "printed PETG handle", 0.04)
    sx0, sx1 = E.SW_X[s]
    add(f"guard_lock_{s}_PSENmlock", box(sx0, sx1, E.Y_IN0, E.Y_IN0 + E.GUARD_LOCK["d"], *E.SW_Z),
        "Pilz PSENmlock mini + actuator (~0.35 kg, UNVERIFIED)", 0.35)
# wet door hinges/switch (outside, on the right wall, MCORE-257)
for k, zc in enumerate((Z0 + 200, Z0 + 370)):
    add(f"wet_door_hinge_{k + 1}", box(1000 - po, 999.5, 818.0, 838.0, zc - 20, zc + 20), "zinc hinge", 0.03)
add("wet_door_switch_PSENmag", box(1000 - po, 999.5, 515.0, 545.0, Z0 + 260, Z0 + 330), "Pilz PSEN ma1.4p-59 + actuator (~0.05 kg, UNVERIFIED)", 0.05)
add("wet_door_handle", box(1000 - po, 999.5, 560.0, 575.0, Z0 + 240, Z0 + 340), "printed PETG handle", 0.03)

# ---------------------------------------------------------------- FFU (filter in the roof opening, plenum + fans above)
fz0 = E.FILTER_Z0
add("ffu_filter_H13", box(fx - hw, fx + hw, fy - hw, fy + hw, fz0, fz0 + E.FILTER["h"]),
    "H13 305x305x69 alu frame (ASSUMPTION)", E.FFU_KG["filter"])
pw = E.PLENUM["w"] / 2
pz0 = fz0 + E.FILTER["h"]
pl = box(fx - pw, fx + pw, fy - pw, fy + pw, pz0, pz0 + E.PLENUM["h"])
pl = pl.cut(box(fx - pw + 1, fx + pw - 1, fy - pw + 1, fy + pw - 1, pz0 - 1, pz0 + E.PLENUM["h"] - 1))
for dx in (-80.0, 80.0):
    pl = pl.cut(cyl("z", (fx + dx, fy), pz0 + E.PLENUM["h"] - 2, pz0 + E.PLENUM["h"] + 2, 116))
sheet_al("ffu_plenum_5052", pl)
for k, dx in enumerate((-80.0, 80.0)):
    add(f"ffu_fan_{k + 1}", box(fx + dx - 60, fx + dx + 60, fy - 60, fy + 60, pz0 + E.PLENUM["h"] - 1 - E.FAN_DEPTH,
                                pz0 + E.PLENUM["h"] - 1), "120x38 axial, 0.30 kg (ASSUMPTION)", 0.30)
gz = pz0 + E.PLENUM["h"]
add("ffu_guard_prefilter", box(fx - pw, fx + pw, fy - pw, fy + pw, gz, gz + E.GUARD_H), "wire guard + G4 pad", 0.15)
add("ffu_dp_sensor_SDP810", box(fx + pw + 10, fx + pw + 40, fy - 15, fy + 15, zt1 + E.ROOF_T, zt1 + E.ROOF_T + 12),
    "Sensirion SDP810 on a carrier (~0.01 kg) + tube", 0.02)

# ---------------------------------------------------------------- CUR canopy + relief vent with backdraft flap
h = E.HOOD
hb = Z0 + E.HOOD_Z_BOTTOM_DECK
can = box(h["x0"], h["x1"], h["y0"], h["y1"], hb, zt1)
can = can.cut(box(h["x0"] + h["t"], h["x1"] - h["t"], h["y0"] + h["t"], h["y1"] - h["t"], hb - 1, zt1 + 1))
sheet_al("hood_canopy_5052", can)
add("vent_flap_housing", cyl("z", E.VENT_C, zt1 + E.ROOF_T, zt1 + E.ROOF_T + 40, E.VENT_D + 10)
    .cut(cyl("z", E.VENT_C, zt1 + E.ROOF_T - 1, zt1 + E.ROOF_T + 41, E.VENT_D)),
    "Ø100 backdraft damper, PP (catalogue ~0.10 kg, ALLOWANCE)", 0.10)

# ---------------------------------------------------------------- sensors, lights
for n, (x, y, z) in E.SENSORS.items():
    add(f"sensor_{n}", box(x - 8, x + 8, y - 12, y + 12, z - 4, z + 4), "TMP117/SHT45 board in a printed clip", 0.01)
for n, (x0, x1, y0, y1) in E.LEDS.items():
    L = (x1 - x0) / 1e3
    add(n, box(x0, x1, y0, y1, *E.LED_Z), f"amber LED strip + alu channel {L:.2f} m x 0.10 kg/m (ASSUMPTION)", 0.10 * L)

# ---------------------------------------------------------------- under-deck skirt (R09), twin-wall, inside the footprint
sz0, sz1 = E.SKIRT_Z
sk_f = box(po, 1000 - po, po, po + 6, sz0, sz1).cut(box(E.PSU_VENT["x0"], E.PSU_VENT["x1"], 0, 20,
                                                          E.PSU_VENT["z0"], E.PSU_VENT["z1"]))
twin("skirt_front_twin", sk_f, ((1000 - 2 * po) * (sz1 - sz0) - (E.PSU_VENT["x1"] - E.PSU_VENT["x0"]) * 40) / 1e6)
twin("skirt_back_twin", box(po, 1000 - po, 850 - po - 6, 850 - po, sz0, sz1).cut(
    box(700, 900, 830, 860, 90, 130)), ((1000 - 2 * po) * (sz1 - sz0) - 200 * 40) / 1e6)
ao = E.AIR_OPEN
sk_l = box(po, po + 6, po + 6, 850 - po - 6, sz0, sz1).cut(box(-5, 15, ao["y0"], ao["y1"], ao["z0"], ao["z1"]))
twin("skirt_left_twin", sk_l, ((850 - 2 * po - 12) * (sz1 - sz0) - (ao["y1"] - ao["y0"]) * 60) / 1e6)
co = E.CAB_OPEN
sk_r = box(1000 - po - 6, 1000 - po, po + 6, 850 - po - 6, sz0, sz1).cut(box(980, 1005, co["y0"], co["y1"], co["z0"], co["z1"] + 1))
twin("skirt_right_twin", sk_r, ((850 - 2 * po - 12) * (sz1 - sz0) - (co["y1"] - co["y0"]) * (co["z1"] - sz0)) / 1e6)

# small hardware not drawn: T-nuts, M5 band sets, brackets, gaskets, film, bonding straps
add_hw = dict(basis="38 M5 band sets + T-nuts (0.01 kg each), 60 cast 2020 corner brackets (0.012 kg), panel clips (40 x "
              "0.005), EPDM/foam gaskets 25 m x 0.02 kg/m, amber film 5 m2 x 0.10 kg/m2, PE straps (ASSUMPTIONS)",
              kg=38 * 0.01 + 60 * 0.012 + 40 * 0.005 + 25 * 0.02 + 5 * 0.10 + 0.05)
mass["hardware_not_drawn"] = add_hw

# External shear facings. Preserve service openings, fragment shields and door travel.
# The solid rear lower sheet sits 1.5 mm off its support and needs a rigid edge packer.
for name, side in [("left_twin", "<X"), ("right_front_twin", ">X"),
                   ("back_left_twin", ">Y"), ("back_upper_right_twin", ">Y"),
                   ("back_lower_solid", ">Y"), ("roof_twin", ">Z")]:
    face = parts["panel_" + name].faces(side).val()
    direction = face.normalAt()
    lam = cq.Solid.extrudeLinear(face.outerWire(), face.innerWires(), direction * .16)
    lam = cq.Workplane(obj=lam.translate(direction * .075))
    if name == "roof_twin":
        lam = lam.cut(box(fx + pw + 9, fx + pw + 41, fy - 16, fy + 16, zt1, zt1 + 15))
    add("panel_facing_" + name, lam, "0.16 mm 5052 and film, maximum 75 g/m²",
        face.Area() * 1e-6 * (.16 * 2.68 + .075))
mass["panel_keys_and_tracks"] = dict(basis="17.5 m carrier, 250 keys, stops and 23 jumpers",
                                     kg=17.5 * 20 * .00270 + 250 * .0015 + .12 + 23 * .006)

# ---------------------------------------------------------------- export
COL = {"cage": (0.82, 0.84, 0.85), "door_": (0.82, 0.84, 0.85), "twin": (0.90, 0.93, 0.95), "solid": (0.85, 0.90, 0.95),
       "pc": (0.85, 0.90, 0.95), "hdpe": (0.93, 0.93, 0.90), "ffu": (0.75, 0.77, 0.80), "hood": (0.75, 0.77, 0.80),
       "sensor": (0.15, 0.15, 0.17), "led": (0.95, 0.65, 0.15), "guard": (0.95, 0.80, 0.10), "skirt": (0.90, 0.93, 0.95)}


def colour(n):
    for k in ("twin", "solid", "_pc", "hdpe", "guard", "led", "sensor", "ffu", "hood", "skirt", "cage", "door_"):
        if k in n:
            return COL.get(k.strip("_"), COL["cage"]) if k != "_pc" else COL["pc"]
    return (0.3, 0.3, 0.32)


def assembly(name, names):
    asm = cq.Assembly(name=name)
    for n in names:
        asm.add(parts[n], name=n, color=cq.Color(*colour(n)))
    return asm


(HERE / "export").mkdir(exist_ok=True)
(HERE / "step").mkdir(exist_ok=True)
assembly("FRM-ENC", list(parts)).save(str(HERE / "export" / "FRM-ENC.step"))
cut = [n for n in parts if not n.startswith(("panel_roof", "door_", "panel_left_front", "skirt_front"))]
assembly("FRM-ENC_cutaway", cut).save(str(HERE / "step" / "FRM-ENC_cutaway.step"))

ctx = cq.Assembly(name="context")
ctx.add(box(0, 1000, 0, 850, Z0 - 6.35, Z0), name="ref_deck", color=cq.Color(0.72, 0.73, 0.76))
ctx.add(box(0, 1000, 0, 850, 139.8, Z0 - 6.35), name="ref_frame_grid", color=cq.Color(0.6, 0.62, 0.65))
ctx.add(box(715, 958, 552, 808, Z0, Z0 + 400), name="ref_WET-EXH_sub", color=cq.Color(0.93, 0.93, 0.9))
ctx.add(box(770, 950, 368, 548, Z0, Z0 + 167), name="ref_CUR-HOT", color=cq.Color(0.8, 0.25, 0.2))
ctx.add(box(47, 373, 477, 803, Z0, Z0 + 719), name="ref_PRS_envelope", color=cq.Color(0.3, 0.3, 0.33))
ctx.add(box(451, 605, 58, 318, Z0, Z0 + 200), name="ref_CTS-SPN", color=cq.Color(0.9, 0.88, 0.82))
ctx.save(str(HERE / "step" / "FRM-ENC_context.step"))
scene = assembly("FRM-ENC_scene", cut)
for ch in ctx.children:
    scene.add(ch.obj, name=ch.name, color=ch.color)
scene.save(str(HERE / "step" / "FRM-ENC_scene.step"))

(HERE / "enc_parts.json").write_text(json.dumps(mass, indent=1))
bb = assembly("bb", list(parts)).toCompound().BoundingBox()
print(f"FRM-ENC CAD: {len(parts)} parts; bounding box x {bb.xmin:.1f}-{bb.xmax:.1f}, y {bb.ymin:.1f}-{bb.ymax:.1f}, "
      f"z {bb.zmin:.1f}-{bb.zmax:.1f} (bench)")
print(f"  footprint inside 0-1000 x 0-850: {bb.xmin >= 0 and bb.ymin >= 0 and bb.xmax <= 1000 and bb.ymax <= 850}")
print(f"  top {bb.zmax:.1f}; with the feet fully up {bb.zmax + E.FEET_UP:.1f} <= {E.SYS_HEIGHT:.0f} "
      f"(margin {E.SYS_HEIGHT - bb.zmax - E.FEET_UP:.1f} mm)")
print(f"  height stack: deck {Z0:.2f} | bottom rail {E.Z_BOT0:.2f}-{E.Z_BOT1:.2f} | top rail {E.Z_TOP0:.0f}-{E.Z_ROOF:.0f} | "
      f"roof panel {E.Z_ROOF:.0f}-{E.Z_ROOF + E.ROOF_T:.0f} | filter {E.FILTER_Z0:.0f}-{E.FILTER_Z0 + E.FILTER['h']:.0f} | "
      f"plenum to {pz0 + E.PLENUM['h']:.0f} | guard to {gz + E.GUARD_H:.0f}")
print(f"  inner faces x {E.X_IN0:.0f} / {E.X_IN1:.0f}, y {E.Y_IN0:.0f} / {E.Y_IN1:.0f}; roof inner {E.Z_ROOF:.0f} "
      f"({E.Z_ROOF - Z0:.1f} above the deck)")
tot = sum(v["kg"] for v in mass.values())
print(f"  mass from the part table: {tot:.2f} kg (calcs M)")
for n in parts:
    b = parts[n].val().BoundingBox()
    print(f"  {n:32s} x {b.xmin:7.1f}-{b.xmax:7.1f} y {b.ymin:7.1f}-{b.ymax:7.1f} z {b.zmin:7.1f}-{b.zmax:7.1f}  "
          f"{mass[n]['kg']:.3f} kg")
