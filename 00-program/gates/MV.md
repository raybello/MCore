---
gate: MV
plane: MCORE-122
date: 2027-03-07
status: open
approved_by:
---
# Gate MV — Visual mock-up freeze — due 2027-03-07 · [MCORE-122](https://plane.raybello.com/voltpak/browse/MCORE-122/)

Signed by the owner only. Criteria: plan.md v1.2 section 10.2 (MV), owner decision 35 (2026-12-14), CAD conventions
ADR-0018. MV is a design gate: it releases no unit and does not move any unit's release gate (`gate:` in
`00-program/units.yaml` stays M0…M6). Every row needs evidence (repo path or URL); "Missing" lists what still stands
between the row and OK.

| Exit criterion | Evidence | OK |
|---|---|---|
| Every hardware/electronics unit has approved requirements (01-requirements gate passed) | `python3 tools/unit.py status`; table below. **Missing:** 20 of 29 units still at `requirements` on 2026-12-14 (CTS-HOT dropped by ADR-0021). | |
| Every hardware/electronics unit has committed CAD exported per ADR-0018 (`<unit>/02-design/cad/export/<UNIT>.step` + `.glb`, or a `step:` mapping in `00-program/layout/placements.yaml` for units designed before ADR-0018) | `build/cell_report.md` from `tools/assemble_cell.py` (CI artifact `mcore-cell`). **Missing:** 20 of 29 units have no CAD and render as envelopes (2026-12-14: 9 from CAD; CTS-HOT dropped by ADR-0021). | |
| Exterior-visible parts accurate in shape and position: FRM-BAS, FRM-ENC, ARM-INT/ATC/WEE/RCK, every station, every tool | `docs/img/mcore-cell.png`; `00-program/layout/placements.yaml` with every `status:` saying where the placement comes from (no PROVISIONAL left). **Missing:** PRS station position on the deck is provisional (zone centre); FRM-ENC and the arm have no CAD. | |
| Internals of M4-gate units may be envelope-accurate (true outer size and mounting interfaces) | PRS-T2P, PRS-T3D, PRS-T4N, FDR-TAP, FDR-TRY, FDR-UPC, ELC-TMB: their 02-design gate (design pulled forward to S04–S06, plan 10.1/10.3) with outer size and mounting interface in the export | |
| The full cell assembles automatically into STEP + GLB | `.github/workflows/cell-render.yml` run on `main` (artifacts `cell.step`, `cell.glb`, `mcore-cell.png`); `python3 tools/assemble_cell.py` 0 placement warnings | |
| Per-part material/colour data present | `00-program/layout/materials.yaml`; `build/cell_report.md` "Materials" column all `0 default` | |
| Owner signs this file | `status: passed`, `approved_by: raybello`, date | |

## Unit status (2026-12-14, `main` + this PR)

| Unit | Plane | Release gate | Stage | Requirements | CAD in the cell | MV scope | OK |
|---|---|---|---|---|---|---|---|
| PRS-MFR | [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/) | M1 | build | passed | mapped: `stations/precision-station/units/metrology-frame/02-design/cad/step/PRS-MFR_assembly_h272p5.step` | exterior accurate | |
| PRS-CXY | [MCORE-23](https://plane.raybello.com/voltpak/browse/MCORE-23/) | M1 | build | passed | mapped: `stations/precision-station/units/coarse-xy-stage/02-design/cad/step/cxy_assembly.step` | exterior accurate | |
| PRS-FST | [MCORE-24](https://plane.raybello.com/voltpak/browse/MCORE-24/) | M1 | build | passed | mapped: `stations/precision-station/units/fine-stage/02-design/cad/PRS-FST_mcore-parts_assembly.step` | exterior accurate | |
| PRS-CHK | [MCORE-25](https://plane.raybello.com/voltpak/browse/MCORE-25/) | M1 | build | passed | mapped: `stations/precision-station/units/vacuum-chuck/02-design/cad/PRS-CHK_assembly.step` | exterior accurate | |
| PRS-OPT | [MCORE-26](https://plane.raybello.com/voltpak/browse/MCORE-26/) | M1 | review | passed | mapped: `stations/precision-station/units/microscope/02-design/cad/prs_opt_assembly.step` | exterior accurate | |
| PRS-DCK | [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/) | M2 | build | passed | mapped: `stations/precision-station/units/tool-dock/02-design/cad/PRS-DCK_assembly.step` | exterior accurate | |
| PRS-T1S | [MCORE-28](https://plane.raybello.com/voltpak/browse/MCORE-28/) | M2 | build | passed | mapped: `stations/precision-station/units/tool-scribe/02-design/cad/PRS-T1S_assembly.step` | exterior accurate | |
| PRS-T2P | [MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| PRS-T3D | [MCORE-30](https://plane.raybello.com/voltpak/browse/MCORE-30/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| PRS-T4N | [MCORE-31](https://plane.raybello.com/voltpak/browse/MCORE-31/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| ARM-INT | [MCORE-32](https://plane.raybello.com/voltpak/browse/MCORE-32/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| ARM-ATC | [MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| ARM-WEE | [MCORE-34](https://plane.raybello.com/voltpak/browse/MCORE-34/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| ARM-RCK | [MCORE-35](https://plane.raybello.com/voltpak/browse/MCORE-35/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| WIO-CAS | [MCORE-36](https://plane.raybello.com/voltpak/browse/MCORE-36/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| WIO-PAL | [MCORE-37](https://plane.raybello.com/voltpak/browse/MCORE-37/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| CTS-SPN | [MCORE-38](https://plane.raybello.com/voltpak/browse/MCORE-38/) | M2 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| WET-BNC | [MCORE-40](https://plane.raybello.com/voltpak/browse/MCORE-40/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| WET-EXH | [MCORE-41](https://plane.raybello.com/voltpak/browse/MCORE-41/) | M2 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| CUR-HOT | [MCORE-42](https://plane.raybello.com/voltpak/browse/MCORE-42/) | M2 | requirements | **open** | **missing** (envelope) | exterior accurate (M2 unit since ADR-0021) | |
| FDR-TAP | [MCORE-43](https://plane.raybello.com/voltpak/browse/MCORE-43/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| FDR-TRY | [MCORE-44](https://plane.raybello.com/voltpak/browse/MCORE-44/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| FDR-UPC | [MCORE-45](https://plane.raybello.com/voltpak/browse/MCORE-45/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |
| FRM-BAS | [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) | M3 | review | passed | mapped: `platform/frame-enclosure/units/base-frame/02-design/cad/step/frm_bas_assembly.step` | exterior accurate | |
| FRM-ENC | [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| ELC-PWR | [MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/) | M3 | build (PR #54) | passed | export: `platform/electronics/units/power-safety/02-design/cad/export/ELC-PWR.step` | exterior accurate (internals envelope-accurate) | |
| ELC-MCB | [MCORE-49](https://plane.raybello.com/voltpak/browse/MCORE-49/) | M1 | review | passed | mapped: `platform/electronics/units/motion-controllers/02-design/cad/mcb_tray.step` | exterior accurate | |
| ELC-IOB | [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) | M3 | requirements | **open** | **missing** (envelope) | exterior accurate | |
| ELC-TMB | [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) | M4 | requirements | **open** | **missing** (envelope) | envelope-accurate internals allowed | |

## Cost-down study (owner decision 39, 2026-12-14)
Before MV is signed, the units whose design cost was accepted above their allocation get a cost-down study; ELC-PWR is
first.

| # | Unit | Accepted design cost | Study scope | Owner |
|---|---|---|---|---|
| 1 | ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | ≈ $2 955 (≈ $2 705 at review + $330 for the second SF-13 detector and the input expansion − $80 SSR/bimetal now on CUR-HOT), 9.50 kg (cap 10 kg) | safety logic (PNOZmulti base + expansion ≈ $1 060) vs a smaller configurable controller or relay modules; contactor count (6 × ≈ $75) and DC-rated relay alternatives; PSU consolidation; enclosure mass (cap margin only 0.50 kg); `platform/electronics/units/power-safety/02-design/calcs/pwr_calcs_output.txt` M | ELC-PWR agent, PGM-BOM |
