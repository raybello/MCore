# 2020 retrofit · load and interface record

Plane: [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS) · [Frame build guide](../../../enclosure/04-build/frame-guide.md)

See the [joint and safety screen](qualification.md) and [all reserves](reserves.md). Reason recorded as “owner decision 2026-12-25: 2020-only base”. FRM-BAS R01 changes section, R04 changes support count, FRM-STD R03 changes the load path and locating pockets. R10 remains 1.00 mm static and 0.30 mm station change. The design screen is tighter at 0.75 and 0.22 mm. No credit for bending or composite action of the deck.

## Inputs and reproduction

Run `python3 platform/frame-enclosure/units/base-frame/04-build/calcs/frame2020.py` from the root. See [support definitions](grid2020.py), [C4](../../02-design/calcs/calcs.py) and [bench compliance](../../../cell-stand/02-design/calcs/pad_compliance.py). The 25 mm nominal mesh includes all candidate seats. Condense beam and torsion DOFs onto the supports. Release joint rotations for the pinned case. Use the same station footprints and C4 gravity cases, replacing PRS by the 34.74 kg loaded MFR budget at (210,650), cage by 39.4 kg gross allowance including the additional PE kits. Distribute the remainder to 170 kg over the deck and separately around the perimeter. Compare like cases with PRS removed. C4 allocations for the other stations are estimates. The four-point station model does not establish local puck settlement.

Use I ≥7000 mm⁴ per principal axis, E 69 GPa and J ≥1000 mm⁴. The no-spread seat model gives 10,430 N/mm, including 5 mm of backing below the aluminium insert. Confirm installed stiffness by the manual coupon check.

The model superposes Navier plate flexibility (50 modes per axis over 1211 × 669.5) and the two S3 apron Green functions. Transfer force and motion by distance to each beam. Both beams use the weaker 76 × 140 section, E 9500 MPa and 1167 span. Use the sum of separate plate bending rigidities for 35 mm bonded plywood (S6, E 6000) and 2 mm aluminium (E 69000), ν 0.30. No metal-to-wood composite multiplier. For the bolted case include rotational restraint of the 18 square seat on the elastic support, Kθ = k × 18²/12, in series with EI/130. Pinned releases shoe rotation and rail end moments. Positive reactions on all installed feet were verified. The largest seat movement from the plate and beams is 0.233 mm. Moisture, support tilt, the duct aperture, elastic slip and bedding require measurement.

| Model | Static mm | R10 margin | PRS change mm | R10 margin | Max reaction N |
|---|---:|---:|---:|---:|---:|
| Bolted, rigid | 0.5860 | 41.4% | 0.1717 | 42.8% | 254 |
| Pinned | 0.6712 | 32.9% | 0.1772 | 40.9% | 241 |

At fixed total mass the heavier perimeter reduces the distributed remainder. The earlier 27.82 kg cage case gave 0.7271 mm pinned. With the clear kit, 0.0788 mm remains to the static design target. [Every removal](support-screen.md) exceeds 0.75 mm, so none qualifies under the 5% rule. Use `--search` to exhaust the subsets with 3–11 legs from the 17 candidate sites, including layouts without corner feet. All failed. This is a discrete minimum. Run the stand calculations after frame2020.py, which supplies the 12 individual reaction envelopes.

## Loads the vertical model does not qualify by itself

* **Member bending.** Beam actions rounded up to 10.57 N m and 185 N. Extreme stress M × 10/I = 15.1 MPa against a 100 MPa screen, factor 6.62. At 268 N a 160 mm² leg sees 1.68 MPa. Fixed-free Euler load π²EI/(2 × 130)² is 70.5 kN. Use a support tray under all seats for lifting a stripped grid, twice peak service load 536 N at the worst seat.
* **Joints.** P04 and P07, the fitted shank, keyed stops, threads and bridge pads are checked in [qualification.py](qualification.py). The 38 bolts retain their centres and use spreading bars in slot 6.
* **Arm and anchors.** Through bolts and lower bridge pads take the C6 pedestal load. Keep both the adverse torque factor and external tension in the calculation.
* **Racking and transport.** The bare cage would move 14.6 mm under 200 N. The removable fixed wall system limits calculated drift to 0.665 mm. Keep braces in place during disassembly. Transport with panels installed and acceleration ≤0.2 g.
* **Deck.** C5's simply supported 100 mm strip with updated 230 clear span, t 6.35 and 34.74 × 9.81/3 N yields PL³/(48EI) = 0.196 mm. That is local sag before levelling. Measure the actual seats and shim under full load to ≤0.30 peak-to-valley. Verify every station swap ≤0.30 and PRS ≤0.22. The grillage calculation alone cannot certify flatness.
* **Cage.** See [E1–E6 and M3](../../../enclosure/02-design/calcs/enc_calcs_output.txt). Weigh the fitted cage against R11 including every key and bonding lead.

## Interfaces and hold points

ICD-10 §10.2 keeps 38 centres at 20 inset. Temporary M6-capable top slots preserve R13. Use revised BD-03 M5 captive sets. The seal, pass-throughs, docking grid, pedestal through-bolts, PRS frame, door locks, filter, wet and exhaust interfaces and 1000 × 850 plan stay fixed. Legs 130 + shoe 29 + shim 0.83 + grid 20 + deck 6.35 = 186.18. Fit C05 infills to close the 20 mm band exposed by the thinner grid. Retain the 120 service minimum. The previous Ø25 foot at X 250 overlapped the IOB starting at X 255. The prior skirt intrusion was 2.5. Row Y 20 now has no foot at X 250 or 500. The nearest IOB edge to the new X 552 leg is 5 mm. The shoe outside edge is 11 from the datum, 1 clear of the skirt. Leg faces at the boundary are flush. Check the installed hardware and harness bend radii. No leg enters the reserved utility rectangles, electrical boxes or slot footprints (assertions in frame2020.py).

The STEP simplifies profiles, keys, ferrules and fasteners and omits wiring and threads. Use the manual for fit, bonding, seat, guard and loaded acceptance tests.
