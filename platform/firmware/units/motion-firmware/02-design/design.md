# FW-MOT · Motion firmware — Design

Scope: the firmware for both motion controller boards (MCB-A fine stage, MCB-B coarse X/Y + nozzle θ), as a fork of
the Open Micro-Manipulator firmware `v1.0.7` (github.com/0x23/MicroManipulatorStepper @ `552f773`, MIT). This stage
fixes the architecture, module boundaries, protocol additions (ICD-06), numbers and test strategy. Implementation goes
into `04-build/src/` only after the 03-review gate (fork plan in `fork-plan.md`).

Evidence files: `calcs/fw_mot_calcs.py` → `calcs/fw_mot_calcs.out.md` (C1–C9), `calcs/upstream_build_check.md`
(upstream compiles with the CI recipe), `fork-plan.md`, `skeleton/mcore/*.h` (interfaces), `ci/platformio.ini`,
`ci/firmware-ci.yml`. No `bom.csv`: a code unit has no made or bought parts (the boards are ELC-MCB's, the sensors
PRS-CXY's and PRS-T1S's).

## 1. Upstream as found (code reading at `552f773`)

| Aspect | Upstream | Where |
|---|---|---|
| Cores | core 0: USB command parser + path planner (main loop) + 2 kHz motion-controller timer ISR; core 1: servo loop, free-running (dt clamped to 100 µs), 30 kHz per README | `main.cpp`, `robot.cpp` |
| Joint | `RobotJoint` = MT6835 + TB6612 + `ServoController`; position = rotor angle [rad] from an encoder→position LUT; field angle from a position→field LUT; cascaded P-I position → P-I velocity → field-angle offset (≤ 0.45π) | `robot_joint.*`, `servo_controller.cpp` |
| Kinematics | `IKinematicModel {foreward, inverse}`; only `KinematicModel_Delta3D`, constructed unconditionally | `robot.cpp:47` |
| Planner | Cartesian segments (6-DOF pose, linear + angular feed) → joint-space segments via IK; queues of 32 | `path_planner.h` |
| Units | X/Y/Z mm; feed `F` mm/s, `R` rad/s (time base in seconds); default F 10, acceleration 500 mm/s² | `robot.cpp:54-55`, `path_segment.cpp` |
| Encoders | SPI0 8 MHz, 6-byte frame, 21-bit angle; CRC check exists but **off** (`ENABLE_ENCODER_CRC = false`, "some chips return crc 0") | `hw_config.h`, `MT6835_encoder.cpp` |
| Homing | stall into a hard stop at 0.15 current, reset encoder period, optional retract | `homing_controller.*` |
| Persistence | LittleFS 0.5 MiB; per-joint LUT files `joint<n>_*.dat` | `robot_joint.cpp`, `platformio.ini` |
| Not present | workspace transform (PRS-FST design R15 assumed it exists), soft limits, enable input, fault reporting, telemetry stream, force loop, linear axes | grep over `src/` |
| Build | PlatformIO, `rpipico2`, Arduino-Pico; builds clean with 23 upstream `-Wvolatile` warnings | `calcs/upstream_build_check.md` |

## 2. Concept and alternatives considered

| Decision | Options | Chosen | Why |
|---|---|---|---|
| D1 Code base | (a) fork upstream; (b) new firmware (e.g. Klipper/grblHAL on RP2350) | **(a)** | ADR-0004: one codebase and toolchain; upstream already does 30 kHz FOC-style closed loop with MT6835 and the jitter-free PWM ELC-MCB-R05 relies on; alternatives have no MT6835 closed loop |
| D2 One tree, two boards | (a) compile-time board role (`MCORE_BOARD_A/B` PlatformIO envs); (b) runtime role from flash | **(a)** | dead code for the other board is excluded; the role cannot be mis-set in the field; `M58` reports the env |
| D3 Coarse-axis control | (a) upstream single loop, commutated from the carriage encoder; (b) **dual loop: open-loop field (microstepping) + linear-encoder integral outer loop**; (c) add a shaft encoder | **(b)** | calc C3: the screw sits between motor and carriage; 1 mm lead / 50 pole pairs = 20 µm per electrical turn, so 5 µm backlash = 90° commutation error and (a) fails; (c) needs a 4th CS line the v4 board does not have |
| D4 θ axis | upstream `RobotJoint` with a shaft encoder | **upstream joint** | the θ encoder is on the motor shaft (PRS-T4N), so upstream commutation is correct; only the encoder→angle factor changes |
| D5 Force loop placement | (a) core 0 in the motion-controller ISR at 4 kHz, async I²C; (b) core 1 inside the servo loop | **(a)** | an I²C read takes 48–120 µs (calc C6); on core 1 it would cut the 30 kHz servo rate; on core 0 it is a non-blocking DMA/IRQ transfer |
| D6 Fork method | vendored copy / subtree / submodule | **vendored copy** | `fork-plan.md` §2 (Q4) |
| D7 LUT format | (a) uniform 0.1 mm grid of corrections (upstream `LookupTable`); (b) raw point list with search | **(a)** | O(1) evaluation in the servo loop; 0.24 µm p-p interpolation residual (PRS-CXY EF §5); 561 entries = 2.3 KiB per axis (calc C4) |

## 3. Chosen design

### 3.1 Architecture

```
core 0 ────────────────────────────────────────────────────────────────────────────────
 USB-CDC ─► CommandParser (upstream) ─► Robot::process_command ─► upstream G/M codes
                                              └─► mcore::dispatch (M100–M128)
 PathPlanner (IK per board) ─► joint-space queue
 MC timer ISR: 2 kHz (B) / 4 kHz (A) ─► joint targets ─► SharedData (spinlock, upstream)
                                     └─► A: ForceController.tick → Δz → Δq = J⁻¹ẑ·Δz
 core-0 loop services: SafetyMonitor (emit !F), TelemetryStreamer (emit #T), CalibStore (flash)
core 1 ────────────────────────────────────────────────────────────────────────────────
 servo pass (≥ 25 kHz): for each joint  IRobotJoint::update(target)
   A: RobotJoint ×3 (upstream, delta)
   B: CoarseJoint X, Y (LinearEncoderAxis + CoarseAxisController) + RobotJoint θ (if attached)
   every pass: SafetyMonitor::outputs_allowed() poll; publish TelemetrySnapshot (seqlock)
GPIO26 falling edge IRQ (both cores) ─► STBY low + PWM 0 (≤ 2 µs) ─► latch fault
```

### 3.2 Coarse axis (board B) — dual loop
Per pass: read MT6835 → CRC/WEAKFIELD check → unwrap to int32 counts → centre-relative float mm → + LUT correction
= x. Field angle = G·x_target + θ_c with G = 2π·50/1 mm; θ_c += Ki·(x_target − x)·dt (Ki = 79 rad per µm·s for
40 Hz crossover, τ = 4 ms), frozen while |e| < 0.25 µm; |θ_c| > 4π (±40 µm) → fault `code=12`. Amplitude cap per axis
(R18). Stiffness of the open-loop field through the screw ≈ 83 N/µm (calc C3), so cable-chain forces of ~1 N move the
carriage ~12 nm before the outer loop acts. Optional same-direction approach: moves ending in −X/−Y overshoot by 50 µm
and return (PRS-CXY budget request), set by `M128 D1`.

### 3.3 Linear encoder pipeline and calibration (board B)
`LinearEncoderAxis` (skeleton): int32 unwrapped counts (period index × 2²¹ + raw), converted to float only relative to
the travel centre (exact below 2²⁴, calc C2). The glass-scale calibration is host-driven (PRS-CXY
`calibration-procedure.md`): the host reads raw positions with `M122` (N-sample mean), measures the scale line with
SW-VIS, and uploads (raw, true) pairs with `M120 … P Q`; `M120 … C` resamples them onto the 0.1 mm grid
(`LookupTable::init_interpolating`, upstream) and `S` saves with metadata (R14).

### 3.4 Force loop (board A, scribe)
`ForceController` (skeleton): integral admittance Δz += Ki_f·(F_set − F)·dt with Ki_f = 2π·20 Hz / k_flex from `M100 K`,
so bandwidth stays 20 Hz for any flexure; the Hall read is started at the end of tick n and consumed at tick n+1
(one-sample latency at 4 kHz = 250 µs). Δz enters the joint targets through the Jacobian column J⁻¹ẑ, recomputed on
core 0 every 10 ms by finite-difference IK at the current pose (the joint-space path segments stay untouched). Limits:
|F| > L or |Δz| > 0.5 mm → Z retract 0.2 mm at 10 mm/s, `!F code=20`. J5 (GPIO16/17) is a PWM tool header upstream;
`M100` switches it to I²C0 (SDA = GPIO16, SCL = GPIO17 — note the v4 net names are swapped, §8 F2) until `M101`, so the
default behaviour stays upstream (R01).

### 3.5 Safety path
`SafetyMonitor` (skeleton): enable input GPIO26 (Rev B opto; Rev A optional adapter, Q1). Falling edge → IRQ on both
cores sets STBY (GPIO18) low and all PWM compares to 0, latches `EnableLost`; the servo pass polls the pin too. Fault
output GPIO27 (Rev B) opens on any latched fault. Recovery only by `M17` with the input high, which re-reads the pose
from the encoders (upstream M17 behaviour) so nothing jumps.

### 3.6 Persistence (`calib_store`)
Files on LittleFS: `mcore_lut_x.dat`, `mcore_lut_y.dat`, `mcore_home.dat`, `mcore_wst.dat` (workspace transform),
`mcore_limits.dat`, `mcore_amp.dat`. Each = 64 B header {magic, schema, fw version, date (host-supplied UNIX time), scale
serial, T₀, grid min/step/count} + payload + CRC32. Upstream joint LUT files are untouched.

## 4. Interfaces

### 4.1 ICD-06 additions (proposal for the PGM-REQ PR; Q3)
Words in brackets are optional. Board: A, B or both. All replies end in `ok` or `error: <text>`.

| Code | Board | Syntax → reply | Req |
|---|---|---|---|
| G0/G1 | B | `G1 X<mm> Y<mm> A<deg> F<mm/s> R<deg/s>`; `A` alone = θ (board A keeps upstream `A B C` rotation vector) | R02 |
| G28 | B | `G28 [A] [B] [C]` = home X / Y / θ (upstream letters = joint index) | R10 |
| M100 | A | `M100 S<mN> L<mN> K<N/m>` enable force control (J5 → I²C) | R04 |
| M101 | A | disable force control and fold the accumulated force-loop Δz into the commanded pose (then `M50` and the next absolute `G1 Z` refer to the actual tip); `busy` while motion is queued, `error: limit` if the folded pose has no IK (ICD-06 §6.2; [MCORE-155](https://plane.raybello.com/voltpak/browse/MCORE-155/), implemented in 04-build `fold_force_offset()`) | R04 |
| M110 | both | `M110 R<Hz> [P] [F] [E]` start `#T` stream, 1–1000 Hz | R06 |
| M111 | both | stop the stream | R06 |
| M120 | B | `M120 J<0|1> B` begin · `M120 J P<raw mm> Q<true mm>` add point · `M120 J C [S] [N<scale serial>] [T<°C>] [D<unix s>]` commit (+save) · `M120 J` report metadata | R03, R14 |
| M121 | both | report `enable=<0|1> fault=<code> crc=<x,y,θ>` | R05, R09 |
| M122 | B | `M122 J<0|1> [N<samples>]` raw unwrapped position mm (mean) | R03 |
| M123 | B | `M123 J<0|1> S` commission home phase (records stop phase, stores φ_h = φ_s + π) · `M123 J` report | R10 |
| M124 | B | `M124 S1` attach θ (checks encoder, θ un-homed) · `M124 S0` detach (motor off) | R17 |
| M125 | A | `M125 Q<yaw deg> [S]` set (and save) the workspace yaw after the fixed (1,1,1)/√3 rotation · `M125` report | R13 |
| M126 | both | `M126 [X<min> U<max> Y<min> V<max>] [S]` (B) / `M126 [L<deg> H<deg>] [S]` (A) soft limits · report | R12 |
| M127 | both | `M127 J<n> A<0..1> [S]` per-axis amplitude cap · report | R18 |
| M128 | B | `M128 [K<rad/(µm·s)>] [W<µm>] [D<0|1>] [S]` coarse loop gain, in-position window, same-direction approach | R11 |

Async lines (ICD-06 §6.2, unchanged format): `#T t=… x=… y=… z=|a=… f=… ex=… ey=… ez=|ea=…` and
`!F code=<n> msg=<text>`. Fault codes: 1 enable lost, 10 encoder CRC, 11 weak field, 12 following error/θ_c limit,
20 force limit, 30 soft limit, 40 calibration missing, 50 VM undervoltage (Rev B). Proposed ICD-06 wording change: the
`!F` line is *queued* ≤ 1 ms after the edge and reaches the host ≤ 2 ms (USB frame, calc C8).

### 4.2 Other interfaces
* **ELC-MCB:** v4 GPIO map unchanged (`v4_board_facts.md`); Rev B adds GPIO26 enable readback, GPIO27 fault out, GPIO28
  VM sense (`revb_power_io.md`). Pins live in `mcore/board_config.h` (fork-plan §3).
* **ICD-02/ICD-04:** θ motor + MT6835 reach MCB-B and the Hall I²C reaches MCB-A through the 12-pin tool connector
  (owner decision 10), so the dock harness splits between the two boards (§8 F3).
* **ICD-08:** stage frames; board A maps its delta frame to the MCore stage frame (R13).
* **Proposed ICD-09:** safety-OK level and timing into GPIO26 (R05).

## 5. Requirement compliance

### FW-MOT-R01 — Board A runs upstream behaviour
Env `mcb_a` = upstream sources + the hooks in fork-plan §3 (≤ 150 changed upstream lines). With no MCore command used,
the code paths are upstream's: delta3d IK, core-1 servo loop, G-code set unchanged (J5 stays PWM until `M100`). The
motion-controller ISR goes from 2 kHz to 4 kHz on board A (needed by R04); it only interpolates joint-space segments
more finely. Upstream compiles with the pinned toolchain (`calcs/upstream_build_check.md`). Servo-pass budget 25.8 µs
(calc C1). **Verification T:** replay the upstream command set (ICD-06 §7) on board A and compare replies; `M57` loop
rate ≥ 25 kHz; same G-code path on the fine stage before/after the fork.

### FW-MOT-R02 — Cartesian model on board B
`KinematicModel_Cartesian` (skeleton): joints X mm, Y mm, θ rad; identity IK/FK with yaw extraction; rejects roll/pitch
and Z ≠ 0. Parser maps `A` deg → yaw, `R` deg/s → rad/s. Coarse joints use the dual loop (§3.2, D3). **Verification T:**
host tests of IK/FK; on the stage, `G1 X10` moves 10.000 mm ± 3 µm on the glass scale (with R03 LUT).

### FW-MOT-R03 — Linear-encoder calibration and LUT
§3.3: `M122` raw read, `M120` upload/commit/save, 561-entry 0.1 mm grid per axis, 2.3 KiB, 0.24 µm p-p interpolation
residual (calc C4, PRS-CXY EF §5) inside the ±1.9 µm PRS-CXY-R05 budget. Unwrap safe to 90 m/s (calc C2).
**Verification T:** host test with a synthetic error curve (54 µm p-p + magnet scatter) → residual ≤ 0.3 µm p-p;
on the stage, PRS-CXY calibration-procedure step 5.

### FW-MOT-R04 — Force loop ≥ 2 kHz
§3.4: 4 kHz loop (2× the minimum), 48–120 µs async I²C per sample (calc C6), 20 Hz admittance bandwidth independent
of flexure stiffness, ramp-tracking error 0.4–1.6 µN ≪ 100 µN (10 % of 1 mN). `M100 S L K` / `M101`. **Verification T:**
`M57` reports the force-loop rate; step response of F on a dummy flexure (spring + Hall) logged with `M110 F` at 1 kHz.

### FW-MOT-R05 — Enable input → outputs off ≤ 1 ms; fault on USB
§3.5: IRQ path ≈ 2 µs, poll backup ≤ 33 µs, worst case 34 µs (calc C8; TB6612 timing UNVERIFIED); `!F code=1` queued
≤ 1 ms. Rev A needs the adapter of Q1 to have an input at all. **Verification T:** scope GPIO26 vs. motor phase voltage,
100 trials, max ≤ 1 ms; host log shows `!F` for each.

### FW-MOT-R06 — Telemetry ≥ 200 Hz
§4.1 `M110`; seqlock snapshot from core 1, printed by core 0; 107-byte line at 200 Hz = 1.8 % of USB FS bulk capacity,
1 kHz = 8.8 % (calc C7). Following error converted to stage axes (board A: FK(q_meas) − FK(q_target)). **Verification T:**
1 h stream at 200 Hz and 10 min at 1 kHz: no gap > 2 periods in `t`, no malformed line, all commands still answered.

### FW-MOT-R07 — CI in GitHub Actions (PlatformIO) on every PR
`ci/firmware-ci.yml`: on PRs touching `04-build/src/**`, cache `~/.platformio`, `pio test -e native`, `pio run -e pico
-e mcb_a -e mcb_b`, upload `.uf2` artefacts. Recipe proven on upstream (`calcs/upstream_build_check.md`). Installed in
`.github/workflows/` at build (Q6). **Verification T:** the first build PR shows the job green and red on a deliberately
broken commit.

### FW-MOT-R08 — Fork structure
`fork-plan.md`: vendored copy at `552f773`, `UPSTREAM.md` with hashes, `LICENSE-upstream`, MCore code in `src/mcore/`,
envs `mcb_a`/`mcb_b`, re-sync script; never pushed upstream. **Verification I:** checklist in review of the import commit.

### FW-MOT-R09 — Encoder integrity
`LinearEncoderAxis::update()` checks CRC (table-driven, 40 cycles, calc C1) and WEAKFIELD on every linear read; bad
sample → hold last good, 3 consecutive → fault `code=10/11` and motors off; counts in `M57`/`M121`. Upstream's comment
that some chips return CRC 0 is handled by a boot self-test: if the first 1 000 reads all carry CRC 0, report
`error: encoder CRC unsupported` and refuse to run board B (a silent fallback would defeat R09). **Verification T:**
10⁶ reads per encoder with production cables, 0 errors (with ELC-MCB-R08); disconnect MISO → fault within 3 passes.

### FW-MOT-R10 — Linear-axis homing ≤ 2 µm
Calc C9: the stall at the stop selects the period, the commissioned phase φ_h = φ_s + π sets home; stall scatter up to
±1.5 mm cannot change the period (needs < ±3 mm); encoder 3σ ≈ 19 nm for a 16-sample mean. Uses upstream
`HomingController` with the encoder-to-motor factor of a linear axis (1 period = 6 motor turns). **Verification T:**
20 homing cycles, camera on a fixed graduation, range ≤ 2 µm (PRS-CXY calibration-procedure step 5.4).

### FW-MOT-R11 — Coarse closed loop, settle ≤ 300 ms, ≥ 25 kHz
§3.2: 40 Hz crossover below the 198–323 Hz axial mode; settle ≈ 40 ms; 20 µm backlash removed in ≈ 9 ms; board B
servo pass 28.1 µs → 35.6 kHz max (calc C1, estimate). **Verification T:** 10 mm moves at 10 mm/s, 100 each direction,
1 kHz telemetry: time to |e| ≤ 2 µm ≤ 300 ms; `M57` rate ≥ 25 kHz.

### FW-MOT-R12 — Soft limits
Board B: limits in `KinematicModel_Cartesian::inverse` (default ±25.5 mm, θ ±183°); board A: `inverse` result checked
against 5°–78° per joint. A segment that fails is rejected at `G0/G1/G24` time → `error: limit`, no motion; force-loop
Δz is clamped so it cannot cross a limit. **Verification T:** commands 0.01 mm / 0.1° beyond each limit are rejected;
joint positions unchanged.

### FW-MOT-R13 — Workspace transform (board A)
Not in upstream (§1). New `workspace_transform`: fixed rotation z ↦ (1,1,1)/√3 (PRS-FST R15) composed with a yaw set by
`M125 Q` (SW-VIS measures it), applied before IK and after FK; stored in flash (R14). **Verification T:** host test
round-trip FK(IK(p)) = p within 1 nm over the PRS-FST-R01 work zone; on the stage, X/Y moves align with the coarse axes
within ±0.5° (camera).

### FW-MOT-R14 — Calibration persistence
§3.6: header + payload + CRC32 per file; loaded at boot; missing/corrupt → axis uncalibrated, motion refused with
`error: not calibrated` (G28 still allowed). 4.5 KiB of 0.5 MiB LittleFS (calc C4). **Verification T:** power-cycle
50×, LUT bit-identical (`M120 J` metadata + CRC); flip one byte in the file → refused.

### FW-MOT-R15 — Command resolution ≤ 5 nm; 50 nm step run
float32 spacing ≤ 1.91 nm over both workspaces (calc C5). For M1: script `step50nm.gcode` (10 × 50 nm Z and X steps
with 2 s dwells via `G1 … ` + `G4`) run on board A with `M110 R1000 P E`; SW-VIS measures the camera trace; the plot
overlays both. **Verification T:** M1 evidence "50 nm step plot" (with PRS-FST-R02, SW-VIS).

### FW-MOT-R16 — Protocol
Upstream framing untouched; new codes M100–M128 outside the upstream set (M3, M17, M18, M50–M59, M204, §4.1); async
lines start with `#`/`!` only and are written whole by core 0. **Verification T:** host parser fuzz test (native env)
and a replay test that interleaves telemetry with 10⁴ commands: every command gets exactly one reply.

### FW-MOT-R17 — θ attach/detach
θ is a `RobotJoint` that exists only between `M124 S1` and `M124 S0`; while detached its encoder is not read and its
outputs are off, so a missing tool raises no fault; after attach, θ motion is refused until `G28 C`. **Verification T:**
run X/Y moves with no tool docked (no fault); dock, `M124 S1`, `G28 C`, `G1 A90` → 90° ± 0.5° (SYS-007 share).

### FW-MOT-R18 — Current limits
`M127` per axis, stored; defaults 0.4 fine (PRS-FST design §F: 9.6 → 4.3 W), 0.467 X/Y, 0.412 θ (ELC-MCB
`motor_current.out.txt`, re-run with measured coil R, ELC-MCB Q2). Upstream uses one global factor (0.6).
**Verification T:** phase current measured at the cap ≤ ELC-MCB-R07 limit.

### FW-MOT-R19 — Host tests
`native` env (Unity): Cartesian model, workspace transform, unwrap/int32/LUT resample, coarse loop step response on a
simulated plant (screw + backlash + 200 Hz mode), force controller on a spring model, protocol parser. Pure-math code
lives in `src/mcore/math/` with no Pico SDK includes. **Verification T:** CI job runs them on every PR (R07).

## 6. Test strategy

| Level | What | Where | When |
|---|---|---|---|
| Host unit tests | math modules, parser, controllers on simulated plants | `pio test -e native`, CI | every PR (R07, R19) |
| Build | `pico` (upstream reference), `mcb_a`, `mcb_b` | CI | every PR |
| Bench, no mechanics | board + motors + encoders on the desk: loop rate, CRC 10⁶ reads, safety timing, telemetry soak, flash persistence | owner bench, scripted from the PC | S02–S03 |
| Stage | homing, settle, LUT calibration (PRS-CXY procedure), 50 nm step plot, force loop on a dummy flexure | precision station | S03 (M1), S04 (force) |

The test plan in 05-verification gets one test per requirement ID from the "Verification" lines above.

## 7. Fabrication routes and why
None: FW-MOT makes no parts. Build output is firmware (`.uf2`) from CI; flashing is by USB bootloader (no tools).

## 8. Risks, findings for other units, open questions

| # | Item | Impact | Plan |
|---|---|---|---|
| F1 | `set_workspace_transform` does not exist upstream at `552f773` (PRS-FST design R15 assumes it) | R13 is new code, not configuration | FW-MOT implements it (R13); note to PRS-FST (Intake) |
| F2 | v4 board names GPIO16 `/I2C_SCL` and GPIO17 `/I2C_SDA`, but the RP2350 hardware I²C0 is SDA = GPIO16, SCL = GPIO17 (RP2350 datasheet GPIO function table, even pins = SDA) | a harness wired by the net names does not work with hardware I²C | firmware uses I²C0 with SDA = GPIO16; harness wires sensor SDA → J5 "SCL" pin; ELC-MCB Rev B renames the nets (Intake to ELC-MCB) |
| F3 | Dock connector serves two boards (θ → MCB-B, Hall I²C → MCB-A) | harness design | ICD-02 note via PGM-REQ |
| F4 | Upstream CRC disabled because "some chips return crc 0" | R09 cannot be met on such chips | boot self-test refuses board B with a clear error (R09); ELC-MCB/PRS-CXY buy MT6835 from one source |
| F5 | ICD-06 `!F` "sent ≤ 1 ms" is not achievable end-to-end over USB FS | wording | "queued ≤ 1 ms, at host ≤ 2 ms" (PGM-REQ PR) |
| R-1 | Servo-pass budget is an estimate (calc C1) | R11 loop rate | measure with `M57` in T3/T6; fallback: read θ every 2nd pass |
| R-2 | TMAG5273 conversion rate/I²C speed UNVERIFIED | force loop 4 kHz | 2 kHz fallback still meets R04 |
| R-3 | Ballscrew backlash and microstep non-linearity UNVERIFIED | R11 limit cycling | integrator freeze window, same-direction approach (`M128 D1`) |
| Q1 | Rev A enable input (adapter on GPIO26 or test R05 on Rev B only) | R05 at M1 | requirements.md Q1 — recommend adapter |
| Q2 | Dual-loop coarse control | R02, R11 | recommend dual loop (D3) |
| Q3 | M-code table §4.1 into ICD-06 | R16 | PGM-REQ PR after review |
| Q4 | Fork method | build | vendored copy |
| Q5 | Board A motion-controller ISR 2 → 4 kHz for the force loop (only deviation from upstream timing) | R01 vs R04 | accept; R01 replay test covers it |
| Q6 | CI workflow lives in `.github/workflows/` (outside the unit folder) | R07 | owner OK to add it in the build PR (CODEOWNERS review) |

UNVERIFIED values (each named where used): CPU cycle estimates (C1), NEMA 11 holding torque (C3), ballscrew backlash,
microstep non-linearity, TB6612 STBY timing (C8), TMAG5273 rate (C6), wafer surface slope (C6), host round-trip
latency (C4), fine-stage position-loop bandwidth (C6).
