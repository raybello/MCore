#!/usr/bin/env python3
"""FRM-STD build-guide pictures (MCORE-236): exploded + finished render for every assembly step, overview renders
with the cell placed on the stand, and the clearance plan. Uses the shared renderer tools/render.py as a library
(headless, deterministic).

  /Users/raybello/.venvs/mcore-cad/bin/python guide_renders.py [--cell path/to/cell.step] [--only 5]

--cell: build/cell.step from `python3 tools/assemble_cell.py --no-glb --png ''` (the cell in its bench frame); it is
placed with its bench origin at (OX, OY, H_TOP) of the stand. Without it the overview renders are skipped.
Images go to ../img/ at 1200 px width with large labels (readable on a phone).
"""
from __future__ import annotations

import argparse
import fnmatch
import math
import sys
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
IMG = HERE.parent / "img"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import render as R  # noqa: E402
import stand_cad as SC  # noqa: E402
import stand_params as P  # noqa: E402
import yaml  # noqa: E402

_SY = yaml.safe_load((HERE.parent / "calcs" / "summary.yaml").read_text())
SUMD = {"door": _SY["duct_door"], "c_drawer": 558.0 - (P.DUCT_Y_V + P.DUCT_D4 / 2)}

W_IMG, H_REND = 1200, 860
FONT_B = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_R = "/System/Library/Fonts/Supplemental/Arial.ttf"


def font(px, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT_R, px)
    except OSError:
        return R._font(px)


ORANGE, BLUE, INK, GREY = (214, 84, 0), (11, 92, 173), (31, 35, 40), (120, 124, 130)

# ------------------------------------------------------------------------------------------------ geometry cache
_PARTS = None
_MESH = {}


def parts():
    global _PARTS
    if _PARTS is None:
        _PARTS = {p["name"]: p for p in SC.build()}
    return _PARTS


def mesh_of(name):
    if name not in _MESH:
        v, f = R.tessellate(parts()[name]["shape"].val().wrapped)
        _MESH[name] = (v, f)
    return _MESH[name]


def select(patterns):
    out = []
    for n in parts():
        if any(fnmatch.fnmatchcase(n, p) for p in patterns):
            out.append(n)
    return out


def look(name, ghost=False):
    p = parts()[name]
    c = p["colour"]
    if ghost:
        c = tuple(0.80 + 0.12 * x for x in c)
        return R.Look(material="context", colour=c, roughness=0.9)
    metal = p["letter"] == "hw"
    return R.Look(material=p["letter"], colour=c, metallic=0.6 if metal else 0.0, roughness=0.4 if metal else 0.7)


def centroid(name, offset=(0, 0, 0)):
    v, _ = mesh_of(name)
    return (v.min(0) + v.max(0)) / 2 + np.array(offset)


# ------------------------------------------------------------------------------------------------ projection
def projector(meshes, cam, size):
    """Same math as tools/render.py render() without title/caption padding; returns p -> (x, y) pixels."""
    right, up, d = cam.basis()
    lo, hi = cam.bounds if cam.bounds is not None else R._bbox_of(meshes)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    cu, cv = corners @ right, corners @ up
    W, H = size
    uw, uh = W * (1 - 2 * cam.margin), H * (1 - 2 * cam.margin)
    scale = min(uw / max(np.ptp(cu), 1e-9), uh / max(np.ptp(cv), 1e-9))
    um, vm = (cu.max() + cu.min()) / 2, (cv.max() + cv.min()) / 2
    ym = H * cam.margin + uh / 2

    def f(p):
        p = np.asarray(p, float)
        return (W / 2 + (p @ right - um) * scale, ym - (p @ up - vm) * scale)
    return f


def arrow(dr, a, b, colour=ORANGE, width=4, dash=14, head=18):
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    if L < 25:
        return
    u = (b - a) / L
    n = 0.0
    while n < L - head:
        s, e = a + u * n, a + u * min(n + dash, L - head)
        dr.line([tuple(s), tuple(e)], fill=colour, width=width)
        n += dash * 1.8
    tip = b
    left = b - u * head + np.array([-u[1], u[0]]) * head * 0.55
    right = b - u * head - np.array([-u[1], u[0]]) * head * 0.55
    dr.polygon([tuple(tip), tuple(left), tuple(right)], fill=colour)


def tag(dr, xy, text, colour=INK, r=26, fill=(255, 255, 255)):
    x, y = xy
    dr.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=colour, width=4)
    f = font(int(r * 1.15), bold=True)
    tw = dr.textlength(text, font=f)
    dr.text((x - tw / 2, y - r * 0.68), text, fill=colour, font=f)


def marker(dr, xy, n, target=None):
    x, y = xy
    if target is not None:
        dr.line([(x, y), tuple(target)], fill=BLUE, width=3)
        dr.ellipse([target[0] - 6, target[1] - 6, target[0] + 6, target[1] + 6], fill=BLUE)
    tag(dr, (x, y), str(n), colour=BLUE, r=22, fill=(232, 241, 251))


def compose(img, title, legend, subtitle=None):
    """Title band + render + legend panel; returns the final image."""
    f_t, f_s, f_l = font(40, True), font(28), font(30)
    lines = []
    for item in legend:
        lines += textwrap.wrap(item, 72, subsequent_indent="     ") or [""]
    band_h = 96 + (40 if subtitle else 0)
    leg_h = 30 + 40 * len(lines)
    out = Image.new("RGB", (W_IMG, band_h + img.size[1] + leg_h), (255, 255, 255))
    dr = ImageDraw.Draw(out)
    dr.rectangle([0, 0, W_IMG, band_h], fill=(246, 247, 249))
    dr.text((24, 22), title, fill=INK, font=f_t)
    if subtitle:
        dr.text((26, 82), subtitle, fill=GREY, font=f_s)
    out.paste(img, (0, band_h))
    y = band_h + img.size[1] + 14
    dr.rectangle([0, y - 14, W_IMG, out.size[1]], fill=(246, 248, 250))
    for ln in lines:
        dr.text((28, y), ln, fill=INK, font=f_l)
        y += 40
    return out


# ------------------------------------------------------------------------------------------------ one picture
def picture(fname, title, ctx, add, explode, view, legend, markers=(), labels=True, subtitle=None, extra=None,
            ghost_ctx=True, size=(W_IMG, H_REND), arrows3d=()):
    """ctx: names drawn in place (greyed); add: names added in this step; explode: {name pattern: offset} applied to
    `add` (empty for the finished picture); markers: [(n, name, point offset from the part centre, screen offset)]."""
    meshes, moved = [], {}
    for n in ctx:
        v, f = mesh_of(n)
        meshes.append(R.Mesh(name=n, vertices=v, faces=f, look=look(n, ghost=ghost_ctx)))
    for n in add:
        v, f = mesh_of(n)
        off = np.zeros(3)
        for pat, o in explode.items():
            if fnmatch.fnmatchcase(n, pat):
                off = np.array(o, float)
                break
        moved[n] = off
        meshes.append(R.Mesh(name=n, vertices=v + off, faces=f, look=look(n)))
    if extra:
        meshes += extra
    az, el = view
    cam = R.Camera(view="custom", azimuth=az, elevation=el, bounds=R._bbox_of(meshes), margin=0.07)
    img = R.render(meshes, cam, size=size)
    pj = projector(meshes, cam, size)
    dr = ImageDraw.Draw(img)
    for n, off in moved.items():
        if np.linalg.norm(off) > 1 and parts()[n]["letter"] != "hw":
            arrow(dr, pj(centroid(n, off)), pj(centroid(n)))
    for a3, b3 in arrows3d:
        arrow(dr, pj(a3), pj(b3))
    if labels:
        seen = {}
        for n, off in moved.items():
            letter = parts()[n]["letter"]
            if letter == "hw":
                continue
            seen.setdefault(letter, []).append(pj(centroid(n, off)))
        placed = []
        for letter, pts in seen.items():
            for p in pts:
                if all(math.dist(p, q) > 140 for q in placed):
                    tag(dr, p, letter)
                    placed.append(p)
    for num, name, poff, soff in markers:
        base = moved.get(name, np.zeros(3))
        tgt = pj(centroid(name, base + np.array(poff, float)))
        mx = min(max(tgt[0] + soff[0], 30), size[0] - 30)
        my = min(max(tgt[1] + soff[1], 30), size[1] - 30)
        marker(dr, (mx, my), num, target=tgt)
    out = compose(img, title, legend, subtitle)
    IMG.mkdir(parents=True, exist_ok=True)
    out.save(IMG / fname, optimize=True)
    print("wrote", fname, out.size)


# ------------------------------------------------------------------------------------------------ steps
ISO = (35.0, 26.0)
ISO_L = (-38.0, 24.0)
LOW = (35.0, -22.0)


def steps():
    S = select
    sills = S(["M_sill_*"])
    casters = S(["hw_caster_*", "hw_lag_caster_*", "N_foot_block_*", "hw_foot_*"])
    legs = S(["K_leg_*"])
    beams = S(["G_apron_*", "H_apron_*"])
    rails = S(["L_rail_*"])
    bolts = S(["hw_bolt_*"])
    frames = beams + rails + legs + bolts
    sides = S(["J_side_apron_*", "hw_lag_side_*", "hw_a35_*"])
    panels = S(["C_side_panel_*", "D_back_panel"])
    shelf = S(["E_shelf", "P_ballast_cleat_*", "Q_ballast_cleat_*", "R_ballast_cleat_*", "hw_ballast_bags"])
    top_a, top_b = S(["A_top_lower"]), S(["B_top_upper"])

    out = []
    # 1 sills
    out.append(dict(n=1, title="Glue up the two sills (M)", ctx=[], add=sills,
                    explode={"M_sill_*_upper": (0, 0, 220)}, view=ISO,
                    legend=["1  Glue: full spread of wood glue on the lower ply's top face.",
                            "2  6 x #9 x 2-1/2\" GRK R4 screws per sill, driven from the top ply, 75 mm from each "
                            "end and every 150 mm on the centre line. Edges and ends flush; clamp; wait 1 h.",
                            "Make 2 sills (left, right). Mark the outer edge of each (it lines up with the side panel)."],
                    markers=[(1, "M_sill_L_lower", (0, -300, 20), (-90, -60)),
                             (2, "M_sill_R_upper", (0, 300, 20), (70, -80))]))
    # 2 casters (view from below)
    out.append(dict(n=2, title="Casters, foot blocks and steel feet under the sills", ctx=sills, add=casters,
                    explode={"hw_lag_caster_*": (0, 0, -230), "hw_caster_*": (0, 0, -130),
                             "N_foot_block_*": (0, 0, -150), "hw_foot_*": (0, 0, -300)}, view=LOW,
                    legend=["Turn each sill upside down (drawing M). Casters: plate centres 152.5 mm in from each end, "
                            "41 / 111 mm hole lines from the OUTER edge.",
                            "1  Ø3/16\" pilots 60 mm deep; 4 x 5/16 x 2-1/2\" lags + washers per caster, 1/2\" socket. "
                            "The caster's own rubber pad stays UP for good.",
                            "2  Foot block N (drawing N): epoxy an M16 nut into the counterbore of the upper ply, glue "
                            "the 2 plies, glue the block under the sill end (outer edge + end flush), 4 x #9 x 2-1/2\" "
                            "up into the sill. Drill the Ø18 x 35 hole in the sill through the block hole first.",
                            "3  Steel foot GN 343.2-60-M16: thread the jam nut onto the stud, screw the stud up through "
                            "the block until the foot base is 5 mm below the wheels. Leave the jam nut loose until step 11."],
                    markers=[(1, "hw_caster_FL_plate", (0, 0, 0), (-120, 60)),
                             (2, "N_foot_block_BR_1", (0, 0, 0), (120, -40)),
                             (3, "hw_foot_FL_base", (0, 0, 0), (-110, 40))]))
    # 3 legs
    out.append(dict(n=3, title="Glue up the four legs (K + K)", ctx=[], add=legs,
                    explode={"K_leg_*L_inner": (140, 0, 0), "K_leg_*R_inner": (-140, 0, 0)}, view=ISO,
                    legend=["Cut all 8 plies with one stop block (547 mm, ±0.5). Glue two plies face to face, ends "
                            "and edges flush, crowns opposed.",
                            "1  6 x #9 x 2-1/2\" screws per leg from the inner ply, 2 columns 20 mm from the edges, "
                            "160 / 260 / 360 mm from the bottom end (clear of the bolt holes). Clamp; check straight.",
                            "Mark each leg's OUTER face (the outer ply) and its top end."],
                    markers=[(1, "K_leg_FR_inner", (0, 0, -100), (-90, 40))]))
    # 4 beams
    out.append(dict(n=4, title="Glue up the front and back beams (G + H)", ctx=[], add=beams,
                    explode={"H_apron_inner_F": (0, 220, 0), "H_apron_inner_B": (0, -220, 0)}, view=ISO,
                    legend=["Lay G flat, inner face up. Glue H on it, centred: 114 mm in from each end of G "
                            "(drawing G, dashed), bottom edges flush.",
                            "1  12 x #9 x 2-1/2\" screws from the H face (drawing H). Clamp every 300 mm.",
                            "The BACK G gets its 1\" counterbores on the OUTER face later (step 5)."],
                    markers=[(1, "H_apron_inner_F", (0, 0, 0), (-60, -90))]))
    # 5 frames
    out.append(dict(n=5, title="Bolt the front and back frames", ctx=[], add=frames,
                    explode={"hw_bolt_*_F*": (0, -260, 0), "hw_bolt_*_B*": (0, 260, 0), "K_leg_*": (0, 0, 120)},
                    view=ISO,
                    legend=["Lay the beam (G+H) and a rail L outer face DOWN on a flat floor, 407 mm apart (585 - 178). "
                            "Stand two legs on them: leg top flush with the beam top, leg bottom flush with the rail "
                            "bottom, outer face flush with the end of G (G overhangs 38 mm for J). Glue the contact "
                            "faces. Square: both diagonals equal ±1 mm. Clamp.",
                            "1  Drill Ø3/8\" through G and the leg together at the drawing G / L positions (98 mm "
                            "from the end; 20/60/100 and 42/102 mm from the bottom edges). Back frame: first a 1\" "
                            "counterbore 7 mm deep for each head.",
                            "2  3/8-16 x 6\" carriage bolt, tap the head in, washer + nut inside, 9/16\" socket: "
                            "3 per beam end + 2 per rail end = 20 bolts."],
                    markers=[(1, "G_apron_outer_F", (-560, 0, 0), (-60, -110)),
                             (2, "hw_bolt_rail_FR0", (0, 0, 0), (90, 70))]))
    # 6 frames on sills, side aprons, angles
    out.append(dict(n=6, title="Stand the frames on the sills; add the side aprons (J)", ctx=sills + casters,
                    add=frames + sides,
                    explode={"J_side_apron_L": (-260, 0, 0), "J_side_apron_R": (260, 0, 0),
                             "hw_lag_side_L*": (-420, 0, 0), "hw_lag_side_R*": (420, 0, 0),
                             "hw_a35_*": (0, 0, 90)},
                    view=ISO,
                    legend=["Stand both frames on the sills (glue on the sill under each leg and rail end). Sill "
                            "outer edge = G end, sill front/back ends flush with the G outer faces.",
                            "1  Side apron J between the G ends, top flush; glue. Through each J hole drill a Ø1/4\" "
                            "pilot 50 mm deep into the leg; 3/8 x 3\" lag screw (in the 1\" counterbore), 9/16\".",
                            "2  Simpson A35Z angle on both sides of each leg at the sill, 12 SD #9 x 1-1/2\" screws.",
                            f"Square check: top frame diagonals (outer corners of the beams) equal ±2 mm (about {math.hypot(P.X_IN1 - P.X_IN0, P.Y1 - P.Y0):.0f} mm)."],
                    markers=[(1, "J_side_apron_R", (0, 300, 0), (90, -60)),
                             (2, "hw_a35_RF_in", (0, 0, 0), (-120, 50))]))
    done6 = sills + casters + frames + sides
    out.append(dict(n=7, title="Glue and screw the shear panels (C, D)", ctx=done6, add=panels,
                    explode={"C_side_panel_L": (-320, 0, 0), "C_side_panel_R": (320, 0, 0),
                             "D_back_panel": (0, 340, 0)},
                    view=ISO_L,
                    legend=["The panels make the stand rigid (no racking): glue every band they touch.",
                            "1  Side panels C: front edge flush with the G front face, bottom edge flush with the sill "
                            "underside; 12 x #9 x 1-3/4\" (drawing C).",
                            "2  Back panel D: 18 x #9 x 1-3/4\" into the back G and back L (drawing D), clear of the "
                            "bolt counterbores. Check the diagonals once more before the glue sets.",
                            "The round hole in the right panel C is the exhaust duct hole: cut it in step 13 (or now, "
                            "before the panel goes on: drawing C)."],
                    markers=[(1, "C_side_panel_L", (0, 0, 220), (-70, -60)),
                             (2, "D_back_panel", (300, 0, 220), (80, -70))]))
    done7 = done6 + panels
    out.append(dict(n=8, title="Drop in the bottom shelf (E) and the ballast", ctx=done7, add=shelf,
                    explode={"E_shelf": (0, 0, 320), "P_ballast_cleat_*": (0, 0, 470), "Q_ballast_cleat_*": (0, 0, 470),
                             "R_ballast_cleat_*": (0, 0, 470), "hw_ballast_bags": (0, 0, 700)}, view=ISO,
                    legend=["Test-fit the notched shelf over the legs; it rests on the top edges of both rails L.",
                            "1  Glue the rail edges; 16 x #9 x 1-3/4\" down into the rails (drawing E).",
                            "2  Front lip R (plywood strip on edge), side cleats Q (2x4 on edge) and the back cleat P "
                            "(2x4 LAID FLAT: the exhaust duct passes above it), 3 screws each from UNDER the shelf "
                            "(drawing E). Inside them: 2 x 30 kg concrete-mix bags (never opened, wrapped in contractor "
                            "bags), flat, one on the other. They keep every foot loaded (calc S2); take them out only to "
                            "move the stand."],
                    markers=[(1, "E_shelf", (0, -420, 0), (-80, -70)),
                             (2, "Q_ballast_cleat_left", (0, 0, 0), (-150, -60))]))
    done8 = done7 + shelf
    out.append(dict(n=9, title="Fix the lower top layer (A)", ctx=done8, add=top_a,
                    explode={"A_top_lower": (0, 0, 330)}, view=ISO,
                    legend=["Glue the tops of the beams, side aprons and legs. A is flush with the back panel and "
                            "both side panels and the front beam (all flush: the top is the full 1400 x 840).",
                            "1  46 x #9 x 2-1/2\" screws, 1/8\" pilot + countersink, on the rows of drawing A.",
                            "The round hole at the left front is the exhaust duct cutout: it is cut through A and B "
                            "together in step 13."],
                    markers=[(1, "A_top_lower", (-500, -400, 0), (-40, -80))]))
    done9 = done8 + top_a
    out.append(dict(n=10, title="Glue the upper top layer (B)", ctx=done9, add=top_b,
                    explode={"B_top_upper": (0, 0, 330)}, view=ISO,
                    legend=["Roll glue over the whole top of A. Lay B on it, all edges flush (best face up).",
                            "1  #8 x 1-1/4\" screws on the drawing B grid, countersunk 1 mm deep, as clamps; weight "
                            "the middle. Next day: fill the screw holes, sand flush (120 then 180 grit), ease "
                            "all edges 2 mm.",
                            "The 4 small round holes in the picture only show where the foot pockets will go: drill "
                            "them in step 12, from the real cell frame. The big one is the duct cutout (step 13)."],
                    markers=[(1, "B_top_upper", (-500, -400, 0), (-40, -80))]))
    return out


def finished(stepdef):
    return dict(stepdef, add=stepdef["add"], explode={}, markers=[])


# ------------------------------------------------------------------------------------------------ overviews
def cell_meshes(cell_step: Path, z_lift=0.0):
    parts_c = R.read_step(cell_step)
    mats = R.Materials()
    m = R.transform((P.OX, P.OY, P.H_TOP + z_lift), (0, 0, 0))
    out = []
    for p in parts_c:
        unit = p.name.split("/")[0] if "/" in p.name else "cell"
        out += R.meshes_from_parts([p], unit, mats, m)
    return out


def overviews(cell_step: Path | None):
    allp = list(parts())
    wood_and_hw = [n for n in allp]
    picture("stand_iso.png", "MCore cell stand · finished", [], wood_and_hw, {}, ISO,
            [f"Top {P.W:.0f} x {P.D:.0f} mm (the owner's floor space), {P.H_TOP:.0f} mm (30 in) high on the "
             "wheels; about 100 kg + 60 kg ballast. Parts are lettered as in the cut list."], labels=False)
    picture("stand_back.png", "MCore cell stand · from behind, left", [], wood_and_hw, {}, (-145.0, 22.0),
            ["Back panel D and side panels C are glued shear walls; the front stays open for the shelf."],
            labels=False)
    bas = R.read_step(ROOT / "platform/frame-enclosure/units/base-frame/02-design/cad/export/FRM-BAS.step")
    cm_up = R.meshes_from_parts(bas, "FRM-BAS", R.Materials(), R.transform((P.OX, P.OY, P.H_TOP + 260), (0, 0, 0)))
    feet = [R.Mesh(name=f"foot_{i}", vertices=v, faces=f, look=R.Look(colour=(0.9, 0.3, 0.1)))
            for i, (v, f) in enumerate([R.box_mesh((x - 22, y - 22, P.H_TOP), (x + 22, y + 22, P.H_TOP + 3))
                                         for x, y in P.FEET])]
    picture("step12_place_cell.png", "12 · Set the cell frame into the foot pockets", [], wood_and_hw, {}, ISO,
            ["Two people lift the bare FRM-BAS frame (32 kg) onto the stand, never the loaded cell (≈160 kg).",
             "1  The four feet drop into the 1-1/8\" x 3 mm pockets (orange; Ø25 feet). Then raise each foot 3 mm "
             "(3 turns of the M6 stem) to keep the enclosure skirt clear of the top, and level the deck (FRM-BAS).",
             "Front doors: their lowest edge is 201 mm above the stand top at every angle up to 105° (calc S9b)."],
            labels=False, extra=cm_up + feet, ghost_ctx=False,
            arrows3d=[((x, y, P.H_TOP + 250), (x, y, P.H_TOP + 8)) for x, y in P.FEET])
    if cell_step is None or not cell_step.exists():
        print("no cell.step: overview with the cell skipped")
        return
    cm = cell_meshes(cell_step)
    picture("stand_with_cell.png", "The cell on its stand", [], wood_and_hw, {}, ISO,
            [f"Cell deck {P.H_TOP + 186.2:.0f} mm above the floor; enclosure top ≤ {P.H_TOP + 1100:.0f} mm. "
             "The cell's 4 feet stand in 3 mm pockets right over the front and back beams.",
             f"Back flush with the wall line, front overhang {P.FRONT_OVERHANG:.1f} mm; left {P.LEFT_ALLOW:.1f} mm "
             f"(WET drawers, aqueous tray), right {P.RIGHT_ALLOW:.0f} mm (mains, air, data)."], labels=False, extra=cm, ghost_ctx=False)


def duct_pictures(cell_step: Path | None):
    """Step 13: the exhaust duct (owner Q8). Exploded and finished with the ballast and top see-through, and the route
    with the cell on the stand (wet door clearance)."""
    duct = select(["hw_duct_*"])
    stand = [n for n in parts() if n not in duct]
    see = select(["A_top_lower", "B_top_upper", "hw_ballast_bags", "C_side_panel_R"])
    solid = [n for n in stand if n not in see]
    clear = [R.Mesh(name=n, vertices=mesh_of(n)[0], faces=mesh_of(n)[1],
                    look=R.Look(material="see-through", colour=parts()[n]["colour"], opacity=0.22, roughness=0.9))
             for n in see]
    ex = {"hw_duct_stub*": (0, 0, 0), "hw_duct_4in_elbow_1": (-60, 0, 260), "hw_duct_4in_spigot_run": (-60, 0, 260),
          "hw_duct_4in_top_run": (-60, -40, 260), "hw_duct_4in_elbow_2": (-60, -80, 260),
          "hw_duct_4in_drop": (-60, -120, 120), "hw_duct_increaser*": (0, -300, 0), "hw_duct_5in_drop": (0, -300, 0),
          "hw_duct_5in_elbow*": (0, -300, 0), "hw_duct_drain*": (0, -300, 0), "hw_duct_5in_run": (0, -560, 0),
          "hw_duct_hanger*": (0, -560, 160)}
    zr = P.DUCT_Z_RUN0
    legend = [f"Cut first: 1  Ø{P.HOLE_TOP:.0f} (4-1/2\") through top A + B at {P.DUCT_X_V:.0f} from the left edge, "
              f"{P.DUCT_Y_V:.0f} from the front; 2  Ø{P.HOLE_C:.0f} (5-1/2\") in the RIGHT panel C "
              f"({P.DUCT_Y_V:.0f} from the front edge, {P.DUCT_EXIT[2] - P.Z_PANEL0:.0f} above its bottom edge). "
              "Jigsaw from a 3/8\" start hole, sand smooth, one coat of polyurethane on the cut edges.",
              "3  From the right: slide the 5 in pipe through the panel C hole, crimped end out, flush with the panel. "
              "4  Hang it on 2 strap hangers from the top underside, rising toward the right (1 % = 13 mm).",
              "5  From the top: the 4 -> 5 in increaser on the run's low elbow, then the 4 in drop through the top, "
              "elbow 2 (turned to the back), the short top run and elbow 1 into the PP-HT stub in the cell socket.",
              "Every joint: 3 #8 screws + UL 181 listed foil tape (or UL 181 mastic) all round. The drain screw sits at the bottom of the run right after "
              "the low elbow. Bond the duct to the cell PE with the green wire."]
    picture("step13_exploded.png", "13 · Exhaust duct: cut the holes, fit the duct", solid, duct, ex, ISO, legend,
            labels=False, subtitle="top, right panel and ballast drawn see-through; arrows: where each piece goes",
            extra=clear,
            arrows3d=[((P.DUCT_X_V, P.DUCT_Y_V - 560, zr + 200), (P.DUCT_X_V + 300, P.DUCT_Y_V - 60, zr)),
                      ((900, P.DUCT_Y_V - 560, zr + 10), (900, P.DUCT_Y_V - 40, zr + 8)),
                      ((P.DUCT_X_V - 60, P.DUCT_Y_V - 120, P.H_TOP + 200), (P.DUCT_X_V, P.DUCT_Y_V, P.H_TOP + 60))])
    picture("step13_done.png", "13 · done: the duct inside the stand", solid, duct, {}, (18.0, 9.0),
            [f"4 in over the wing and through the top, 5 in from under the top to the right panel. The run rises "
             f"{P.DUCT_SLOPE:.0%} to the right, so condensate runs back to the drain screw at the low elbow. Inside the "
             f"stand: {P.DUCT_EXIT[0] - P.DUCT_X_V:.0f} mm of run, 3 elbows."], labels=False,
            extra=clear)
    picture("duct_route_right.png", "13 · the exit: right panel C, toward the window", stand, duct, {}, (62.0, 14.0),
            [f"The 5 in pipe ends flush with the right panel at {P.DUCT_EXIT[2]:.0f} mm above the floor, "
             f"{P.DUCT_Y_V:.0f} mm from the front. Everything beyond it is the owner part: 5 in rigid galvanized (or "
             "semi-rigid aluminium), ≤ 2 elbows, ≤ 3 m, backdraft damper, window terminal, rising toward the window."],
            labels=False, ghost_ctx=False)
    if cell_step is None or not cell_step.exists():
        print("no cell.step: duct pictures with the cell skipped")
        return
    cm = cell_meshes(cell_step)
    picture("duct_route_cell.png", "13 · the duct and the cell's wet side", stand, duct, {}, (-58.0, 18.0),
            [f"The Ø110 stub leaves the cell's left wall at {P.SPIGOT[2]:.0f} mm, elbow 1 turns to the front over the "
             f"wing and elbow 2 turns down in front of the drawers ({SUMD['c_drawer']:.0f} mm clear). The wet door's "
             f"lowest edge is {SUMD['door']:.0f} mm above the stub at every angle: full swing, no door stop.",
             "The aqueous tray sits on the wing in front of the drop; the cabinet drawers pull out behind it."],
            labels=False, extra=cm, ghost_ctx=False)


def clearance_plan(cell_step: Path | None = None):
    """CAD top view of the stand (and the cell, if given) inside the owner's 1400 x 840 floor space, with the side
    allowances, swing areas and dimensions drawn on it (numbers from stand_params.py and calc S12)."""
    names = list(parts())
    meshes = []
    for n in names:
        v, f = mesh_of(n)
        meshes.append(R.Mesh(name=n, vertices=v, faces=f, look=look(n)))
    if cell_step is not None and cell_step.exists():
        meshes += cell_meshes(cell_step)
    lo, hi = np.array([-130.0, -560.0, 0.0]), np.array([1530.0, 980.0, 2000.0])
    cam = R.Camera(view="top", azimuth=0.0, elevation=90.0, bounds=(lo, hi), margin=0.02)
    size = (1200, 1120)
    img = R.render(meshes, cam, size=size).convert("RGBA")
    pj = projector(meshes, cam, size)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_b, f_s = font(26, True), font(21)

    def P2(x, y):
        return pj((x, y, 2000.0))

    def poly(pts, fill, outline, w=3):
        d.polygon([P2(*p) for p in pts], fill=fill, outline=outline)
        q = [P2(*p) for p in pts] + [P2(*pts[0])]
        d.line(q, fill=outline, width=w)

    def arc_sector(cx, cy, r, a0, a1, fill, outline):
        pts = [(cx, cy)] + [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                            for a in np.linspace(a0, a1, 40)]
        poly(pts, fill, outline, 2)

    ox, oy = P.OX, P.OY
    wall = ox + 4.0
    # zones
    poly([(wall - 290, oy + 564), (wall, oy + 564), (wall, oy + 801), (wall - 290, oy + 801)],
         (125, 60, 152, 70), (125, 60, 152, 255))                                    # cabinet drawers out
    arc_sector(ox, oy + 820, 276, 180, 270, (21, 101, 192, 55), (21, 101, 192, 255))  # wet door 0-90 deg
    poly([(24, 60), (274, 60), (274, 410), (24, 410)], (230, 81, 0, 60), (230, 81, 0, 255))     # aqueous tray
    # exhaust duct (owner Q8): over the wing (solid in the render) and under the top (dashed centre line)
    run = [P2(P.DUCT_X_V, P.DUCT_Y_V), P2(P.W + 110, P.DUCT_Y_V)]
    n_ = 40
    for k in range(0, n_, 2):
        a_ = np.array(run[0]) + (np.array(run[1]) - np.array(run[0])) * k / n_
        b_ = np.array(run[0]) + (np.array(run[1]) - np.array(run[0])) * (k + 1) / n_
        d.line([tuple(a_), tuple(b_)], fill=(69, 90, 100, 255), width=6)
    poly([(ox + 996, oy + 680), (P.W, oy + 680), (P.W, oy + 760), (ox + 996, oy + 760)],
         (46, 125, 50, 90), (46, 125, 50, 255))                                      # right entries
    for hx, sgn in ((10, 1), (990, -1)):                                            # front doors
        a0, a1 = (-105, 0) if sgn > 0 else (180, 285)
        arc_sector(ox + hx, oy + 4, 468, a0, a1, (46, 125, 50, 40), (46, 125, 50, 200))
    # owner floor space
    q = [P2(0, 0), P2(P.W, 0), P2(P.W, P.D), P2(0, P.D), P2(0, 0)]
    for (x0, y0), (x1, y1) in zip(q, q[1:]):
        n = int(math.hypot(x1 - x0, y1 - y0) // 14)
        for k in range(0, n, 2):
            d.line([(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n),
                    (x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n)], fill=(200, 30, 30, 255), width=4)
    img = Image.alpha_composite(img, ov).convert("RGB")
    dr = ImageDraw.Draw(img)

    def dimline(p0, p1, text, off=(0, 0)):
        a, b = np.array(P2(*p0)), np.array(P2(*p1))
        dr.line([tuple(a), tuple(b)], fill=BLUE, width=3)
        for e in (a, b):
            dr.ellipse([e[0] - 5, e[1] - 5, e[0] + 5, e[1] + 5], fill=BLUE)
        m = (a + b) / 2 + np.array(off)
        tw = dr.textlength(text, font=f_b)
        dr.rectangle([m[0] - tw / 2 - 6, m[1] - 18, m[0] + tw / 2 + 6, m[1] + 18], fill=(255, 255, 255))
        dr.text((m[0] - tw / 2, m[1] - 15), text, fill=BLUE, font=f_b)

    dimline((0, P.D + 60), (P.W, P.D + 60), f"{P.W:.0f} floor space (stand top)")
    dimline((-60, 0), (-60, P.D), f"{P.D:.0f}", off=(0, 0))
    dimline((0, -150), (ox + 0.5, -150), f"left {P.LEFT_ALLOW:.1f}")
    dimline((ox + 996, -150), (P.W, -150), f"right {P.RIGHT_ALLOW:.0f}", off=(0, 40))
    dimline((ox + 0.5, -230), (ox + 996, -230), "cell 995.5")
    lab = [((wall - 145, oy + 600), "drawers 290", (125, 60, 152)), ((wall - 200, oy + 845), "wet door", (21, 101, 192)),
           ((P.DUCT_X_V + 40, P.DUCT_Y_V - 75), "duct", (55, 71, 79)), ((149, 230), "aqueous\ntray", (230, 81, 0)),
           ((P.W - 40, P.DUCT_Y_V + 60), "to the\nwindow", (55, 71, 79)),
           ((ox + 1080, oy + 720), "mains\nair, data", (46, 125, 50)), ((ox + 500, -420), "front doors 105°",
                                                                           (46, 125, 50)),
           ((ox + 500, oy + 425), "MCore cell", INK)]
    for (x, y), t, c in lab:
        px, py = P2(x, y)
        for k, line in enumerate(t.split("\n")):
            tw = dr.textlength(line, font=f_s)
            dr.text((px - tw / 2, py - 12 + 24 * k), line, fill=c, font=f_s)
    out = compose(img, "Top view: the stand in the 1400 x 840 floor space",
                  [f"Red dashed: the owner's floor space (wall at the back). The cell's back is flush with it; the cell "
                   f"front sticks out {P.FRONT_OVERHANG:.1f} mm past the stand front (owner accepted).",
                   f"Left {P.LEFT_ALLOW:.1f} mm: cabinet drawers (290 out), cabinet door, wet door, aqueous tray, "
                   f"exhaust duct. Right {P.RIGHT_ALLOW:.0f} mm: mains plug, air hose, Ethernet bends.",
                   "Exhaust (owner Q8): down through the left wing, across under the top (dashed) and out of the "
                   "right panel toward the window; wet door at full swing (calc S13). Cabinet branch hose: intake "
                   "MCORE-241."], subtitle="numbers in mm, stand frame; feet, casters at any swivel angle, blocks "
                                              "and ballast all inside")
    out.save(IMG / "clearances.png", optimize=True)
    print("wrote clearances.png", out.size)


def level_diagram():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon

    fig, axs = plt.subplots(1, 2, figsize=(12, 5.0))
    F = P.FOOT_HARD
    for ax, parked, ttl in ((axs[0], False, "ROLLING\nsteel feet 5 mm up, on the wheels"),
                            (axs[1], True, "PARKED\nsteel feet down, wheels 3 mm up")):
        lift = P.FOOT_LIFT if parked else 0.0
        fz = 0.0 if parked else 5.0 + lift              # foot base height above the floor
        ax.add_patch(Rectangle((-150, -2), 420, 2, fc="#999"))
        ax.add_patch(Rectangle((-120, 102 + lift), 360, 76, fc="#e6c98f", ec="k"))
        ax.text(60, 145 + lift, "sill M", ha="center", fontsize=14)
        ax.add_patch(Rectangle((-120, 65 + lift), 75, 37, fc="#9e7a4c", ec="k"))
        ax.text(-82, 80 + lift, "N", ha="center", fontsize=13, color="w", weight="bold")
        # steel foot (centre x = -82)
        ax.add_patch(Rectangle((-112, fz), 60, 10, fc="#7a7d82", ec="k"))
        ax.add_patch(Rectangle((-97, fz + 10), 30, F["l3"] - 10, fc="#a9adb3", ec="k"))
        ax.add_patch(Rectangle((-90, fz + F["l3"]), 16, 65 + lift - fz - F["l3"], fc="#c4c7cb", ec="k"))
        ax.add_patch(Rectangle((-94, 52 + lift), 24, 13, fc="#555", ec="k"))
        # caster (centre x = 113 relative: 152.5 from the end)
        cx = 113
        ax.add_patch(Rectangle((cx - 45, 98 + lift), 90, 4, fc="#555"))
        ax.add_patch(Rectangle((cx - 35, 40 + lift), 70, 58, fc="#2b2b2b"))
        ax.add_patch(Circle((cx + 46, 31.5 + lift), 31.5, fc="#ecebe6", ec="k"))
        ax.add_patch(Rectangle((cx - 30, 12 + lift), 60, 10, fc="#111"))
        ax.text(cx + 20, -45, "caster\n(its pad stays up)", ha="center", fontsize=12)
        ax.text(-82, -45, "steel foot\n" + ("on the floor" if parked else "5 mm up"), ha="center", fontsize=12)
        if parked:
            ax.add_patch(FancyArrowPatch((-140, 95), (-140, 15), arrowstyle="-|>", mutation_scale=25, color="#d35400"))
            ax.text(-148, 55, "turn the stud\n(24 mm hex),\nthen lock\nthe jam nut", ha="right", va="center",
                    fontsize=12, color="#d35400")
        ax.set_xlim(-280, 280)
        ax.set_ylim(-75, 200)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(ttl, fontsize=15)
    fig.suptitle("Parked on 4 steel feet (GN 343.2-60-M16, no rubber): no rocking, no creep.\nThe casters only roll.",
                 fontsize=15, x=0.02, ha="left")
    fig.subplots_adjust(top=0.80, bottom=0.02, left=0.01, right=0.99, wspace=0.05)
    fig.savefig(IMG / "caster_levelling.png", dpi=100, metadata={"Software": None})
    plt.close(fig)
    print("wrote caster_levelling.png")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", type=Path)
    ap.add_argument("--only", type=int, nargs="*")
    a = ap.parse_args(argv)
    for sd in steps():
        if a.only and sd["n"] not in a.only:
            continue
        n = sd["n"]
        picture(f"step{n:02d}_exploded.png", f"{n} · {sd['title']}", sd["ctx"], sd["add"], sd["explode"], sd["view"],
                sd["legend"], sd["markers"], subtitle="exploded: orange arrows show where each part goes")
        picture(f"step{n:02d}_done.png", f"{n} · done", sd["ctx"], sd["add"], {}, sd["view"],
                [f"End of step {n}: grey = parts from earlier steps, colour = parts added now."], labels=True)
    if a.only and 13 in a.only and 0 not in a.only:      # --only 13 = the duct step pictures alone
        duct_pictures(a.cell)
    if not a.only or 0 in a.only:          # --only 0 = the overviews, the clearance plan and the caster diagram
        overviews(a.cell)
        duct_pictures(a.cell)
        clearance_plan(a.cell)
        level_diagram()
    return 0


if __name__ == "__main__":
    sys.exit(main())
