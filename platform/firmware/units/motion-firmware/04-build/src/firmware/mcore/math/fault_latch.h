// FW-MOT (MCORE-52) · MIT. Fault latch shared by both cores (FW-MOT-R05, ICD-06 §6.2).
// First fault wins and stays latched until M17 with the enable input high. Each latched fault is reported once as
// `!F` by core 0. Plain 32-bit aligned stores/loads are atomic on the Cortex-M33; the latch itself is taken with a
// compare-and-swap so two cores latching at once keep exactly one code.
#pragma once
#include <atomic>
#include <cstdint>

#include "faults.h"

namespace mcore {

class FaultLatch {
 public:
  // Any core, ISR-safe. Returns true if this call latched the fault (no other fault was active).
  bool latch(Fault f) {
    uint32_t expected = 0;
    bool won = code_.compare_exchange_strong(expected, static_cast<uint32_t>(f));
    if (won) reported_.store(false);
    return won;
  }
  Fault active() const { return static_cast<Fault>(code_.load()); }
  bool ok() const { return code_.load() == 0; }

  // M17: clears only when the enable input is high; returns false (fault stays) otherwise.
  bool clear(bool enable_input_high) {
    if (!enable_input_high) return false;
    code_.store(0);
    reported_.store(true);
    return true;
  }

  // Core 0: returns the fault to report once (`!F`), or None if nothing new.
  Fault take_report() {
    if (code_.load() == 0 || reported_.exchange(true)) return Fault::None;
    return active();
  }

 private:
  std::atomic<uint32_t> code_{0};
  std::atomic<bool> reported_{true};
};

}  // namespace mcore
