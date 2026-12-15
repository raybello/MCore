# WET-BNC · Build plan

Plane: [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) (WET-BNC).

Design: `../02-design/design.md`. Its Q7 option B and the round-2 PM review define the bowl. Nothing is ordered by
agents: order drafts go in `orders/` with status `draft`, and the owner places them. **WET-R03 is at JLCPCB CNC** (owner
decision 2026-12-15, PM item 25): it is a line of the program order `00-program/bom/orders/ORD-018-jlcpcb-cnc-large-aluminium.md`
(package `jlcpcb/`, owner item [MCORE-189](https://plane.raybello.com/voltpak/browse/MCORE-189/)), not a WET-BNC order. Drill and tap 4 × M3 on PCD 50 in W02 for its flange.

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| B1 CAM for the Carvera parts in queue order P8: W02, R04, R08, R09, W05, W06 ring, W06F disc, W06C collar, W07, W08, W09, W10, W11, W20 shells, W22 clamps, W06b trim ring (`carvera_rev1.py`: 58.4 h; R03 at JLCPCB) | Carvera Air | agent CAM, human mills | 58 | stock (B3) |
| B2 J01 shaft with the CTS-SPN J01 order (JLCPCB); S02 belt guard and W21 base plate with the CTS SendCutSend order | jlcpcb / sendcutsend | order drafts by the agent, the owner orders | — | — |
| B3 COTS order draft from `bom.csv`, listed below. Every line is UNVERIFIED until quoted | cots | agent drafts, owner orders | 2 | — |
| B4 **Bowl (Q7 option B).** (a) W06 ring from PP-H pipe Ø160 × 14.6 × 75. Profile the OD to 154 and the ID to 146 above the lip, from both ends (37 mm per side, long-reach 1/8 in end mill). Then the lip, hood, stub and R6 bellmouth. (b) W06F floor disc from 15 mm plate: radial O-ring groove, 6 PEEK M4 inserts from below, collar socket. (c) W06C collar: bore 40.8 → 42, faces. (d) Assemble with FFKM O-rings, lubricated only with DI water, and 6 × M4 A4 screws from below, torque 1.0 N m | Carvera + hand | human | (in B1) + 1 | B1 |
| B5 **DI leak test of the bowl joints before any chemistry** (PM decision Q7). (1) Bowl on the bench, drain plugged. (2) Fill with DI to the stub's inner bottom (about 100 ml), 30 min. (3) Check the joint underside and the collar base with dry tissue, and weigh the bowl before and after: **pass = no wet spot and < 0.5 g loss**. (4) Repeat after 10 thermal/handling cycles at commissioning. Record the result in `build-log.md` and attach a photo | hand | human | 1 | B4 |
| B6 Drive pod: reused CTS drive (turned +40.2°, raised 25 mm) on W02. Pod shells with their O-ring; conduit and harness; S-BX switch and the connector box on the cell side | hand | human | 4 | B1, B3 |
| B7 Install in the WET-EXH tray. Base plate, 2 wedges, 2 back-rim C-clamps: no hole in the tray. Lines fall ≥ 3° to the WET-EXH pedestal strip (bench x 170–190, y 563–595) | hand | human | 3 | B5, B6, WET-EXH pedestal (intake MCORE-212) |
| B8 Commissioning, listed below | hand + agent | human measures, agent records | 4 | B7, ELC-IOB expansion |
| B9 **First teach of the hand-off** (heading 166°, A = 25, 143 mm straight entry, 60 mm retreat, lift 25). Measure the joint margin along the entry: PM accepted 10.8° as thin. Record each joint's distance to its limit; if any is < 10°, stop and re-run `calcs/bnc_arm_check.py` with the taught pose | arm | human + agent | 2 | B7, ARM-INT |

## B3 COTS order draft lines
* 9 air-operated PTFE valves and 15 pilot/pot valves.
* S-BX switch.
* Regulator, reliefs and check valves.
* Round PP bottles with caps.
* PFA tubing and fittings.
* PEEK restrictors.
* EZO-EC interface and PT1000.
* Level sensor and reeds.
* FFKM O-rings.
* Fasteners.
* Stock: PP-H pipe Ø160 and Ø50, PP-H plate, HDPE, 6061 offcuts.

## B8 commissioning steps
1. Bowl exhaust with the lid closed, by hot-wire anemometer in the stub: 25.9–27.3 m³/h expected; ≤ 30 (fit W06b if above).
2. S-BX trip set to 28.9 Pa and checked by throttling the stub to 24 m³/h.
3. Solvent overspeed trip at 120 rpm, checked with SLV set.
4. Dispense limiter at 4.5 s.
5. Gravimetric calibration of each line (±10 %).
6. DI inlet check ≥ 5 MΩ·cm (`E_DI_QUALITY`).
7. Segregation logic test: every refused combination of calcs E.

## Handover to 05-verification (test plan items set by the review)
* **PID meter check of the solvent worst case at M3** (PM round 2). Pure acetone spin-off at the 120 rpm trip, bowl
  flow throttled to the 24 m³/h S-BX trip, PID probe in the stub: must read ≤ 25 % LEL (calc H4: 22.5 %). If above,
  lower the overspeed trip to 80 rpm and repeat.
* SAF-HAZ interlock tests for this unit: IT-04, IT-05, IT-06, IT-07, IT-09, IT-12.
* Hold-down and deliberate wafer break at 3000 rpm, lid closed (R16).
* Bowl joint leak record (B5) and the joint-margin record from the first teach (B9).
