# F9 feasibility study: the CTS-SPN hand-off and the arm's own base

Plane: [MCORE-240](https://plane.raybello.com/voltpak/browse/MCORE-240/) (ARM-INT), parent
[MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) (ARM-INT). Finding F9 is from SW-ORC design 8.7
(SW-UI branch MCORE-57-sw-ui-operator-app): on the CTS-SPN place and pick, the arm comes within 5 mm of its own base
(SW-ORC-R37). Requested by the PM on 2026-12-15, due 2026-12-17 12:00 Ottawa. Author: agent:claude-arm-int.

**Result: neither (a) a CTS-SPN move nor (b) a fork change fixes F9 in the present layout.
WEE-M01 does not need to change for F9, so ORD-018 can be placed as drafted.** The CTS hand-off stays refused on the
real cell. A fix needs a layout change: open space beside the CTS approach (recommendation below).

## Method

* **Arm self:** the SW-ORC check `twin/selfcol.py` (SW-UI branch, SW-ORC-R37). It uses the vendor reBot-DevArm B601-DM
  collision meshes @ 99255f66, decimated to 16 k faces per link. The decimation deviation of both bodies is
  subtracted, up to 2.5 mm per pair, so the results are conservative. Rule: 5 mm; contact is red.
* **Cell:** the SW-ORC twin rules (ICD-03 3.4): 20 mm to other stations, 10 mm to the station served, 30 mm to the
  walls, 10 mm to raised lids. Two known findings are left out of the cell minimum: F3 (the ARM-INT neck allocation
  7.4 mm under the CTS lid) and F2 (the WIO-CAS slot-5 top plate).
* **Paths:** the SW-ORC hand-off paths (`poses.wafer_path`). For CTS these are the 140 mm horizontal entry at
  Z_s + A under the raised lid, the hand-off, and the 60 mm retreat. They are swept at ≤ 4 mm TCP and ≤ 1° per joint
  (`sample_path`). Every IK seed of `poses.SEEDS` is tried, plus six wrist and elbow perturbations.
* **Fork model:** the SW-ORC / ARM-INT fork (`kinematics._make_fork`) with four variables: pitch, crank,
  horizontal reach LH and drop V, plus a lateral tool-plate offset. Its cell-rule bodies are the changer, the neck
  allocation, the ICD-03 tines and the wafer.
* **Scripts** are in this folder and their outputs in `out/`. Run them with the SW-ORC package that has `selfcol.py`
  on `PYTHONPATH`, after PR #77, or with an overlay.

## What fails today

![CTS place, current fork: worst sample](../../img/f9_cts_current.png)

* **One branch.** Only one IK branch reaches the CTS seat (535, 728, z 125) with the fork: the elbow over the base.
* **The pose clears; the motion doesn't.** The hand-off pose clears 7.2 mm (link1 to link4). As soon as the fork
  slides back toward the base, link5, link6 or the changer touch `base_link`. Those motions are the 60 mm retreat
  and the horizontal entry. Shortening the entry to 120, 100 or 80 mm does not help (−1.0 to −1.4 mm at each length). The
  measured contact is −1.4 to 0 mm.
* **Why.** The heading (68°) is only 12.5° off the radial direction from the arm axis (80.5°). Any approach along the
  radial direction folds the wrist into the base. The reach map shows this holds everywhere around the arm.

![Reach map](../../img/f9_reach_map.png)

`reach_map.py` puts a CTS-class hand-off (z_s 125, the same entry and retreat) at 24 bearings × 5 radii around the
arm, with the heading radial or turned ±45°:

* With the heading radial, no seat has an IK path.
* With the heading turned ±45°, the self check clears 6.5–11.7 mm almost everywhere. The arm then reaches with the
  elbow swung to one side of the approach, so it needs free space on that side.

## (b) Fork change

| Variants (`fork_study.py`, `lat_study.py`) | CTS self (5 mm) | Other hand-offs | Verdict |
|---|---|---|---|
| Today (pitch 30, crank −30, LH 170, V 60) | **−1.4** (base_link–link5) | every one passes: WIO-CAS 1/3/5 self ≥ 7.4, cell ≥ +1.1; WIO-PAL, CUR, WET, PRS chuck all pass; RCK:5 fork seat +16.7 | fails CTS only |
| 405 coarse: pitch 0–60, crank −60…+60, LH 130–210, V 20–100 | best −0.13 (pitch 60, crank −60, LH 130, V 100) | — | fail |
| 180 short-neck: pitch 45–75, crank −75…0, LH 50–110, V 100–180 | **17 pass CTS** (self 6.5–9.2, cell ≥ +0.1), e.g. pitch 60, crank −75, LH 90, V 140: 9.2 | **all 17 fail elsewhere:** WET-BNC links into the WET-EXH arm-side wall (−11.4 vs rule); PRS chuck: the neck under the dock bar (−2.3 vs the ICD-03 3.2 2 mm rule); some CUR no IK or joint margin < 10 | fail |
| Lateral tool-plate offset ±30, ±60, ±90 mm (4 base forks) | −0.6 … −1.4, or no IK | — | fail |

![Fork variant that clears CTS, at WET-BNC](../../img/f9_fork_variant_wet.png)

* **What clears CTS.** Only a short neck with a deep drop (LH ≤ 110, V ≥ 140) clears CTS: it keeps the wrist high
  and away from the base during the retreat.
* **Why it fails elsewhere.** A neck that rises 140–180 mm above the paddle cannot pass under the PRS dock bar
  (ICD-03 3.2 keeps the neck within H_w + 20.7 there). It also brings the wrist into the WET-EXH wall above the shutter
  opening.
* **Nothing in between works.** No pitch, crank, reach, drop or lateral offset satisfies CTS, WET and PRS together.
  **WEE-M01 does not need to change for F9.**

## (a) CTS-SPN move

The coater, its lid, the seat and the heading move and rotate together (`cts_move_study.py`). The slot-5 fork cradle
is now at (720, 410) (MCORE-226).

| Move (dx, dy mm, rotation deg; heading = 68 + rotation) | Self | Cell, governing pair | Verdict |
|---|---|---|---|
| dx −120…+80, dy −60…0, rotation −40…+40 (90 cases) | ≤ −0.9 where IK exists; 7.2–9.0 only with WET or wall contact | red: WET-EXH walls, PRS-T4N envelope, CUR wall, slot-5 cradle, PRS-MFR | fail |
| Rotation +50…+60 at dx −60…0 (heading 118–128), with and without the slot-5 cradle | 6.5–6.7 at +55/+60 | red: link6 into the slot-5 cradle; **with the cradle removed**, the fork tines or neck into the PRS-MFR front column (x 620) | fail |
| dx −40…−80, rotation +60…+80 (heading 128–148) | 6.4–8.7 | red: fork neck into PRS-MFR / PRS-FST / PRS-CXY, the slot-5 cradle, the PRS dock bar | fail |
| Heading 34–48 (left side), with WET-EXH + WET-BNC moved up to −60 x / +80 y (`wet_shift.py`) | 7.2–7.4 | red: link3/link4 into the WET-EXH front wall at every shift (the arm hits it at the hand-off pose itself) | fail |

![Coater rotated +60, slot-5 cradle removed: fork into PRS-MFR](../../img/f9_cts_rot60.png)

**The ±45° approach needs room for the elbow:** on the right it swings over the PRS front (PRS-MFR column, dock bar,
slot-5 cradle); on the left it swings into the WET-EXH sub-enclosure. Neither side has room in this layout.

What a move would touch: the CTS-SPN deck plate and placement (`placements.yaml` CTS-SPN, `handoffs`), the CTS
lid arm orientation, the CTS exhaust pass-through at (515, 778) (ICD-01 §1.6, FRM-BAS deck hole), and the ARM-RCK
slot-5 fork cradle (right side). CTS-SPN's machined parts (the CTS-M03 bearing housing is an optional line in
ORD-018; the M2 Carvera batch) do not depend on the coater's position on the deck. A move changes the deck plate
holes and the exhaust pass-through, not the coater parts.

## Other levers checked (ARM-INT side)

| Lever | Result |
|---|---|
| Arm mount yaw 0…180° (`yaw_study.py`) | the same branch, relabelled in J1: self −1.1 … −1.4 at every yaw |
| Riser height 100–300 mm (`riser_study.py`, today 200) | self −1.3 … −2.8 at every height; ≥ 225 mm also hits WET-EXH |
| CTS seat raised z +40 / +80 / +120 | +40: −1.3; higher: no IK |

## Recommendation

**Recommendation: a cell-layout study for CTS-SPN (PGM-REQ, owner decision), not a fork change.**

* **Where.** The reach map gives the shape of a fix: a CTS seat whose approach heading is about 45° off radial, with
  the elbow side free of other stations by 20 mm.
* **Candidates.** Two layout options are worth testing in the twin:
  1. **Swap CTS-SPN with CUR-HOT** (left side, bearing ~180°). The reach map is green there with the heading turned
     +45°. CUR's hotplate is the station that needs the least reach, and it is not in a sub-enclosure.
  2. **Narrow the WET-EXH sub-enclosure's front-right corner** to open the left-side elbow space for the CTS heading
     34–48° (self 7.2–7.4 there). This needs a WET-EXH redesign.
* **Until then** CTS stays refused on the real cell. SW-ORC keeps its simulation-only allowance
  `cts-handoff-link4-base`, unchanged.
* **The park-cradle PR** carries F9 as open and leaves the CTS teach unchanged.

## Files

`fork_study.py`, `lat_study.py`, `cts_move_study.py`, `wet_shift.py`, `yaw_study.py`, `riser_study.py`, `reach_map.py`,
`plot_reach_map.py`, `f9_renders.py`; outputs in `out/`; renders `../../img/f9_*.png`.
