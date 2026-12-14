// FW-MOT (MCORE-52) · MIT. Cartesian model for board B (FW-MOT-R02, R12).
#include "cartesian_kinematics.h"

#include <cmath>

namespace mcore {

namespace {
constexpr float kDeg2Rad = 0.017453292519943295f;
constexpr float kPi = 3.14159265358979323846f;
}

float KinematicModel_Cartesian::yaw_of(const QuaternionF& q, float* tilt_rad) {
  const QuaternionF n = q.normalized();
  const Vec3F ez = n.rotate(Vec3F(0.0f, 0.0f, 1.0f));
  if (tilt_rad) *tilt_rad = std::acos(std::fmax(-1.0f, std::fmin(1.0f, ez.z)));
  // yaw of the z component of the rotation, wrapped to (-pi, pi]
  float yaw = 2.0f * std::atan2(n.z, n.w);
  if (yaw > kPi) yaw -= 2.0f * kPi;
  if (yaw <= -kPi) yaw += 2.0f * kPi;
  return yaw;
}

QuaternionF KinematicModel_Cartesian::from_yaw(float yaw_rad) {
  return QuaternionF(std::cos(0.5f * yaw_rad), 0.0f, 0.0f, std::sin(0.5f * yaw_rad));
}

bool KinematicModel_Cartesian::foreward(const float* q, Pose6DF& pose) {
  pose.translation = Vec3F(q[0], q[1], 0.0f);
  pose.rotation = from_yaw(q[2]);
  return true;
}

bool KinematicModel_Cartesian::inverse(const Pose6DF& pose, float* q) {
  float tilt = 0.0f;
  const float yaw = yaw_of(pose.rotation, &tilt);
  if (std::fabs(pose.translation.z) > kZTolMm || tilt > kTiltTolRad) return false;
  const float sol[3] = {pose.translation.x, pose.translation.y, yaw};
  if (!joints_within_limits(sol)) return false;
  q[0] = sol[0];
  q[1] = sol[1];
  q[2] = sol[2];
  return true;
}

bool KinematicModel_Cartesian::joints_within_limits(const float* q) const {
  return q[0] >= limits_.x_min_mm && q[0] <= limits_.x_max_mm && q[1] >= limits_.y_min_mm &&
         q[1] <= limits_.y_max_mm && q[2] >= limits_.theta_min_deg * kDeg2Rad &&
         q[2] <= limits_.theta_max_deg * kDeg2Rad;
}

}  // namespace mcore
