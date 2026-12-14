// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream. FW-MOT-R12, R13 (board A).
// The fine stage (upstream delta3d) has its natural axis along (1,1,1)/sqrt3 of its own frame. G-code on board A is
// given in MCore stage axes (ICD-08: Z up, X/Y along the coarse axes). The workspace transform is
//   p_delta = R · p_stage,  R = R0 · Rz(yaw)
// with R0 the fixed rotation taking +Z to (1,1,1)/sqrt3 (PRS-FST-R15; shortest rotation, about (-1,1,0)/sqrt2 by
// acos(1/sqrt3) = 54.7356°) and yaw calibrated by SW-VIS and set with `M125 Q` so stage X/Y align with the coarse axes.
// KinematicModel_Workspace wraps the upstream model: it applies the transform before IK / after FK and rejects any
// solution outside the joint guard (default 5°..78° of rotor angle from the home stop, PRS-FST-R13).
#pragma once

#include "kinematic_models/kinematic_model_base.h"
#include "utilities/math3d.h"

namespace mcore {

class WorkspaceTransform {
 public:
  explicit WorkspaceTransform(float yaw_deg = 0.0f) { set_yaw_deg(yaw_deg); }
  void set_yaw_deg(float yaw_deg);
  float yaw_deg() const { return yaw_deg_; }
  // Change of frame: positions rotate by R, orientations are conjugated (R q R^-1), so the identity end-effector
  // orientation of the delta stays the identity (the delta is a translation stage).
  Pose6DF stage_to_delta(const Pose6DF& p_stage) const { return change(r_, r_inv_, p_stage); }
  Pose6DF delta_to_stage(const Pose6DF& p_delta) const { return change(r_inv_, r_, p_delta); }
  static QuaternionF fixed_rotation();  // R0

 private:
  static Pose6DF change(const QuaternionF& r, const QuaternionF& r_inv, const Pose6DF& p) {
    return Pose6DF(r.rotate(p.translation), r * p.rotation * r_inv);
  }
  float yaw_deg_ = 0.0f;
  QuaternionF r_, r_inv_;
};

struct JointGuard {
  float min_deg = 5.0f;   // PRS-FST-R13
  float max_deg = 78.0f;
  bool contains(float q_rad) const;
};

class KinematicModel_Workspace : public IKinematicModel {
 public:
  // `inner` is owned by the caller (upstream KinematicModel_Delta3D on board A).
  KinematicModel_Workspace(IKinematicModel* inner, const WorkspaceTransform& t, const JointGuard& g)
      : inner_(inner), transform_(t), guard_(g) {}

  int get_joint_count() override { return 3; }
  bool foreward(const float* joint_positions, Pose6DF& pose) override;
  bool inverse(const Pose6DF& pose, float* joint_positions) override;

  WorkspaceTransform& transform() { return transform_; }
  JointGuard& guard() { return guard_; }

 private:
  IKinematicModel* inner_;
  WorkspaceTransform transform_;
  JointGuard guard_;
};

// FW-MOT-R12: a straight segment start -> end (translation lerp, rotation slerp, as the upstream planner does) is
// accepted only if inverse() succeeds at both ends and at `samples` evenly spaced points in between. Called at
// G0/G1/G24 time so a bad segment is refused before anything moves.
bool segment_reachable(IKinematicModel& model, const Pose6DF& start, const Pose6DF& end, int samples = 32);

// Finite-difference Jacobian column dq/dz at `pose` (stage frame): joint change per mm of stage Z, used to add the
// force-loop offset to the joint targets (design §3.4). Returns false if IK fails at pose or pose + h·z.
bool joint_rate_per_z(IKinematicModel& model, const Pose6DF& pose, float out_dq_per_mm[3], float h_mm = 0.01f);

}  // namespace mcore
