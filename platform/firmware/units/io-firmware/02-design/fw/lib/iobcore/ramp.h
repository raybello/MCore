// Spin ramp tables (FW-IO-R03, R10; CTS-SPN-R01/R19, WET-BNC-R22): a recipe is a list of steps
// {rpm, ramp rpm/s, hold s, dispense action}; the runner yields the rpm command through a rate limiter.
// Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

namespace iob {

// Rate limiter: moves `out` toward `target` by at most `rate` units per second.
inline float slew(float out, float target, float rate, float dt) {
  float d = target - out, m = rate * dt;
  if (d > m) return out + m;
  if (d < -m) return out - m;
  return target;
}

enum class DispenseAct : uint8_t { None, V9_Resist, V10_Ebr };

struct SpinStep {
  float rpm;          // 0 = stop
  float ramp_rpm_s;   // acceleration to `rpm`, <= the station limit
  float hold_s;       // time at rpm after reaching it
  DispenseAct act;    // dispense at the start of the hold
  uint16_t pulse_ms;  // dispense pulse length
};

struct SpinLimits {
  float rpm_min;      // lowest regulated speed when spinning (0 allowed always = stop)
  float rpm_max;
  float ramp_max;     // rpm/s
};

constexpr SpinLimits kCtsLimits{300.0f, 6000.0f, 3000.0f};   // CTS-SPN-R01
constexpr SpinLimits kWetLimits{0.0f, 3000.0f, 3000.0f};     // WET-BNC-R03 (0-60 rpm puddle allowed)

// Validates one step against the limits and an extra rpm cap (WET solvent cap); returns nullptr or a reason.
const char* check_step(const SpinStep& s, const SpinLimits& lim, float cap_rpm);

class SpinRecipe {
 public:
  static constexpr int kMaxSteps = 16;
  const char* load(const SpinStep* steps, int n, const SpinLimits& lim, float cap_rpm);  // nullptr = ok
  void start(float rpm_now);
  void stop() { running_ = false; }
  // Advances by dt given the measured rpm; returns the rpm command. `fire` is set to the step whose dispense
  // action starts now (-1 otherwise).
  float step(float dt, float rpm_meas, int& fire);
  bool running() const { return running_; }
  bool done() const { return done_; }
  int index() const { return idx_; }
  const SpinStep& at(int i) const { return s_[i]; }
  int size() const { return n_; }

 private:
  SpinStep s_[kMaxSteps];
  int n_ = 0, idx_ = 0;
  float cmd_ = 0, hold_t_ = 0;
  bool reached_ = false, running_ = false, done_ = false, fired_ = false;
};

}  // namespace iob
