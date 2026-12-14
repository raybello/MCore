// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream. FW-MOT-R02, R12.
// Board B kinematic model: joint 0 = coarse X [mm], joint 1 = coarse Y [mm], joint 2 = nozzle theta [rad].
// Pose: translation x/y in mm, z must be 0; rotation must be a pure yaw about +Z (the planner's quaternion).
// Soft limits are enforced in inverse(): a pose outside them has no joint solution (`error: limit`).
//
// Theta range: the planner carries orientation as a quaternion, so yaw is unique only in (-180°, 180°]. The default
// soft limit is therefore ±179° (1° clear of the branch cut) inside the ±183° no-wrap range of the nozzle
// (design §R12); a theta move whose shortest rotation crosses ±180° is rejected by the segment check.
#pragma once

#include "kinematic_models/kinematic_model_base.h"
#include "utilities/math3d.h"

namespace mcore {

struct CartesianLimits {
  float x_min_mm = -25.5f, x_max_mm = 25.5f;  // inside the ±26.5 mm hard stops (PRS-CXY-R01, FW-MOT-R12)
  float y_min_mm = -25.5f, y_max_mm = 25.5f;
  float theta_min_deg = -179.0f, theta_max_deg = 179.0f;
};

class KinematicModel_Cartesian : public IKinematicModel {
 public:
  static constexpr float kZTolMm = 1e-4f;      // |z| above this is not a board-B pose
  static constexpr float kTiltTolRad = 1e-4f;  // roll/pitch above this is rejected

  explicit KinematicModel_Cartesian(const CartesianLimits& limits = CartesianLimits()) : limits_(limits) {}

  int get_joint_count() override { return 3; }
  bool foreward(const float* joint_positions, Pose6DF& pose) override;
  bool inverse(const Pose6DF& pose, float* joint_positions) override;

  bool joints_within_limits(const float* q) const;
  void set_limits(const CartesianLimits& l) { limits_ = l; }
  const CartesianLimits& limits() const { return limits_; }

  // yaw [rad] in (-pi, pi] and tilt [rad] (angle between the rotated and the world Z axis) of a rotation
  static float yaw_of(const QuaternionF& q, float* tilt_rad);
  static QuaternionF from_yaw(float yaw_rad);

 private:
  CartesianLimits limits_;
};

}  // namespace mcore
