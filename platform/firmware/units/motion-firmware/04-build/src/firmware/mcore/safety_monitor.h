// FW-MOT (MCORE-52) · MIT. Safety path (FW-MOT-R05; design §3.5, calc C8; ICD-06 §6.2).
// * GPIO26 falling edge → IRQ: STBY (GPIO18) low (all TB6612 outputs high-impedance) and fault 1 latched.
// * Every core-1 servo pass also polls the pin (backup path ≤ one pass) and skips all motor updates while a fault
//   is latched, so nothing re-drives the outputs.
// * Rev B: GPIO27 "firmware healthy" drops on any latched fault; GPIO28 VM sense trips code 50 below 80 % for 1 ms.
// * Recovery only through M17 with the input high and stable for 10 ms (`try_clear`).
#pragma once
#include <cstdint>

#include "mcore/math/fault_latch.h"

namespace mcore {

class SafetyMonitor {
 public:
  void init();
  bool enable_input_high() const;
  bool outputs_allowed() const { return latch_.ok(); }
  // Any core / ISR: latch a fault and cut the outputs.
  void trip(Fault f);
  // Faults that must leave the outputs on so the axis can still act (force limit → Z retract, design §3.4; soft
  // limit of the force offset): latched and reported, motion commands refused, STBY untouched.
  void latch_only(Fault f) {
    latch_.latch(f);
    if (kFaultOutPin >= 0) drop_fault_out();
  }
  // Core 1, every servo pass (poll backup of the IRQ).
  void poll_core1() {
    if (latch_.ok() && !enable_input_high()) trip(Fault::EnableLost);
  }
  // Core 0 loop: VM sense (Rev B) and fault-output pin; returns a fault to report as `!F`, or None.
  Fault service_core0();
  // M17: true if the latch was cleared (input high for kEnableStableMs); outputs re-enabled by the caller.
  bool try_clear();
  void release_stby();  // STBY high (after a successful clear)
  Fault active() const { return latch_.active(); }

 private:
  static void on_enable_edge();
  static void drop_fault_out();
  static constexpr int kFaultOutPin =
#if defined(MCORE_REV_B)
      27;
#else
      -1;
#endif
  FaultLatch latch_;
  uint32_t vm_low_since_us_ = 0;
  bool vm_low_ = false;
};

SafetyMonitor& safety();

}  // namespace mcore
