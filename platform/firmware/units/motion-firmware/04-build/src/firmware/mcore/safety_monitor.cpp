// FW-MOT (MCORE-52) · MIT. Safety path (FW-MOT-R05).
#include "safety_monitor.h"

#include <Arduino.h>

#include "hardware/gpio.h"
#include "mcore/board_config.h"
#include "mcore/math/ea_checks.h"
#include "utilities/logging.h"

namespace mcore {

SafetyMonitor& safety() {
  static SafetyMonitor s;
  return s;
}

void SafetyMonitor::on_enable_edge() { safety().trip(Fault::EnableLost); }

void SafetyMonitor::drop_fault_out() {
  if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, 0);
}

// EA rev A boot probe (ea_checks.h): before the IRQ is attached and with STBY low. Only meaningful while the opto is
// off; with SAFETY-OK present both reads are high and the probe passes.
void SafetyMonitor::boot_probe() {
  const bool high_pd = gpio_get(cfg::kPinEnableIn);
  gpio_pull_up(cfg::kPinEnableIn);
  busy_wait_us_32(200);  // pad ≈ 50 kΩ into ≤ 10 pF + gate input: τ < 1 µs
  const bool high_pu = gpio_get(cfg::kPinEnableIn);
  gpio_pull_down(cfg::kPinEnableIn);
  busy_wait_us_32(200);
  const SokProbe p = classify_sok_probe(high_pd, high_pu);
  if (probe_blocks_motion(p)) {
    probe_ok_ = false;
    trip(Fault::EnableLost);
    LOG_ERROR("mcore: EA self-test failed (%s): SAFETY_OK_LOGIC %s; fault 1 until power cycle",
              p == SokProbe::NodeFloating ? "R5 and R8 open" : "implausible",
              p == SokProbe::NodeFloating ? "floats" : "reads high with pull-down, low with pull-up");
  }
}

void SafetyMonitor::init() {
  gpio_init(cfg::kPinEnableIn);
  gpio_set_dir(cfg::kPinEnableIn, GPIO_IN);
  if (cfg::kEnableActiveHigh) gpio_pull_down(cfg::kPinEnableIn);
  else gpio_pull_up(cfg::kPinEnableIn);
  busy_wait_us_32(200);
  if (cfg::kEaBootProbe) boot_probe();
  attachInterrupt(digitalPinToInterrupt(cfg::kPinEnableIn), on_enable_edge, cfg::kEnableActiveHigh ? FALLING : RISING);
  if (cfg::kPinFaultOut >= 0) {
    gpio_init(cfg::kPinFaultOut);
    gpio_put(cfg::kPinFaultOut, 0);  // open (= fault) until the checks below pass
    gpio_set_dir(cfg::kPinFaultOut, GPIO_OUT);
    gpio_set_drive_strength(cfg::kPinFaultOut, cfg::kFaultOutDriveMa >= 12  ? GPIO_DRIVE_STRENGTH_12MA
                                               : cfg::kFaultOutDriveMa >= 8 ? GPIO_DRIVE_STRENGTH_8MA
                                                                            : GPIO_DRIVE_STRENGTH_4MA);
  }
  if (cfg::kPinVmSense >= 0) analogReadResolution(12);
  if (!enable_input_high()) trip(Fault::EnableLost);  // no safety-OK at boot: stay off until M17
  else if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, fault_out_level(latch_.ok(), probe_ok_));
}

bool SafetyMonitor::motion_permitted() const {
  return mcore::motion_permitted(latch_.ok(), probe_ok_, enable_input_high());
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
  if (!probe_ok_) return false;  // EA self-test failure holds until power cycle
  const uint32_t t0 = millis();
  while (millis() - t0 < cfg::kEnableStableMs) {
    if (!enable_input_high()) return false;
  }
  if (!latch_.clear(true)) return false;
  if (cfg::kPinFaultOut >= 0) gpio_put(cfg::kPinFaultOut, fault_out_level(latch_.ok(), probe_ok_));
  return true;
}

void SafetyMonitor::release_stby() { gpio_put(cfg::kPinStby, 1); }

}  // namespace mcore
