"""Park cradle outboard support (MCORE-240 Step 0, option A'): the one source of its dimensions.

Read by ../cad/arm_int_cad.py (the CAD) and park_cradle.py (the clearance checks), so both use the same numbers.
Deck frame D (ICD-01), mm. Both heads keep their seats (data/park.json); one column in the free deck corner outboard
of the CTS-SPN coater and the FDR-TRY tray carries them on two cantilever plates, stacked on one M6 tie-rod:
P07 - lower column - P11 (link6) - upper column - P10 (link3) - nut. Why this corner: isaac-rl Phase 3 Step 0
(MCORE-265) and the owner's option A' (2026-12-19). The first spot, (626, 312) between the coater (x <= 605) and the
FDR-TRY tray plate (x >= 625, y <= 295), failed the rack check: the fork in rack slot 5 stands with its tilted paddle at
deck x 622-689, y 307-477, z 31-171, 3.5 mm from that column, so the fork carried on the couple lift and the release
approach came to 0 mm (rule 10 mm). A first move to (600, 345) put the P10 column block 2 mm under link2 on the CUR-HOT
hand-offs. (618, 346) comes from a search over x 596-618, y 326-352 with these envelopes against the CTS-SPN, FDR-TRY,
FRM-BAS pedestal, ARM-RCK and racked ARM-WEE parts and the moving arm on the CUR-HOT pick / place and the RCK:5 fork
carry (.work search, numbers in the ARM-INT design 6.2): link2 16.5 mm, fork carried 20.1 mm, statics 7.3 mm. Outside
the CTS zone (y > 330), inside the ICD-01 1.5 arm corridor (named exception, PGM-REQ).
"""
from __future__ import annotations

import math

import numpy as np

COL_XY = (618.0, 346.0)              # column axis (clear of the racked fork at RCK:5, see the module docstring)
COL_B, COL_T = 25.4, 3.175           # 1 x 1/8 in 6061-T6 square tube (COTS)
ARM_W, ARM_H = 25.0, 25.0            # cantilever plate: beam width x plate thickness (Carvera 6061, 2 setups)
BLOCK = 37.0                         # plate outline round the column
POCKET, SPIG_POCKET, SPIG_L = 10.0, 12.0, 18.0
SPIG_B = 19.05                       # 3/4 in square 6061 bar = the heads' socket size (cad COL_W)
SOCKET = 6.0                         # head socket depth (cad)
PAD_H = 1.0                          # shim rings under P07
P07_T = 9.525                        # 3/8 in 6061 (arm_calcs L: 1/4 in gives x 1.9 in bending)
P07_SEAT = 2.0
P10_DROP = 43.0                      # P10 top this far below the link3 head socket floor (6 mm above P11): link2 passes
                                     # over the column on the FDR-TRY / FDR-TAP picks; the head stands on a C15 post
# L plate: clear of the FRM-BAS arm pedestal (x <= 565, y 325-475), the CTS-SPN parts (x <= 605, y <= 318), the
# FDR-TRY plate (x >= 625, y <= 295) and the RCK slot 5 base plate (y >= 418)
P07_POLY = [(608.0, 306.0), (644.0, 306.0), (644.0, 394.0), (580.0, 394.0), (580.0, 326.0), (608.0, 326.0)]
P07_PIN = (637.5, 312.5)             # deck grid G(25, 12): Ø8 H7 locating pin (ICD-01 1.2 grid, 1.4 3-2-1 fixing)
P07_BOLTS = [(587.5, 337.5), (612.5, 387.5)]   # G(23, 13), G(24, 15): M6 clamp bolts


def head_centre(seat: dict) -> tuple[tuple[float, float], float, float]:
    """(x, y) of the head centre, its socket floor z and its axis (deg), from a park.json seat (deck frame)."""
    a = math.radians(seat["axis_deg"])
    xc = 0.5 * sum(seat["x_range"])
    ax, ay, az = seat["apex_deck"]
    return (ax + xc * math.cos(a), ay + xc * math.sin(a)), az + seat["profile"]["zbot"], seat["axis_deg"]


def _box(lo, hi):
    import trimesh
    return trimesh.creation.box(bounds=[lo, hi])


def spigot_length(drop: float) -> float:
    """C15 length: SPIG_POCKET in the cantilever, `drop` up to the head socket floor, SOCKET into the head."""
    return SPIG_POCKET + drop + SOCKET


def _spigot(c, z0, z_head, axis_deg):
    """The spigot above the plate (z0 = plate top) to the head socket floor z_head + SOCKET, turned to the head axis as
    in the CAD (_spigot in ../cad/arm_int_cad.py)."""
    import trimesh
    h = z_head + SOCKET - z0
    m = trimesh.creation.box(extents=[SPIG_B, SPIG_B, h])
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(axis_deg), [0, 0, 1]))
    m.apply_translation([c[0], c[1], z0 + h / 2])
    return m


def _plate(p0, p1, z_top):
    """Cantilever plate as an oriented box over its beam plus the block round the column (no fillets, no holes:
    an envelope of the milled part)."""
    import trimesh
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    beam = trimesh.creation.box(extents=[L + ARM_W / 2, ARM_W, ARM_H])
    beam.apply_translation([(L + ARM_W / 2) / 2, 0, 0])
    beam.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
    beam.apply_translation([p0[0], p0[1], z_top - ARM_H / 2])
    blk = _box([p0[0] - BLOCK / 2, p0[1] - BLOCK / 2, z_top - ARM_H], [p0[0] + BLOCK / 2, p0[1] + BLOCK / 2, z_top])
    return trimesh.util.concatenate([beam, blk])


def support_meshes(seats: list[dict]) -> dict[str, list]:
    """Envelope meshes (deck frame, mm) of the support, grouped by the head they carry: link3 -> P10 (P10_DROP below
    its head) + upper column + its C15 post, link6 -> P11 + lower column + its spigot."""
    heads = {s["link"]: head_centre(s) for s in seats}
    (h3, z3, a3), (h6, z6, a6) = heads["link3"], heads["link6"]
    cx, cy = COL_XY
    b = COL_B / 2
    foot = PAD_H + P07_T - P07_SEAT
    z10 = z3 - P10_DROP
    out = {"link3": [_plate(COL_XY, h3, z10),
                     _box([cx - b, cy - b, z6 - POCKET], [cx + b, cy + b, z10 - ARM_H + POCKET]),
                     _spigot(h3, z10, z3, a3)],
           "link6": [_plate(COL_XY, h6, z6),
                     _box([cx - b, cy - b, foot], [cx + b, cy + b, z6 - ARM_H + POCKET]),
                     _spigot(h6, z6, z6, a6)]}
    return out


def support_in_seat_frame(seat_T: np.ndarray, meshes: list, deck_z: float):
    """The support meshes (deck frame) in a seat frame whose 4x4 maps seat -> bench (bench z = deck z + deck_z)."""
    import trimesh
    m = trimesh.util.concatenate([x.copy() for x in meshes])
    v = np.asarray(m.vertices) + [0, 0, deck_z]
    inv = np.linalg.inv(seat_T)
    v = v @ inv[:3, :3].T + inv[:3, 3]
    return v, np.asarray(m.faces)
