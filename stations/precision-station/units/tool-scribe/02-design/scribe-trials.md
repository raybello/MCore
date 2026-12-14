# PRS-T1S · Scribe trials on bare Si (design validation, batch 1)

Status: plan, 2026-12-13, agent:claude-prs-t1s. Runs in S04–S05 (2027-01-25 → 2027-02-21) once the PRS stack
(M1), the dock and this tool are built. It is design validation that feeds PRC-RCP (MCORE-58) and the R05–R07
verification; it does not replace them. Numbers in brackets point to `calcs/t1s_calcs_output.txt`.

## Wafer budget: one wafer
Owner decision 2026-12-13 (via the coordinator): 9 of the 10 batch 1 bare wafers go to oxidation and Cr/Au
(batch 2), so **one bare wafer (W1)** is left for these trials until more are bought.

The plan fits on W1 because resist is cheap and strippable: the wafer is coated, scribed, inspected, stripped
(acetone, then IPA rinse, spin-dry, per the SAF-HAZ SOP) and recoated. Five coats are planned (4 strip/recoat
cycles). The worst coat uses 34 % of the 50 × 50 mm patterning field [K]:

| Coat | Trials | Field used [K] | Path |
|---|---|---|---|
| 1 | T2 force ladder (tip A), T3 gap matrix (tip A), T4 speed sweep | 138 mm² (6 %) | 1.5 m |
| 2 | T5 wear 0–25 m + width witnesses | 824 mm² (33 %) | 25.1 m |
| 3 | T5 wear 25–50 m + witnesses + end-of-life force ladder | 838 mm² (34 %) | 25.2 m |
| 4 | T2 + T3 with tip B (R 5 µm), if the second radius is bought | 80 mm² (3 %) | 1.1 m |
| 5 | T6 bare-Si scratch, no resist (destructive, last) | 28 mm² (1 %) | 0.1 m |

**Risk:** a single wafer has no spare. A crack or chip in handling, or contamination that the strip does not remove,
ends the trials until a new wafer arrives. **Owner decision 2026-12-14 (design review): buy 2 more** bare wafers of the
same listing (CAD 45.99 = USD 32.00 each, about **USD 64** for 2; master BOM LL-08a) to arrive by **2027-01-25**, the trial start. One is a spare
for W1; the other allows a second tip radius on a fresh surface if coat 4 shows residue from earlier strips. If no
more wafers are bought, the trials still run on W1 in the order above, so the most valuable data (T2, T3, then T5)
comes first.

## Why bare Si is a valid first trial, and what it cannot show
* Resist on Si cuts like resist on Au as far as the resist is concerned: the force to clear, the width at the top
  and the gap built by passes all depend on tip and resist [A]. Cleared Si is easy to see (bare Si against a
  coloured resist film).
* Si is about 12× harder than thin Au [A]. Above the clearing force, the tip rides on Si instead of ploughing the
  metal, so bare Si **cannot** give the upper end of the window on Cr/Au, nor show Au/Cr damage or etch-mask
  quality. Those come from the TV-0 DOE on batch 2 (PRC-RCP).
* Si itself is damaged above about 7.8 mN with R = 2 µm and 49 mN with R = 5 µm (mean Hertz pressure = Si
  hardness) [A]. The width trials stay below these loads; T6 goes above them on purpose, last.

## Prerequisites
* PRS stack running: coarse XY, fine stage with `M100` force loop (FW-MOT) and telemetry `M110`, microscope 10×
  with SW-VIS edge fitting (manual image analysis is acceptable for M2), dock with the tool seated.
* Tool calibrated: k and the 3rd-order ratio fit on a 1 mg balance (design R01), zero tared, R14 touch-mark done.
* Resist coat by hand on the CTS spinner: dehydration bake, S1813-class resist spun to 1.2–1.5 µm (CTS-SPN spin
  curve), soft bake per the resist datasheet. Measure the thickness of each coat by colour against the CTS spin
  chart, or on a step if a profiler is available.
* Amber light only (DR-11) while resist is on the wafer.

## Trials
Every trial records: tip ID, coat number, set-point, measured force (mean, σ, min/max from `M110`), speed,
temperature at the tool, and 10× images at 3 points along each line. Line width is measured at the resist top and
at the trench bottom where the edge is visible.

| ID | Purpose (requirement) | Design | Measure | Pass / output |
|---|---|---|---|---|
| T0 | Sensor and loop check (R01, R02, R12) | tip in air, then held on the wafer at 1, 1.7, 5, 20 mN for 60 s each; steps of 0.1 mN at 1.7 mN | force noise at 200 Hz, step response, drift | σ ≤ 0.033 mN at 200 Hz; 0.1 mN steps resolved; regulation ±10 % |
| T1 | Breakaway and stops (R08) | off the wafer, tip pushed on the balance pan until the cartridge lets go, 10 repeats | breakaway force | 212–288 mN, always < 300 mN |
| T2 | Force vs line width (R06) | 12 forces × 3 speeds (0.5, 2, 5 mm/s) × 3 repeats, 3 mm lines at 100 µm pitch. Tip A (R 2 µm): 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0 mN (below 7.8 mN). Tip B (R 5 µm): 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20 mN | width vs force; clearing force (lowest force with the Si exposed along 100 % of the line) | width-vs-force curve per tip; F_clear; nominal force = F_clear × 1.3 (proposal to PRC-RCP) |
| T3 | Passes per 20 µm gap (R06, risk R17, SYS-004) | at F_clear, 1.3 F_clear and 1.6 F_clear: pass pitch = 0.5, 0.7 and 0.9 × measured width; N = 2…10 passes stepped so the nominal gap spans 10–30 µm. 3 mm long structures at 200 µm spacing | gap width, residual resist islands or ridges inside the gap, edge roughness (RMS of the fitted edge, 1 µm sampling) | smallest N giving a clean 20 µm gap; gap width ±2 µm (3σ) (SYS-005 target); edge roughness ≤ 1 µm RMS (R05) |
| T4 | Speed (R02) | 2 forces (F_clear, 1.3 F_clear) × 6 speeds (0.5, 1, 2, 3, 4, 5 mm/s) × 3, 10 mm lines | force regulation during the stroke, width vs speed | regulation ±10 % at all speeds; highest speed with unchanged width |
| T5 | Tip wear (R07) | 50 m at the nominal force and 5 mm/s as 40 mm lines at 30 µm pitch, coats 2 and 3 (2 × 25 m). Width witnesses: 5 lines at the nominal force after every 5 m | witness width vs distance | width growth ≤ 20 % at 50 m; tip image at 10× before and after |
| T6 | Si damage onset (design check of [A]) | no resist, 10 forces from 2 to 60 mN × 3 lines, tip A last (it is the end of its life) | visible scratch/crack on Si vs force | compare with 7.8 mN (R 2 µm) and 49 mN (R 5 µm) [A] |

Run time estimate: T5 is 50 m at 5 mm/s = 2.8 h of scribing plus moves; the other trials take about a day in total,
plus one strip/recoat cycle per coat (≈ 1 h each by hand).

## Outputs
* Results go to the unit's verification stage when it opens (`05-verification/results/`) or, if the unit is still in
  build, to `04-build/build-log.md` with the raw data alongside. Nothing is written in later stage folders early.
* Width-vs-force curves, F_clear and passes-per-gap go to PRC-RCP (MCORE-58) as the starting point of the TV-0 DOE
  on batch 2, which then confirms the window on Cr/Au.
* If F_clear with R 2 µm is above 7.8 mN (harder resist than assumed), the R 2 µm tip cannot clear resist on Si
  without damaging it; switch the trials to tip B and report to PRC-RCP (risk R2).
