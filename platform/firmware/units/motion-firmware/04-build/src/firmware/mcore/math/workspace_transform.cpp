// FW-MOT (MCORE-52) · MIT. Workspace transform and joint guard for board A (FW-MOT-R12, R13).
#include "workspace_transform.h"

#include <cmath>

namespace mcore {

namespace {
constexpr float kDeg2Rad = 0.017453292519943295f;
}

QuaternionF WorkspaceTransform::fixed_rotation() {
  // rotation taking +Z to n = (1,1,1)/sqrt3: axis z × n = (-1,1,0)/sqrt3 (normalised in from_axis_angle),
  // angle acos(z·n) = acos(1/sqrt3)
  return QuaternionF::from_axis_angle(Vec3F(-1.0f, 1.0f, 0.0f), std::acos(1.0f / std::sqrt(3.0f)));
}

void WorkspaceTransform::set_yaw_deg(float yaw_deg) {
  yaw_deg_ = yaw_deg;
  r_ = (fixed_rotation() * QuaternionF::from_axis_angle(Vec3F(0, 0, 1), yaw_deg * kDeg2Rad)).normalized();
  r_inv_ = r_.normalized_inverse();
}

bool JointGuard::contains(float q_rad) const {
  return q_rad >= min_deg * kDeg2Rad && q_rad <= max_deg * kDeg2Rad;
}

bool KinematicModel_Workspace::foreward(const float* q, Pose6DF& pose) {
  Pose6DF p_delta;
  if (!inner_->foreward(q, p_delta)) return false;
  pose = transform_.delta_to_stage(p_delta);
  return true;
}

bool KinematicModel_Workspace::inverse(const Pose6DF& pose, float* q) {
  float sol[3];
  if (!inner_->inverse(transform_.stage_to_delta(pose), sol)) return false;
  for (float v : sol) {
    if (!std::isfinite(v) || !guard_.contains(v)) return false;
  }
  for (int i = 0; i < 3; i++) q[i] = sol[i];
  return true;
}

bool segment_reachable(IKinematicModel& model, const Pose6DF& start, const Pose6DF& end, int samples) {
  float q[3];
  for (int i = 0; i <= samples + 1; i++) {
    const float t = static_cast<float>(i) / static_cast<float>(samples + 1);
    if (!model.inverse(Pose6DF::lerp(start, end, t), q)) return false;
  }
  return true;
}

bool joint_rate_per_z(IKinematicModel& model, const Pose6DF& pose, float out[3], float h_mm) {
  float q0[3], q1[3];
  Pose6DF up = pose;
  up.translation.z += h_mm;
  if (!model.inverse(pose, q0) || !model.inverse(up, q1)) return false;
  for (int i = 0; i < 3; i++) out[i] = (q1[i] - q0[i]) / h_mm;
  return true;
}

}  // namespace mcore
