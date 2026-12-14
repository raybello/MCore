// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream.
// McoreRobot = upstream Robot + the MCore additions, one class for both boards (compile-time role, design D2).
// main.cpp (patch 0004) instantiates it instead of Robot. Robot's members are protected (patch 0002), so this class
// reuses the upstream planner, motion controller, parser and joints and only replaces what the boards need:
//  * board A: delta3d behind the workspace transform + joint guard (R12, R13), motion-controller ISR at 4 kHz with
//    the scribe force loop (R04), per-axis amplitude caps (R18);
//  * board B: Cartesian X/Y/θ model (R02, R12), coarse joints with the dual loop (R03, R09–R11), θ attach (R17);
//  * both: safety enable input + fault latch (R05), `#T` telemetry (R06), M100–M128 (R16), calibration files (R14).
// With no MCore command used, board A runs the upstream code paths (R01): upstream G-codes reach Robot unchanged
// except for the up-front reachability check and the fault gate.
#pragma once
#include <string>

#include "mcore/board_config.h"
#include "mcore/math/calib_file.h"
#include "mcore/math/cartesian_kinematics.h"
#include "mcore/math/uniform_lut.h"
#include "mcore/math/force_loop.h"
#include "mcore/math/protocol.h"
#include "mcore/math/workspace_transform.h"
#include "robot.h"

namespace mcore {

class CoarseJoint;
class Tmag5273;

class McoreRobot : public Robot, public IMcoreBackend {
 public:
  explicit McoreRobot(float path_segment_time_step);

  // These hide the Robot methods of the same name; main.cpp calls them on the McoreRobot object.
  void init();
  void update_path_planner();                // core 0 loop: upstream planner + MCore services
  void update_servo_controllers(float dt);   // core 1

  void process_command(const GCodeCommand& cmd, std::string& reply) override;

  // IMcoreBackend (M100–M128)
  std::string force_enable(const ForceSetpoint& sp) override;
  std::string force_disable() override;
  std::string telemetry_start(float rate_hz, uint8_t fields) override;
  std::string telemetry_stop() override;
  std::string lut_begin(int axis) override;
  std::string lut_add(int axis, float raw_mm, float true_mm) override;
  std::string lut_commit(int axis, bool save, uint32_t serial, float t0_c, uint32_t date) override;
  std::string lut_report(int axis) override;
  std::string status_report() override;
  std::string raw_position(int axis, int samples) override;
  std::string home_phase(int axis, bool commission) override;
  std::string theta_attach(bool attach) override;
  std::string workspace_yaw(bool set, float yaw_deg, bool save) override;
  std::string soft_limits(bool set, const float v[4], bool save) override;
  std::string amplitude(int joint, bool set, float a, bool save) override;
  std::string coarse_params(bool set, float k, float w_um, int d, bool save) override;

 private:
  static constexpr Board kBoard =
#if defined(MCORE_BOARD_A)
      Board::A;
#else
      Board::B;
#endif
  bool fault_gate(std::string& reply);  // motion refused while a fault is latched (ICD-06 §6.2)
  bool pose_from_words(const GCodeCommand& cmd, Pose6DF& end, std::string& reply);
  void motion_command(const GCodeCommand& cmd, std::string& reply);
  void set_pose_command(const GCodeCommand& cmd, std::string& reply);
  void enable_motors(std::string& reply);   // M17
  void disable_motors();                    // M18
  std::string info_lines();                 // appended to M57
  void service_telemetry();
  void load_calibration();
  void apply_amplitudes();
  CalibHeader header(CalibKind kind) const;

#if defined(MCORE_BOARD_A)
  static bool mc_isr_a(repeating_timer_t* timer);
  void force_service_core0();
  bool fold_force_offset();
  KinematicModel_Workspace* workspace_ = nullptr;
  ForceLoop force_;
  Tmag5273* hall_ = nullptr;
  volatile bool force_active_ = false;  // ISR ticks the loop and reads the sensor
  volatile float jz_[3] = {0, 0, 0};    // dq/dz at the current pose, refreshed every 10 ms on core 0
  float tare_ratio_ = 0.0f;
  volatile float last_force_mN_ = 0.0f;
  volatile float applied_dz_ = 0.0f;    // dz in the joint targets now (may lag dz when the guard stops it)
  volatile bool j5_i2c_ = false;        // J5 switched from the PWM tool outputs to I2C0 (M100 .. M101)
  uint32_t jz_time_us_ = 0;
  FrequencyCounter force_rate_counter_{1000};
#else
  void servo_pass_b(float dt);
  std::string home_command_b(const GCodeCommand& cmd);
  bool require_calibration(std::string& reply);
  void hold_measured_pose();
  KinematicModel_Cartesian* cartesian_ = nullptr;
  CoarseJoint* coarse_[2] = {nullptr, nullptr};
  RobotJoint* theta_ = nullptr;
  bool theta_attached_ = false;
  bool theta_homed_ = false;
  bool lut_session_[2] = {false, false};
  CalibHeader lut_header_[2] = {};
  UniformLut* staging_ = nullptr;  // calibration points being uploaded (one axis at a time)
  int staging_axis_ = -1;
#endif
  float amplitude_[3];
  // telemetry (R06)
  float telemetry_period_us_ = 0.0f;  // 0 = off
  uint8_t telemetry_fields_ = 0;
  uint64_t telemetry_next_us_ = 0;
};

}  // namespace mcore
