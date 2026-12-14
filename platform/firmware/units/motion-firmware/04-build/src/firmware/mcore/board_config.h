// FW-MOT (MCORE-52) · MIT. Per-board configuration of the MCore additions (FW-MOT-R05, R18; fork-plan §3).
// Upstream pins (motor PWM, STBY = GPIO18, encoder SPI, CS 20/21/22, J5 = GPIO16/17) stay in upstream hw_config.h.
#pragma once
#include <cstdint>

#if defined(MCORE_BOARD_A) == defined(MCORE_BOARD_B)
#error "build exactly one of MCORE_BOARD_A (env mcb_a) or MCORE_BOARD_B (env mcb_b)"
#endif
#if defined(MCORE_REV_B) && defined(MCORE_REVA_EA)
#error "MCORE_REVA_EA (Rev A + EA rev A adapter) and MCORE_REV_B are exclusive"
#endif

namespace mcore::cfg {

#if defined(MCORE_BOARD_A)
constexpr const char* kBoardName = "mcb_a";
#else
constexpr const char* kBoardName = "mcb_b";
#endif
constexpr const char* kVersion = "v1.0.7-mcore.1";  // upstream lineage + MCore revision (fork-plan §5)

// ---- Safety (FW-MOT-R05, ELC-MCB revb_power_io.md §2/§3/§6, ICD-06 §6.2) -----------------------------------------
// Enable input: GPIO26, high = safety OK. Rev B: on-board opto pulls a 10 kΩ node to 3.3 V when the 24 V safety-OK
// is present and also gates STBY in hardware. Rev A: the same signal comes from the opto adapter on the Pico header
// (owner decision Q1, MCORE-101). The pin has a pull-down, so a board without the adapter reads "not enabled" and
// stays safe (motion refused, STBY low) instead of floating.
constexpr int kPinEnableIn = 26;
constexpr bool kEnableActiveHigh = true;
constexpr uint32_t kEnableStableMs = 10;  // M17 needs the input high for this long (glitch filter on recovery only)
constexpr int kPinStby = 18;              // upstream PIN_MOTOR_EN: STBY of all three TB6612

#if defined(MCORE_REV_B)
constexpr int kPinFaultOut = 27;          // high = firmware healthy (opto closed); low on any latched fault
constexpr int kPinVmSense = 28;           // ADC2, divider 47k/10k → k = 0.1754
constexpr float kVmDividerK = 10.0f / 57.0f;
#if defined(MCORE_BOARD_A)
constexpr float kVmNominal = 6.0f;
#else
constexpr float kVmNominal = 12.0f;
#endif
constexpr float kVmTripFraction = 0.80f;   // trip below 80 % for ≥ 1 ms, clear at 85 %
#elif defined(MCORE_REVA_EA)
// Rev A (v4 PCB) + EA rev A safety enable adapter (MCORE-101, ELC-MCB 04-build/jlcpcb/enable-adapter): envs
// mcb_a_reva_ea, mcb_b_reva_ea. GPIO27 drives the adapter's fault opto LED through R9 330 Ω; at 12 mA drive strength
// I_F = 4.62–7.04 mA and the isolated contact sinks ≥ 2.57 mA at end of life (design-notes §3.5). GPIO26 readback as
// above (the adapter's SAFETY_OK_LOGIC through R7 1 kΩ). GPIO18 reaches STBY only through the adapter's AND gate;
// STBY itself has no readback on Rev A (mcore/math/ea_checks.h). No VM sense, never code 50.
constexpr int kPinFaultOut = 27;           // high = firmware healthy (contact closed); low on any latched fault
constexpr int kFaultOutDriveMa = 12;
constexpr bool kEaBootProbe = true;        // probe of the SAFETY_OK_LOGIC node at boot: R5 and R8 both open (design-notes §4)
constexpr int kPinVmSense = -1;
#else
constexpr int kPinFaultOut = -1;           // Rev A (v4 PCB) without the adapter: no fault output, no VM sense
constexpr int kPinVmSense = -1;
#endif
#if !defined(MCORE_REVA_EA)
constexpr int kFaultOutDriveMa = 4;        // RP2350 pad default
constexpr bool kEaBootProbe = false;
#endif

// ---- Per-axis amplitude caps (FW-MOT-R18) — `M127` overrides and stores them --------------------------------------
#if defined(MCORE_BOARD_A)
constexpr float kAmplitudeDefault[3] = {0.4f, 0.4f, 0.4f};          // PRS-FST request (design §F: 9.6 → 4.3 W)
#else
constexpr float kAmplitudeDefault[3] = {0.467f, 0.467f, 0.412f};    // ELC-MCB motor_current.py, until coil R measured
#endif

// ---- Board A: force loop (FW-MOT-R04) -------------------------------------------------------------------------------
// Motion-controller ISR period: upstream 500 µs (2 kHz); board A with the force loop 250 µs (4 kHz, owner Q5).
#if defined(MCORE_BOARD_A) && defined(MCORE_FORCE_LOOP)
constexpr int kMcPeriodUs = 250;
#else
constexpr int kMcPeriodUs = 500;
#endif
// J5 I²C for the scribe Hall sensor. MCORE-99: the v4 board labels GPIO16 "SCL" and GPIO17 "SDA", but the RP2350
// I2C0 function is SDA on GPIO16 and SCL on GPIO17 (RP2350 datasheet GPIO function table). The firmware uses the
// hardware assignment; the Rev A harness wires sensor SDA to the J5 pin labelled SCL (ELC-MCB design M4, MCORE-97).
constexpr int kPinI2cSda = 16;
constexpr int kPinI2cScl = 17;
constexpr uint32_t kI2cHz = 400000;        // Fast-mode with 2.2 kΩ pull-ups (ELC-MCB calcs/i2c_hall_timing.md)
constexpr uint8_t kTmagAddress = 0x35;     // TMAG5273A1 default address (TI SLYS045C ordering table; UNVERIFIED, PRS-T1S)
// Force from the Bz/Bx ratio (PRS-T1S design R01/[D]): 255 µT/mN at Bx ≈ 54.1 mT → 212.2 mN per unit ratio. Sign:
// Bz falls when the blade is pressed (dBz/dδ = −26.9 mT/mm) → negative. Linear default until the per-tool 3rd-order
// fit exists (PRS-T1S calibration [F]); sign and gain UNVERIFIED until the first tool is on the bench.
constexpr float kForcePerRatioMn = -212.2f;
constexpr int kForceTareSamples = 64;

// ---- Board B: coarse axes (FW-MOT-R02, R10, R11) --------------------------------------------------------------------
constexpr float kHomeVelocityMmS = 1.0f;     // stall search speed toward the −X/−Y hard stop
constexpr float kHomeCurrent = 0.15f;        // upstream HOMING_CURRENT
constexpr float kHomeSearchMm = 60.0f;       // > 53 mm full travel
constexpr float kHardStopMm = 26.5f;         // PRS-CXY-R01
constexpr float kHomePositionMm = -kHardStopMm + 3.0f;  // home phase = stop + half a 6 mm period (calc C9)
constexpr int kHomeDirection = -1;           // toward the negative stop (UNVERIFIED against the motor wiring)
constexpr uint32_t kCrcSelfTestReads = 1000; // R09 boot self-test
// θ encoder bus buffer OE (ELC-MCB revb_power_io.md §7): Rev B GPIO TBD by ELC-MCB; Rev A on the MCORE-101 adapter.
constexpr int kPinThetaBusOe = -1;           // unassigned until ELC-MCB fixes it

}  // namespace mcore::cfg
