// FW-MOT (MCORE-52) · MIT. Coarse-axis dual loop (FW-MOT-R11).
#include "coarse_loop.h"

namespace mcore {

namespace {
constexpr float kTwoPi = 6.283185307179586f;
}

void CoarseLoop::set_params(const CoarseLoopParams& p) {
  p_ = p;
  g_ = kTwoPi * p_.pole_pairs / p_.lead_mm;
}

void CoarseLoop::engage(float x_measured_mm, float field_angle_now_rad) {
  theta_0_ = field_angle_now_rad - g_ * x_measured_mm;
  theta_c_ = 0.0f;
  e_um_ = 0.0f;
}

float CoarseLoop::update(float x_target_mm, float x_measured_mm, float dt) {
  e_um_ = (x_target_mm - x_measured_mm) * 1e3f;
  if (!in_position()) theta_c_ += p_.ki_rad_per_um_s * e_um_ * dt;
  if ((theta_c_ > p_.theta_c_limit_rad || theta_c_ < -p_.theta_c_limit_rad) && fault_ == Fault::None)
    fault_ = Fault::FollowingError;
  if (theta_c_ > p_.theta_c_limit_rad) theta_c_ = p_.theta_c_limit_rad;
  if (theta_c_ < -p_.theta_c_limit_rad) theta_c_ = -p_.theta_c_limit_rad;
  return g_ * x_target_mm + theta_0_ + theta_c_;
}

bool approach_via_point(float start_mm, float end_mm, float overshoot_mm, float* via_mm) {
  if (!(end_mm < start_mm)) return false;
  *via_mm = end_mm - overshoot_mm;
  return true;
}

}  // namespace mcore
