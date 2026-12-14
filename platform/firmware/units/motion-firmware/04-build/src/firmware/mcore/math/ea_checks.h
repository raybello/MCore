// FW-MOT (MCORE-52) · MIT. Plausibility checks for Rev A boards with the EA rev A safety enable adapter
// (MCORE-101; ELC-MCB 04-build/jlcpcb/enable-adapter/design-notes.md §3.5, §4). Pure logic, host-tested.
//
// Adapter signals seen by the Pico:
//   GPIO26  SAFETY_OK_LOGIC readback through R7 1 kΩ (opto U2 to 3V3, R5 10 kΩ ∥ R8 4.7 kΩ = 3.2 kΩ to GND, EA PRD D6);
//           high = 24 V SAFETY-OK present.
//   GPIO27  fault opto LED through R9 330 Ω; high = healthy (isolated contact closed), 12 mA drive strength.
//   GPIO18  firmware enable into the AND gate; the gate output (STBY) has no readback on Rev A.
#pragma once
#include <cstdint>

namespace mcore {

// Boot probe of the SAFETY_OK_LOGIC node (design-notes §4, "R5 and R8 both open"): read GPIO26 once with the pad
// pull-down and once with the pad pull-up (≥ 50 kΩ; RP2040 datasheet range 50–80 kΩ, RP2350 UNVERIFIED, bench check H15).
// The node has two pull-downs, R5 10 kΩ ∥ R8 4.7 kΩ. With at least one fitted, the pull-up lifts the pad to at most
// 3.3 V × 11 k / 61 k = 0.60 V (R8 open, R5 alone), 0.34 V (R5 open, R8 alone) or 0.26 V (both fitted): reads low and
// stays below the 74LVC1G08 V_IL of 0.8 V, so STBY is not affected. A single open pull-down therefore leaves the node
// held low and is not reported (the other resistor still does the job, EA design-notes §4). Only with R5 and R8 both
// open and the opto off does the pull-up win (reads high).
enum class SokProbe : uint8_t {
  SafetyOkAbsent,   // low with both pulls: R5 and/or R8 present, opto off (normal at power-up without 24 V)
  SafetyOkPresent,  // high with both pulls: opto on (or U2 shorted C–E; not separable on the board, see below)
  NodeFloating,     // low with pull-down, high with pull-up: R5 and R8 both open; nothing holds STBY low in hardware
  Implausible,      // high with pull-down, low with pull-up: no healthy circuit does this
};

constexpr SokProbe classify_sok_probe(bool high_with_pulldown, bool high_with_pullup) {
  return high_with_pulldown ? (high_with_pullup ? SokProbe::SafetyOkPresent : SokProbe::Implausible)
                            : (high_with_pullup ? SokProbe::NodeFloating : SokProbe::SafetyOkAbsent);
}

// A probe result that must keep the board in fault until the next power cycle (M17 refused even with 24 V present).
constexpr bool probe_blocks_motion(SokProbe p) {
  return p == SokProbe::NodeFloating || p == SokProbe::Implausible;
}

// Motion gate (design-notes §4, "GPIO26 low while motion commanded"): a motion command or M17 is accepted only with
// no latched fault, a passed boot probe and GPIO26 high right now. The GPIO26 falling-edge IRQ and the core-1 poll
// latch fault 1 and drop GPIO18; this check also covers the window between the edge and the latch.
constexpr bool motion_permitted(bool latch_ok, bool probe_ok, bool enable_high) {
  return latch_ok && probe_ok && enable_high;
}

// GPIO27 level (EA-R07: high = healthy, contact closed). Any latched fault or a failed boot probe opens the contact,
// as does a Pico in reset or unpowered (GPIO27 low/high-Z, U3 off).
constexpr bool fault_out_level(bool latch_ok, bool probe_ok) { return latch_ok && probe_ok; }

// Not checkable on Rev A:
// * STBY (gate output) has no readback, so "GPIO18 high but STBY low" (U1 or STBY fault) and "U1 output stuck high"
//   are found only by bench/maintenance test T-EA-02 (design-notes §8).
// * U2 shorted C–E reads as SafetyOkPresent. The check is host-side: SW-ORC compares `enable=` of M121 with the
//   ELC-IOB safety state (ICD-06 safety event); enable=1 while the IOB reports "tripped" means the adapter's hardware
//   channel is lost, and the host stops the board (M18) and raises the fault.

}  // namespace mcore
