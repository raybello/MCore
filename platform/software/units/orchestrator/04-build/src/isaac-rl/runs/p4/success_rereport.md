| Run | Episodes | GPU success old flag | GPU success new flag | of which unresolved (< 1 mm) | GPU violation / red | Native success (graded subset) |
|---|---|---|---|---|---|---|
| Gen 0 gate (model_99, 194 legs, runs/p4/gen0) | 194 | 194 (100.00 %) | 193 (99.48 %) | 2 | 1 / 0 | 193/194 |
| Gen 1 first policy, failed gate (model_348, runs/p4/gen1_v1_failed) | 278 | 276 (99.28 %) | 244 (87.77 %) | 6 | 34 / 7 | 245/278 |
| Gen 1 zero offsets (runs/p4/gen1_nominal) | 278 | 278 (100.00 %) | 278 (100.00 %) | 54 | 0 / 0 | 278/278 |
| Gen 1 gate, heuristic 10 mm gate (runs/p4/gen1_heuristic_gate) | 278 | 278 (100.00 %) | 275 (98.92 %) | 49 | 3 / 0 | 277/278 |
| Gen 1 gate, gap 16 mm (runs/p4/gen1_gap16) | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | 278/278 |
| Gen 1 gate, MCORE-274 exact gap 5 mm, per pair | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | n/a |
| Gen 1 gate, MCORE-274 exact gap 100 mm, per pair | 278 | 278 (100.00 %) | 278 (100.00 %) | 55 | 0 / 0 | 278/278 |
| Gen 1 gate, MCORE-274 exact gap 5 mm, global S (runs/p4/gen1, accepted) | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | 278/278 |
| Gen 1 gate, MCORE-274 exact gap 100 mm, global S | 278 | 278 (100.00 %) | 278 (100.00 %) | 53 | 0 / 0 | n/a |
| TOPP-RA baseline, Gen 1 legs (278/278) | 278 | 278 (100.00 %) | 278 (100.00 %) | 58 | 0 / 0 | n/a |
| TOPP-RA baseline, Gen 1 legs, strict corners | 278 | 278 (100.00 %) | 278 (100.00 %) | 58 | 0 / 0 | n/a |
| TOPP-RA baseline, Gen 2 legs | 152 | 152 (100.00 %) | 152 (100.00 %) | 68 | 0 / 0 | n/a |
| Gen 2 gate, first 116 legs (runs/p4/gen2_first116) | 116 | 116 (100.00 %) | 116 (100.00 %) | 49 | 0 / 0 | 116/116 |
| Gen 2 re-gate, vacuum on (152 legs, runs/p4/gen2) | 152 | 152 (100.00 %) | 152 (100.00 %) | 66 | 0 / 0 | 152/152 |
| Gen 2 re-gate, vacuum loss | 152 | 0 (0.00 %) | 0 (0.00 %) | 0 | 10 / 8 | 0/152 |
| Gen 2 re-gate, gravity only | 152 | 17 (11.18 %) | 17 (11.18 %) | 2 | 0 / 0 | 17/152 |
| Gen 2 legs, safe stop (vacuum loss) | 152 | 54 (35.53 %) | 45 (29.60 %) | 3 | 9 / 0 | n/a |
| Gen 3 split gate, policy (model_449, floor off) | 2048 | 2027 (98.98 %) | 1774 (86.62 %) | 314 | 252 / 1 | 382/587 |
| Gen 3 split gate, TOPP control (floor off) | 2048 | 2025 (98.88 %) | 1777 (86.77 %) | 318 | 249 / 6 | n/a |
| Gen 3 split gate, policy (floor on) | 2048 | 2027 (98.98 %) | 1774 (86.62 %) | 314 | 252 / 1 | n/a |
| Gen 3 split gate, TOPP control (floor on) | 2048 | 2025 (98.88 %) | 1777 (86.77 %) | 318 | 249 / 6 | n/a |
| Gen 4 split gate, policy (model_749, seed 9466) | 2048 | 2018 (98.53 %) | 1752 (85.55 %) | 321 | 265 / 5 | n/a |
| Gen 4 split gate, TOPP control (seed 9466) | 2048 | 2020 (98.63 %) | 1747 (85.30 %) | 314 | 272 / 7 | n/a |
| Drive study: integral Gen 3 legs, feedforward on | 66 | 60 (90.91 %) | 50 (75.76 %) | 11 | 2 / 0 | n/a |
| Drive study: feedforward on, plant model error | 66 | 49 (74.24 %) | 38 (57.58 %) | 5 | 11 / 0 | n/a |
