// FW-MOT (MCORE-52) host tests, MIT. FW-MOT-R02 (Cartesian model), R12 (soft limits, joint guard), R13 (workspace
// transform), R15 (command resolution).
#include <unity.h>

#include <cmath>
#include <cstdio>

#include "kinematic_models/kinematic_model_delta3d.h"
#include "mcore/math/cartesian_kinematics.h"
#include "mcore/math/workspace_transform.h"

using namespace mcore;

static constexpr float kDeg = 0.017453292519943295f;

void setUp() {}
void tearDown() {}

static Pose6DF pose_xy_yaw(float x, float y, float yaw_deg) {
  return Pose6DF(Vec3F(x, y, 0), KinematicModel_Cartesian::from_yaw(yaw_deg * kDeg));
}

void test_cartesian_identity_and_yaw() {
  KinematicModel_Cartesian m;
  float q[3];
  TEST_ASSERT_TRUE(m.inverse(pose_xy_yaw(10.0f, -12.5f, 90.0f), q));
  TEST_ASSERT_EQUAL_FLOAT(10.0f, q[0]);
  TEST_ASSERT_EQUAL_FLOAT(-12.5f, q[1]);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 90.0f * kDeg, q[2]);
  Pose6DF p;
  TEST_ASSERT_TRUE(m.foreward(q, p));
  float q2[3];
  TEST_ASSERT_TRUE(m.inverse(p, q2));
  for (int i = 0; i < 3; i++) TEST_ASSERT_FLOAT_WITHIN(1e-6f, q[i], q2[i]);
  // yaw sweep: inverse(from_yaw(a)) == a over the allowed range
  for (float a = -179.0f; a <= 179.0f; a += 0.5f) {
    TEST_ASSERT_TRUE(m.inverse(pose_xy_yaw(0, 0, a), q));
    TEST_ASSERT_FLOAT_WITHIN(2e-5f, a * kDeg, q[2]);
  }
}

void test_cartesian_rejects_z_tilt_and_limits() {
  KinematicModel_Cartesian m;
  float q[3];
  Pose6DF p = pose_xy_yaw(0, 0, 0);
  p.translation.z = 0.01f;
  TEST_ASSERT_FALSE(m.inverse(p, q));
  p = Pose6DF(Vec3F(0, 0, 0), QuaternionF::from_axis_angle(Vec3F(1, 0, 0), 0.01f));
  TEST_ASSERT_FALSE(m.inverse(p, q));
  // ±25.5 mm default (R12): 0.01 mm beyond is refused, the limit itself is accepted
  TEST_ASSERT_TRUE(m.inverse(pose_xy_yaw(25.5f, -25.5f, 0), q));
  TEST_ASSERT_FALSE(m.inverse(pose_xy_yaw(25.51f, 0, 0), q));
  TEST_ASSERT_FALSE(m.inverse(pose_xy_yaw(0, -25.51f, 0), q));
  TEST_ASSERT_FALSE(m.inverse(pose_xy_yaw(0, 0, 179.1f), q));
  CartesianLimits l;
  l.x_max_mm = 10.0f;
  m.set_limits(l);
  TEST_ASSERT_FALSE(m.inverse(pose_xy_yaw(10.01f, 0, 0), q));
}

void test_segment_check_catches_theta_branch_cut() {
  KinematicModel_Cartesian m;
  // -170° -> +170°: the planner slerps the short way through 180°, which is outside ±179° -> refused at G1 time
  TEST_ASSERT_FALSE(segment_reachable(m, pose_xy_yaw(0, 0, -170), pose_xy_yaw(0, 0, 170)));
  TEST_ASSERT_TRUE(segment_reachable(m, pose_xy_yaw(-20, -20, -90), pose_xy_yaw(20, 20, 90)));
  TEST_ASSERT_FALSE(segment_reachable(m, pose_xy_yaw(0, 0, 0), pose_xy_yaw(26.0f, 0, 0)));
}

void test_fixed_rotation_maps_z_to_111() {
  const Vec3F n = WorkspaceTransform::fixed_rotation().rotate(Vec3F(0, 0, 1));
  const float s = 1.0f / std::sqrt(3.0f);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, s, n.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, s, n.y);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, s, n.z);
  // yaw turns stage X about stage Z before R0: stage X at yaw 90° equals stage Y at yaw 0
  WorkspaceTransform t0(0.0f), t90(90.0f);
  const Vec3F a = t90.stage_to_delta(Pose6DF(Vec3F(1, 0, 0), QuaternionF())).translation;
  const Vec3F b = t0.stage_to_delta(Pose6DF(Vec3F(0, 1, 0), QuaternionF())).translation;
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, b.x, a.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, b.y, a.y);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, b.z, a.z);
}

void test_workspace_round_trip_over_work_zone() {
  // FW-MOT-R13: FK(IK(p)) = p over the fine-stage work zone. The tolerance is float32 round-off through the upstream
  // delta model (sphere intersections), reported below; the design aim of 1 nm is checked at the joint-angle
  // resolution the firmware actually commands.
  KinematicModel_Delta3D delta;
  KinematicModel_Workspace m(&delta, WorkspaceTransform(12.5f), JointGuard());
  float worst = 0.0f;
  int n = 0;
  for (float x = -3.0f; x <= 3.0f; x += 1.0f)
    for (float y = -3.0f; y <= 3.0f; y += 1.0f)
      for (float z = -6.0f; z <= 6.0f; z += 1.0f) {  // PRS-FST work zone: |x|,|y| <= 3 mm, Z -6..+6 mm
        Pose6DF p(Vec3F(x, y, z), QuaternionF());
        float q[3];
        if (!m.inverse(p, q)) {
          char where[96];
          float qd[3];
          bool raw = delta.inverse(m.transform().stage_to_delta(p), qd);
          std::snprintf(where, sizeof(where), "unreachable %.0f %.0f %.0f raw=%d q=%.1f %.1f %.1f deg", x, y, z, raw,
                        qd[0] / kDeg, qd[1] / kDeg, qd[2] / kDeg);
          TEST_FAIL_MESSAGE(where);
        }
        Pose6DF back;
        TEST_ASSERT_TRUE(m.foreward(q, back));
        const float e = (back.translation - p.translation).length();
        worst = std::fmax(worst, e);
        n++;
      }
  char msg[96];
  std::snprintf(msg, sizeof(msg), "round trip over %d points: worst %.2f nm", n, worst * 1e6f);
  TEST_MESSAGE(msg);
  TEST_ASSERT_TRUE_MESSAGE(worst < 50e-6f, msg);  // < 50 nm in float32; see build-log for the figure
}

void test_joint_guard_rejects_and_jacobian() {
  KinematicModel_Delta3D delta;
  KinematicModel_Workspace m(&delta, WorkspaceTransform(0.0f), JointGuard());
  float q[3];
  TEST_ASSERT_TRUE(m.inverse(Pose6DF(), q));
  for (float v : q) TEST_ASSERT_TRUE(v > 5.0f * kDeg && v < 78.0f * kDeg);
  // narrow the guard around the neutral pose so a 3 mm Z move leaves it
  m.guard().min_deg = q[0] / kDeg - 0.5f;
  m.guard().max_deg = q[0] / kDeg + 0.5f;
  TEST_ASSERT_FALSE(m.inverse(Pose6DF(Vec3F(0, 0, 3.0f), QuaternionF()), q));
  TEST_ASSERT_FALSE(segment_reachable(m, Pose6DF(), Pose6DF(Vec3F(0, 0, 3.0f), QuaternionF())));
  m.guard() = JointGuard();
  float dq[3];
  TEST_ASSERT_TRUE(joint_rate_per_z(m, Pose6DF(), dq));
  // pure stage Z on the symmetric delta moves all three joints by the same amount
  TEST_ASSERT_FLOAT_WITHIN(0.02f * std::fabs(dq[0]), dq[0], dq[1]);
  TEST_ASSERT_FLOAT_WITHIN(0.02f * std::fabs(dq[0]), dq[0], dq[2]);
  TEST_ASSERT_TRUE(std::fabs(dq[0]) > 1e-3f);
}

void test_float_resolution_of_50nm_steps() {
  // FW-MOT-R15 / calc C5: 50 nm steps stay distinct and evenly spaced in float32 at the workspace extremes
  const float bases[] = {3.0f, 6.0f, 25.5f};
  for (float b : bases)
    for (int i = 0; i < 10; i++) {
      const float a = b + 50e-6f * i, c = b + 50e-6f * (i + 1);
      TEST_ASSERT_FLOAT_WITHIN(5e-6f, 50e-6f, c - a);  // quantisation ≤ 5 nm (R15)
    }
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_cartesian_identity_and_yaw);
  RUN_TEST(test_cartesian_rejects_z_tilt_and_limits);
  RUN_TEST(test_segment_check_catches_theta_branch_cut);
  RUN_TEST(test_fixed_rotation_maps_z_to_111);
  RUN_TEST(test_workspace_round_trip_over_work_zone);
  RUN_TEST(test_joint_guard_rejects_and_jacobian);
  RUN_TEST(test_float_resolution_of_50nm_steps);
  return UNITY_END();
}
