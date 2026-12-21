# FW-MOT · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-fw-mot | Imported upstream `firmware/MotionControllerRP` @ `552f773` verbatim into `src/vendor/` with `LICENSE-upstream`, `UPSTREAM.md` (65-file sha256 manifest) and `sync_upstream.sh`; PlatformIO project `src/firmware/` with envs `pico`, `mcb_a`, `mcb_b`, `native`; CI workflow `.github/workflows/firmware-ci.yml` | Layout: upstream in a vendor folder + build-time patches instead of edits in place (build-plan.md). Upstream declares `IKinematicModel::get_joint_count()` without a definition, so the host build gets a shim in `native_support/`. Local `pio run`: pico / mcb_a / mcb_b SUCCESS, RAM 25 960 B, flash 127 936 B each (no MCore code yet); `pio test -e native` 3/3 | `src/UPSTREAM.md`, `src/firmware/platformio.ini`, PR 1 CI run |
| 2026-12-14 | agent:claude-fw-mot | MCore features (PR 2): patches 0001–0004 (8 changed upstream lines: include guard in `kinematic_model_base.h`, `Robot` members protected, servo amplitude setter, `main.cpp` builds `mcore::McoreRobot`); `mcore/math/` (Cartesian model, workspace transform + joint guard + segment check, linear-encoder track with CRC/WEAKFIELD hold and 3-strike fault, home phase, uniform 0.1 mm LUT, coarse dual loop, force loop, fault latch, calibration file + CRC32, M100–M128 handler, `#T`/`!F` lines); board glue `mcore/` (McoreRobot, CoarseJoint, SafetyMonitor GPIO26 IRQ + poll, TMAG5273 non-blocking I²C on J5 with SDA = GPIO16 (MCORE-99), LittleFS calib store); board A motion-controller ISR 4 kHz with the force offset; envs `mcb_a_revb`/`mcb_b_revb` | see "Deviations and findings" below | `src/firmware/`, host tests 33/33, PR 2 CI run |
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | `M101` behaviour documented from the build: folds Δz into the commanded pose (`fold_force_offset()`), replies `busy` / `error: limit`; design §4 table row and ICD-06 §6.2 updated ([MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/)). No code change. A host test that checks the fold (Z after `M101` = pose + Δz) is not in `test_protocol` yet: add it with the T12 force-loop tests | yes: `02-design/design.md` table row edited after the gate to match the build | `02-design/design.md`, `04-build/src/firmware/mcore/mcore_robot.cpp`, `00-program/interfaces/ICD-06-device-protocols.md` |

## Results (2026-12-14, local macOS arm64 + CI ubuntu-24.04)

| Check | Result | Requirement |
|---|---|---|
| `pio run` pico / mcb_a / mcb_b / mcb_a_revb / mcb_b_revb | all SUCCESS; mcb_a RAM 26 488 B (5.1 %), flash 145 480 B (4.0 %); mcb_b RAM 26 672 B, flash 149 064 B (static only; LUT buffers ≈ 60 KiB are heap on board B) | R07, R08 |
| MCore code warnings | 0 (`-Wall -Wextra -Werror` on `mcore/`; upstream headers keep their 23 `-Wvolatile` + `-Wreorder` warnings) | R07 |
| Upstream change size | 4 patches, 8 changed lines (budget ≤ 150, fork-plan §3) | R08 |
| test_kinematics (7) | Cartesian IK/FK, ±25.5 mm and θ limits, segment check; workspace FK(IK(p)) worst **30.7 nm** over 637 points of the PRS-FST work zone (|x|,|y| ≤ 3 mm, Z ±6 mm); joint guard; dq/dz symmetric on the delta axis; 50 nm steps resolved | R02, R12, R13, R15 |
| test_encoder_lut (9) | CRC-8 vs reference; unwrap ±53 mm exact; bad sample held, fault after 3; home phase stable for ±1.5 mm stall scatter; LUT residual **0.059 µm p-p** (≤ 0.3); 561 entries, 2 312 B file; byte flip / wrong kind rejected | R03, R09, R10, R14 |
| test_controllers (8) | coarse 10 mm @ 10 mm/s with 20 µm backlash, 198 Hz mode: settle 2 ms (ζ 0.2), 9–33 ms (ζ 0.1) ≪ 300 ms; blocked axis → fault 12; force loop k = 50/200 N/m worst error 0.4/1.5 µN after 0.5 s with a 1 µm/s ramp; limit trip + 0.2 mm retract; fault latch | R04, R05, R11 |
| test_protocol (6) | every M100–M128 form and refusal on boards A/B, `busy` framing, 20 000-line fuzz: one reply each; `#T` ≤ 107 B, `!F` format | R06, R16 |
| test_upstream_parser (3) | upstream tokenizer with ICD-06 syntax | R16 |

## Deviations and findings

| # | Item | Action |
|---|---|---|
| D1 | Upstream unmodified in `src/vendor/` + build-time patches instead of edits in place (build-stage instruction) | build-plan.md; manifest check in CI |
| D2 | θ soft limit default ±179° (design ±183°): the planner carries orientation as a quaternion, so yaw is unique only in (−180°, 180°]; moves whose shortest rotation crosses ±180° are refused | `cartesian_kinematics.h` |
| D3 | R13 round-trip aim "within 1 nm" is not reachable in float32 through the upstream delta model: 30.7 nm worst (smooth, systematic; 50 nm steps stay resolved, R15). Verification criterion to use < 50 nm | 05 test plan |
| D4 | LUT resampling is MCore's own fixed-capacity `UniformLut` (no heap in the servo loop, host-testable) instead of upstream `LookupTable::init_interpolating` | `uniform_lut.h` |
| D5 | Board A keeps upstream behaviour without a stored workspace yaw (yaw 0, warning) instead of refusing motion (R01 over R14); board B refuses motion without a glass-scale LUT except while a calibration session `M120 J B` is open (the calibration itself must move the axis) | `mcore_robot.cpp` |
| D6 | Force (code 20) and force-offset soft-limit (30) faults latch without cutting STBY so the 0.2 mm retract can run; all other faults cut STBY | `safety_monitor.h` |
| F1 | Coarse loop at the design gain (K = 79, 40 Hz) is unstable if the 198 Hz axial mode has ζ ≲ 0.05; `M128 K20` is stable down to ζ 0.02 and settles < 200 ms | Intake [MCORE-134](https://plane.raybello.com/voltpak/browse/MCORE-134/) (PRS-CXY damping) |
| F2 | ICD-06 has no command for the per-tool force calibration (3rd-order fit of Bz/Bx); linear default −212.2 mN/ratio from PRS-T1S numbers, sign/gain UNVERIFIED | Intake [MCORE-135](https://plane.raybello.com/voltpak/browse/MCORE-135/) (PGM-REQ) |
| F3 | θ encoder-bus buffer OE GPIO not assigned | Intake [MCORE-136](https://plane.raybello.com/voltpak/browse/MCORE-136/) (ELC-MCB) |
| F4 | Upstream `kinematic_model_base.h` has no include guard and `IKinematicModel::get_joint_count()` has no definition | patch 0001; host shim in `native_support/` |
| D7 | Rev A + EA rev A adapter variant (`MCORE_REVA_EA`, envs `mcb_a_reva_ea`, `mcb_b_reva_ea`; Project Manager decision Q7 on [MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)): GPIO27 fault out at 12 mA drive (adapter R9 330 Ω, EA design-notes §3.5), GPIO26 readback, boot probe of SAFETY_OK_LOGIC with pad pull-down then pull-up (R5 and R8 both open → fault 1 until power cycle; a single open pull-down still holds the node low and is not reported, since R8 is fitted per EA PRD D6). Every motion command and M17 now also checks GPIO26 high at the moment of the command (latches fault 1 if the edge is not latched yet), in all envs. STBY has no readback on Rev A: gate faults are bench checks (T-EA-02); U2 shorted C–E is a host check (SW-ORC compares M121 `enable=` with the ELC-IOB safety state) | `mcore/math/ea_checks.h`, `test/test_ea_checks` |
| O1 | θ (T13, needed for M4): `M124` attach/detach and refusal logic done; θ homing (`G28 C`) and θ servo calibration need PRS-T4N data (gear ratio, encoder factor, range) and answer `error:` until then | T13 stays open (S06) |

## Hardware-in-the-loop checks (not run: no boards yet; they go into `05-verification/test-plan.md` when the unit reaches that stage)

| # | Check | Board | Pass | Req |
|---|---|---|---|---|
| H1 | Flash `mcb_a`/`mcb_b` `.uf2`; `M58` shows `v1.0.7-mcore.1 <board> build <sha>`; `M57` servo loop ≥ 25 kHz, motion controller 4000 Hz (A) / 2000 Hz (B) | A, B | rates met | R01, R04, R11 |
| H2 | Replay the upstream command set (ICD-06 §7) on board A with no MCore code: same replies as upstream `pico` build | A | identical | R01 |
| H3 | GPIO26 enable: scope input edge vs motor phase voltage, 100 trials; `!F code=1` in the host log each time; M17 refused while low | A, B (Rev A adapter MCORE-101) | ≤ 1 ms, 100/100 | R05 |
| H4 | 10⁶ reads per linear encoder, production cable: CRC errors 0 (`M121`); MISO unplugged → `!F code=10` within 3 passes; CRC self-test on the MT6835 lot | B | 0 / fault | R09 |
| H5 | `M123 J0 S`, then 20 × `G28 A` with the camera on a graduation | B | range ≤ 2 µm | R10 |
| H6 | 10 mm moves at 10 mm/s, 100 each way, `M110 R1000 E`: settle to ±2 µm; tune `M128 K` per F1 | B | ≤ 300 ms | R11 |
| H7 | Glass-scale calibration per PRS-CXY procedure with `M122`/`M120`, power-cycle 50×, LUT metadata identical; flip one byte in the file → `error: not calibrated` | B | identical / refused | R03, R14 |
| H8 | Soft limits: commands 0.01 mm / 0.1° beyond each limit → `error: limit`, joints unchanged | A, B | refused | R12 |
| H9 | `M125 Q`: fine-stage X/Y moves aligned to the coarse axes (camera) | A | ±0.5° | R13 |
| H10 | 50 nm step script with `M110 R1000 P E` (M1 plot) | A | steps resolved | R15 |
| H11 | Force loop on a dummy flexure (spring + TMAG5273 on J5, SDA on the pin labelled SCL): `M100` step response, `M57` force rate ≥ 2 kHz, limit trip + retract, sign of F | A | ±10 % of 1 mN | R04 |
| H12 | Telemetry soak: 1 h at 200 Hz, 10 min at 1 kHz with commands interleaved | A, B | no gap > 2 periods, every command answered | R06, R16 |
| H13 | `M127` caps: phase current at the cap ≤ ELC-MCB-R07 | A, B | ≤ limit | R18 |
| H14 | X/Y run with no tool docked, `M124 S1/S0` (after T13) | B | no fault | R17 |
| H15 | Rev A + EA adapter (`*_reva_ea`): (a) boot without 24 V → `!F code=1`, J1.3–J1.4 open; 24 V on + M17 → contact closed; (b) R5 and R8 both lifted → boot log "EA self-test failed (R5 and R8 open)", M17 refused with 24 V on; R5 or R8 lifted alone → no self-test fault (node still pulled low); (c) scope TP2 during the boot probe: ≤ 0.8 V; (d) 24 V removed during a move → STBY low ≤ 100 µs (TP3), `!F code=1`, contact open | A, B (EA) | as stated | R05 |
