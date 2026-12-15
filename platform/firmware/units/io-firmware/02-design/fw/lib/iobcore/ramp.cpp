// Plane: MCORE-53 (FW-IO). See ramp.h.
#include "ramp.h"

#include <math.h>

namespace iob {

const char* check_step(const SpinStep& s, const SpinLimits& lim, float cap_rpm) {
  if (!(s.rpm >= 0) || s.rpm > lim.rpm_max) return "rpm out of range";
  if (s.rpm > 0 && s.rpm < lim.rpm_min) return "rpm below the regulated minimum";
  if (s.rpm > cap_rpm) return "rpm above the solvent cap";
  if (!(s.ramp_rpm_s > 0) || s.ramp_rpm_s > lim.ramp_max) return "ramp out of range";
  if (!(s.hold_s >= 0) || s.hold_s > 3600) return "hold out of range";
  if (s.act != DispenseAct::None && (s.pulse_ms == 0 || s.pulse_ms > 10000)) return "pulse out of range";
  return nullptr;
}

const char* SpinRecipe::load(const SpinStep* steps, int n, const SpinLimits& lim, float cap_rpm) {
  if (n < 1 || n > kMaxSteps) return "1..16 steps";
  for (int i = 0; i < n; ++i) {
    const char* r = check_step(steps[i], lim, cap_rpm);
    if (r) return r;
    s_[i] = steps[i];
  }
  n_ = n;
  running_ = done_ = false;
  return nullptr;
}

void SpinRecipe::start(float rpm_now) {
  idx_ = 0;
  cmd_ = rpm_now;
  hold_t_ = 0;
  reached_ = false;
  fired_ = false;
  running_ = n_ > 0;
  done_ = false;
}

float SpinRecipe::step(float dt, float rpm_meas, int& fire) {
  fire = -1;
  if (!running_) return cmd_;
  const SpinStep& s = s_[idx_];
  cmd_ = slew(cmd_, s.rpm, s.ramp_rpm_s, dt);
  // "reached" = command at target and measured within 2 % (or 20 rpm at low speed)
  if (!reached_ && cmd_ == s.rpm && fabsf(rpm_meas - s.rpm) <= fmaxf(20.0f, 0.02f * s.rpm)) reached_ = true;
  if (reached_) {
    if (!fired_) {
      fired_ = true;
      if (s.act != DispenseAct::None) fire = idx_;
    }
    hold_t_ += dt;
    if (hold_t_ >= s.hold_s) {
      if (++idx_ >= n_) {
        idx_ = n_ - 1;
        running_ = false;
        done_ = true;
      } else {
        hold_t_ = 0;
        reached_ = false;
        fired_ = false;
      }
    }
  }
  return cmd_;
}

}  // namespace iob
