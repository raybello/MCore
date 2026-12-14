# SW-CAM · Design review

| Field | Value |
|---|---|
| Design commit | 901eb68 (PR #52, branch MCORE-56-sw-cam-design); review changes in the follow-up commit of the same PR |
| Reviewers | Project Manager under owner delegation (raybello; [MCORE-152](https://plane.raybello.com/voltpak/browse/MCORE-152/) approved) |
| Date | 2026-12-14 |
| Outcome | **Approved** with the decisions below |

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| F1 (Q1, P1) | Fine stage scribes in 4.8 mm tiles, coarse stage parks per tile | H | Accepted as designed (design 4.5) | this PR |
| F2 (Q2, P3) | ICD-05 "metal-free" fiducial keep-outs vs scribed fiducial crosses | M | Accepted: wording becomes "feature-free"; PGM-REQ intake [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/) | — (PGM-REQ) |
| F3 (Q3, P4) | Power-trace width: ICD-05 R6 200 µm vs plan.md 500 µm | M | Accepted: 500 µm (plan.md governs); necks ≤ 1 mm into DFT pads allowed when R03 passes; PGM-REQ intake [MCORE-154](https://plane.raybello.com/voltpak/browse/MCORE-154/). The skeleton already implements this (`P-NECK` warning, `P-MIN` error) | this PR / PGM-REQ |
| F4 (Q4, P5) | Placement-field centre in Fw: prove the sign, do not ask | M | **Proved: (0, +11) mm.** Nozzle (0, −22) in the ICD-08 station frame; flat toward bench +Y (decision 30) makes Fw the bench frame turned 180°; coarse ±25 mm → P_y ∈ [−3, 47] mm ∩ field → 50 × 28 mm centred (0, +11). Code default was already correct. Derivation in design.md §3, calcs [I], function `drc.place_field_from_geometry`, test `test_placement_field_derived_from_geometry_q4` (also asserts the opposite flat gives (0, −11)) | this PR |
| F5 (Q5, P6) | `M101` and the force-loop Δz | M | Decided: FW-MOT defines `M101` to fold Δz into the commanded pose; SW-CAM designed for it (design 4.4), `M50` fallback noted. FW-MOT intake [MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/) | this PR / FW-MOT |
| F6 (Q6, P7) | KiCad round-rect pads arrive as aperture macros | L | Accepted: `RoundRect` macro support is a 04-build task | 04-build |
| F7 (Q7, P2) | Seam offset meets R07 only with coarse read-back | M | Accepted: SW-ORC reads back the coarse encoder after each tile move and offsets the tile; required for R07; intake [MCORE-153](https://plane.raybello.com/voltpak/browse/MCORE-153/) kept | — (SW-ORC) |
| F8 (Q8, P8) | One tip for all passes; fine-stage residual assumption | L | Accepted: one tip for MVP. Fine-stage residual (0.5 µm 3σ) measured at M1 / TV-0 seams; `tile_um` reduced if worse | 04-build |

## Agent pre-review (agent:claude-sw-cam, 2026-12-14): items for the reviewer to decide

These are not review findings. Each one is an open question from `02-design/design.md` section 8 with the
recommended answer; design questions go to the Project Manager, none needs a purchase.

| # | Item | Severity (H/M/L) | Proposed resolution | Commit |
|---|---|---|---|---|
| P1 | Scribe moves by the fine stage in 4.8 mm tiles, not by the coarse stage (Q1) | H | Accept tiles: coarse repeat 5 µm cannot place 6 passes of one channel within fractions of a µm (calcs C, D) | |
| P2 | Seam offset meets R07 (≤ 1.0 µm 3σ) only if SW-ORC reads back the coarse encoder after each tile move and offsets the tile (0.82 vs 1.02 µm) (Q7) | M | Make it an SW-ORC requirement (intake to SW-ORC, MCORE-54) | |
| P3 | ICD-05 "metal-free" fiducial keep-outs contradict scribed fiducials (Q2) | M | PGM-REQ PR: "feature-free"; SW-CAM generates the crosses | |
| P4 | ICD-05 R6 power width 200 µm vs plan.md 500 µm (Q3) | M | PGM-REQ PR: 500 µm, ≤ 1 mm necks into DFT pads when R03 passes | |
| P5 | Placement-field centre (0, +11) mm in Fw (Q4) | L | Confirm; state it in ICD-03 / ICD-08 | |
| P6 | `M101` must fold the force-loop Δz into the commanded pose (Q5) | M | FW-MOT confirms or SW-CAM lifts relative to `M50` | |
| P7 | KiCad round-rect pads come as aperture macros (Q6) | L | Support the `RoundRect` macro in 04-build | |
| P8 | Fine-stage residual over ±2.4 mm (0.5 µm 3σ assumed) drives the seam and gap budgets | M | Measure in the M1 histograms and on TV-0 seams; reduce `tile_um` if it is worse | |
