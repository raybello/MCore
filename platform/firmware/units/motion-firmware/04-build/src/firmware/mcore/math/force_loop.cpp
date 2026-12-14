// FW-MOT (MCORE-52) · MIT. Scribe force loop (FW-MOT-R04).
#include "force_loop.h"

#include <cmath>

namespace mcore {

bool ForceLoop::enable(const ForceSetpoint& sp) {
  if (!(sp.force_mN > 0.0f) || !(sp.limit_mN > sp.force_mN) || !(sp.k_N_per_m > 0.0f) || !(sp.bandwidth_hz > 0.0f))
    return false;
  sp_ = sp;
  ki_ = 6.283185307179586f * sp.bandwidth_hz / sp.k_N_per_m;
  fault_ = Fault::None;
  state_ = State::Regulating;
  return true;
}

void ForceLoop::hold() {
  if (state_ == State::Regulating) state_ = State::Holding;
}

void ForceLoop::trip() {
  fault_ = Fault::ForceLimit;
  state_ = State::Retracting;
  retract_left_ = sp_.retract_mm;
}

void ForceLoop::tick(float force_mN, bool fresh, float dt) {
  switch (state_) {
    case State::Regulating:
      if (!fresh) return;  // integrate only new samples; the previous one is already accounted for
      if (std::fabs(force_mN) > sp_.limit_mN || !std::isfinite(force_mN)) {
        trip();
        return;
      }
      dz_ -= ki_ * (sp_.force_mN - force_mN) * dt;
      if (std::fabs(dz_) > sp_.dz_limit_mm) trip();
      return;
    case State::Retracting: {
      const float step = std::fmin(retract_left_, sp_.retract_speed_mm_s * dt);
      dz_ += step;
      retract_left_ -= step;
      if (retract_left_ <= 0.0f) state_ = State::Retracted;
      return;
    }
    default:
      return;
  }
}

}  // namespace mcore
