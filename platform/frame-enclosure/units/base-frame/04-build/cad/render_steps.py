"""Assembly-kit-1 step renders for FRM-BAS and FRM-ENC (AGENTS.md 6a), from the units' CAD with the shared renderer.

Sources (no geometry is drawn by hand):
  * FRM-BAS 02-design export `02-design/cad/export/FRM-BAS.step` (members, legs, feet, foot brackets, pedestal);
  * the rev B deck plates, built here from `../sendcutsend/deck_rev_b.py` (the cut files that go to SendCutSend);
  * the P07 corner / hold-down bracket (`02-design/cad/layout.py` CB_*), placed at every joint and hold-down
    (the 02-design export leaves the 76 brackets out);
  * FRM-ENC 02-design export `enclosure/02-design/cad/export/FRM-ENC.step` (cage, panels, doors, skirt).
Rendering: `tools/render.py` (meshes_from_parts, render, materials.yaml). New parts of each step are orange.

Run (shared CAD venv, AGENTS.md 7a):
  /Users/raybello/.venvs/mcore-cad/bin/python render_steps.py
Writes FRM-BAS `04-build/img/kit1_step_NN.png` + `kit1_frame_steps.png`, FRM-ENC `04-build/img/kit1_step_NN.png` +
`kit1_enclosure_steps.png`, and `kit1_joint_detail.png` (FRM-BAS).
"""
from __future__ import annotations

import fnmatch
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
BAS = HERE.parents[1]
ENC = BAS.parent / "enclosure"
ROOT = BAS.parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(BAS / "04-build" / "sendcutsend"))
import render as R  # noqa: E402
import deck_rev_b as DB  # noqa: E402

LY = DB.LY
ORANGE = R.Look(material="this step", colour=(0.91, 0.35, 0.05), finish="highlight", roughness=0.5)
GREY = (0.70, 0.72, 0.75)
OUT_BAS = BAS / "04-build" / "img"
OUT_ENC = ENC / "04-build" / "img"


def deck_plates() -> list[R.Part]:
    """Rev B deck plates as solids (plate-local DXF geometry extruded, bench frame)."""
    L = DB.deck_layout_b()
    z0 = LY.Z_GRID_TOP
    out = []
    for plate in (1, 2):
        x0 = 0.0 if plate == 1 else LY.SEAM_X
        wp = cq.Workplane("XY").box(LY.PLATE_W, LY.CELL_Y, LY.T_DECK, centered=False).translate((x0, 0, z0))
        holes = [h for h in L.holes if LY.plate_of(h.x) == plate]
        by_d: dict[float, list] = {}
        for h in holes:
            by_d.setdefault(h.d, []).append((h.x, h.y))
        solid = wp.val()
        for d, pts in by_d.items():
            cyl = cq.Workplane("XY").pushPoints(pts).circle(d / 2).extrude(LY.T_DECK + 2).translate((0, 0, z0 - 1))
            solid = solid.cut(cyl.val())
        for s in L.slots:
            if LY.plate_of(s.cx) != plate:
                continue
            ob = cq.Workplane("XY").center(s.cx, s.cy).slot2D(s.length, s.width).extrude(LY.T_DECK + 2) \
                .translate((0, 0, z0 - 1))
            solid = solid.cut(ob.val())
        for n in L.notches:
            solid = solid.cut(cq.Workplane("XY").center(n.x, n.y).circle(n.d / 2).extrude(LY.T_DECK + 2)
                              .translate((0, 0, z0 - 1)).val())
        out.append(R.Part(f"deck_plate_{plate}", solid.wrapped))
    return out


def bracket(corner, dir_a, dir_b, z0, z1, name) -> R.Part:
    """P07 angle: two 40 mm legs from `corner` along unit vectors dir_a and dir_b (in XY), thickness 3.175 on the
    outside of the joint, spanning z0..z1 (bend line vertical). Used for the member-to-rail joints."""
    t, leg = LY.CB_T, LY.CB_LEG
    cx, cy = corner
    parts = []
    for (dx, dy), (ox, oy) in ((dir_a, dir_b), (dir_b, dir_a)):
        # leg runs along (dx, dy) from the corner, thickness grows along (ox, oy)
        xs = sorted([cx, cx + dx * leg + ox * t])
        ys = sorted([cy, cy + dy * leg + oy * t])
        parts.append(cq.Workplane("XY").box(max(xs[1] - xs[0], t), max(ys[1] - ys[0], t), z1 - z0, centered=False)
                     .translate((xs[0], ys[0], z0)).val())
    return R.Part(name, parts[0].fuse(parts[1]).wrapped)


def frame_brackets() -> tuple[list[R.Part], list[R.Part]]:
    """(structural joint brackets, deck hold-down brackets)."""
    H, P = LY.H, LY.P
    zb, zt = LY.Z_GRID_BOTTOM + 2, LY.Z_GRID_TOP - 2
    joints = []
    for name, axis, c, a, b in LY.TOP_MEMBERS:
        if axis != "y":
            continue
        for yface, sgn in ((a, 1), (b, -1)):             # member end at the rail inner face
            for side in (-1, 1):
                xface = c + side * H
                if xface <= 0 or xface >= LY.CELL_X:
                    continue
                joints.append(bracket((xface, yface), (side, 0), (0, sgn), zb, zt, f"P07_{name}_{yface:.0f}_{side}"))
    for name, axis, c, a, b in LY.TOP_MEMBERS:          # arm cross members into the Y members
        if not name.startswith("arm_"):
            continue
        for xface, sgn in ((a, 1), (b, -1)):
            for side in (-1, 1):
                joints.append(bracket((xface, c + side * H), (sgn, 0), (0, side), zb, zt, f"P07_{name}_{xface:.0f}_{side}"))
    holds = []
    L = DB.deck_layout_b()
    for h in L.holes:
        if h.kind != "hold":
            continue
        # vertical leg on the member side face, horizontal leg under the deck
        members = [(abs(h.x - c), c, "x") for c in (250.0, 500.0, 750.0, 865.0)] + \
                  [(abs(h.y - 400.0), 400.0, "y")]
        _d, c, ax = min(members)
        t, leg, w = LY.CB_T, LY.CB_LEG, LY.CB_W
        if ax == "x":
            s = 1 if h.x > c else -1
            face = c + s * H
            x0, x1 = sorted([face, face + s * leg])
            hz = cq.Workplane("XY").box(x1 - x0, w, t, centered=False).translate((x0, h.y - w / 2, LY.Z_GRID_TOP - t))
            vx0 = face if s > 0 else face - t
            vt = cq.Workplane("XY").box(t, w, leg, centered=False).translate((vx0, h.y - w / 2, LY.Z_GRID_TOP - leg))
        else:
            s = 1 if h.y > c else -1
            face = c + s * H
            y0, y1 = sorted([face, face + s * leg])
            hz = cq.Workplane("XY").box(w, y1 - y0, t, centered=False).translate((h.x - w / 2, y0, LY.Z_GRID_TOP - t))
            vy0 = face if s > 0 else face - t
            vt = cq.Workplane("XY").box(w, t, leg, centered=False).translate((h.x - w / 2, vy0, LY.Z_GRID_TOP - leg))
        holds.append(R.Part(f"P07_hold_{h.x:.0f}_{h.y:.0f}", hz.val().fuse(vt.val()).wrapped))
    return joints, holds


def pick(parts: list[R.Part], patterns: list[str]) -> list[R.Part]:
    return [p for p in parts if any(fnmatch.fnmatchcase(p.name, q) for q in patterns)]


def meshes(unit, parts, mats, new=False):
    ms = R.meshes_from_parts(parts, unit, mats)
    if new:
        for m in ms:
            if m.look.opacity >= 0.999:
                m.look = ORANGE
            else:
                m.look = R.Look(material="this step", colour=(0.91, 0.45, 0.10), opacity=0.45, roughness=0.3)
    return ms


def main() -> None:
    OUT_BAS.mkdir(parents=True, exist_ok=True)
    OUT_ENC.mkdir(parents=True, exist_ok=True)
    mats = R.Materials()
    bas = R.read_step(BAS / "02-design/cad/export/FRM-BAS.step")
    bas = [p for p in bas if not p.name.startswith("deck_plate")] + deck_plates()
    enc = R.read_step(ENC / "02-design/cad/export/FRM-ENC.step")
    joints, holds = frame_brackets()
    leg_b = []
    for i, (x, y) in enumerate(LY.LEG_XY):              # 2 brackets per leg, on its +-X faces under the rail
        for s in (-1, 1):
            xf = x + s * LY.H
            z = LY.Z_GRID_BOTTOM
            hz = cq.Workplane("XY").box(LY.CB_LEG, LY.CB_W, LY.CB_T, centered=False) \
                .translate((xf if s > 0 else xf - LY.CB_LEG, y - LY.CB_W / 2, z - LY.CB_T))
            vt = cq.Workplane("XY").box(LY.CB_T, LY.CB_W, LY.CB_LEG, centered=False) \
                .translate((xf if s > 0 else xf - LY.CB_T, y - LY.CB_W / 2, z - LY.CB_LEG))
            leg_b.append(R.Part(f"P07_leg{i}_{s}", hz.val().fuse(vt.val()).wrapped))

    ring = ["rail_front", "rail_back", "side_left", "side_right"]
    grid = ["ymem_*", "arm_left", "arm_right"]
    legs = ["leg_*", "foot*"]
    steps_bas = [
        ("F1", "Perimeter ring upside down on a flat bench: 2 x 1000 + 2 x 770 4040, 8 P07 brackets",
         pick(bas, ring) + [j for j in joints if "side_" in j.name]),
        ("F2", "Interior members 250 / 500 / 750 / 865 and the arm '+' (2 x 210): 24 P07 brackets",
         pick(bas, grid) + [j for j in joints if "side_" not in j.name]),
        ("F3", "Legs 4 x 110 with 8 P07 brackets, foot brackets and M6 levelling feet; flip, level on the bench",
         pick(bas, legs) + leg_b),
        ("F4", "Deck rev B: 2 plates 500 x 850 x 6.35, seam butted <= 0.2 mm; 36 P07 hold-downs from below",
         pick(bas, ["deck_plate_*"]) + holds),
        ("F5", "Arm pedestal 170 x 150 (4 x M6 x 20 into T-nuts); pass-through grommets; seam tape",
         pick(bas, ["arm_pedestal"])),
    ]
    steps_enc = [
        ("E1", "Cage bottom ring: 2020 rails drilled at the 38 band holes, EPDM strip, M5 x 30 button heads into T-nuts",
         pick(enc, ["cage_bot_*"])),
        ("E2", "Posts (8), top ring, FFU cross rails, wet rails, back mid rail; square the cage (diagonals +-1 mm)",
         pick(enc, ["cage_post_*", "cage_top_*", "cage_ffu_*", "cage_wet_*", "cage_back_rail_mid"])),
        ("E3", "Fixed solid PC (wet lower, back lower), HDPE wet sealing frame, two-wall walls and roof",
         pick(enc, ["panel_*", "seal_frame_wet_hdpe"])),
        ("E4", "Doors: 3/4 in tube frames + gussets, 4.5 mm PC, hinges, handles; wet door with grille holder",
         pick(enc, ["door_*", "wet_door_pc", "wet_door_grille*", "wet_door_hinge*", "wet_door_handle"])),
        ("E5", "Under-deck skirt (two-wall) clipped to the perimeter rail bottom slots: kit 1 complete",
         pick(enc, ["skirt_*"])),
    ]
    all_lo, all_hi = (-20, -20, 0), (1020, 870, 1090)
    frame_bounds = ((-20, -20, 0), (1020, 870, 200))
    prev: list = []
    ims = []
    for tag, cap, new in steps_bas:
        ms = meshes("FRM-BAS", prev, mats) + meshes("FRM-BAS", new, mats, new=True)
        im = R.render(ms, R.Camera.named("iso", frame_bounds), size=(1100, 720), title=f"Kit 1 · {tag}", caption=cap)
        im.save(OUT_BAS / f"kit1_step_{tag}.png")
        ims.append(im)
        prev += new
    R.sheet(ims, cols=2).save(OUT_BAS / "kit1_frame_steps.png")
    frame_parts = prev
    eims = []
    prev_enc: list = []
    for tag, cap, new in steps_enc:
        ms = meshes("FRM-BAS", frame_parts, mats) + meshes("FRM-ENC", prev_enc, mats) + \
             meshes("FRM-ENC", new, mats, new=True)
        im = R.render(ms, R.Camera.named("iso", (all_lo, all_hi)), size=(1100, 900), title=f"Kit 1 · {tag}",
                      caption=cap)
        im.save(OUT_ENC / f"kit1_step_{tag}.png")
        eims.append(im)
        prev_enc += new
    R.sheet(eims, cols=3).save(OUT_ENC / "kit1_enclosure_steps.png")
    # joint detail: front-left of ymem_250 at the front rail, with its 2 brackets and a hold-down
    det = pick(bas, ["rail_front", "ymem_250", "leg_0", "foot*_0"]) + \
        [j for j in joints if j.name.startswith("P07_ymem_250_40")] + \
        [p for p in leg_b if p.name.startswith("P07_leg0")]
    lo, hi = (160, -10, 0), (340, 160, 200)
    im = R.render(meshes("FRM-BAS", det, mats), R.Camera.named("iso-left", (lo, hi)), size=(1100, 800),
                  title="Joint detail · ymem_250 into rail_front, leg_0",
                  caption="2 P07 brackets per butt joint on the side faces (top plane clear for the deck); "
                          "2 per leg under the rail; 1 x M6 x 12 + slot-8 T-nut per bracket leg")
    im.save(OUT_BAS / "kit1_joint_detail.png")
    print("written:", sorted(p.name for p in OUT_BAS.glob("kit1_*")), sorted(p.name for p in OUT_ENC.glob("kit1_*")))


if __name__ == "__main__":
    main()
