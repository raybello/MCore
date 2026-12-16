# ARM-INT · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| **B0 Receipt check** | — | human | 0.5 | ORD-001 delivered |
| **B1 Arm assembly** | Seeed assembly guide | human | 4–6 | B0 |
| **B2 Joint zero calibration** | rebot_driver calibrate | human + agent | 1 | B1 |
| **B3 Riser build and mount** | Carvera mill + hand tools | human | 2 | B1 |
| **B4 Discharge module mount and receipt check** | multimeter + DIN rail | human | 0.5 | B0, B3 |
| B5 ARM-INT-P05 teach pin tool rev B from JLCPCB CNC (ORD-018 line 7, package `jlcpcb/`; [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/)); finish the 3 slots to the ARM-ATC Ø4.000 go / Ø4.012 no-go pins, lap the pads, press the ISO 8734 Ø3 × 16 pin to the bottom, measure the TCP height | jlcpcb + hand | owner orders, human finishes | 1.5 | ORD-018 (≈ 2027-01-02), ARM-ATC gauge pins |

## B0 · Receipt check

Inspect both parcels against the packing list:
- Order 4000640767: Body Motor Kit, Body Structure Kit, Power Adapter Kit, Soft Gripper, DAMIAO USB-CAN board, XT30 power separation board, hex keys, USB cable.
- Order 4000640785: Circuit Protection and Emergency Stop Switch Module with its e-stop button.
- Weigh the arm body and record the actual mass; ARM-INT-R16 uses 4.7 kg (design value, unverified until receipt).
- Confirm joint limits and rated payload match the URDF used in `calcs/arm_calcs.py`; update the design if the delivered firmware differs.

## B1 · Arm assembly (unassembled kit)

The B601-DM was ordered as the Unassembled Kit (Body Motor Kit + Body Structure Kit, order 4000640767). The arm ships as sub-assemblies requiring mechanical and electrical assembly per Seeed's guide:

- **Assembly guide:** follow the official Seeed reBot Arm B601-DM assembly document (shipped with the kit or available from the product page). Do not skip the torque specs on the joint fasteners.
- **Joint zero calibration:** after assembly, run the zero-calibration procedure from `rebot_driver` (or the vendor's calibration tool) for all six joints. Record the calibration offsets in `04-build/build-log/arm-calibration.json`.
- **Time estimate:** 4–6 hours for a first-time build.
- **Verification:** after calibration, verify that the park pose `[−147.5, −80, −30, −8, −8, −90]°` (seated on the park cradle, design §6.2) is reachable and that J5 ± 90° limit is correct per the URDF. Run one manual jog through each joint's full range.
- **Mass and joint limits check:** weigh the assembled arm; compare against the design value of 4.7 kg (ARM-INT-R16). Confirm the URDF joint limits (J1 ±160°, J2 −180…0°, J3 −180…0°, J4 −107…90°, J5 ±90°, J6 ±180°) against the delivered firmware. If limits differ, update `calcs/arm_calcs.py` and re-run the reachability study before teaching poses.
- **Soft gripper:** not used by the cell (ATC carries the tools). Store it as a spare; do not remove any design reference to the gripper in the URDF or calcs.

## B2 · Joint zero calibration

See B1. Run calibration with the arm mounted on its riser (B3) so the gravity model is correct. Document the calibration offsets; they are required before teaching station poses (ARM-INT-R04).

## B3 · Riser build and mount

Build and mount the riser assembly (C01 tube, P01 top plate, P02 bottom plate, C02 rods, C03 nuts) per design §4.1. Build the park cradle (design §6.2): print P08/P09 in TPU 95A (100 % infill), mill P07, saw-cut C12, clamp the columns with C13, fit P07 on the deck grid (pin + 2 bolts), fit the heads (2 × M3 each). Cable and clip the harness.

## B4 · Discharge module receipt check and mount

Before connecting the discharge module (C04, ORD-001 order 4000640785, SKU 100050746):
- Measure the clamp threshold: power the module from a bench supply and ramp the voltage until the crowbar/clamp activates. Record the trip voltage. The arm's drive over-voltage limit is 28 V; the module must clamp before that (Seeed datasheet states the threshold; confirm it matches).
- If the threshold is > 28 V, do not use the module on the arm bus; flag as a blocker on MCORE-32.
- Mount the module on the DIN-rail carrier P06 (under-deck DIN rail, FRM-BAS R05). Connect per the B601-DM wiring guide.
