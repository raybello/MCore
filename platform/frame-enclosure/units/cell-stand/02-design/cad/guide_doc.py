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
p(f"Plane: {plane(236, 'FRM-STD')}. The stand is the mobile workbench the MCore cell stands on: a machined 2 mm aluminium face over a bonded 35 mm "
  f"plywood top on a 2x6 / 2x4 spruce frame, three glued plywood shear walls, four steel levelling feet (parked) and four casters (rolling). Top "
  f"{P.W:.0f} x {P.D:.0f} mm (the owner's floor space, wall at the back), **{P.H_TOP:.0f} mm (30 in) high**; the cell deck ends up about "
  f"{P.H_TOP + 186.2:.0f} mm above the floor. About 109 kg + 60 kg ballast. Bought parts "
  f"**{TOTAL:.2f} CAD + HST = {TOTAL * 1.13:.2f} CAD**; what drives it: plywood, hardware, the steel feet, the finish "
  f"and the casters (shopping list). The WET exhaust duct runs through the stand: down through the left wing, across "
  f"under the top and out of the right side toward the window (owner decision Q8, step 13). Build time: two weekends "
  f"(glue needs to set between steps).")
img("stand_with_cell.png", "The cell on its stand")
img("stand_iso.png", "The finished stand")
note("Follow the steps in order. Every part has a letter (A to R) that is the same in the cut list, the drawings and "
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
  f"Full list with links: `{REL}/shopping_list.md`. **Confirm the metal top, casters and steel stand feet before purchase**: online, the longest lead.")
rows = []
for ref, item, store, sku, u, q, basis, link, use, stock in SH.LINES:
    rows.append([ref, f"[{item}]({link})", store, sku, f"{u:.2f}", str(q), f"{u * q:.2f}", use])
rows.append(["", "**Total before tax**", "", "", "", "", f"**{TOTAL:.2f}**", f"with 13 % HST: {TOTAL * 1.13:.2f}"])
table(["Ref", "Item", "Store", "SKU", "Unit $", "Qty", "Ext $", "For"], rows)
SITE_TOT = sum(l[4] * l[5] for l in SH.SITE if l[0] != "W1a")
p("**Owner part: the site exhaust run from the stand's right panel to the window** (not in the stand cost; PM decision "
  "2026-12-15). It is specified here so it can be bought in the same trip: **5 in rigid galvanized** (or semi-rigid "
  "aluminium, W1a), every joint with 3 screws plus UL 181 listed tape (S33) or mastic, **at most 2 elbows and 3 m**, an "
  "online **backdraft damper** (W3) and a "
  "**window terminal** (W4: a 5 in wall hood with damper, mounted in a plywood window insert panel), rising toward "
  "the window. The WET-EXH fan sits in this run.")
srows = [[ref, f"[{item}]({link})", store, sku, f"{u:.2f}", str(q), f"{u * q:.2f}", use]
         for ref, item, store, sku, u, q, basis, link, use, stock in SH.SITE]
srows.append(["", "**Owner part, before tax** (W1-W6, rigid)", "", "", "", "", f"**{SITE_TOT:.2f}**",
              f"with 13 % HST: {SITE_TOT * 1.13:.2f}"])
table(["Ref", "Item", "Store", "SKU", "Unit $", "Qty", "Ext $", "For"], srows)

h(2, "2 · Tools")
ul(["Circular saw with a fine plywood blade and a straight-edge guide (or track saw); jigsaw (shelf notches, duct "
    "cutouts)",
    "Duct work: aviation (tin) snips, a 1/4\" hex nut driver for the #8 screws, a marker; gloves (sheet-metal edges)",
    "Drill/driver and impact driver; bits: 1/8\" (pilots), 3/16\" (caster pilots), 1/4\" (lag pilots), "
    "3/8\" x 6\" long (bolt holes through 127 mm), 1\" spade or Forstner (counterbores), "
    "router sled, hex broach or sharp chisel, low-range torque driver, countersink; T25 star bit (GRK), #2 square bit, 5/16\" hex driver (SD screws)",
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
for pid in ["A", "B", "C", "D", "E", "G", "H", "J", "K", "L", "M", "N", "P", "Q", "R"]:
    img(f"part_{pid}.png", f"Drawing, part {pid}")
img("duct_cutouts.png", "Exhaust duct cutouts (top A + B, right panel C) and the route through the stand")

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
    8: "The shelf carries the 60 kg ballast at the front-left; it is not a step. The space behind the bags is where "
       "the exhaust duct runs (step 13): keep it free.",
    9: "Let the glue set overnight before step 10. Do not cut the duct hole yet (step 13).",
    10: "Finish the backing to 35 mm including its bond film. Keep all screw heads below the final face.",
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
    f"{P.LEFT_ALLOW:.0f} mm left wing on the WET side, the right side toward the window (the exhaust duct leaves there, "
    "step 13), the front clear for the doors (top view below).",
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

h(3, "Step 12 · Fit the machined metal top")
img("metal-top.png", "S18 plate, 12 cell anchors and the independent PE connection")
p("Order the [plate drawing](cad/metal-top.dxf) at 1:1 in mm. Use cut-to-size 6061-T6, 1400 × 840 × 2. The sheet exceeds the Carvera travel. Check both diagonals and the duct opening against the dry fit. Use the aluminium as the upper surface. Keep the finished A + B backing including film at 35 mm, so the top remains 762 mm on wheels.")
h(4, "If your bench is already built")
p("Unload and isolate the bench. Remove the duct stub. Plug any obsolete recesses flush and locate all screw heads. Remove or lower them before using a router sled to skim the backing. Check thickness across the top. Keep the original structure and outline. Re-seal all exposed wood.")
img("../../enclosure/04-build/img/plate.png", "Thirteen upward M6 bolts in the plate before the frame goes on")
p("Use drawing B after bonding the backing. With a guided flat-bottom cutter bore twelve Ø20 seats 30 deep from the upper face. Leave 5 mm intact. Bond in flush 6061 cylinders with centred hex pockets 10.6 across flats × 5 deep facing up. Only the PE pocket goes directly into the wood. Seat thirteen M6 × 20 A2 hex bolts from below the plate with the heads captured against rotation. Dry-fit first. Bond over the sealed backing with a compatible structural film, clamp flat per the film data sheet and seal the perimeter. Keep the outlet open. Verify flatness within 0.30 mm peak-to-valley, full backing contact and no exposed fluid traps. Leave the PE terminal free.")
img("../../enclosure/04-build/img/level.png", "Shimmed frame on the completed metal bench")
p("Follow the [frame guide](../../enclosure/04-build/frame-guide.md) for shimming, the 1.2 N·m M6 tightening sequence and the dedicated PE test. Recheck the deck before loading.")

note("**WARNING · while the frame and enclosure go on.** Until the stations are installed, keep the steel feet down "
     "and locked and the ballast in, and do not push, pull or lean on the enclosure top. With only the frame and "
     f"enclosure on, the top-heavy cell is easier to tip (calc S9, factor {SUM['tip_build']:.2f} instead of "
     f"{SUM['tip_f']:.2f} with the stations). "
     "Project Manager rule, design review round 1.")
p("**Front doors:** they swing out to 105° about vertical hinges, so their lowest edge stays **201 mm above the stand "
  "top** at every angle (measured in the FRM-ENC CAD, calc S9b). The stand has no front ledge: the cell front sticks out "
  f"{P.FRONT_OVERHANG:.1f} mm past the stand front edge (owner accepted). The wet-side door's lowest edge is 341 mm above the left wing: keep the aqueous tray and its bottles lower "
  "than 330 mm where it swings (y 542-818 of the cell).")

h(3, "Step 13 · Exhaust duct: down through the left wing, out to the right")
p("Owner decision Q8 (2026-12-15): the WET exhaust goes **down, then out to the right toward the window**; the wet door "
  "keeps its **full swing, no door stop**. Inside the stand it is 4 in galvanized over the wing and through the top, "
  f"then 5 in from a 4 -> 5 in increaser under the top to the right panel (PM decision: the 5 in keeps the fan margin). "
  "Do this step when the cell's WET-EXH spigot is in place (FRM-ENC / WET-EXH build plans).")
img("duct_cutouts.png", "Cutouts (dimensioned) and the route, section at the duct")
img("step13_exploded.png", "Step 13, exploded")
img("step13_done.png", "Step 13, done (top, right panel and ballast see-through)")
img("duct_route_cell.png", "The duct at the cell's wet side: wet door at full swing")
img("duct_route_right.png", "The exit in the right panel, toward the window")
ol([f"**Top cutout:** mark the centre {P.DUCT_X_V:.0f} mm from the left edge and {P.DUCT_Y_V:.0f} mm from the front "
    f"edge; check with a square that it is {P.DUCT_X_V - P.X_J_L[1]:.0f} mm inside the side apron J line. Draw a "
    f"Ø{P.HOLE_TOP:.1f} (4-1/2\") circle, drill a 3/8\" start hole inside the line, jigsaw through **both layers A + B** "
    "in one cut, sand to the line. Seal the cut edge with polyurethane.",
    f"**Right panel hole:** on the right panel C, centre {P.DUCT_Y_V:.0f} mm from the front edge and "
    f"{P.DUCT_EXIT[2] - P.Z_PANEL0:.0f} mm above its bottom edge ({P.DUCT_EXIT[2]:.0f} mm above the floor), "
    f"Ø{P.HOLE_C:.1f} (5-1/2\"); it sits in the open bay, {P.Z_APRON0 - P.DUCT_EXIT[2] - P.HOLE_C / 2:.0f} mm below the "
    "side apron J. Same jigsaw method; seal the edge. Do not cut any other part of the panel.",
    "**Run:** cut the 5 in x 60 in pipe to "
    f"{P.W - (P.DUCT_X_V + P.DUCT_D5) + 30:.0f} mm (snips; plain end cut, crimped end kept). From the right, push it "
    "through the panel hole, crimped end out and flush with the panel face. Fit the 5 in elbow (low elbow 3, turned "
    "up) on its left end. Hang the run on 2 straps of galvanized strapping screwed to the top underside at "
    f"x 600 and 1100 mm: the left end {P.DUCT_Z_RUN0:.0f} mm (centre) above the floor, the exit "
    f"{P.DUCT_EXIT[2]:.0f} mm, i.e. **rising {P.DUCT_SLOPE:.0%} to the right** (check with the level: bubble just "
    "off centre toward the left).",
    f"**Drop and increaser:** the 4 -> 5 in increaser on the low elbow, directly under the top cutout; the 4 in pipe "
    "(cut to fit) through the cutout into the increaser; hang the increaser from the top underside with a strap.",
    f"**Over the wing:** elbow 2 on the drop, turned to the back; a short 4 in piece; elbow 1 turned toward the cell. "
    f"Push the plain end of elbow 1 30 mm into the Ø110 PP-HT stub ({P.STUB_L:.0f} mm, cut from the WET-EXH pipe) that "
    "sits in the cell's socket. Adjust the elbows' swivel joints so every horizontal piece falls toward the drop.",
    "**Seal and screw:** this duct carries solvent vapour, so every joint gets **3 #8 x 1/2\" self-drilling screws plus "
    "a listed sealant**: a full wrap of UL 181A-P / 181B-FX aluminium foil tape (3M 3340, S33), or UL 181 listed duct "
    "mastic brushed over the joint. Never unlisted foil tape or cloth duct tape. At the PP-HT stub the 3 screws go "
    "through the stub into the elbow's collar, then two wraps of the listed tape. Clean the metal (dry, no oil) before "
    "taping and rub the tape down hard.",
    f"**Drain point:** drive one #8 screw with a turn of the listed tape into the bottom of the run {P.DRAIN_X - P.DUCT_X_V:.0f} "
    "mm right of the drop (the low point). At the monthly check, back it out over a cup; condensate drains here.",
    "**Bond to earth (ICD-07):** green 10 AWG wire with ring terminals from a #8 screw on the run (near the exit) to the "
    "cell's PE stud. Metal duct parts are bonded to PE; no PVC or ABS anywhere in the exhaust path.",
    f"**Check:** the wet door opens fully over the stub ({SUM['duct_door']:.0f} mm clear); the cabinet drawers pull out "
    f"past the drop; the aqueous tray sits on the wing in front of the drop (x 24-274, y 60-410 from the left / front "
    "edges); the ballast is in."])
note("**Weigh the stand.** Use calibrated load pads under all four feet. Subtract the separately weighed ballast and cell. Include the duct and all installed wiring. Total plus instrument uncertainty must be ≤110 kg. Above the 109.615 kg estimate allow at most 75 g fasteners, 150 g sealant and finish, 80 g wiring, 20 g labels and 60 g weighing allowance.")
note(f"**Owner part (the site run).** From the stand's right panel to the window: **5 in rigid galvanized** (or "
     "semi-rigid aluminium), every joint with 3 screws plus UL 181 listed tape or mastic, **at most 2 elbows and 3 m**, "
     "a **backdraft damper** ([Vortex 5 in, online](https://www.homedepot.ca/product/1001690360), flap hinge on top) "
     "and a **window terminal** (wall hood through a window insert panel), rising toward the window so condensate "
     "runs back to the stand's drain point; the WET-EXH fan sits in this run (4 in, with a 5 -> 4 in reducer each "
     f"side). Worst case (dirty filter, fan at full speed, 2 elbows, 3 m, damper, terminal) the fan leaves "
     f"**{SUM['duct_margin']:.1f} Pa more suction than WET-EXH needs** at 148 m³/h (calc S13). The WET-EXH airflow "
     "switch and the WET permit refuse chemistry if the flow is low, so a poor site run fails safe, but the run must "
     "still meet this spec. Parts and prices: shopping list, owner part.")

h(2, "6 · Checks when finished")
table(["Check", "How", "Pass"],
      [["Top height", "tape from floor to top surface, 4 corners", f"{P.H_TOP:.0f} to {P.H_TOP + 15:.0f} mm"],
       ["Level", "600 mm spirit level, 4 edges + 2 diagonals", "bubble centred"],
       ["No rocking", "push hard on each corner, then sideways at the top; all 4 wheels off the floor", "no visible "
        "movement or click"],
       ["Square", "top diagonals", "equal ±2 mm"],
       ["Stiffness (R06)", "tap test: phone vibration app on the cell deck, knock the stand top sideways", "lowest "
        f"peak ≥ 18 Hz (calc {SUM['f_low']:.0f} Hz)"],
       ["Beam sag (R05)", "straight edge over the front and back beam with the cell frame on", "< 1 mm"],
       ["Exhaust airflow", "WET-EXH airflow switch / WET permit at start-up (WET-EXH commissioning)",
        "permit given at the design flow"],
       ["Duct slope", "level on the run under the top", "rises toward the right exit"]])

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
       ["Exhaust duct: suction above the WET-EXH need at 148 m³/h (worst case)",
        f"{SUM['duct_margin']:.1f} Pa", "≥ 15 Pa"],
       ["Wet door over the exhaust duct", f"{SUM['duct_door']:.0f} mm at every angle (full swing)", "> 0"],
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
            path = b[1] if b[1].startswith("../") else "img/" + b[1]
            out += [f"![{b[2]}]({path})", ""]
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
            out.append(f'<p><img src="{base}{b[1]}" alt="{html.escape(b[2])}" width="100%" height="auto" alignment="center"></p><p><em>{html.escape(b[2])}</em></p>')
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
