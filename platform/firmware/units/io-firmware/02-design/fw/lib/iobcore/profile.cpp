// Plane: MCORE-53 (FW-IO). See profile.h.
#include "profile.h"

namespace iob {

bool Profile::load(const ProfileStep* steps, int n, float max_c) {
  if (n < 1 || n > kMaxSteps) return false;
  for (int i = 0; i < n; ++i) {
    if (!(steps[i].target_c <= max_c) || steps[i].target_c < 0 || steps[i].ramp_s < 0 || steps[i].soak_s < 0) return false;
    s_[i] = steps[i];
  }
  n_ = n;
  running_ = false;
  done_ = false;
  return true;
}

void Profile::start(float start_c) {
  idx_ = 0;
  from_ = start_c;
  t_ = 0;
  t_step_ = 0;
  running_ = n_ > 0;
  done_ = false;
}

float Profile::step(float dt, float& slope) {
  slope = 0;
  if (!running_) return idx_ < n_ ? s_[idx_].target_c : (n_ ? s_[n_ - 1].target_c : 0);
  t_ += dt;
  t_step_ += dt;
  for (;;) {
    const ProfileStep& s = s_[idx_];
    if (t_step_ < s.ramp_s) {
      slope = (s.target_c - from_) / s.ramp_s;
      return from_ + slope * t_step_;
    }
    if (t_step_ < s.ramp_s + s.soak_s) return s.target_c;
    // step finished
    t_step_ -= s.ramp_s + s.soak_s;
    from_ = s.target_c;
    if (++idx_ >= n_) {
      idx_ = n_ - 1;
      running_ = false;
      done_ = true;
      return s.target_c;
    }
  }
}

}  // namespace iob
