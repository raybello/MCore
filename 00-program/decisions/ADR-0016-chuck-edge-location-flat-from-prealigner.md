# ADR-0016 · PRS chuck locates the wafer edge only; the flat angle comes from the prealigner

* Status: accepted (owner decision 2026-12-13 on PR #15, PRS-CHK Q3). Recorded by agent:claude-prs-chk; the owner's merge of this PR confirms the record.
* Date: 2026-12-13
* Plane: MCORE-25 (PRS-CHK), MCORE-63 (PGM-RSK)
* Related: PRS-CHK-R03, R08; ICD-03 §3.3; DR-03, DR-04; PRS-FST-R14; WIO-PAL-R03; SW-VIS-R03

## Context
plan.md v1.1 PRS-CHK-R03 asked for the wafer "edge and flat located by 3 retractable PEEK pins or a flat-finder
fence". The PRS-CHK design (PR #15, `stations/precision-station/units/vacuum-chuck/02-design/`) found that neither
option works:
* A pin that touches the wafer edge stands at r ≈ 50–53 mm. Any three pins spread around the wafer put at least
  one in the tine band |x| 43–53 mm of the fork paddle (ICD-03 §3.2), so it would have to retract whenever the
  paddle is present. Retracting needs an actuator on the moving fine-stage end effector, which PRS-FST-R14 does not
  allow, and it costs mass against PRS-CHK-R02 (≤ 90 g).
* A fixed fence on the flat locates nothing. The flat-to-centre distance varies by 0.86 mm across the SEMI
  flat-length range (calc §J), and nothing pushes the wafer onto the fence.

## Decision
The chuck locates the wafer **edge** with four fixed PEEK locators outside the paddle footprint (contact radius
50.3 mm, 45° lead-ins, capture ±3.05 mm, location 0.47 mm for a nominal wafer). The **flat is not located
mechanically**. Its angle comes from the WIO-PAL prealigner chain (±0.5° at PRS, ICD-03 §3.3). PRS-CHK-R03 is
reworded accordingly.

## Consequences
* There is no actuator, cable or extra air line on the fine stage. The chuck stays passive.
* The first pattern layer is aligned to the stage, not to the flat. The flat angle error (≤ ±0.5°) only rotates
  the pattern on the wafer, which is cosmetic. Every later step registers to the scribed wafer fiducials
  (SW-VIS-R03), so SYS-006 is unaffected.
* If a later product needs the pattern aligned to the flat, the options are an active pusher (a pneumatic line
  through the PRS-FST vacuum spiral) or a vision step that finds the flat. The camera cannot reach the flat with
  the 50 mm stages, so the vision route needs the v1.1 100 mm stages.
