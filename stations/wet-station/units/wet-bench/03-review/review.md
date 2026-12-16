# WET-BNC · Design review

| Field | Value |
|---|---|
| Unit | WET-BNC, Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC) |
| Design commit | PR #67 head (`02-design/` as passed by the agent design gate, revised in PM rounds 1 and 2) |
| Reviewers | Project Manager under owner delegation: round 1 and round 2 on 2026-12-15; owner decision Q1 (cost) on 2026-12-15; `GATE.md` signed `raybello` under the owner delegation (as PR #66) |
| Agent pre-review | agent:claude-wet-bnc, 2026-12-14. **This is not an approval.** |
| Date | 2026-12-15 |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | BOM $2,102 per cell vs the $900 allocation (+$1,202); the MV target $600 assumed the coater + $150 and did not count air-operated valves or 4 drain valves | H | **Closed: owner decision Q1 (2026-12-15, MCORE-210): about $2,000 accepted for rev 1**; levers (≈ $1,610) in the MV study and overrun tables of cost-allocations.md | this PR |
| P2 | The ICD-03 approach A = 40 puts the wafer into the raised lid skirt | H | A = 25 with a 65 mm lid stroke; ICD-03 change Q6 | this PR |
| P12 | Full-cycle check (owner request): with A = 20 and the CTS 55 mm stroke, the 143 mm straight entry through the shutter opening passes 19.2 mm from the closed CTS lid (rule 20) | H | **Fixed:** A = 25 + 65 mm stroke (same cylinder family): whole path incl. the entry scores 0.08, 42.1 mm to the CTS lid, joint margin 10.8°, skirt 16.9 mm; full-cycle GIF with exact BRepExtrema distances shows 0 red / 0 amber frames (`cad/bnc_cycle_gif.py`, `img/cycle.gif`, `img/cycle_clearance.png`) | this PR |
| P3 | A moving drain spout over 4 funnels passes over other funnels while it moves: no funnel order keeps oxidiser and solvent apart | H | Replaced by 4 NC drain valves + decoder + pneumatic dispense gating + AQX/SLV latches; 0 failing sequences of 1.74 M (calcs E1) | this PR |
| P4 | Acetone spin-off could take the bowl stub to ~76 % LEL for ≤ 10 s | H | **PM: Q10 not accepted.** Fixed in hardware: S-BX bowl-flow proof ≥ 24 m³/h, solvent rpm cap (overspeed trip 120 rpm), 4.5 s dispense limiter, 4 mm skirt annulus + bellmouth stub; worst case the hardware allows 22.5 % LEL at the stub, normal recipe (IPA chase) 13.1 % (calcs H4, H4n); PID check at M3 | this PR |
| P5 | Air-equilibrated DI water (1.25 MΩ·cm) barely exceeds the 1.2 trip | M | R20 + polishing cartridge; supply self-check before every run | this PR |
| P6 | The reused CTS drive plate does not fit the WET floor tray at any motor angle | M | W02 = the CTS M02 drawing with a trimmed outline; motor at −118°; turret 3.7/6.2 mm to the tray walls | this PR |
| P7 | The unit cannot bolt to the deck without piercing the WET-EXH floor tray; drains and supplies must cross the tray floor | M | Q2 (stand in the tray, ICD-01 deviation), Q3 (raised bulkhead pedestal, WET-EXH) | this PR |
| P8 | Rectangular pressurised supply bottles would yield at the relief pressure | M | Round PP bottles (Q4) | this PR |
| P9 | The bowl is 35 h of Carvera time and makes the M3 Carvera load 11 d late | M | Q7: tube-stock bowl (~6 h) | this PR |
| P13 | PM: frame 10 of the cycle GIF showed 1.0 mm between the closed lid and the bowl | M | **Fixed:** it was the exhaust stub modelled 1 mm proud of the bowl wall; the stub now ends flush (bellmouth) and the skirt is Ø138: 4.0 mm radial gap; lid centring on the twin-rod guide ±0.5 mm (design 3.1) | this PR |
| P14 | Found while placing the Q3 pedestal: the deck pass-through lies mostly under the motor turret; only a 20 × 32 mm strip is free | M | Pedestal in that strip with 8 lines at 8 mm pitch; drain lines 1/4 in falling ≥ 3° round the pod; WET-EXH intake MCORE-212 updated | this PR |
| P15 | PM Q2: restraint without holes and stability | M | W21 base plate + 2 wedges + 2 C-clamps over the back tray rim (the only side with room); tip angle 36°; spin reaction 1.6 N vs 11 N friction (calcs N) | this PR |
| P10 | CTS-SPN calcs B10 divides the spindle torque by the pulley ratio (should multiply: motor torque = 2 × spindle torque) | M | Not a WET-BNC item: intake on CTS-SPN; corrected the coater still passes (≈ 1.8×); WET uses the correct formula (2.2× at 3000 rpm) | intake |
| P11 | Unverified bought-part data: air-operated valve response, BLD-305S low speed, DI cartridge, PP–iodine compatibility, rinse mixing volume | L | 04-build open items OI-1…OI-5; margins in D2 (3σ ≤ ±8.9 %) and F1 | this PR |

## Reviewer findings (Project Manager under owner delegation)

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| R1 | Round 1: about 76 % LEL at the bowl stub breaks R14 and hazard row 12 by 3×; a recipe rule alone is a software-only control on a fire hazard (Q10 not accepted) | H | Round 2 accepted: hardware solvent rpm cap with a 120 rpm trip, S-BX flow proof in series with the solvent pilots, SLV latch until the DI flush, dispense limiter; 22.5 % worst case at the stub. The 1.11× margin is accepted as thin, with the PID check at M3 in the verification plan | e57a700 |
| R2 | Q2: show stability and restraint without holes | M | Accepted: base plate, 2 wedges, 2 C-clamps over the back rim; tip angle 36°; spin reaction 7× under friction | e57a700 |
| R3 | Frame 10 of the cycle GIF: 1.0 mm between the closed lid and the bowl (CTS has 2 mm) | M | Accepted: the stub was modelled 1 mm proud; now flush, 4.0 mm radial gap, lid centring ±0.5 mm | e57a700 |
| R4 | Q7: say which machine turns the bowl (no lathe on record) | M | Option B decided: two Carvera parts with an FFKM O-ring joint, a DI leak test of the joint before the first chemistry in the build procedure. Detailed inside the Ø157 limit (wall ring from pipe, floor disc, collar), 14.5 h | this PR |
| R5 | Polished DI required: add the cartridge to the site requirements and an inlet conductivity check | M | Accepted: `gtm/docs/site-requirements.md`, `E_DI_QUALITY` check before every run | e57a700 |
| R6 | Q6 joint margin 10.8° on the entry is thin | L | Accepted as thin; measure at the first teach (build plan) | this PR |
| R7 | The JLCPCB split parts (WET-R03, WEE-M01) that recover the M3 Carvera time are an owner purchase; WEE-M01 may get a tip chamfer from the CTS-SPN check | L | Not added to any order; raised by the PM with the owner | — |
| R8 | CTS-SPN calc B10 (pulley ratio): good catch; the intake is enough, the coater still passes at 1.8× | L | Intake MCORE-211 | — |

## Decisions

**PM review round 1, 2026-12-15 (PR #67):**

| # | Decision |
|---|---|
| Q2 | approved, with a no-hole restraint and a stability check (done: P15) |
| Q3, Q4, Q5, Q8, Q9, Q11 | approved as recommended |
| Q6 | approved; joint margin 10.8° accepted as thin |
| Q10 | not accepted; fixed in hardware (P4) |

**PM review round 2, 2026-12-15:**
* The Q10 fix is accepted (22.5 % worst case, 1.11× thin, PID check at M3).
* Q7 is option B with the DI leak test.
* The restraint, the 4.0 mm lid gap and the DI cartridge are accepted.
* The JLCPCB split is not ordered here.
* **Design review approved.**

**Owner decision Q1, 2026-12-15:** about $2,000 per cell accepted for rev 1; the levers go to the MV study.

**Gate:** `GATE.md` signed `raybello` under the owner delegation, 2026-12-15 (as PR #66).

## Post-review change: hand-off heading 166° → 169° (2026-12-16, PM-approved, [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/))

With the real ARM-WEE fork in the SW-ORC twin (F3, layout E placement PR) the fork neck M01 passed **2.32 mm** from the
WET-EXH shutter at heading 166° (rule 3, own station). The seat (195, 690, Z_s 150), A = 25, the 143 mm entry, the
60 mm retreat and the lift are unchanged; only the heading turns 3°, inside the 166–172° range of design §3.

| Heading | Neck → shutter (3) | Other stations (20) | Joint margin (10°) | Result |
|---|---|---|---|---|
| 166° (before) | 2.32 | 28.1 | 10.8 | FAIL |
| 168° | 3.19 | 23.8 | 13.6 | pass |
| **169° (taught)** | **3.57** | **21.9** (link4 → PRS-MFR column) | **14.9** | **pass** |
| 170° | 3.92 | 20.1 | 16.3 | pass (thin) |
| 172° | 3.6 | 17.2 | 19.0 | FAIL |

Intake [MCORE-254](https://plane.raybello.com/voltpak/browse/MCORE-254/) (WET-BNC / WET-EXH, ARM-WEE), closed by this PR. Render: `04-build/img/retaught_wet_bnc_heading.png`.
