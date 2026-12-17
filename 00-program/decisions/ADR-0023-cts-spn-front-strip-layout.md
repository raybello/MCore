# ADR-0023 · CTS-SPN to the front strip; ARM-RCK plate C to the vacated CTS zone

* Status: **accepted** (owner item 25, 2026-12-16: layout E and both deviations; PM decision on F3: option (a)).
  **In effect** with the placement PR ([MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/), 2026-12-16):
  placements.yaml, CTS-SPN and ARM-RCK placements and export, re-taught hand-offs, all four SW-ORC allowances removed,
  the ARM-WEE fork in the twin (F3: 11.2 mm to the raised lid, rule 10; no lid-stroke change). Loading the real fork
  also needed three PM-approved re-teaches outside CTS (WET heading 169°, WIO-CAS slot 1 raised exit) and a CUR-HOT
  plate correction (root cut sign error against ICD-03 §3.3); see the placement PR.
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

## Decision (accepted 2026-12-16)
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
4. **F3** is cleared independently of the layout, by PM decision **(a)**: the SW-ORC twin carries the real ARM-WEE
   fork geometry in the flange frame (CTS-SPN design D4 measured 12.0 mm with it). A 58–60 mm lid stroke (CTS-C02
   alternate SMC CXSM10-60; 58 mm gives 10.4 mm on the allocation model, 11.5 mm exact) is the fallback, used only
   if the real fork still fails.
5. ICD-01 §1.5 records two approved deviations, each with the conditions the owner set:
   * **CTS base plate 28 mm from the front door inner face** (rule 30). Condition (a): no dispense with a front door
     open. This is proven by the hardware chain SF-02 → MAIN → WET PERMIT → K3/K4 → WET valve rail → V9/V10 (3/2
     exhausting, in series with the lid switch). The SW-ORC precondition gap is filed as
     [MCORE-251](https://plane.raybello.com/voltpak/browse/MCORE-251/). Condition (b): solvent capture holds. The
     worst-case bowl-gap inflow is 2.45 m/s against 0.4 m/s (6.1×) and vapour stays ≤ 20.8 % LEL against 25 %. The
     coater branch calc gap is filed as [MCORE-252](https://plane.raybello.com/voltpak/browse/MCORE-252/).
     Evidence: study §11.
   * **Chemistry tray 82 mm from the arm axis** (keep-out 100). Conditions: the tray stays ≤ 112 mm above the deck;
     the twin checks the coater as a station body on every path.

## Consequences
* **Strict twin, layout E:**
  * CTS place and pick pass every SW-ORC rule: self 6.7 mm, other stations ≥ 25.0 mm, smallest structure margin
    18.4 mm (fork tines to the door R hinge frame, 48.4 / 30), walls 50.4 mm, joint margin 27.7°. F3 is cleared by
    item 4. These are the numbers on main after the park cradle (PR #84); before it they were the same except
    structure 24.4 mm to the park rest P04, which PR #84 removed.
  * Every other hand-off and tool change passes or is unchanged. RCK:3 gains joint margin: 11.4° → 29.5°.
  * The PRS → CTS and CTS → CUR wafer transits and the CTS ↔ park transits plan and pass with no exclusion
    (main after PR #84).
* **SW-ORC**, in the placement PR, drops `cts-handoff-link4-base`, `cts-handoff-riser-arm-int` and the CTS staging leg,
  plus `cts-lid-arm-int-neck` once the real fork geometry is in the twin (item 4).
  `arm-self-fold-arm-int-r06` is a park allowance: the park was re-taught on the cradle in PR #84 (MCORE-240), and
  no CTS move in layout E needs it.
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
