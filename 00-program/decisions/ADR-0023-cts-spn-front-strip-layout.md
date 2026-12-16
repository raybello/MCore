# ADR-0023 · CTS-SPN to the front strip; ARM-RCK plate C to the vacated CTS zone

* Status: **proposed** (owner decision pending: study Q1–Q3)
* Date: 2026-12-16
* Plane: [MCORE-247](https://plane.raybello.com/voltpak/browse/MCORE-247/) (PGM-REQ), parent
  [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ); [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) (CTS-SPN),
  [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) (ARM-RCK), [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT F9 study)
* Study: `00-program/layout/cts-spn-study.md`, calcs `00-program/layout/calcs/cts_spn_study/`

## Context
On the strict SW-ORC twin (the real-cell configuration since PR #77), the CTS-SPN wafer hand-off at (535, 728),
heading 68°, fails three ways:

* the arm's own base touches link5 (self −1.4 mm, rule 5, finding F9);
* link6 and the fork enter the ARM-INT riser (−0.7 mm, rule 10; 368 mm³ overlap on exact geometry, F11);
* the fork neck passes 7.4 mm under the raised lid (rule 10, F3).

Today the simulated cell runs this hand-off only with three named exclusions (`cts-handoff-link4-base`,
`cts-handoff-riser-arm-int`, `cts-lid-arm-int-neck`), and the real cell refuses it. The ARM-INT F9 study
(MCORE-240) showed that no re-teach, fork variant or local coater move fixes it.

The cause is geometric. The CTS seat is low (Z_s 125 mm above the deck, under the arm's shoulder on its 200 mm
riser), and the 140 mm horizontal entry under the raised lid adds to the 170 mm fork reach. The flange therefore comes
back toward the arm base unless the heading is turned about 45° off radial. With the heading turned, the elbow swings
to one side and the forearm drops to 310–350 mm bench height over a wide arc, which must be free of stations by 20 mm.

## Decision (proposed)
1. **CTS-SPN moves to the open front strip between WIO and FDR.**
   * Seat (528, 140), Z_s 125 mm above the deck, paddle heading −22°.
   * The coater turns −90° about its spindle, so the fork approaches, releases and retreats exactly as today in the
     coater's own frame: A 20 mm, 140 mm entry, 60 mm retreat turned 4° counter-clockwise, away from the drive motor.
   * Its 5 location and clamp holes land on rev B deck grid holes. The coater is not modified.
2. **ARM-RCK base plate C** (rack slot 3 and the accessory block) moves +125 x, +475 y on the deck grid into the
   vacated CTS zone. Slot 3 goes (360, 200) → (485, 675). The parked dispense tool PRS-T3D moves with it.
3. Deck services move with the coater:
   * Ø40 exhaust hole (515, 778) → (578, 160), hole-sawn at install;
   * CTS harness slot (400, 675) → (400, 150), in the ORD-017 DXF before the order is placed;
   * exhaust hose about 0.6 → 1.3 m.
4. **F3** is cleared independently of the layout. SW-ORC carries the ARM-WEE fork geometry (CTS-SPN design D4:
   12.0 mm). The fallback is the 60 mm stroke lid cylinder (CTS-C02 alternate SMC CXSM10-60; 58 mm already gives
   10.4 mm).
5. ICD-01 gets two named deviations: the CTS base plate 28 mm from the front door inner face (rule 30), and the
   chemistry tray 82 mm from the arm axis (keep-out 100).

## Consequences
* **Strict twin, layout E:**
  * CTS place and pick pass every SW-ORC rule: self 6.7 mm, other stations ≥ 25.0 mm, structure ≥ 24.4 mm
    (24.7 mm exact), walls 50.4 mm, joint margin 27.7°. F3 is cleared by item 4.
  * Every other hand-off and tool change passes or is unchanged. RCK:3 gains joint margin: 11.4° → 29.5°.
  * The PRS → CTS and CTS → CUR wafer transits plan and pass.
* **SW-ORC** drops `cts-handoff-link4-base`, `cts-handoff-riser-arm-int` and the CTS staging leg, and, with item 4,
  `cts-lid-arm-int-neck`. `arm-self-fold-arm-int-r06` and the park allowances are not CTS items and stay until park
  is re-taught (MCORE-240, PR #80).
* **Cost:** about +$5 (hose). No part is remade, no allocation changes.
* **TV-1:** +1.2 s per wafer on a ~75 min run (+0.03 %).
* **Re-work (all units in build, no redesign):**
  * CTS-SPN: placement, deck holes;
  * ARM-RCK: plate C position, slot table;
  * FRM-BAS: deck DXF slot before ORD-017;
  * WET-EXH: branch orifice re-trim for +10.9 Pa;
  * ARM-INT: re-teach CTS and RCK:3;
  * SW-ORC: placements, `poses.RACK[3]`, retreat turn in the coater frame.
* **Service access:** better for the coater (directly behind the front door). Rack slots 1, 2 and 4 are reached over
  the 200 mm coater, and slot 3 sits at the back centre. Tool changes are done by the arm, so this affects
  maintenance only.
* **Rejected:**
  * A, swap with CUR-HOT: WET-EXH contact on both CTS and CUR, and the hotplate would sit next to PRS-MFR.
  * B, open the WET-EXH corner: even with the whole shell removed, the forearm hits the CUR-HOT hotplate and the
    WET-BNC lid lock.
  * C, move or rotate in the zone: PRS-MFR frame contact.
  * D, swap with FDR: PRS dock bar contact.
