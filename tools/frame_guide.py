"""Build the 2020 retrofit and render the frame manual from the two unit STEP files."""

from dataclasses import replace
import sys
import numpy as np
from pathlib import Path
import yaml
import render as R
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / "platform/frame-enclosure/units"
B = UNITS / "base-frame"
E = UNITS / "enclosure"
SYS = yaml.safe_load((ROOT / "00-program/layout/placements.yaml").read_text())["units"]
sys.path[:0] = [str(B / "04-build/calcs"), str(B / "02-design/cad")]
from grid2020 import SUPPORTS, BASE, CAGE, remainder
import layout as L

OUT = E / "04-build"
IMG = OUT / "img"


def export(folder):
    return (
        folder
        / "02-design/cad/export"
        / ("FRM-BAS.step" if folder == B else "FRM-ENC.step")
    )


def build():
    import cadquery as cq

    a = cq.Assembly(name="FRM-BAS")

    def box(name, x, y, z, w, d, h):
        part = cq.Workplane("XY").box(w, d, h).translate((x, y, z + h / 2))
        if name.startswith(("arm_", "ymem_500")):
            for bx, by in L.PED_FRAME_BOLTS:
                if abs(bx-x) < w/2 and abs(by-y) < d/2:
                    part = part.cut(cq.Workplane("XY").circle(3.3).extrude(h).translate((bx,by,z)))
        a.add(part, name=name)

    for name, axis, p, lo, hi in L.TOP_MEMBERS:
        if axis == "y":
            box(name, p, 425, 159.83, 20, 790, 20)
        elif name.startswith("arm"):
            box(name, (lo + hi) / 2, p, 159.83, 230, 20, 20)
        else:
            box(name, 500, p, 159.83, 1000, 20, 20)
    for index, (x, y) in enumerate(L.PED_FRAME_BOLTS):
        pad = cq.Workplane("XY").rect(22,16).circle(3.3).extrude(6)
        if x == 500:
            pad = pad.rotate((0,0,0),(0,0,1),90)
        a.add(pad.translate((x,y,153.83)), name=f"backer_{index}")
    # 18 square clevis foot. Bottom window accepts the M6 nut and washer.
    shoe = cq.Workplane("XY").box(18, 18, 29, centered=(True, True, False))
    window = (
        cq.Workplane("XY").box(14, 24, 12).edges("|Y").fillet(1).translate((0, 0, 15))
    )
    shoe = shoe.cut(window).cut(cq.Workplane("XY").circle(4.25).extrude(9))
    shoe = shoe.cut(cq.Workplane("XY").circle(2.55).extrude(8).translate((0, 0, 21)))
    shim = cq.Workplane("XY").rect(18, 18).circle(4.25).extrude(0.83)
    cq.exporters.export(shoe, str(B / "04-build/mill/foot2020.step"))
    for i, ((x, y), (u, v)) in enumerate(SUPPORTS, 1):
        assert (x, y) == (u, v)
        box(f"leg_{i}", x, y, 29.83, 20, 20, 130)
        # Offset-bored fitted bush locks the shank after float alignment.
        bush = cq.Workplane("XY").circle(4.25).circle(3.025).extrude(8.9)
        a.add(bush, name=f"locating_bush_{i}", loc=cq.Location(cq.Vector(x, y, 0.83)))
        a.add(shoe, name=f"foot_{i}", loc=cq.Location(cq.Vector(x, y, 0.83)))
        a.add(shim, name=f"shim_{i}", loc=cq.Location(cq.Vector(x, y, 0)))
    # Preserve ADR-0024 services when reusing the earlier pitch/hold-down algorithm.
    slots, zones = L.PASS_THROUGHS, L.ZONES
    anchors = lambda layout: {(h.x, h.y) for h in layout.holes if h.kind == "perim"}
    original = anchors(L.deck_layout())
    sys.path.insert(0, str(B / "04-build/sendcutsend"))
    import deck_rev_b as rev

    L.PASS_THROUGHS, L.ZONES = slots, zones
    L._deck_layout = lambda: rev.deck_layout_b(extra_rail=135)
    layout = L.deck_layout()
    assert anchors(layout) == original and len(original) == 38
    print("Hold downs", sum(h.kind == "hold" for h in layout.holes), flush=True)
    rev.BD.HERE = B / "04-build/sendcutsend"
    for plate in (1, 2):
        rev.BD.write_plate_dxf(plate, suffix="_2020")
        x0, holes, openings = rev.BD.plate_features(plate)
        shape = cq.Workplane("XY").box(500, 850, L.T_DECK, centered=False)
        for dia in sorted({h.d for h in holes}):
            pts = [(h.x - x0, h.y) for h in holes if h.d == dia]
            shape = (
                shape.faces(">Z")
                .workplane(origin=(0, 0, L.T_DECK))
                .pushPoints(pts)
                .hole(dia)
            )
        for slot in openings:
            shape = shape.cut(
                cq.Workplane("XY")
                .center(slot.cx - x0, slot.cy)
                .slot2D(slot.length, slot.width)
                .extrude(L.T_DECK)
            )
        for n in layout.notches:
            shape = shape.cut(
                cq.Workplane("XY")
                .center(n.x - x0, n.y)
                .circle(n.d / 2)
                .extrude(L.T_DECK)
            )
        a.add(
            shape,
            name=f"deck_plate_{plate}",
            loc=cq.Location(cq.Vector(x0, 0, L.Z_GRID_TOP)),
        )
    # Four offcut infill strips keep the skirt closed below the shallower grid.
    for y in (7, 843):
        box(f"infill_y{y}", 500, y, 139.83, 992, 6, 20)
    for x in (7, 993):
        box(f"infill_x{x}", x, 425, 139.83, 6, 830, 20)
    for name, xyz in [
        ("arm_pedestal", (L.PED_X0, L.PED_Y0, L.Z_DECK_TOP)),
    ]:
        a.add(
            cq.importers.importStep(str(B / "02-design/cad/step" / f"{name}.step")),
            name=name,
            loc=cq.Location(cq.Vector(*xyz)),
        )
    a.save(str(export(B)))


def meshes(folder):
    unit = export(folder).stem
    t = SYS[unit]
    return R.meshes_from_parts(
        R.read_step(export(folder)),
        unit,
        R.Materials(),
        R.transform(t["position"], t.get("rotation", [0] * 3)),
    )


def clear_panel_edges(meshes):
    """Tint the actual cut faces, including the vent and filter openings."""
    for mesh in meshes:
        if not mesh.name.endswith("_solid5"):
            yield mesh
            continue
        # Planar sheets have constant thickness. Only the rim triangles
        # connect both broad faces, even at the curved vent wall.
        axis = np.ptp(mesh.vertices, axis=0).argmin()
        rim = np.ptp(mesh.vertices[mesh.faces, axis], axis=1) > 1e-5
        yield replace(mesh, faces=mesh.faces[~rim])
        edge = replace(mesh.look, colour=R.hex_rgb("#5596B1"), opacity=0.65)
        yield replace(mesh, name=mesh.name + "_rim", faces=mesh.faces[rim], look=edge)


def cuts(rows, key):
    im = Image.new("RGB", (1330, 110 + 46 * len(rows)), "#f6f8fa")
    d = ImageDraw.Draw(im)

    def label(x, y, s, color="#162d42"):
        d.text((x, y), s, font=R._font(18), fill=color)

    label(
        22,
        15,
        "Bar          Finished lengths (mm)     /     3 mm saw cuts in orange                                      Offcut (mm)",
    )
    for i, row in enumerate(rows, 1):
        y = 20 + 46 * i
        label(25, y + 6, str(i))
        x = 100
        d.rectangle((x, y, x + 1000, y + 34), fill="#ced9e2")
        for j, n in enumerate(row):
            d.rectangle((x, y, x + n - 1, y + 34), fill=["#145975", "#16776f"][j % 2])
            label(x + 12, y + 6, f"{n:g}", "white")
            x += n
            if n != 1000:
                d.rectangle((x, y, x + 2, y + 34), fill="#e37430")
                x += 3
        assert remainder(row) >= 0
        label(1140, y + 6, f"{remainder(row):.2f}")
    label(
        22,
        y + 52,
        f"{len(rows)} bars    /    Total offcut {sum(map(remainder, rows)):.2f} mm",
    )
    im.save(IMG / f"{key}-cuts.png")


def metal_top():
    import ezdxf

    cad = UNITS / "cell-stand/02-design/cad"
    sys.path.insert(0, str(cad))
    import stand_params as P

    doc = ezdxf.new("R2010")
    doc.units = 4
    ms = doc.modelspace()
    ms.add_lwpolyline([(0, 0), (P.W, 0), (P.W, P.D), (0, P.D)], close=True)
    im = Image.new("RGB", (1640, 1120), "white")
    d = ImageDraw.Draw(im)

    def label(x, y, t, size=19):
        d.text((x, y), t, font=R._font(size), fill="#14354b")

    label(
        60,
        18,
        "S18    /    6061-T6     1400 × 840 × 2 mm     /     TOP VIEW     /     Front left datum (0, 0)",
        25,
    )
    label(
        60,
        65,
        "13 × Ø6.6 +0.1/0 through   •   centres ±0.10 per axis   •   outline ±0.5   •   installed flatness 0.30 mm P–V",
    )
    d.rectangle((120, 140, 1520, 980), fill="#edf4f7", outline="#284559", width=3)
    for u in sorted({x for x, y in P.FEET}):
        d.line((120 + u, 140, 120 + u, 980), "#b9d0df", 2)
    for v in sorted({y for x, y in P.FEET}):
        d.line((120, 980 - v, 1520, 980 - v), "#b9d0df", 2)
    for i, (u, v) in enumerate([*P.FEET, P.PE_POINT], 1):
        ms.add_circle((u, v), P.BOLT_DIA / 2)
        x, y = u + 120, 980 - v
        d.ellipse(
            (x - 8, y - 8, x + 8, y + 8), fill="#097267" if i <= 12 else "#dc651f"
        )
        label(
            x - 49,
            y + (18 if v > 700 else -44),
            f"{i if i <= 12 else 'PE'}  {u:g},{v:g}",
            16,
        )
    ms.add_circle((P.DUCT_X_V, P.DUCT_Y_V), P.HOLE_TOP / 2)
    x, y = 120 + P.DUCT_X_V, 980 - P.DUCT_Y_V
    d.ellipse(
        (x - 57, y - 57, x + 57, y + 57), fill="white", outline="#14354b", width=3
    )
    label(x - 59, y + 63, f"Ø{P.HOLE_TOP:g} duct", 17)
    label(x - 59, y + 85, f"{P.DUCT_X_V:g}, {P.DUCT_Y_V:g}", 17)
    label(
        120,
        1000,
        "(0,0)     FRONT      +X right, +Y back      /      Numbers identify feet. Coordinates are absolute X,Y in mm.",
    )
    label(
        120,
        1040,
        "Orange = dedicated PE terminal. Hole symbols enlarged. Use the DXF at 1:1. Deburr both faces.",
    )
    doc.saveas(cad / "metal-top.dxf")
    im.save(IMG / "metal-top.png")
    im.save(cad.parent / "img/metal-top.png")


def tables():
    """Refresh marked sections only, preserving the assembly instructions."""
    import csv
    from decimal import Decimal

    path = OUT / "frame-guide.md"
    text = path.read_text()

    def replace(key, lines):
        nonlocal text
        start = f"<!-- {key} -->"
        end = f"<!-- END {key.split()[0]} -->"
        a = text.index(start) + len(start)
        b = text.index(end, a)
        text = text[:a] + "\n\n" + "\n".join(lines) + "\n\n" + text[b:]

    for key, folder in [("BASE", B), ("CAGE", E)]:
        table = ["| ID | Part | Qty | CAD line | Source |", "|---|---|---:|---:|---|"]
        rows = {}
        for source in [
            folder / "02-design/bom.csv",
            folder / "04-build/bom-changes.csv",
        ]:
            if source.is_file():
                with source.open() as f:
                    for r in csv.DictReader(f):
                        rows[r["part_id"]] = r
        for pid, r in rows.items():
            cost = Decimal(r["qty"]) * Decimal(r["unit_cost_usd"]) * Decimal("1.40")
            table.append(
                f"| {pid.split('-')[-1]} | {r['name']} | {r['qty']} | {cost:.2f} | {r['supplier']} |"
            )
        replace(key + " BOM", table)
    replace(
        "SUPPORTS",
        ["| Pad | Rail X, Y | Leg and foot X, Y |", "|---|---|---|"]
        + [
            f"| {i} | {x}, {y} | {u}, {v} |"
            for i, ((x, y), (u, v)) in enumerate(SUPPORTS, 1)
        ],
    )
    path.write_text(text)


def companion_views():
    """Regenerate remaining PR images from the historical STEP and current bench."""
    import subprocess

    before = "b9651fd04c1320a95cea3d24de1fb8b18adb29ed"
    rel = export(B).relative_to(ROOT)
    subprocess.run(["git", "cat-file", "-e", f"{before}:{rel}"], check=True)
    R.main(["diff", str(rel), "--before", before, "--unit", "FRM-BAS",
            "-o", str(B / "04-build/img/base-2020-diff.png")])
    cad = UNITS / "cell-stand/02-design/cad"
    subprocess.run([sys.executable, str(cad / "guide_renders.py"), "--only", "10"], check=True)


def main():
    if "--companions" in sys.argv:
        companion_views()
        return
    tables()
    IMG.mkdir(parents=True, exist_ok=True)
    if "--build" in sys.argv:
        build()
    cuts(BASE, "base")
    cuts(CAGE, "cage")
    metal_top()
    b = meshes(B)
    e = list(clear_panel_edges(meshes(E)))
    print([m.name for m in b][:8], [m.name for m in e][:6], flush=True)
    if "--build" in sys.argv:
        R.write_glb(b, export(B).with_suffix(".glb"))
    stand = UNITS / "cell-stand/02-design/cad/export/FRM-STD.step"
    st = R.meshes_from_parts(
        R.read_step(stand),
        "FRM-STD",
        R.Materials(),
        R.transform((-294, 6, -762), (0, 0, 0)),
    )
    top = [
        m
        for m in st
        if any(k in m.name for k in ("metal_plate", "hw_anchor", "B_top_upper", "seat_insert"))
    ]
    assert len(top) == 27
    for key, group, caption in [
        (
            "plate",
            top,
            "2 mm aluminium   /   Separate PE stud on the left wing   /   Twelve captive M6 bolts",
        ),
        (
            "foot",
            [
                m
                for m in b + st
                if m.name.split("/")[-1] in ("foot_1", "shim_1", "hw_anchor_1", "seat_insert_1", "locating_bush_1")
            ],
            "M6 × 20 from below   /   Ø8.5 fitted bush   /   Shim and tighten to 1.2 N m",
        ),
        (
            "level",
            top
            + [
                m
                for m in b
                if not m.name.split("/")[-1].startswith(("deck", "arm_ped", "infill"))
            ],
            "Shim under each foot   /   Tighten in three passes   /   Check the datum again",
        ),
        (
            "grid",
            [
                m
                for m in b
                if m.name.split("/")[-1].startswith(("rail", "side", "ymem", "arm_"))
                and "pedestal" not in m.name
            ],
            "M5 slot-6 angles   /   1000 × 850 mm   /   Check both diagonals",
        ),
        (
            "pads",
            [m for m in b if not m.name.split("/")[-1].startswith(("deck", "arm_ped"))],
            "12 × M6 through bolts   /   18 mm shoes   /   Shim before tightening",
        ),
        (
            "deck",
            b,
            "Deck top Z 186.18 mm   /   38 × M5 shared anchors   /   Four M6 pedestal bolts",
        ),
        (
            "ring",
            b + [m for m in e if m.name.split("/")[-1].startswith("cage_bot")],
            "Compressed EPDM 3 mm   /   Fit the four bottom rails before the posts",
        ),
        (
            "posts",
            b + [m for m in e if m.name.split("/")[-1].startswith("cage_")],
            "Eight posts   /   M5 corners   /   Check the wet opening on the right",
        ),
        (
            "walls",
            b
            + [
                m
                for m in e
                if m.name.split("/")[-1].startswith(("cage", "panel", "skirt"))
            ],
            "Guard panels and skirt   /   Keep the access faces clear",
        ),
        (
            "doors",
            b
            + [
                m
                for m in e
                if not m.name.split("/")[-1].startswith(
                    ("ffu", "sensor", "led", "hood", "vent")
                )
            ],
            "Four front hinges and two wet hinges   /   Check the locks with power isolated",
        ),
        (
            "frame",
            b + e,
            "FRM-BAS + FRM-ENC   /   2020 extrusion   /   Bench datum to guard 1082 mm",
        ),
    ]:
        print(key, len(group), flush=True)
        R._views_sheet(group, ["iso"], key.title(), caption, (1280, 800)).save(
            IMG / f"{key}.png"
        )


if __name__ == "__main__":
    main()
