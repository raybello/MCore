# ELC-TMB · Test and measurement board — Requirements

Plane: [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) (ELC-TMB). Gate: M4 (design pulled forward for visual mock-up gate MV, owner decision 35).
Seeded from `plan.md` §7.2.4; this file is the controlled requirements baseline for `ELC-TMB`.

Requirements gate 2026-12-17 (`agent:gemini-elc-tmb`): `ELC-TMB-R01`…`R04` reflect `plan.md` v1.2 and owner decision 13 (`SYS-009` / gap `G-06`: isolation `10 MΩ–1 GΩ ±10 %` at `10 V`, system leakage `≤ 0.50 nA`). `ELC-TMB-R05`…`R14` are derived from the merged `PRS-T2P`, `PRS-DCK`, `ELC-PWR`, `ELC-IOB`, `SW-ORC` designs, `ICD-01`/`02`/`05`/`06`/`07`, `ADR-0018`, `ADR-0024` (`MCORE-257`), and IEC/UL 61010-1.

## 1. Baseline requirements (`plan.md` §7.2.4, `SYS-009`)

| ID | Requirement | Target | Source | Ver. |
|---|---|---|---|---|
| ELC-TMB-R01 | Source-measure (SMU-lite) | 1 programmable SMU channel, `±10 V` source/sink, 4 current ranges (`1 µA`, `100 µA`, `10 mA`, `100 mA`), programmable voltage & current compliance limit, modes `fv` / `fi` / `off` | `plan.md` §7.2.4, `SYS-009`, `ICD-06 §6.3` | T |
| ELC-TMB-R02 | Measurement accuracy | 24-bit sigma-delta ADC (`AD7124-8` / `ADS1262` class); 4-wire Kelvin R `0.1 Ω–10 MΩ ±1 %`; 2-wire R & diode `Vf`; high-R isolation `10 MΩ–1 GΩ ±10 %` at `10 V` | `plan.md` §7.2.4, `SYS-009`, owner decision 13 (`G-06`) | T |
| ELC-TMB-R03 | Switching matrix & leakage | `16 × 4` low-leakage reed-relay matrix connecting Force+ (`FH`), Force− (`FL`), Sense+ (`SH`), Sense− (`SL`) Kelvin buses to any of the 16 `PRS-T2P` needles; total system leakage `≤ 0.50 nA` at `10 V` (`PRS-T2P` allocated `0.20 nA` → `ELC-TMB` board + relays + connector `≤ 0.30 nA` at `10 V`) | `plan.md` §7.2.4, `SYS-009` (`G-06`), `ICD-02 §2.4`, `PRS-T2P-R04` | T |
| ELC-TMB-R04 | Self-test | On-board precision reference resistors (decade span `10 Ω` to `100 MΩ`) switched into the SMU Kelvin buses via self-test relays for daily automated verification (`selftest/run`) | `plan.md` §7.2.4, `ICD-06 §6.3` | T |

## 2. Derived requirements (ICDs, merged units, safety & program rules)

| ID | Requirement | Target | Source | Ver. |
|---|---|---|---|---|
| ELC-TMB-R05 | Probe-dock 20-pin interface & active guard | 20-conductor shielded probe harness mating to `PRS-DCK` 20-pin spring-pin strip: 16 needle lines (`P1`–`P16`), 2 unity-gain driven active guard outputs (`GUARD_A`, `GUARD_B`, `|ΔV_guard| ≤ 2 mV` tracking `FH`/`SH`, plus column-8 guard switch `P8`/`P16`), and 2 `GND/SHIELD` return lines bonding `PRS-T2P` chassis | `ICD-02 §2.4`, `ICD-05 §5.3 R5`, `PRS-T2P-R04` | T, I |
| ELC-TMB-R06 | Host protocol & MCU | Galvanically isolated USB-CDC (`role: tmb`, `/dev/mcore/tmb`, unique serial) implementing 100 % of `ICD-06 §6.3` TMB JSON-lines tree & `SW-ORC` `devices/tmb.py` (`hello`, `ping`, `smu/mode\|level\|compliance\|range\|measure`, `matrix/connect\|clear`, `test/r4w\|r2w\|iso\|vf`, `selftest/run`), `≤ 1024 B` framing, `2.0 s` host watchdog forcing SMU `off` & matrix `clear`; RP2350 MCU (shared toolchain with `ELC-IOB` / `ELC-MCB`) | `ICD-06 §6.1, §6.3`, `SW-ORC` `devices/tmb.py`, `ELC-IOB-R01` | T |
| ELC-TMB-R07 | Power supply & protection | `24 V` DC input from `ELC-PWR` control rail (`PS3`, `20.4–28.8 V`), on-board `1.0 A T` limited-energy fuse (IEC 61010-1 §9.4), reverse-polarity P-FET, SMBJ33A TVS, isolated low-noise `±15 V` analog SMU rails and `5 V` relay/logic rail; plausible power `≤ 10 W`, worst-case `≤ 15 W` | `ELC-PWR` (`pwr_params.py`), `ICD-07`, `ICD-09`, `DR-10` | A, T |
| ELC-TMB-R08 | Electrical safety, isolation & ESD | Strictly SELV (`≤ ±10 V` probe port, `24 V` DC input, IEC/UL 61010-1); `≥ 2.5 kVrms` galvanic isolation between USB host and TMB analog/SMU domain (prevents wafer-chuck ground loops); hardware current-limit clamp `≤ 120 mA` protecting DUTs and `Ø0.25 mm` tungsten probe needles; `±8 kV` contact ESD protection on host/power ports and relay-open / low-leakage clamping on probe port | `IEC/UL 61010-1`, `SAF-HAZ ADR-0020`, `DR-10`, `PRS-T2P-R12` | A, T |
| ELC-TMB-R09 | Faraday shielding & PE ground bond | Conductive Faraday enclosure (milled 6061-T6 base plate + 5052-H32 top cover) with dedicated M4 PE ground stud bonded to cell PE star point at `≤ 0.1 Ω`, shielding the nA SMU and reed matrix from `ELC-PWR` switching noise | `IEC 61010-1`, `ELC-IOB` pattern, `SYS-009` | I, T |
| ELC-TMB-R10 | Thermal rise & relay drift | Under worst-case continuous SMU sourcing (`±10 V`, `100 mA`) and simultaneous relay activation (`≤ 8` active coils), enclosure & PCB temperature stays `≤ 45 °C` at `35 °C` under-deck ambient (`ΔT ≤ 10 K`, well below `DR-06` `60 °C` ceiling) | `DR-06`, `SYS-013`, `ELC-IOB` thermal basis | A, T |
| ELC-TMB-R11 | Under-deck placement & routing | Fits under `FRM-BAS` deck (`z < 139.8 mm`) post-`MCORE-257` (`ADR-0024`) with `≥ 15 mm` clearance to `ELC-IOB`, `ELC-MCB`, `ELC-PWR`, `FRM-BAS` legs/brackets, `FRM-ENC` skirt, `WET-EXH` waste cabinet, and `AIR` zone; 0 BRep collisions (`assemble_cell.py` 0 warnings for `ELC-TMB`); clean shielded harness routing to Top-Left `PRS` deck pass-through `(320, 500)` | `ICD-01 §1.8`, `ADR-0024`, `placements.yaml` | I, A |
| ELC-TMB-R12 | Fabrication routes | All FR4 PCBs (`TMB-PCB` / `TMB-PCBA`) routed strictly to `jlcpcb` (**no fiberglass / FR4 / G10 on Carvera**); 6061-T6 base plate routed to `mill-carvera` (`≤ 300 × 200 × 130 mm`); 5052-H32 Faraday cover routed to `sendcutsend` | `SYS-020`, `00-program/fab-routes.yaml`, `AGENTS.md §3b` | I |
| ELC-TMB-R13 | Cost against allocation | Unit BOM cost tracked against `$200.00` bottom-up allocation (`$105.00` target-scaled) in `00-program/bom/cost-allocations.md`; any overage raised as an open review question with MV cost-down levers | `SYS-022`, `AGENTS.md §4a`, `cost-allocations.md` | A |
| ELC-TMB-R14 | CAD & digital twin compliance | Parametric CadQuery model exported to `02-design/cad/export/ELC-TMB.step` and lean `ELC-TMB.glb` (`< 200 KB`, `< 6,000 faces`), registered in `placements.yaml` and `materials.yaml` with updated `SW-ORC` twin cache (`test_twin.py` passes 10/10) | `ADR-0018`, `SW-ORC-R27`, `AGENTS.md §3a` | I, T |

## 3. Dependencies

| On | What | Status |
|---|---|---|
| PRS-T2P ([MCORE-29](https://plane.raybello.com/voltpak/browse/MCORE-29/)) | 16-needle + 2-active-guard + 2-GND pinout on `T2P-PAD20`; `0.20 nA` probe-card leakage allocation (`0.32 pA` nominal / `3.2 pA` contaminated) | 03-review / design merged |
| PRS-DCK ([MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)) | 20-pin spring-pin strip at `rel (12, -12)` (`ICD-02 §2.4`) and shielded harness exit through Top-Left `PRS` deck pass-through `(320, 500)` | 04-build |
| ELC-PWR ([MCORE-48](https://plane.raybello.com/voltpak/browse/MCORE-48/)) | Unswitched `24 V` control rail (`PS3`, `150 W`; ~`90 W` used by `ELC-PWR` + `ELC-IOB` → `60 W` headroom available for `ELC-TMB`'s `≤ 10 W` feed) | 04-build |
| SW-ORC ([MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/)) | `devices/tmb.py` JSON-lines driver and `twin` geometry cache (`test_twin.py`) | 02-design merged |
| PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | Dedicated `ELC-PWR` fuse assignment for `ELC-TMB` (e.g. `F49` on `PS3` or tap from `F42` spare terminal) | open question in 02-design |

## 4. Open questions

Raised and analysed in `../02-design/design.md` and `../03-review/review.md` (`Q1`–`Q4`):
1. **Q1:** Cost vs `$200` allocation & reed-relay sourcing / MV cost-down lever (64-relay `16 × 4` matrix dominates BOM).
2. **Q2:** `ELC-PWR` `24 V` power feed tap (`PS3` spare fuse `F49 2 A ATO` vs sharing `F42`).
3. **Q3:** Probe harness architecture from `ELC-TMB` to `PRS-DCK` (`1.5 m` low-capacitance shielded twisted-pair / triax-guarded bundle vs 20-way micro-coax).
4. **Q4:** Rev-1 Faraday cover route (`sendcutsend` 1.5 mm `5052-H32` bent U-cover vs `print-ad5m` ESD-PETG-CF cover with copper foil liner).
