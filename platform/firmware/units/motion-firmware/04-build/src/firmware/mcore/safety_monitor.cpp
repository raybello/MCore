// FW-MOT (MCORE-52) · MIT. Safety path (FW-MOT-R05).
#include "safety_monitor.h"

#include <Arduino.h>

#include "hardware/gpio.h"
#include "mcore/board_config.h"

namespace mcore {

SafetyMonitor& safety() {
  static SafetyMonitor s;
  return s;
}

void SafetyMonitor::on_enable_edge() { safety().trip(Fault::EnableLost); }

void SafetyMonitor::drop_fault_out() {
  if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, 0);
}

void SafetyMonitor::init() {
  gpio_init(cfg::kPinEnableIn);
  gpio_set_dir(cfg::kPinEnableIn, GPIO_IN);
  if (cfg::kEnableActiveHigh) gpio_pull_down(cfg::kPinEnableIn);
  else gpio_pull_up(cfg::kPinEnableIn);
  attachInterrupt(digitalPinToInterrupt(cfg::kPinEnableIn), on_enable_edge, cfg::kEnableActiveHigh ? FALLING : RISING);
  if (cfg::kPinFaultOut >= 0) {
    gpio_init(cfg::kPinFaultOut);
    gpio_set_dir(cfg::kPinFaultOut, GPIO_OUT);
  }
  if (cfg::kPinVmSense >= 0) analogReadResolution(12);
  if (!enable_input_high()) trip(Fault::EnableLost);  // no safety-OK at boot: stay off until M17
  else if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, 1);
}

bool SafetyMonitor::enable_input_high() const {
  return gpio_get(cfg::kPinEnableIn) == (cfg::kEnableActiveHigh ? 1 : 0);
}

void SafetyMonitor::trip(Fault f) {
  gpio_put(cfg::kPinStby, 0);  // first: outputs off (≈ 2 µs from the edge, calc C8)
  latch_.latch(f);
  drop_fault_out();
}

Fault SafetyMonitor::service_core0() {
#if defined(MCORE_REV_B)
  const float vm = analogRead(cfg::kPinVmSense) * (3.3f / 4095.0f) / cfg::kVmDividerK;
  const uint32_t now = time_us_32();
  if (vm < cfg::kVmTripFraction * cfg::kVmNominal) {
    if (!vm_low_) {
      vm_low_ = true;
      vm_low_since_us_ = now;
    } else if (now - vm_low_since_us_ >= 1000) {
      trip(Fault::VmUndervoltage);
    }
  } else if (vm > 0.85f * cfg::kVmNominal) {
    vm_low_ = false;
  }
#endif
  return latch_.take_report();
}

bool SafetyMonitor::try_clear() {
  const uint32_t t0 = millis();
  while (millis() - t0 < cfg::kEnableStableMs) {
    if (!enable_input_high()) return false;
  }
  if (!latch_.clear(true)) return false;
  if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, 1);
  return true;
}

void SafetyMonitor::release_stby() { gpio_put(cfg::kPinStby, 1); }

}  // namespace mcore
