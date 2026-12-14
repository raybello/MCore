# SW-CAM · Design-to-toolpath — Requirements

Seeded from plan.md 7.4.3 on scaffold. This file is now the controlled copy for this unit.
Rev. A, 2026-12-14, agent:claude-sw-cam ([MCORE-56](https://plane.raybello.com/voltpak/browse/MCORE-56/)).
R01–R05 keep the plan.md v1.2 wording word for word; the "Refined" notes below them add numbers taken from the
requirement each one serves and never weaken a target. R06–R14 are added. IDs are never renumbered.

## Concept (plan.md 1.1, ADR-0008, ADR-0009)
SW-CAM turns a single-layer circuit layout (KiCad, exported as Gerber X2 + position file) into the jobs the
precision station runs: **scribe** isolation outlines through the 1.3 µm positive resist (the etch then removes
the metal under every scribed line), **dispense** dots of silver epoxy, **placement** of parts, and the **probe**
test list on the ICD-05 DFT pad array. It is a Python library and CLI with no hardware of its own; SW-ORC executes
its jobs over ICD-06 after SW-VIS registration.

## Requirements

| ID | Requirement | Target | Ver. |
|---|---|---|---|
| SW-CAM-R01 | Design kit | KiCad template: 4-inch wafer outline, 50 × 50 field, fiducials, DFT pad array footprint (ICD-05), thin-film DRC (min 20/20 µm, power ≥ 500 µm and sized by the R03 drop check, edge keep-out; 200 µm gives a 12 % drop at TV-1 current, calc D2) | T |
| SW-CAM-R02 | Scribe paths | Gerber/DXF copper → isolation outlines (offset polygons), path ordering, lead-in/out, force/speed per path | T |
| SW-CAM-R03 | Resistance check | computes trace resistance from sheet resistance; warns if a net drops > 5 % of supply | T |
| SW-CAM-R04 | Other jobs | dispense dots from paste layer, placement list from position file, probe test list from netlist + DFT map | T |
| SW-CAM-R05 | Preview | job preview image overlaid on the wafer map | D |
| SW-CAM-R06 | Multi-pass isolation channel | every net is enclosed by a cleared channel of nominal width W_iso = 20 µm (50 µm around DFT pads, ICD-05 §5.1) built from n parallel passes of single-line width w (3–8 µm, PRS-T1S-R06) with overlap ≥ 30 % (ADR-0008, risk R17); the geometric error the CAM itself adds to any channel edge ≤ 0.1 µm; no pass centre-line closer than w/2 to any copper | T |
| SW-CAM-R07 | Field, tiling and stitching | every scribe, dispense and probe point inside the 50 × 50 mm patterning field (SYS-003); scribe work split into tiles whose fine-stage moves stay inside ±2.5 mm (PRS-FST-R01 ±3 mm minus a 0.5 mm margin); paths crossing a tile seam overlap by ≥ 2 w; the seam offset budget (coarse step error) ≤ 1.0 µm 3σ, shown by calc | A, T |
| SW-CAM-R08 | Machine program | jobs rendered to the ICD-06 §6.2 command set only (G0, G1, G4, M53, M100, M101, M110, M111 and the board-B Cartesian G1), one command per line with its board, after applying the SW-VIS registration (similarity, SW-VIS-R03) and the tool working-point offset (PRS-T1S-R14, PRS-T4N-R06); coordinates quantised to 10 nm; force set-points within 1–20 mN (PRS-T1S-R01, R13) and speeds within 0.5–5 mm/s (PRS-T1S-R02) or the job is refused | T |
| SW-CAM-R09 | Job record | each job is a versioned YAML/JSON file carrying the SHA-256 of every input file, the SW-CAM version, the tool and process parameters used and the result of every check; the same inputs give a byte-identical job (SYS-019) | T |
| SW-CAM-R10 | Cycle time and tip use | each scribe job reports scribed length, pass count, touchdowns and an estimated run time (moves, touchdowns, coarse steps, command streaming); it warns when a TV-1 scribe exceeds 2 h or 50 m of tip life (risk R17 triggers, PRS-T1S-R07) | T |
| SW-CAM-R11 | Placement and dispense reach | every placed part centre inside the 28 × 50 mm placement field (SYS-003, calc D1) and outside the ICD-05 §5.4 probe-card keep-outs (3.0 mm on −Y of the array, 1.0 mm elsewhere); dispense dots Ø 100–300 µm (PRS-T3D-R02) | T |
| SW-CAM-R12 | Thin-film DRC on the fabrication data | the R01 rules are checked again on the Gerber input (not only in KiCad): min trace 20 µm, min gap 20 µm, power nets ≥ 500 µm, no other net within 50 µm of a DFT pad, no copper within the fiducial keep-outs (1.0 mm global, 200 µm local, ICD-05 §5.2, §5.5), field and edge keep-out; a job is not written while an error remains | T |
| SW-CAM-R13 | Platform and speed | Python 3.12, runs on the N100 cell PC (plan.md 7.4); a TV-1 job (all four job types) is generated in ≤ 60 s | T |
| SW-CAM-R14 | Tests | pytest + ruff in the code-units CI; ≥ 80 % line coverage; synthetic boards including TV-0 and TV-1 (PRC-TVY-R01, R02) exercised end to end | T |

### Refined notes (do not change the targets above)
* **R01** — "Fiducials" = the 4 global crosses at (±24, ±24) mm in Fw (ICD-05 §5.5) and the F1/F2 crosses of every
  DFT array (ICD-05 §5.2). Under isolation routing a fiducial is a **scribed** cross (metal removed) in unbroken
  metal; SW-CAM generates it from the ICD-05 positions, so the designer only reserves its keep-out (question Q2).
  Power ≥ 500 µm: calc D2 (plan_v1_1_calcs.py) gives 480 µm for ≤ 5 % at 20 mA over 2 × 20 mm; ICD-05 §5.3 R6 still
  says 200 µm (question Q3, PGM-REQ). "Edge keep-out" = everything outside the 50 × 50 mm field, which keeps the
  Ø 100 mm wafer edge ≥ 14.6 mm away.
* **R02** — Input is Gerber RS-274X with X2 attributes as KiCad 8 exports it (`%TO.N` net, `%TO.P` pad). DXF is
  read as closed polylines on a copper layer, with no net names (connectivity is computed). "Lead-in/out" = a
  force-controlled touchdown on the path itself, a dwell until the force loop settles, and a closing overrun on
  closed loops (design §4.4).
* **R03** — Sheet resistance 0.15 Ω/□ (ρ 3.0 × 10⁻⁸ Ω·m, 200 nm Au; calc D2). The drop is supply plus return, from
  the DFT supply pads to each load pin, at the load currents given in the board's `cam.yaml`.
* **R04** — "Netlist + DFT map" = the X2 net attributes of the copper and the DFT pad array (ICD-05 §5.3); the
  output is `dft_map.yaml` (ICD-05 R7). Dispense dots are placed on the paste-layer apertures; parts come from the
  KiCad `.pos` file.
* **R05** — The preview is a PNG: wafer outline, field, placement field, tiles, every pass, fiducials, dots, parts
  and probe sites, with the job's key numbers in the caption. SW-UI shows it before a run.
* **R06** — The channel width W_iso is what SYS-004/005 call the gap where two nets are far apart (the metal
  between channels stays as floating islands, ADR-0008). Where two nets are closer than 2 W_iso, the channels
  merge and the whole design gap is cleared.
* **R07** — Tiles exist because the coarse stage repeats to only 5 µm (PRS-CXY-R04) while the passes of one
  channel must sit within fractions of a µm of each other; the fine stage (50 nm resolution) does every scribe move.
* **R08** — The force set-point and speed come from the PRC-RCP-R02 scribe window; until it exists the defaults are
  PRS-T1S's (2 mN at 2 mm/s). 20 mN is the PRS-T1S-R13 lateral-stiffness limit for scribing.
* **R10** — Command streaming: ICD-06 §6.2 is strictly one command per acknowledgement, so very short segments limit
  speed. The estimate uses 2 ms per command (UNVERIFIED, measured on FW-MOT in 04-build).

## Dependencies
| Unit / document | What SW-CAM needs | Status |
|---|---|---|
| ICD-05 (PGM-REQ, [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | DFT array geometry, net rules, fiducials, keep-outs | draft M0; Q2, Q3 below |
| ICD-06 §6.2 (FW-MOT, [MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/)) | G-code subset, M100/M101 force control, M110 telemetry | fixed 2026-12-13 |
| ICD-03 §3.1 | wafer frame Fw | draft M0 |
| ICD-08, owner decision 30 | nozzle at (0, −22) bench; wafer flat toward bench +Y → placement field centre in Fw | derived, Q4 |
| SW-VIS ([MCORE-55](https://plane.raybello.com/voltpak/browse/MCORE-55/)) | registration `Similarity` (Fw → stage), fine/coarse stage mapping, autofocus surface map | build stage |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | executes the machine program, owns the run record (SYS-019) | requirements |
| PRS-T1S ([MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/)) | single-line width w vs force, flexure k = 105 N/m, force-loop bandwidth | build stage |
| PRS-FST, PRS-CXY | fine stroke ±3 mm, coarse repeat 5 µm / accuracy ±3 µm, settle 300 ms | build stage |
| PRC-RCP ([MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/)) | scribe window (force, speed, w, overlap), dispense dot size vs time | requirements |
| PRC-TVY ([MCORE-59](https://plane.raybello.com/voltpak/browse/MCORE-59/)) | TV-0 and TV-1 layouts (SW-CAM provides synthetic stand-ins until they exist) | requirements |
| PRS-T2P | probe-card keep-out (ICD-05 open item 05-3) | requirements |

## Open questions (each with the recommended answer; full list in the PR and design.md)
1. **Q1** Scribe with the fine stage in tiles (chosen) or with the coarse stage on long strokes? → tiles.
2. **Q2** ICD-05 calls the fiducial keep-out "metal-free"; under isolation routing the fiducial is a scribed cross
   in unbroken metal. → change ICD-05 wording to "feature-free (no other scribing)" via PGM-REQ.
3. **Q3** ICD-05 §5.3 R6 says power traces ≥ 200 µm; plan.md v1.2 says ≥ 500 µm. → update ICD-05 to 500 µm.
4. **Q4** Placement-field centre in Fw: (0, +11) mm, derived from ICD-08 and owner decision 30. → confirm.
