// FW-MOT design skeleton (interface only; implementation in 04-build/src after 03-review).
// Requirement: FW-MOT-R02, R12. Licence: MIT (same as upstream).
#pragma once

#include "kinematic_models/kinematic_model_base.h"  // upstream IKinematicModel

class Pose6DF;

// Board B model: joint 0 = coarse X [mm], joint 1 = coarse Y [mm], joint 2 = nozzle theta [rad].
// Pose: translation.x/.y in mm (translation.z ignored, must be 0), rotation = pure yaw about +Z.
// G-code on board B: `A` = theta in degrees, `R` = angular feed in deg/s (converted at the parser).
class KinematicModel_Cartesian : public IKinematicModel {
 public:
  struct Limits {
    float x_min_mm = -25.5f, x_max_mm = 25.5f;   // inside the +-26.5 mm hard stops (PRS-CXY-R01)
    float y_min_mm = -25.5f, y_max_mm = 25.5f;
    float theta_min_rad = -3.2f, theta_max_rad = 3.2f;  // nozzle: +-183 deg, no wrap
  };

  explicit KinematicModel_Cartesian(const Limits& limits);

  int get_joint_count() override;  // 3
  // Identity mapping with yaw extraction; returns false if the pose has roll/pitch or Z != 0.
  bool foreward(const float* joint_positions, Pose6DF& pose) override;
  // Returns false (planner rejects the segment, reply `error: limit`) outside Limits.
  bool inverse(const Pose6DF& pose, float* joint_positions) override;

  void set_limits(const Limits& limits);
  const Limits& limits() const;

 private:
  Limits limits_;
};
