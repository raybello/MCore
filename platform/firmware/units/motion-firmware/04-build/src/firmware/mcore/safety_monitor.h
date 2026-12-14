// FW-MOT (MCORE-52) · MIT. Safety path (FW-MOT-R05; design §3.5, calc C8; ICD-06 §6.2).
// * GPIO26 falling edge → IRQ: STBY (GPIO18) low (all TB6612 outputs high-impedance) and fault 1 latched.
// * Every core-1 servo pass also polls the pin (backup path ≤ one pass) and skips all motor updates while a fault
//   is latched, so nothing re-drives the outputs.
// * Rev B: GPIO27 "firmware healthy" drops on any latched fault; GPIO28 VM sense trips code 50 below 80 % for 1 ms.
// * Rev A + EA adapter (MCORE_REVA_EA): GPIO27 "firmware healthy" at 12 mA drive, and a boot probe of the adapter's
//   SAFETY_OK_LOGIC node (R5 and R8 both open → fault 1 until power cycle). Checks: mcore/math/ea_checks.h.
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
    drop_fault_out();
  }
  // Motion commands and M17 (ea_checks.h motion_permitted): no fault, boot probe passed, enable input high now.
  bool motion_permitted() const;
  bool probe_ok() const { return probe_ok_; }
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
  void boot_probe();  // MCORE_REVA_EA only
  FaultLatch latch_;
  bool probe_ok_ = true;
  uint32_t vm_low_since_us_ = 0;
  bool vm_low_ = false;
};

SafetyMonitor& safety();

}  // namespace mcore
