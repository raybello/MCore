"""Inspection-objective adapter (owner request, MCORE-79): Nikon CFI60 20x -> PRS-OPT objective seat.

Single source of the adapter dimensions; used by nikon_adapter.py (CadQuery) and
../calcs/nikon_adapter_calcs.py (pure stdlib). The optics-body interface (barrel clamp diameter, shoulder
height, thread stub) is imported from prs_opt_params.py so the adapter follows any change made there after the
Mitutoyo receiving inspection. Nothing here changes a PRS-OPT requirement or an existing design number.

Coordinates as in prs_opt_params.py: origin on the optical axis at the focal plane, +Z up. All lengths in mm.
"""
import prs_opt_params as P

# ---------------- Nikon objective (ASSUMED model, see design.md "Inspection objective adapter") -------------
# Owner's barrel reads "Plan Apo 20x" / "0.75" -> assumed Nikon CFI Plan Apo (lambda) 20x/0.75, CFI60 series.
# CFI60 standard: 60 mm parfocal, 200 mm tube lens, M25 x 0.75 thread
#   https://micro.magnet.fsu.edu/primer/anatomy/nikoninfinity.html (60 mm parfocal from 45:150 = x:200)
#   https://www.microscope.healthcare.nikon.com/resources/glossary/cfi60-objective
#   Edmund CFI60 listings give "M25 x 0.75" mounting thread, e.g.
#   https://www.edmundoptics.com/p/10x-nikon-cfi60-tu-plan-epi-infinity-corrected-obj/15370/
NIK_MAG = 20.0
NIK_NA = 0.75                 # read off the barrel by the owner (2026-12-13)
NIK_F = 200.0 / NIK_MAG       # 10 mm focal length with the 200 mm CFI60 tube-lens standard
NIK_PARFOCAL = 60.0           # shoulder -> object plane (CFI60). Edmund listings show 59.5-60.5 by model
NIK_WD = 1.0                  # CFI Plan Apo lambda 20x/0.75 WD ~1.0 mm (Nikon catalog) - UNVERIFIED for this unit
NIK_COVER = 0.17              # cover-glass correction of the biological CFI Plan Apo (engraved "/0.17") - UNVERIFIED
NIK_THREAD_D = 25.0           # M25 x 0.75
NIK_THREAD_P = 0.75
NIK_THREAD_L_MAX = 6.0        # objective thread length must be <= this to seat on the shoulder - UNVERIFIED (measure)
NIK_PUPIL_BELOW_SHOULDER = 10.0  # assumed exit-pupil depth below the shoulder (vignetting calc) - UNVERIFIED

# ---------------- PRS-OPT seat (copied from the Mitutoyo interface, not changed) ----------------
SEAT_SHOULDER_Z = P.OBJ_PARFOCAL      # 95: body step the Mitutoyo shoulder sits on (axial datum)
SEAT_CLAMP_D = P.OBJ_BARREL_D         # 34: split-clamp bore diameter (Mitutoyo barrel)
SEAT_CLAMP_L = P.SEAT_DEPTH           # 12: clamp engagement below the shoulder
STUB_CLEAR_D = P.STUB_CLEAR_D         # 28: clearance bore above the shoulder
MIT_THREAD_D = P.OBJ_STUB_D           # M26 x 0.706 (36 TPI) Mitutoyo stub
MIT_THREAD_P = 25.4 / 36
MIT_STUB_L = P.OBJ_STUB_L             # 5: same stub length as the Mitutoyo, fits the 6 mm deep clearance bore

# ---------------- Adapter geometry ----------------
ADP_SEAT_Z = SEAT_SHOULDER_Z - (P.OBJ_PARFOCAL - NIK_PARFOCAL)   # Nikon shoulder plane = 60 above focus
ADP_BODY_L = SEAT_SHOULDER_Z - ADP_SEAT_Z                        # 35: Nikon shoulder -> adapter shoulder
ADP_OD = SEAT_CLAMP_D - 0.10          # printed 0.10 under the 34.02 bore so it slides in; split clamp closes it
ADP_BORE_D = 23.0                     # bore between the threads (wall >= 1.5 under both thread roots)
ADP_CLEAR_D = 20.5                    # baffle-rib inner diameter = clear aperture (>= 20, >= Nikon pupil 15)
RIB_PITCH = 2.5                       # sawtooth ribs: 45 deg cone (self-supporting) + flat step
STUB_BORE_D = 22.0                    # bore through the M26 stub (root wall (25.13-22)/2 = 1.57 mm)
F_THREAD_L = NIK_THREAD_L_MAX         # female M25 thread length from the seat face
F_RELIEF_L = 1.0                      # undercut at the end of the female thread
F_RELIEF_D = NIK_THREAD_D + 0.6
ENTRY_CHAMFER = 0.6                   # 45 deg lead-in on both threads (also eats the first-layer elephant foot)
FOOT_CHAMFER = 0.5                    # outer bottom edge

# Thread fit variants: radial clearance added to the female and removed from the male flank surfaces.
# ISO 60 deg profile, H1 = 0.5413 P. A = tight, B = default, C = loose. Pick after printing the coupon.
FITS = {"A": 0.10, "B": 0.15, "C": 0.20}
DEFAULT_FIT = "B"
TAP_BORE_D = 24.25                    # fallback "T": plain bore = M25 x 0.75 tap drill, chase with a tap

# Test coupon: 3 rings (one per fit), female M25 below, male M26 stub above
CPN_OD = 30.0
CPN_F_L = 4.0
CPN_BASE_L = 7.0                      # ring height: female thread 4 + relief 1 + 45° cone 1.8
CPN_STUB_L = 4.0
CPN_SPACING = 36.0

PETG_DENSITY = 1.27e-3                # g/mm3


def derived() -> dict:
    return {
        "nikon_front_z": NIK_WD,
        "nikon_shoulder_z (adapter seat face)": ADP_SEAT_Z,
        "adapter_shoulder_z (= Mitutoyo shoulder)": SEAT_SHOULDER_Z,
        "clamp_section_bottom_z": SEAT_SHOULDER_Z - SEAT_CLAMP_L,
        "stub_top_z": SEAT_SHOULDER_Z + MIT_STUB_L,
        "adapter_length_total": ADP_BODY_L + MIT_STUB_L,
    }
