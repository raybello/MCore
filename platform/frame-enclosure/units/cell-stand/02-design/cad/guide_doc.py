#!/usr/bin/env python3
"""FRM-STD build guide (MCORE-236): one source, two outputs.

  /Users/raybello/.venvs/mcore-cad/bin/python guide_doc.py            -> ../build-guide.md (images relative)
  /Users/raybello/.venvs/mcore-cad/bin/python guide_doc.py --html SHA -> ../build-guide.plane.html (images at
      https://raw.githubusercontent.com/raybello/MCore/<SHA>/..., for the Plane page "MCore · Build guide · Cell stand")

Numbers come from stand_params.py, the calcs summary and the shopping list, so the guide follows the design.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DESIGN / "calcs"))
import stand_params as P  # noqa: E402
import shopping as SH  # noqa: E402
from drawings import inch, mi  # noqa: E402

REL = "platform/frame-enclosure/units/cell-stand/02-design"
SUM = yaml.safe_load((DESIGN / "calcs" / "summary.yaml").read_text())
TOTAL = sum(l[4] * l[5] for l in SH.LINES)


def plane(n, unit):
    return f"[MCORE-{n}](https://plane.raybello.com/voltpak/browse/MCORE-{n}/) ({unit})"


B: list = []


def h(level, text):
    B.append(("h", level, text))


def p(text):
    B.append(("p", text))


def ul(items):
    B.append(("ul", items))


def ol(items):
    B.append(("ol", items))


def img(name, alt):
    B.append(("img", name, alt))


def table(head, rows):
    B.append(("table", head, rows))


def note(text):
    B.append(("note", text))


# ================================================================================================ content
h(1, "Build guide · MCore cell stand (FRM-STD)")
p(f"Plane: {plane(236, 'FRM-STD')}. The stand is the mobile workbench the MCore cell stands on: a two-layer 3/4 in "
  f"plywood top on a 2x6 / 2x4 spruce frame, three glued plywood shear walls, four steel levelling feet (parked) and four casters (rolling). Top "
  f"{P.W:.0f} x {P.D:.0f} mm (the owner's floor space, wall at the back), **{P.H_TOP:.0f} mm (30 in) high**; the cell deck ends up about "
  f"{P.H_TOP + 186.2:.0f} mm above the floor. About {SUM['m_stand']:.0f} kg + 60 kg ballast. Bought parts "
  f"**{TOTAL:.2f} CAD + HST = {TOTAL * 1.13:.2f} CAD**; what drives it: plywood, hardware, the steel feet, the finish "
  f"and the casters (shopping list). Build time: two weekends (glue needs to set between steps).")
img("stand_with_cell.png", "The cell on its stand")
img("stand_iso.png", "The finished stand")
note("Follow the steps in order. Every part has a letter (A to N) that is the same in the cut list, the drawings and "
     "the pictures. Dimensions are millimetres first, inches in brackets. Positions are always measured from the edge "
     "or end named on the drawing.")

h(2, "0 · Safety")
ul(["**Never lift the loaded cell** (about 160 kg). Put the bare cell frame (FRM-BAS, 32 kg) on the stand with two "
    "people and build the cell up on the stand (step 12).",
    f"**Moving with the cell installed:** only on a smooth flat floor, slope ≤ 2°, no steps or thresholds at all "
    f"(the limit is {SUM['hs_max']:.1f} mm), two people, pushing low (at the lower rail, not the top). A 10 mm threshold tips the stand "
    "before the small wheels climb it (calc S9). Cross thresholds only with the cell removed and the ballast taken out, "
    "over a plywood ramp (1:8 or flatter), pushing low.",
    "**Parked = steel feet down.** Before anyone works on the cell, screw the four steel feet down until the wheels are "
    "off the floor and lock the jam nuts (step 11). Raise the feet only to move the stand.",
    "**Ballast stays in** (60 kg tote, front-left of the shelf) whenever the stand is parked: it keeps every foot "
    "loaded so the stand cannot rock under a person leaning on a corner (calc S2).",
    "Cutting and drilling: safety glasses, hearing protection, N95 dust mask; clamp the work, never hold small parts "
    "by hand at the saw; keep hands out of the blade path; unplug to change bits or blades.",
    "Finishing: oil-based polyurethane is flammable and its rags can self-heat. Ventilate, wear nitrile gloves and an "
    "organic-vapour respirator, lay used rags flat outside to dry before discarding.",
    "Two people for: flipping the sills, standing the frames up, laying the top layers, tipping the finished stand."])

h(2, "1 · Shopping list")
p(f"Prices in CAD before HST, read on 2026-12-15 (Home Depot South Keys, 2056 Bank St, Ottawa, stock shown). "
  f"Full list with links: `{REL}/shopping_list.md`. **Order the casters (vevor.ca) and the steel feet (Elesa Canada, with the kit-1 feet order MCORE-194) first**: online, the longest lead.")
rows = []
for ref, item, store, sku, u, q, basis, link, use, stock in SH.LINES:
    rows.append([ref, f"[{item}]({link})", store, sku, f"{u:.2f}", str(q), f"{u * q:.2f}", use])
rows.append(["", "**Total before tax**", "", "", "", "", f"**{TOTAL:.2f}**", f"with 13 % HST: {TOTAL * 1.13:.2f}"])
table(["Ref", "Item", "Store", "SKU", "Unit $", "Qty", "Ext $", "For"], rows)

h(2, "2 · Tools")
ul(["Circular saw with a fine plywood blade and a straight-edge guide (or track saw); jigsaw (shelf notches)",
    "Drill/driver and impact driver; bits: 1/8\" (pilots), 3/16\" (caster pilots), 1/4\" (lag pilots), "
    "3/8\" x 6\" long (bolt holes through 127 mm), 1\" spade or Forstner (counterbores), "
    "1-1/8\" Forstner (foot pockets, for the Ø25 feet), countersink; T25 star bit (GRK), #2 square bit, 5/16\" hex driver (SD screws)",
    "Socket wrench with 9/16\" (3/8 bolts and lags) and 1/2\" (5/16 lags) sockets; two 24 mm open-end wrenches "
    "(steel feet and jam nuts); 11/16\" and 1-1/8\" bits (foot blocks); hammer or mallet",
    "Clamps: 6 bar or pipe clamps ≥ 600 mm (24\") and 2 ≥ 1500 mm (60\") for squaring the frame",
    "Tape measure, combination square, framing square, 600 mm (24\") spirit level, 1.2 m straight edge, pencil",
    "Glue roller or old card, damp rag; random-orbit sander with 120 / 180 grit; brush or foam roller",
    "PPE: safety glasses, hearing protection, N95, nitrile gloves, organic-vapour respirator for the finish"])

h(2, "3 · Cut list")
p(f"Plywood is 3/4 in spruce, **{P.TP} mm actual**; lumber is SPF, **2x4 = {P.T:.0f} x {P.W4:.0f}, "
  f"2x6 = {P.T:.0f} x {P.W6:.0f} mm actual**. Saw kerf {P.KERF} mm (1/8\") is already allowed for in the diagrams. "
  "Square one end of every board first. Cut identical parts with one stop block.")
crows = []
for pid, name, stock, qty, L, Wd, Tk in P.PARTS:
    src = {"ply": "sheet", "2x4": "2x4 board", "2x6": "2x6 board"}[stock]
    crows.append([f"**{pid}**", name, str(qty), stock if stock != "ply" else "3/4 ply", mi(L), mi(Wd), mi(Tk),
                  f"![](img/part_{pid}.png)" if False else f"drawing {pid}"])
table(["Part", "Name", "Qty", "Stock", "Length mm (in)", "Width mm (in)", "Thick", "Drawing"], crows)
p("Store cuts: the orange **S** lines on the sheet diagrams are the cuts to ask for at the Home Depot panel saw (so the "
  "plywood fits in the car). Make every final cut at home with the guide rail; the store saw is ±3 mm.")
for n in range(1, 5):
    img(f"cut_sheet_{n}.png", f"Cutting diagram, sheet {n}")
img("cut_boards.png", "Cutting diagram for the 2x6 and 2x4 boards")

h(2, "4 · Part drawings (every hole, cut and notch)")
p("All holes are drawn on the face you look at; THROUGH = all the way through; BLIND = to the stated depth (wrap "
  "tape on the bit as a depth flag). Holes for the bolts are drilled through two parts together during assembly "
  "(match drilling), so they always line up: the drawing tells you where to start the bit.")
for pid in ["A", "B", "C", "D", "E", "G", "H", "J", "K", "L", "M", "N"]:
    img(f"part_{pid}.png", f"Drawing, part {pid}")

h(2, "5 · Assembly")
p("Each step: first the exploded picture (orange arrows = where each part goes, blue numbers = fasteners in the "
  "legend), then the finished step (grey = parts from earlier steps). Glue: a thin, even film on both faces, clamp "
  "until a small bead squeezes out, wipe it off with a damp rag, keep the clamps on 1 h, no load for 24 h.")
steps_text = {
    1: f"Square-check: each sill is straight (string line) and both are the same length ({P.Y1 - P.Y0:.1f} mm).",
    2: "With the steel feet screwed down the sills stand still; keep them down while you build.",
    3: "Label the legs FL, FR, BL, BR (front/back, left/right) on their top ends.",
    4: "Check the beam is straight after gluing (straight edge along the top): ±1 mm.",
    5: "Diagonals of each frame (beam top corner to rail bottom corner) equal within 1 mm before drilling. Tighten "
       "the nuts after the glue has set (snug + 1/4 turn; do not crush the wood).",
    6: "The frames now stand on the sills, legs straight up (check with the level on two faces).",
    7: "Diagonals across the top of the frame (front-left to back-right and front-right to back-left) equal ±2 mm "
       "while the panel glue is wet; push the frame square if needed, then drive the screws.",
    8: "The shelf carries the 60 kg ballast at the front-left; it is not a step.",
    9: "Let the glue set overnight before step 10.",
    10: "Do not drill the foot pockets yet.",
}
TITLES = {1: "Glue up the two sills (M)", 2: "Casters, foot blocks (N) and steel feet",
          3: "Glue up the four legs (K + K)", 4: "Glue up the front and back beams (G + H)",
          5: "Bolt the front and back frames", 6: "Frames on the sills, side aprons (J), angles",
          7: "Glue and screw the shear panels (C, D)", 8: "Bottom shelf (E) and ballast",
          9: "Fix the lower top layer (A)", 10: "Glue the upper top layer (B)"}
for n in range(1, 11):
    h(3, f"Step {n} · {TITLES[n]}")
    img(f"step{n:02d}_exploded.png", f"Step {n}, exploded")
    img(f"step{n:02d}_done.png", f"Step {n}, done")
    p(steps_text[n])

h(3, "Step 11 · Finish, level and lock")
img("caster_levelling.png", "Steel foot and caster: rolling and parked")
ol(["Sand the top 120 then 180 grit, fill the screw holes in B, ease all edges. Vacuum.",
    "Polyurethane, 3 coats, on **every face and edge of the top**, both shear panels, the back panel and the shelf "
    "(the underside of the top and the frame need 1 coat). Light sanding (220) between coats, 24 h between coats. "
    "This is the spill seal (R11): the top has no lip or groove, so a spill runs off the edge instead of pooling under "
    "the cell. Wipe solvent (acetone) spills at once; the PP aqueous tray on the left wing is the containment for the "
    "DI water and rinse bottles.",
    f"Roll the stand to its place in the {P.W:.0f} x {P.D:.0f} floor space: back edge against the wall line, the "
    f"{P.LEFT_ALLOW:.0f} mm left wing on the extraction-duct side, the front clear for the doors (top view below).",
    "Floor: the stand is designed for a **concrete floor** (calc S8). On a wood floor, put it over a joist line and "
    "check the tap test before the cell goes on.",
    "Put the ballast tote in place (step 8). Turn each steel foot down with the 24 mm wrench on its stud until the base "
    "touches the floor, then keep turning each one in turn until all four wheels are just off the floor (a sheet of "
    "paper slides under every wheel, ≈ 3 mm). The casters' own rubber pads stay up.",
    "Put the 600 mm spirit level on the top along the front edge, the back edge and both sides. Turn the low corner's "
    "foot down (or the high one up) a quarter turn at a time until the bubble is centred in all four positions. Then "
    "put the level across both diagonals.",
    "Rock test at each corner: push hard down and sideways; no movement, no click. If one corner is light, turn its "
    "foot down a quarter turn. Then hold each stud with one 24 mm wrench and tighten its jam nut up against the block "
    "with the other.",
    "Write the date on the underside of the top. Re-check level after the cell frame is on (step 12) and after 1 week."])
img("clearances.png", "What must stay clear around the stand")

h(3, "Step 12 · Place the cell frame and drill the foot pockets")
img("step12_place_cell.png", "The cell frame drops into the four foot pockets")
ol(["Two people put the **bare FRM-BAS frame** (32 kg, no deck stations, no enclosure panels) on the top: its left "
    f"edge {P.OX:.0f} mm from the stand's left edge, its back edge {P.D - P.OY - 850:.0f} mm in front of the stand's back "
    f"edge (so the finished enclosure ends flush with the back, and its front {P.FRONT_OVERHANG:.1f} mm past the front "
    f"edge). The front feet then sit {P.FEET[0][1]:.0f} mm from the front edge over the front beam, the back feet "
    f"{P.D - P.FEET[2][1]:.0f} mm from the back edge over the back beam.",
    "Trace around each foot with a sharp pencil. Lift the frame off.",
    f"Measure a foot pad. At each traced circle drill a **Forstner pocket 3-5 mm larger than the pad, "
    f"{P.POCKET_DEPTH:.0f} mm deep** (flat bottom), centred on the circle: 1-1/8\" for the Ø25 Ganter GN 343.2 feet "
    "on order, 1-3/4\" if the frame has Ø40 Elesa feet (nominal centres: drawing B). Seal the pockets with one coat "
    "of polyurethane.",
    "Put the frame back: each foot drops into its pocket and the frame cannot slide. Raise each foot 3 mm (about 3 "
    "turns of the M6 stem on the 1 mm pitch) so the enclosure skirt keeps its 3 mm gap above the top; then level the "
    "deck to FRM-BAS-R03 with the feet (FRM-BAS build plan).",
    "Build the cell up on the stand (FRM-BAS / FRM-ENC build plans)."])
note("**WARNING · while the frame and enclosure go on.** Until the stations are installed, keep the steel feet down "
     "and locked and the ballast in, and do not push, pull or lean on the enclosure top. With only the frame and "
     "enclosure on, the top-heavy cell is easier to tip (calc S9, factor 2.03 instead of 3.20 with the stations). "
     "Project Manager rule, design review round 1.")
p("**Front doors:** they swing out to 105° about vertical hinges, so their lowest edge stays **201 mm above the stand "
  "top** at every angle (measured in the FRM-ENC CAD, calc S9b). The stand has no front ledge: the cell front sticks out "
  f"{P.FRONT_OVERHANG:.1f} mm past the stand front edge (owner accepted). The wet-side door's lowest edge is 341 mm above the left wing: keep the aqueous tray and its bottles lower "
  "than 330 mm where it swings (y 542-818 of the cell).")

h(2, "6 · Checks when finished")
table(["Check", "How", "Pass"],
      [["Top height", "tape from floor to top surface, 4 corners", f"{P.H_TOP:.0f} to {P.H_TOP + 15:.0f} mm"],
       ["Level", "600 mm spirit level, 4 edges + 2 diagonals", "bubble centred"],
       ["No rocking", "push hard on each corner, then sideways at the top; all 4 wheels off the floor", "no visible "
        "movement or click"],
       ["Square", "top diagonals", "equal ±2 mm"],
       ["Stiffness (R06)", "tap test: phone vibration app on the cell deck, knock the stand top sideways", "lowest "
        f"peak ≥ 18 Hz (calc {SUM['f_low']:.0f} Hz)"],
       ["Beam sag (R05)", "straight edge over the front and back beam with the cell frame on", "< 1 mm"]])

h(2, "7 · Design numbers (from the calcs)")
table(["Item", "Value", "Requirement"],
      [["Beam deflection under the cell feet", f"{SUM['w_feet']:.2f} mm", "≤ 1 mm"],
       ["Beam bending, factor on CSA strength", f"{SUM['bend_fac']:.1f}", "≥ 2"],
       ["Bolted joints, factor on yield", f"{SUM['bolt_fac']:.1f}", "≥ 2"],
       ["Worst foot load (design) x 2", f"{2 * SUM['rpark']:.0f} kg", "≤ 714 kg steel foot rating (7 kN)"],
       ["Smallest foot load, person + 50 kg on any corner", f"{SUM['rmin']:.1f} kg", "≥ 20 kg (no rocking)"],
       ["Lowest natural frequency", f"{SUM['f_low']:.1f} Hz", "≥ 22.5 Hz (1.25 x 18)"],
       ["Tipping, 200 N at the enclosure top", f"factor {SUM['tip_f']:.2f}, tip angle {SUM['tip_ang']:.0f}°",
        "≥ 1.5, ≥ 10°"],
       ["Door clearance above the top", "201 mm at every angle", "> 0"],
       ["Stand mass", f"{SUM['m_stand']:.0f} kg (+ 60 kg ballast)", "≤ 110 kg"]])
p(f"Full calculations: `{REL}/calcs/stand_calcs_output.md`. Design: `{REL}/design.md`. CAD: "
  f"`{REL}/cad/stand_cad.py` (STEP and GLB in `cad/export/`).")


# ================================================================================================ writers
def inline_md(t):
    return t


def inline_html(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def to_md():
    out = []
    for b in B:
        k = b[0]
        if k == "h":
            out += ["#" * b[1] + " " + b[2], ""]
        elif k == "p":
            out += [b[1], ""]
        elif k == "note":
            out += ["> " + b[1], ""]
        elif k == "ul":
            out += [f"* {x}" for x in b[1]] + [""]
        elif k == "ol":
            out += [f"{i + 1}. {x}" for i, x in enumerate(b[1])] + [""]
        elif k == "img":
            out += [f"![{b[2]}](img/{b[1]})", ""]
        elif k == "table":
            out += ["| " + " | ".join(b[1]) + " |", "|" + "---|" * len(b[1])]
            out += ["| " + " | ".join(r) + " |" for r in b[2]] + [""]
    return "\n".join(out)


def to_html(sha):
    base = f"https://raw.githubusercontent.com/raybello/MCore/{sha}/{REL}/img/"
    out = []
    for b in B:
        k = b[0]
        if k == "h":
            lv = min(b[1], 3)
            out.append(f"<h{lv}>{inline_html(b[2])}</h{lv}>")
        elif k == "p":
            out.append(f"<p>{inline_html(b[1])}</p>")
        elif k == "note":
            out.append(f"<blockquote><p>{inline_html(b[1])}</p></blockquote>")
        elif k == "ul":
            out.append("<ul>" + "".join(f"<li><p>{inline_html(x)}</p></li>" for x in b[1]) + "</ul>")
        elif k == "ol":
            out.append("<ol>" + "".join(f"<li><p>{inline_html(x)}</p></li>" for x in b[1]) + "</ol>")
        elif k == "img":
            out.append(f'<p><img src="{base}{b[1]}" alt="{html.escape(b[2])}"></p><p><em>{html.escape(b[2])}</em></p>')
        elif k == "table":
            rows = "".join("<tr>" + "".join(f"<td><p>{inline_html(c)}</p></td>" for c in r) + "</tr>" for r in b[2])
            head = "<tr>" + "".join(f"<th><p>{inline_html(c)}</p></th>" for c in b[1]) + "</tr>"
            out.append(f"<table><tbody>{head}{rows}</tbody></table>")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", metavar="SHA")
    ap.add_argument("--out", help="HTML output path (default ../build-guide.plane.html; not committed)")
    a = ap.parse_args(argv)
    if a.html:
        out = Path(a.out) if a.out else DESIGN / "build-guide.plane.html"
        out.write_text(to_html(a.html))
        print("wrote build-guide.plane.html")
    else:
        md = to_md()
        md = md.replace(f"Plane: {plane(236, 'FRM-STD')}.", f"Plane: {plane(236, 'FRM-STD')}. Generated by "
                        "`cad/guide_doc.py` from the design numbers; do not edit by hand.", 1)
        (DESIGN / "build-guide.md").write_text(md + "\n")
        print("wrote build-guide.md")


if __name__ == "__main__":
    main()
