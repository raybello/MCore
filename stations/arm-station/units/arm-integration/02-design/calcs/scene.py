"""Bench scene and hand-off targets for the ARM-INT pose study (deck frame D, metres).

Every value is either from a cited document or an ALLOCATION proposed by ARM-INT for the owning unit to
confirm in its own design (the allocation table in design.md section 3 lists them all).
"""
import math

from arm_model import Box

MM = 1e-3

# ---------------------------------------------------------------- PRS (ICD-08, PRS-MFR design on main, PR #30)
# Granite top above the deck: PRS-MFR calcs/budgets_results.md: seats + balls + cups 30, tray 6.35, isolators
# 15.9 unloaded, granite 50.8 = 103.0 mm (loaded isolator sag lowers it 3-5 mm: ignored, the arm teaches poses).
Z_GRANITE = 103.0 * MM
H_W = 240.0 * MM                      # ICD-08 8.2, wafer surface above the granite
Z_WAFER_PRS = Z_GRANITE + H_W         # 343.0 mm above the deck
SEAT_PRS = Z_WAFER_PRS - 0.525 * MM   # paddle hand-off reference = wafer underside (ICD-03 3.4)
# Optical axis in the deck frame: ALLOCATION (TBD-FRM-BAS / PRS-MFR), set by this study (calcs A4).
# The paddle must enter along deck +Y (ICD-03, owner decision 30) and a level paddle can point at most ~60 deg
# off the radial direction from the arm base (J5 +-90 deg, calcs A3). (790, 640) puts the axis at azimuth 37.7 deg
# from the base, so +Y is 52 deg off radial, and keeps the PRS-MFR tray (+-163) and its kinematic seats
# (-130,-120), (130,-120), (0,140) inside the PRS zone x 620-1000, y 300-850.
PRS_AX = (790 * MM, 640 * MM)
DOCK_PLATE_DY = 0.060   # recommendation (Q1); 0 = plate over C as in the PRS-DCK design

# ---------------------------------------------------------------- enclosure (FRM-ENC at requirements)
# Inner faces: ALLOCATION 40 mm inside the deck edge (FRM-BAS 40 mm perimeter band carries the cage, R13).
# Ceiling: SYS-001 1100 above the bench - deck top 186.2 (FRM-BAS R07) - FFU 120 (FRM-ENC-R03, ALLOCATION).
WALLS = (0.040, 0.960, 0.040, 0.810, (1100 - 186.2 - 120) * MM)


def prs_boxes():
    """PRS-MFR rev. B (PR #30): columns 44.45 x 101.6 x 440 at x +-(105...149.45), y +-50.8, on the granite;
    bridge plate behind the axis (front pad y = +40, ~25 thick) at the lowest clear height 260 (worst case),
    150 tall; tray 325.5 square. PRS-DCK (PR #28): dock bar; PRS-OPT envelope y >= -23."""
    ax, ay = PRS_AX
    g = Z_GRANITE
    b = []
    b.append(Box("PRS granite+tray", (ax - .16275, ay - .16275, 0), (ax + .16275, ay + .16275, g), "PRS"))
    # coarse XY + fine stage up to the chuck seat plane, envelope Ø170 (ICD-08 8.4) -> box
    b.append(Box("PRS stages", (ax - .085, ay - .120, g), (ax + .085, ay + .110, g + .2274 - .003), "PRS"))
    for s in (-1, 1):
        x0, x1 = sorted((ax + s * .105, ax + s * .14945))
        b.append(Box(f"PRS column {'L' if s < 0 else 'R'}", (x0, ay - .0508, g), (x1, ay + .0508, g + .440), "PRS"))
    b.append(Box("PRS bridge plate", (ax - .14945, ay + .040, g + .260), (ax + .14945, ay + .0662, g + .460), "PRS"))
    # objective barrel Ø34 from H_w + 34 (ICD-08 8.2); microscope body above H_w + 83 inside the PRS-OPT envelope
    b.append(Box("PRS objective", (ax - .017, ay - .017, g + H_W + .034), (ax + .017, ay + .017, g + H_W + .083), "PRS"))
    b.append(Box("PRS-OPT body", (ax - .050, ay - .023, g + H_W + .083), (ax + .050, ay + .040, g + H_W + .376), "PRS"))
    # dock bar (PRS-DCK, PR #28): central pad |x| <= 40, y -100...-25, z H_w + 22.7...36.7; arms and end
    # blocks y -85...-50.8, z H_w + 12...36.7 out to the columns
    b.append(Box("PRS dock pad", (ax - .040, ay - .100, g + H_W + .0227), (ax + .040, ay - .025, g + H_W + .0367), "PRS"))
    b.append(Box("PRS dock arms", (ax - .130, ay - .085, g + H_W + .012), (ax + .130, ay - .0508, g + H_W + .0367), "PRS"))
    return b


def other_boxes():
    """Station bodies other than the seat itself (the paddle's clearance to the seat is ICD-03's)."""
    return [
        # WET sub-enclosure: zone x 0-330, y 550-850. ALLOCATION (Q4): its arm-side wall at x <= 300 and <= 400
        # tall (C10 range 400-600): when the arm serves CTS its elbow passes x ~ 330. The paddle passes an
        # opening in the arm-side wall; the arm links stay outside the box.
        Box("WET sub-enclosure", (0, .550, 0), (.300, .850, .400), "WET"),
        # CTS: coater bowl + hotplate housings below the zone height allocation 200 (ICD-01), but the seats
        # are at 120 / 80: bodies modelled as the zone up to the seat level - 5 mm (wafer over the station)
        Box("CTS coater body", (.435, .700, 0), (.585, .850, .115), "CTS"),
        Box("CTS hotplate body", (.310, .690, 0), (.460, .840, .115), "CTS"),
        Box("CUR hotplate body", (.055, .375, 0), (.205, .525, .115), "CUR"),
        Box("WIO cassette", (.040, .015, 0), (.175, .150, .290), "WIO"),
        Box("WIO prealigner", (.190, .030, 0), (.290, .130, .155), "WIO"),
        Box("RCK rack", (.155, .185, 0), (.395, .435, .120), "RCK"),
        Box("FDR feeders", (.630, .230, 0), (.830, .290, .120), "FDR"),
        Box("FDR trays+camera", (.640, .020, 0), (.980, .220, .060), "FDR"),
    ]


def boxes():
    return prs_boxes() + other_boxes()


# ---------------------------------------------------------------- hand-off targets
# kind "fork": p = wafer centre at the seat top Z_s (ICD-03 3.4), dir = insertion heading [deg] in the deck.
#     approach = Z_s + A above the same point (A from ICD-03 3.4); for "slot" seats approach is horizontal
#     (backed out 130 mm along -dir at Z_s + 1.5).
# kind "T": p = interface T (tool plate) centre, flange pointing down; approach 60 mm above.
# kind "nozzle": p = nozzle tip; approach 30 mm above.
def heading(frm, to):
    return math.degrees(math.atan2(to[1] - frm[1], to[0] - frm[0]))


BASE_XY = (0.480, 0.400)
ax, ay = PRS_AX


def T(name, station, kind, p, A, dir_or_yaw=None, slot=False):
    if dir_or_yaw is None:
        dir_or_yaw = heading(BASE_XY, p)
    return dict(name=name, station=station, kind=kind, p=tuple(p), A=A, dir=dir_or_yaw, slot=slot)


TARGETS = [
    # WIO: cassette (slot seats, 5 wafers in alternate slots, ICD-03 3.5), lowest and highest used slot. Seats at
    # z 160-200 (cassette on a 140 mm stand): lower seats put the arm links over the rack (calcs B1)
    T("WIO cassette slot 1", "WIO", "fork", (.105, .080, .160), 0, slot=True),
    T("WIO cassette slot 9", "WIO", "fork", (.105, .080, .200), 0, slot=True),
    T("WIO prealigner", "WIO", "fork", (.240, .080, .160), .030),
    T("CTS coater", "CTS", "fork", (.510, .775, .120), .040),
    # CTS hotplate: no position in the CTS zone works once the coater sits at x >= 510 (open question Q5)
    T("CTS hotplate", "CTS", "fork", (.385, .765, .120), .030),
    T("WET spin-etch", "WET", "fork", (.210, .690, .150), .040),
    T("CUR hotplate", "CUR", "fork", (.110, .470, .160), .030),
    T("PRS chuck", "PRS", "fork", (ax, ay, SEAT_PRS), .015, 90.0),
    # PRS dock: interface T = top of a docked tool's ICD-04 plate at H_w + 49.5 (PRS-DCK design PR #28: plate
    # underside 0.96 above the post chamfer top at H_w + 44.5, plate 4 mm). The plate centre is offset
    # DOCK_PLATE_DY in front of the ball-circle centre C = (0, -60) (calcs B3: open question Q1).
    T("PRS dock", "PRS", "T", (ax, ay - .060 - DOCK_PLATE_DY, Z_GRANITE + H_W + .0495), .020),
    # RCK: 6 plate-up cradles at >= 80 mm pitch (ICD-02 tool envelope 80 x 80), interface T at z 200, cradles
    # <= 120 high (ALLOCATION to ARM-RCK, open question Q3). The wrist hangs ~90 mm beside the flange (calcs B3):
    # slots next to the 290 mm cassette or the left wall fail, and the front centre is the J1 gap. All 6 sit
    # in one cluster x 155-395, y 185-435, outside the r 100 arm-base keep-out (a cradle in the back corridor
    # blocks the coater retreat, calcs history in design.md 4.5).
    # ICD-04 4.6: the master approaches along -Z.
    *[T(f"RCK slot {i + 1}", "RCK", "T", (x, y, .200), .060) for i, (x, y) in
      enumerate([(.195, .305), (.275, .305), (.355, .305), (.325, .225), (.245, .385), (.325, .395)])],
    # FDR: feeder pick points (nozzle tip), up-camera, trays (ALLOCATION to FDR units)
    *[T(f"FDR feeder lane {i + 1}", "FDR", "nozzle", (x, .260, .125), .030) for i, x in
      enumerate([.650, .682, .714, .746, .778, .810])],
    T("FDR up-camera", "FDR", "nozzle", (.690, .175, .090), .030),
    T("FDR tray A", "FDR", "nozzle", (.790, .160, .065), .030),
    T("FDR tray B", "FDR", "nozzle", (.790, .220, .065), .030),
]

# Park pose: found in joint space by arm_calcs.py section F (R06, SF-11, FMEA M-03).
RISER = 0.200   # R01: riser height chosen in calcs A5
