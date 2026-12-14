// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream. McoreRobot: see mcore_robot.h.
#include "mcore/mcore_robot.h"

#include <Arduino.h>

#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <vector>

#include "hardware/pio.h"
#include "hw_config.h"
#include "mcore/calib_store.h"
#include "mcore/coarse_joint.h"
#include "mcore/safety_monitor.h"
#include "mcore/tmag5273.h"
#include "robot_joint/robot_joint.h"
#include "robot_tool/pwm_tool.h"
#include "utilities/math_constants.h"

#ifndef MCORE_BUILD_ID
#define MCORE_BUILD_ID "local"
#endif

namespace mcore {

namespace {
constexpr int kPlannerHeadroom = 30;  // PathPlanner::CT_QUEUE_SIZE (32) minus the via segment of R11

std::string fmt(const char* f, ...) __attribute__((format(printf, 1, 2)));
std::string fmt(const char* f, ...) {
  char b[256];
  va_list a;
  va_start(a, f);
  vsnprintf(b, sizeof(b), f, a);
  va_end(a);
  return b;
}
}  // namespace

//--- construction / init ------------------------------------------------------------------------------------------

McoreRobot::McoreRobot(float path_segment_time_step) : Robot(path_segment_time_step) {
  for (int i = 0; i < 3; i++) amplitude_[i] = cfg::kAmplitudeDefault[i];
#if defined(MCORE_BOARD_A)
  // upstream delta3d stays the inner model; G-code is in stage axes (R13)
  workspace_ = new KinematicModel_Workspace(kinematic_model, WorkspaceTransform(0.0f), JointGuard());
  kinematic_model = workspace_;
#else
  delete kinematic_model;
  cartesian_ = new KinematicModel_Cartesian();
  kinematic_model = cartesian_;
#endif
  path_planner.set_kinematic_model(kinematic_model);
}

CalibHeader McoreRobot::header(CalibKind kind) const { return calib_header(kind, cfg::kVersion); }

void McoreRobot::init() {
#if defined(MCORE_BOARD_A)
  Robot::init();  // upstream joints, tools, 2 kHz motion-controller timer
  cancel_repeating_timer(&motion_controller_update_timer);
  hall_ = new Tmag5273();
  add_repeating_timer_us(-cfg::kMcPeriodUs, McoreRobot::mc_isr_a, this, &motion_controller_update_timer);
#else
  MT6835Encoder::setup_spi(spi0, PIN_ENCODER_SCK, PIN_ENCODER_MOSI, PIN_ENCODER_MISO, 8000000);
  auto driver = [](uint8_t ap, uint8_t an, uint8_t bp, uint8_t bn) {
    return new TB6612MotorDriver(PIN_MOTOR_EN, ap, an, PIN_MOTOR_PWMAB, PIN_MOTOR_EN, bp, bn, PIN_MOTOR_PWMAB);
  };
  coarse_[0] = new CoarseJoint(0, new MT6835Encoder(spi0, PIN_ENCODER1_CS),
                               driver(PIN_M1_PWM_A_POS, PIN_M1_PWM_A_NEG, PIN_M1_PWM_B_POS, PIN_M1_PWM_B_NEG), amplitude_[0]);
  coarse_[1] = new CoarseJoint(1, new MT6835Encoder(spi0, PIN_ENCODER2_CS),
                               driver(PIN_M2_PWM_A_POS, PIN_M2_PWM_A_NEG, PIN_M2_PWM_B_POS, PIN_M2_PWM_B_NEG), amplitude_[1]);
  // θ (nozzle tool, PRS-T4N): upstream joint on CS3 / motor 3, initialised only when attached (M124 S1, R17)
  theta_ = new RobotJoint(new MT6835Encoder(spi0, PIN_ENCODER3_CS),
                          driver(PIN_M3_PWM_A_POS, PIN_M3_PWM_A_NEG, PIN_M3_PWM_B_POS, PIN_M3_PWM_B_NEG),
                          static_cast<int>(MOTOR3_POLE_PAIRS));
  staging_ = new UniformLut();
  load_calibration();  // LUTs, home phases and loop parameters before the axes start
  for (CoarseJoint* j : coarse_) j->init();
  robot_tools[0] = new PwmTool();
  static_cast<PwmTool*>(robot_tools[0])->init(PIN_TOOL1, 2000, 12);
  robot_tools[1] = new PwmTool();
  static_cast<PwmTool*>(robot_tools[1])->init(PIN_TOOL2, 2000, 12);
  add_repeating_timer_us(-cfg::kMcPeriodUs, Robot::update_motion_controller_isr, this, &motion_controller_update_timer);
#endif
#if defined(MCORE_BOARD_A)
  load_calibration();
#endif
  apply_amplitudes();
  safety().init();  // last: a missing safety-OK latches fault 1 and holds STBY low
  LOG_INFO("MCore %s %s (build %s): enable=%d", cfg::kVersion, cfg::kBoardName, MCORE_BUILD_ID,
           safety().enable_input_high());
}

void McoreRobot::load_calibration() {
  CalibHeader h;
  std::vector<float> p;
  if (calib_load(files::kAmplitude, CalibKind::Amplitude, &h, &p) && p.size() == 3)
    for (int i = 0; i < 3; i++) amplitude_[i] = p[i];
#if defined(MCORE_BOARD_A)
  if (calib_load(files::kWorkspace, CalibKind::Workspace, &h, &p) && p.size() == 1)
    workspace_->transform().set_yaw_deg(p[0]);
  else
    LOG_WARNING("mcore: no workspace yaw stored, using 0 deg (set with M125 Q.. S)");
  if (calib_load(files::kLimits, CalibKind::Limits, &h, &p) && p.size() == 2) {
    workspace_->guard().min_deg = p[0];
    workspace_->guard().max_deg = p[1];
  }
#else
  const char* lut_files[2] = {files::kLutX, files::kLutY};
  for (int j = 0; j < 2; j++) {
    if (calib_load(lut_files[j], j == 0 ? CalibKind::LutX : CalibKind::LutY, &h, &p) &&
        coarse_[j]->lut().load(h.grid_min, h.grid_step, p.data(), static_cast<int>(p.size()))) {
      lut_header_[j] = h;
    } else {
      LOG_WARNING("mcore: axis %d has no glass-scale LUT: motion refused until M120 (R14)", j);
    }
  }
  if (calib_load(files::kHome, CalibKind::HomePhase, &h, &p) && p.size() == 4) {
    coarse_[0]->set_home_phase(static_cast<int32_t>(p[0]), p[1] != 0.0f);
    coarse_[1]->set_home_phase(static_cast<int32_t>(p[2]), p[3] != 0.0f);
  }
  if (calib_load(files::kLimits, CalibKind::Limits, &h, &p) && p.size() == 4) {
    CartesianLimits l = cartesian_->limits();
    l.x_min_mm = p[0];
    l.x_max_mm = p[1];
    l.y_min_mm = p[2];
    l.y_max_mm = p[3];
    cartesian_->set_limits(l);
  }
  if (calib_load(files::kCoarse, CalibKind::CoarseLoop, &h, &p) && p.size() == 3) {
    CoarseLoopParams prm;
    prm.ki_rad_per_um_s = p[0];
    prm.inpos_window_um = p[1];
    prm.same_direction_approach = p[2] != 0.0f;
    for (CoarseJoint* j : coarse_) j->loop().set_params(prm);
  }
#endif
}

void McoreRobot::apply_amplitudes() {
#if defined(MCORE_BOARD_A)
  for (int i = 0; i < NUM_JOINTS; i++) joints[i]->servo_controller->set_motor_current_amplitude(amplitude_[i]);
#else
  for (int j = 0; j < 2; j++) coarse_[j]->set_amplitude(amplitude_[j]);
  theta_->servo_controller->set_motor_current_amplitude(amplitude_[2]);
#endif
}

//--- loops --------------------------------------------------------------------------------------------------------

void McoreRobot::update_path_planner() {
  Robot::update_path_planner();
  const Fault f = safety().service_core0();
  if (f != Fault::None) {
    const std::string line = format_fault(f);
    Serial.write(line.c_str(), line.size());
    if (f != Fault::ForceLimit && f != Fault::SoftLimit) disable_motors();
  }
#if defined(MCORE_BOARD_A)
  force_service_core0();
#endif
  service_telemetry();
}

void McoreRobot::update_servo_controllers(float dt) {
  safety().poll_core1();
#if defined(MCORE_BOARD_A)
  if (!safety().outputs_allowed() && safety().active() != Fault::ForceLimit && safety().active() != Fault::SoftLimit) {
    servo_loop_frequency_counter.update(dt);  // outputs off: no field updates until M17 re-syncs the pose
    return;
  }
  Robot::update_servo_controllers(dt);
#else
  servo_pass_b(dt);
#endif
}

#if defined(MCORE_BOARD_B)
void McoreRobot::servo_pass_b(float dt) {
  float tp[3], tv[3];
  spin_lock_unsafe_blocking(shared_data.lock);
  for (int i = 0; i < 3; i++) {
    tp[i] = shared_data.joint_target_positions[i];
    tv[i] = shared_data.joint_target_velocities[i];
  }
  spin_unlock_unsafe(shared_data.lock);

  const bool allowed = safety().outputs_allowed();
  spin_lock_unsafe_blocking(joints_spin_lock);
  for (int j = 0; j < 2; j++) {
    if (!allowed && coarse_[j]->enabled()) coarse_[j]->disengage();
    const Fault f = coarse_[j]->update(tp[j], dt);
    if (f != Fault::None) safety().trip(f);
  }
  if (theta_attached_ && allowed) {
    theta_->update_target(tp[2], tv[2]);
    theta_->update(dt, 1.0f / dt);
  }
  spin_unlock_unsafe(joints_spin_lock);
  servo_loop_frequency_counter.update(dt);
}
#endif

void McoreRobot::service_telemetry() {
  if (telemetry_period_us_ <= 0.0f) return;
  const uint64_t now = time_us_64();
  if (now < telemetry_next_us_) return;
  telemetry_next_us_ += static_cast<uint64_t>(telemetry_period_us_);
  if (now > telemetry_next_us_ + 2 * static_cast<uint64_t>(telemetry_period_us_)) telemetry_next_us_ = now;

  TelemetrySample s;
  s.t_us = static_cast<uint32_t>(now);
#if defined(MCORE_BOARD_A)
  float qm[3], qt[3];
  for (int i = 0; i < 3; i++) {
    qm[i] = joints[i]->servo_controller->get_position();
    qt[i] = shared_data.joint_target_positions[i];
  }
  Pose6DF pm, pt;
  if (kinematic_model->foreward(qm, pm) && kinematic_model->foreward(qt, pt)) {
    s.pos[0] = pm.translation.x;
    s.pos[1] = pm.translation.y;
    s.pos[2] = pm.translation.z;
    s.err_um[0] = (pm.translation.x - pt.translation.x) * 1e3f;
    s.err_um[1] = (pm.translation.y - pt.translation.y) * 1e3f;
    s.err_um[2] = (pm.translation.z - pt.translation.z) * 1e3f;
  }
  s.force_valid = force_active_;
  s.force_mN = last_force_mN_;
#else
  for (int j = 0; j < 2; j++) {
    s.pos[j] = coarse_[j]->position_mm();
    s.err_um[j] = coarse_[j]->error_um();
  }
  if (theta_attached_) {
    s.pos[2] = theta_->servo_controller->get_position() * Constants::RAD2DEG;
    s.err_um[2] = theta_->servo_controller->get_position_error() * Constants::RAD2DEG;
  }
#endif
  char buf[160];
  const int n = format_telemetry(buf, sizeof(buf), kBoard, telemetry_fields_, s);
  Serial.write(buf, n);
}

//--- commands -----------------------------------------------------------------------------------------------------

bool McoreRobot::fault_gate(std::string& reply) {
  safety().poll_core1();  // enable input already low but the edge not latched yet: latch fault 1 now
  if (safety().motion_permitted()) return true;
  reply = fmt("error: fault %u\n", static_cast<unsigned>(safety().active()));
  return false;
}

void McoreRobot::process_command(const GCodeCommand& cmd, std::string& reply) {
  const std::string& c = cmd.get_command();
  if (McodeHandler::is_mcore_code(c)) {
    McodeHandler h(kBoard, *this);
    reply = h.handle(cmd);
    return;
  }
  if (c == "G0" || c == "G1") return motion_command(cmd, reply);
  if (c == "G24") return set_pose_command(cmd, reply);
  if (c == "G4") {
    if (fault_gate(reply)) Robot::process_command(cmd, reply);
    return;
  }
  if (c == "G28") {
    if (!fault_gate(reply)) return;
#if defined(MCORE_BOARD_A)
    Robot::process_command(cmd, reply);
#else
    reply = home_command_b(cmd);
#endif
    return;
  }
  if (c == "M17") return enable_motors(reply);
  if (c == "M18") {
    disable_motors();
    reply = "ok\n";
    return;
  }
  if (c == "M58") {
    reply = fmt("%s %s build %s\nok\n", cfg::kVersion, cfg::kBoardName, MCORE_BUILD_ID);
    return;
  }
  if (c == "M57") {
#if defined(MCORE_BOARD_A)
    Robot::process_command(cmd, reply);
    const size_t ok = reply.rfind("ok\n");
    reply.insert(ok == std::string::npos ? reply.size() : ok, info_lines());
#else
    reply = fmt("Servo Loop: %lu kHz\nMotion Controler: %lu Hz\n",
                static_cast<unsigned long>(servo_loop_frequency_counter.get() / 1000),
                static_cast<unsigned long>(motion_controller_frequency_counter.get()));
    reply += info_lines() + "ok\n";
#endif
    return;
  }
#if defined(MCORE_BOARD_B)
  // upstream codes that address the three upstream joints directly
  if (c == "M51") {
    for (int j = 0; j < 2; j++)
      reply += fmt("Axis %c: raw %.6f mm, position %.6f mm\n", "XY"[j], static_cast<double>(coarse_[j]->raw_mm()),
                   static_cast<double>(coarse_[j]->position_mm()));
    reply += "ok\n";
    return;
  }
  if (c == "M55" || c == "M56" || c == "M59") {
    reply = "error: " + c + " addresses the upstream servo joints; board B uses M120-M128 (theta: M124)\n";
    return;
  }
#endif
  Robot::process_command(cmd, reply);
}

bool McoreRobot::pose_from_words(const GCodeCommand& cmd, Pose6DF& end, std::string& reply) {
#if defined(MCORE_BOARD_A)
  (void)reply;  // every word combination is a pose on board A
  // same word semantics as upstream Robot::process_motion_command
  end.translation.x = cmd.get_value('X', current_pose.translation.x);
  end.translation.y = cmd.get_value('Y', current_pose.translation.y);
  end.translation.z = cmd.get_value('Z', current_pose.translation.z);
  if (cmd.has_word('A') && cmd.has_word('B') && cmd.has_word('C'))
    end.rotation = QuaternionF::from_rot_vec(Vec3F(cmd.get_value('A'), cmd.get_value('B'), cmd.get_value('C')));
  else
    end.rotation = current_pose.rotation;
  return true;
#else
  // board B: X, Y [mm], A = θ [deg] (ICD-06 §6.2); no Z, B, C
  if (cmd.has_word('Z') || cmd.has_word('B') || cmd.has_word('C')) {
    reply = "error: board B takes X Y A only\n";
    return false;
  }
  if (cmd.has_word('A') && !(theta_attached_ && theta_homed_)) {
    reply = "error: theta not attached and homed (M124 S1, G28 C)\n";
    return false;
  }
  end.translation = Vec3F(cmd.get_value('X', current_pose.translation.x), cmd.get_value('Y', current_pose.translation.y), 0);
  end.rotation = cmd.has_word('A') ? KinematicModel_Cartesian::from_yaw(cmd.get_value('A') * Constants::DEG2RAD)
                                   : current_pose.rotation;
  return true;
#endif
}

void McoreRobot::motion_command(const GCodeCommand& cmd, std::string& reply) {
  if (!fault_gate(reply)) return;
  if (path_planner.input_queue_size() >= kPlannerHeadroom) {
    reply = "busy\n";
    return;
  }
#if defined(MCORE_BOARD_B)
  if (!require_calibration(reply)) return;
#endif
  Pose6DF end;
  if (!pose_from_words(cmd, end, reply)) return;
  // R12: the whole segment must be reachable and inside the soft limits, checked before anything is queued
  if (!segment_reachable(*kinematic_model, current_pose, end)) {
    reply = "error: limit\n";
    return;
  }
#if defined(MCORE_BOARD_A)
  Robot::process_command(cmd, reply);  // upstream segment creation (R01)
#else
  current_feedrate.linear = cmd.get_value('F', current_feedrate.linear);
  if (cmd.has_word('R')) current_feedrate.angular = cmd.get_value('R') * Constants::DEG2RAD;  // deg/s on board B
  if (cmd.has_word('I')) state = ERobotState::EXECUTING_PATH;
  // R11 same-direction final approach: a move ending in −X/−Y goes 50 µm past and comes back
  Pose6DF via = end;
  bool use_via = false;
  const CoarseLoopParams& prm = coarse_[0]->loop().params();
  if (prm.same_direction_approach) {
    float v;
    if (approach_via_point(current_pose.translation.x, end.translation.x, prm.overshoot_mm, &v)) {
      via.translation.x = v;
      use_via = true;
    }
    if (approach_via_point(current_pose.translation.y, end.translation.y, prm.overshoot_mm, &v)) {
      via.translation.y = v;
      use_via = true;
    }
    if (use_via && !segment_reachable(*kinematic_model, current_pose, via)) {
      reply = "error: limit\n";
      return;
    }
  }
  bool ok = true;
  Pose6DF from = current_pose;
  if (use_via) {
    ok = path_planner.add_cartesian_path_segment(
        CartesianPathSegment(from, via, current_feedrate, max_acceleration, current_tool_outputs));
    from = via;
  }
  ok = ok && path_planner.add_cartesian_path_segment(
                 CartesianPathSegment(from, end, current_feedrate, max_acceleration, current_tool_outputs));
  if (ok) {
    path_planner.run_look_ahead_planning();
    current_pose = end;
    reply = "ok\n";
  } else {
    reply = "error\n";
  }
#endif
}

void McoreRobot::set_pose_command(const GCodeCommand& cmd, std::string& reply) {
  if (!fault_gate(reply)) return;
  Pose6DF p;
  if (!pose_from_words(cmd, p, reply)) return;
  float q[3];
  if (!kinematic_model->inverse(p, q)) {
    reply = "error: limit\n";
    return;
  }
#if defined(MCORE_BOARD_A)
  Robot::process_command(cmd, reply);
#else
  if (!require_calibration(reply)) return;
  set_pose(p);
  reply = "ok\n";
#endif
}

void McoreRobot::enable_motors(std::string& reply) {
  safety().poll_core1();
  if (!safety().outputs_allowed()) {
    // the queue drains while faulted (outputs off); resume only from a quiet planner so the pose re-read holds
    if (!path_planner.all_finished()) {
      reply = "busy\n";
      return;
    }
    if (!safety().try_clear()) {
      reply = safety().probe_ok()
                  ? fmt("error: fault %u, enable input low\n", static_cast<unsigned>(safety().active()))
                  : fmt("error: fault %u, safety input self-test failed, power cycle\n",
                        static_cast<unsigned>(safety().active()));
      return;
    }
  }
#if defined(MCORE_BOARD_A)
  if (force_active_ || applied_dz_ != 0.0f) {
    if (!path_planner.all_finished()) {
      reply = "busy\n";
      return;
    }
    fold_force_offset();
  }
#endif
  safety().release_stby();
#if defined(MCORE_BOARD_A)
  GCodeCommand m17;
  m17.from_command_str("M17");
  Robot::process_command(m17, reply);  // upstream: pose from encoders, motors on with the field synchronised
#else
  spin_lock_unsafe_blocking(joints_spin_lock);
  for (CoarseJoint* j : coarse_) {
    j->clear_faults();
    j->refresh();
  }
  hold_measured_pose();  // targets first, then close the loops on them
  for (CoarseJoint* j : coarse_)
    if (j->homed()) j->engage();
  if (theta_attached_ && theta_->is_calibrated) theta_->servo_controller->set_motor_enabled(true, true);
  spin_unlock_unsafe(joints_spin_lock);
  reply = "ok\n";
#endif
}

void McoreRobot::disable_motors() {
#if defined(MCORE_BOARD_A)
  GCodeCommand m18;
  m18.from_command_str("M18");
  std::string r;
  Robot::process_command(m18, r);
#else
  spin_lock_unsafe_blocking(joints_spin_lock);
  for (CoarseJoint* j : coarse_) j->disengage();
  if (theta_attached_) theta_->servo_controller->set_motor_enabled(false, false);
  spin_unlock_unsafe(joints_spin_lock);
#endif
}

std::string McoreRobot::status_report() {
  std::string crc;
#if defined(MCORE_BOARD_A)
  for (int i = 0; i < 3; i++) {
    auto* e = joints[i]->encoder;
    crc += (i ? "," : "") + std::to_string(e->is_crc_enabled() ? static_cast<long>(e->get_crc_error_count(false)) : -1L);
  }
#else
  crc = std::to_string(coarse_[0]->track().crc_errors()) + "," + std::to_string(coarse_[1]->track().crc_errors()) + "," +
        (theta_attached_ && theta_->encoder->is_crc_enabled()
             ? std::to_string(theta_->encoder->get_crc_error_count(false))
             : std::string("-1"));
#endif
  return fmt("enable=%d fault=%u crc=%s\n", safety().enable_input_high() ? 1 : 0,
             static_cast<unsigned>(safety().active()), crc.c_str());
}

std::string McoreRobot::info_lines() {
#if defined(MCORE_BOARD_A)
  return fmt("MCore %s %s: enable=%d fault=%u yaw=%.3f deg guard=%.1f..%.1f deg force=%s rate=%lu Hz dz=%.5f mm "
             "hall_aborts=%lu\n",
             cfg::kVersion, cfg::kBoardName, safety().enable_input_high(), static_cast<unsigned>(safety().active()),
             static_cast<double>(workspace_->transform().yaw_deg()), static_cast<double>(workspace_->guard().min_deg),
             static_cast<double>(workspace_->guard().max_deg), force_active_ ? "on" : "off",
             static_cast<unsigned long>(force_rate_counter_.get()), static_cast<double>(force_.dz_mm()),
             static_cast<unsigned long>(hall_ ? hall_->aborts() : 0));
#else
  std::string r = fmt("MCore %s %s: enable=%d fault=%u\n", cfg::kVersion, cfg::kBoardName,
                      safety().enable_input_high(), static_cast<unsigned>(safety().active()));
  for (int j = 0; j < 2; j++) {
    const CoarseJoint* a = coarse_[j];
    r += fmt("Axis %c: homed=%d crc_ok=%d lut=%d pos=%.6f mm err=%.3f um crc_errors=%lu weak=%lu samples=%lu\n",
             "XY"[j], a->homed(), a->crc_ok(), coarse_[j]->lut().valid(), static_cast<double>(a->position_mm()),
             static_cast<double>(a->error_um()), static_cast<unsigned long>(a->track().crc_errors()),
             static_cast<unsigned long>(a->track().weak_field_errors()),
             static_cast<unsigned long>(a->track().samples()));
  }
  r += fmt("Theta: attached=%d calibrated=%d homed=%d\n", theta_attached_, theta_attached_ && theta_->is_calibrated,
           theta_homed_);
  return r;
#endif
}

//--- M110 / M111 telemetry (R06) ------------------------------------------------------------------------------------

std::string McoreRobot::telemetry_start(float rate_hz, uint8_t fields) {
  telemetry_fields_ = fields;
  telemetry_period_us_ = 1e6f / rate_hz;
  telemetry_next_us_ = time_us_64();
  return "";
}

std::string McoreRobot::telemetry_stop() {
  telemetry_period_us_ = 0.0f;
  return "";
}

//--- M127 amplitude (R18) -----------------------------------------------------------------------------------------

std::string McoreRobot::amplitude(int joint, bool set, float a, bool save) {
  if (set) {
    amplitude_[joint] = a;
    spin_lock_unsafe_blocking(joints_spin_lock);
#if defined(MCORE_BOARD_A)
    ServoController* s = joints[joint]->servo_controller;
    s->set_motor_current_amplitude(a);
    if (s->get_motor_driver().get_amplitude() > 0.0f) s->get_motor_driver().set_amplitude(a, true);
#else
    if (joint < 2) {
      coarse_[joint]->set_amplitude(a);
    } else {
      theta_->servo_controller->set_motor_current_amplitude(a);
      if (theta_attached_ && theta_->servo_controller->get_motor_driver().get_amplitude() > 0.0f)
        theta_->servo_controller->get_motor_driver().set_amplitude(a, true);
    }
#endif
    spin_unlock_unsafe(joints_spin_lock);
  }
  if (save && !calib_save(files::kAmplitude, header(CalibKind::Amplitude), amplitude_, 3))
    return "error: flash write failed";
  return fmt("J0 A=%.3f\nJ1 A=%.3f\nJ2 A=%.3f\n", static_cast<double>(amplitude_[0]),
             static_cast<double>(amplitude_[1]), static_cast<double>(amplitude_[2]));
}

//--- board A ------------------------------------------------------------------------------------------------------

#if defined(MCORE_BOARD_A)

// Motion-controller tick, 4 kHz on core 0 (upstream ISR body + the force offset, design §3.4).
bool McoreRobot::mc_isr_a(repeating_timer_t* timer) {
  auto* r = static_cast<McoreRobot*>(timer->user_data);
  float q[NUM_JOINTS], qd[NUM_JOINTS], tools[NUM_TOOLS];
  const uint64_t now = time_us_64();
  const float dt = static_cast<float>(now - r->last_mc_update_time) * 1e-6f;
  r->last_mc_update_time = now;
  bool have = r->motion_controller.update(dt, q, qd, tools);

  if (r->force_active_) {
    float force = r->last_force_mN_;
    const bool fresh = r->hall_->poll();
    if (fresh) {
      force = cfg::kForcePerRatioMn * (r->hall_->ratio() - r->tare_ratio_);
      r->last_force_mN_ = force;
      r->force_rate_counter_.update(dt);
    }
    r->hall_->start_read();
    r->force_.tick(force, fresh, dt);
    if (r->force_.fault() != Fault::None) safety().latch_only(r->force_.fault());
    if (!have) {  // planner idle: start from the targets the servo loops hold now
      for (int i = 0; i < NUM_JOINTS; i++) {
        q[i] = r->shared_data.joint_target_positions[i] - r->applied_dz_ * r->jz_[i];
        qd[i] = 0.0f;
      }
      have = true;
    }
    float qf[NUM_JOINTS];
    bool inside = true;
    for (int i = 0; i < NUM_JOINTS; i++) {
      qf[i] = q[i] + r->jz_[i] * r->force_.dz_mm();
      inside = inside && r->workspace_->guard().contains(qf[i]);
    }
    if (inside) {
      r->applied_dz_ = r->force_.dz_mm();
    } else {  // R12: the force offset may not push a joint out of its guard
      safety().latch_only(Fault::SoftLimit);
      r->force_.hold();
      for (int i = 0; i < NUM_JOINTS; i++) qf[i] = q[i] + r->jz_[i] * r->applied_dz_;
    }
    for (int i = 0; i < NUM_JOINTS; i++) q[i] = qf[i];
  }

  if (have && spin_try_lock_unsafe(r->shared_data.lock)) {
    for (int i = 0; i < NUM_JOINTS; i++) {
      r->shared_data.joint_target_positions[i] = q[i];
      r->shared_data.joint_target_velocities[i] = qd[i];
    }
    spin_unlock_unsafe(r->shared_data.lock);
  }
  if (have && !r->j5_i2c_) {
    for (int i = 0; i < NUM_TOOLS; i++)
      if (r->robot_tools[i] != nullptr) r->robot_tools[i]->set_value(tools[i]);
  }
  r->motion_controller_frequency_counter.update(dt);
  return true;
}

void McoreRobot::force_service_core0() {
  const uint32_t now = time_us_32();
  if (!force_active_ || now - jz_time_us_ < 10000) return;
  jz_time_us_ = now;
  float q[3], dq[3];
  for (int i = 0; i < 3; i++) q[i] = shared_data.joint_target_positions[i] - applied_dz_ * jz_[i];
  Pose6DF p;
  if (!workspace_->foreward(q, p) || !joint_rate_per_z(*workspace_, p, dq)) return;
  const uint32_t irq = save_and_disable_interrupts();  // the 4 kHz tick runs on this core
  for (int i = 0; i < 3; i++) jz_[i] = dq[i];
  restore_interrupts(irq);
}

bool McoreRobot::fold_force_offset() {
  // M101 / M17 after a force fault: make the present Z (planner pose + dz) the planner pose, dz = 0
  const uint32_t irq = save_and_disable_interrupts();
  force_active_ = false;
  Pose6DF p = current_pose;
  p.translation.z += applied_dz_;
  float q[3];
  const bool ok = kinematic_model->inverse(p, q);
  if (ok) {
    set_pose(p);
    force_.reset();
    applied_dz_ = 0.0f;
  }
  restore_interrupts(irq);
  if (j5_i2c_) {  // J5 back to the upstream PWM tool outputs (PIO state machines kept running)
    hall_->end();
    pio_gpio_init(pio0, PIN_TOOL1);
    pio_gpio_init(pio0, PIN_TOOL2);
    j5_i2c_ = false;
  }
  return ok;
}

std::string McoreRobot::force_enable(const ForceSetpoint& sp) {
  std::string r;
  if (!fault_gate(r)) return r.substr(0, r.size() - 1);
  if (!path_planner.all_finished()) return "busy";
  if (!j5_i2c_) {
    if (!hall_->begin()) {
      hall_->end();
      pio_gpio_init(pio0, PIN_TOOL1);
      pio_gpio_init(pio0, PIN_TOOL2);
      return "error: force sensor not found on J5 (TMAG5273, SDA=GPIO16)";
    }
    j5_i2c_ = true;
  }
  // tare: mean Bz/Bx ratio with the blade free (no contact)
  double sum = 0.0;
  int n = 0;
  const uint32_t t0 = millis();
  hall_->start_read();
  while (n < cfg::kForceTareSamples && millis() - t0 < 200) {
    if (hall_->poll()) {
      sum += hall_->ratio();
      n++;
      hall_->start_read();
    }
  }
  if (n < cfg::kForceTareSamples) return "error: force sensor not answering";
  tare_ratio_ = static_cast<float>(sum / n);
  last_force_mN_ = 0.0f;
  jz_time_us_ = time_us_32() - 10000;
  float q[3], dq[3];
  for (int i = 0; i < 3; i++) q[i] = shared_data.joint_target_positions[i];
  Pose6DF p;
  if (!workspace_->foreward(q, p) || !joint_rate_per_z(*workspace_, p, dq)) return "error: limit";
  ForceLoop fresh;
  if (!fresh.enable(sp)) return "error: bad force set-point";
  const uint32_t irq = save_and_disable_interrupts();
  for (int i = 0; i < 3; i++) jz_[i] = dq[i];
  force_ = fresh;
  applied_dz_ = 0.0f;
  force_active_ = true;
  restore_interrupts(irq);
  return "";
}

std::string McoreRobot::force_disable() {
  if (!force_active_) return "";
  if (!path_planner.all_finished()) return "busy";
  return fold_force_offset() ? "" : "error: limit";
}

std::string McoreRobot::workspace_yaw(bool set, float yaw_deg, bool save) {
  if (set) {
    if (!path_planner.all_finished()) return "busy";
    workspace_->transform().set_yaw_deg(yaw_deg);
    // the joints do not move: the planner pose is re-expressed in the new stage frame
    float q[3];
    for (int i = 0; i < 3; i++) q[i] = shared_data.joint_target_positions[i];
    Pose6DF p;
    if (workspace_->foreward(q, p)) current_pose = p;
  }
  if (save) {
    const float y = workspace_->transform().yaw_deg();
    if (!calib_save(files::kWorkspace, header(CalibKind::Workspace), &y, 1)) return "error: flash write failed";
  }
  return fmt("yaw=%.4f deg\n", static_cast<double>(workspace_->transform().yaw_deg()));
}

std::string McoreRobot::soft_limits(bool set, const float v[4], bool save) {
  JointGuard g = workspace_->guard();
  if (!std::isnan(v[0])) g.min_deg = v[0];
  if (!std::isnan(v[1])) g.max_deg = v[1];
  if (set) {
    if (!(g.min_deg < g.max_deg)) return "error: L must be below H";
    workspace_->guard() = g;
  }
  if (save) {
    const float p[2] = {g.min_deg, g.max_deg};
    if (!calib_save(files::kLimits, header(CalibKind::Limits), p, 2)) return "error: flash write failed";
  }
  return fmt("L=%.2f H=%.2f deg\n", static_cast<double>(g.min_deg), static_cast<double>(g.max_deg));
}

// board-B-only codes never reach these on board A (McodeHandler rejects them first)
std::string McoreRobot::lut_begin(int) { return "error: not on this board"; }
std::string McoreRobot::lut_add(int, float, float) { return "error: not on this board"; }
std::string McoreRobot::lut_commit(int, bool, uint32_t, float, uint32_t) { return "error: not on this board"; }
std::string McoreRobot::lut_report(int) { return "error: not on this board"; }
std::string McoreRobot::raw_position(int, int) { return "error: not on this board"; }
std::string McoreRobot::home_phase(int, bool) { return "error: not on this board"; }
std::string McoreRobot::theta_attach(bool) { return "error: not on this board"; }
std::string McoreRobot::coarse_params(bool, float, float, int, bool) { return "error: not on this board"; }

#else  // board B

void McoreRobot::hold_measured_pose() {
  // called with the servo pass held off (joints lock): planner pose and servo targets = measured positions
  float q[3] = {coarse_[0]->position_mm(), coarse_[1]->position_mm(),
                theta_attached_ ? theta_->servo_controller->get_position() : 0.0f};
  Pose6DF p;
  cartesian_->foreward(q, p);
  float qi[3];
  if (!cartesian_->inverse(p, qi)) {  // outside the soft limits (e.g. not homed yet): write the targets directly
    spin_lock_unsafe_blocking(shared_data.lock);
    for (int i = 0; i < 3; i++) {
      shared_data.joint_target_positions[i] = q[i];
      shared_data.joint_target_velocities[i] = 0.0f;
    }
    spin_unlock_unsafe(shared_data.lock);
    current_pose = p;
    return;
  }
  set_pose(p);
}

bool McoreRobot::require_calibration(std::string& reply) {
  for (int j = 0; j < 2; j++) {
    if (!coarse_[j]->homed()) {
      reply = "error: not homed (G28)\n";
      return false;
    }
    // R14: no LUT → not calibrated, except while a glass-scale session for that axis is open (M120 J B)
    if (!coarse_[j]->lut().valid() && !lut_session_[j]) {
      reply = "error: not calibrated\n";
      return false;
    }
  }
  return true;
}

std::string McoreRobot::home_command_b(const GCodeCommand& cmd) {
  if (cmd.contains_unsupported_words("A,B,C,G")) return "error: G28 takes A (X), B (Y), C (theta)\n";
  bool hx = cmd.has_word('A'), hy = cmd.has_word('B');
  const bool ht = cmd.has_word('C');
  if (!hx && !hy && !ht) hx = hy = true;
  if (ht) return "error: theta homing needs the PRS-T4N tool data (FW-MOT T13)\n";
  bool ok = true;
  spin_lock_unsafe_blocking(joints_spin_lock);
  if (hx) ok = coarse_[0]->home(false, nullptr) && ok;
  if (hy) ok = coarse_[1]->home(false, nullptr) && ok;
  hold_measured_pose();  // targets = measured positions before the servo pass resumes (no jump, no wind-up)
  spin_unlock_unsafe(joints_spin_lock);
  if (!safety().outputs_allowed()) return fmt("error: fault %u\n", static_cast<unsigned>(safety().active()));
  all_joints_ready = coarse_[0]->homed() && coarse_[1]->homed();
  return ok ? "ok\n" : "error: homing failed (stop not found, no home phase, or encoder CRC)\n";
}

std::string McoreRobot::lut_begin(int axis) {
  staging_->begin();
  staging_axis_ = axis;
  lut_session_[axis] = true;
  return "";
}

std::string McoreRobot::lut_add(int axis, float raw_mm, float true_mm) {
  if (staging_axis_ != axis) return fmt("error: start with M120 J%d B", axis);
  if (!staging_->add_point(raw_mm, true_mm)) return "error: too many points or not a number";
  return "";
}

std::string McoreRobot::lut_commit(int axis, bool save, uint32_t serial, float t0_c, uint32_t date) {
  if (staging_axis_ != axis) return fmt("error: start with M120 J%d B", axis);
  if (!path_planner.all_finished()) return "busy";
  if (!staging_->commit(0.1f)) return "error: need at least 2 points with different raw positions";
  spin_lock_unsafe_blocking(joints_spin_lock);
  coarse_[axis]->lut().load(staging_->x0(), staging_->step(), staging_->data(), staging_->size());
  coarse_[axis]->refresh();  // position with the new correction
  hold_measured_pose();      // the measured position just changed by the correction: hold the carriage (no jump)
  spin_unlock_unsafe(joints_spin_lock);
  CalibHeader h = header(axis == 0 ? CalibKind::LutX : CalibKind::LutY);
  h.scale_serial = serial;
  h.t0_c = t0_c;
  h.date_unix = date;
  h.grid_min = staging_->x0();
  h.grid_step = staging_->step();
  h.count = static_cast<uint32_t>(staging_->size());
  lut_header_[axis] = h;
  lut_session_[axis] = false;
  staging_axis_ = -1;
  if (save && !calib_save(axis == 0 ? files::kLutX : files::kLutY, h, staging_->data(), h.count))
    return "error: flash write failed";
  return lut_report(axis);
}

std::string McoreRobot::lut_report(int axis) {
  const UniformLut& l = coarse_[axis]->lut();
  const CalibHeader& h = lut_header_[axis];
  return fmt("lut entries=%d min=%.4f step=%.3f serial=%lu t0=%.2f date=%lu fw=%s session=%d points=%d\n", l.size(),
             static_cast<double>(l.x0()), static_cast<double>(l.step()), static_cast<unsigned long>(h.scale_serial),
             static_cast<double>(h.t0_c), static_cast<unsigned long>(h.date_unix), h.fw_version, lut_session_[axis],
             staging_axis_ == axis ? staging_->point_count() : 0);
}

std::string McoreRobot::raw_position(int axis, int samples) {
  double sum = 0.0;
  for (int i = 0; i < samples; i++) {
    sum += coarse_[axis]->raw_mm();  // written by core 1 every pass (≈ 33 µs)
    delayMicroseconds(40);
  }
  return fmt("raw=%.6f mm\n", sum / samples);
}

std::string McoreRobot::home_phase(int axis, bool commission) {
  if (commission) {
    std::string r;
    if (!fault_gate(r)) return r.substr(0, r.size() - 1);
    int32_t phase = 0;
    spin_lock_unsafe_blocking(joints_spin_lock);
    const bool ok = coarse_[axis]->home(true, &phase);
    hold_measured_pose();
    spin_unlock_unsafe(joints_spin_lock);
    if (!ok) return "error: homing failed";
    const float p[4] = {static_cast<float>(coarse_[0]->home_phase()), coarse_[0]->home_phase_valid() ? 1.0f : 0.0f,
                        static_cast<float>(coarse_[1]->home_phase()), coarse_[1]->home_phase_valid() ? 1.0f : 0.0f};
    if (!calib_save(files::kHome, header(CalibKind::HomePhase), p, 4)) return "error: flash write failed";
  }
  const CoarseJoint* a = coarse_[axis];
  return fmt("phase=%ld commissioned=%d homed=%d\n", static_cast<long>(a->home_phase()), a->home_phase_valid(),
             a->homed());
}

std::string McoreRobot::theta_attach(bool attach) {
  if (attach == theta_attached_) return fmt("theta attached=%d\n", theta_attached_);
  if (attach) {
    if (cfg::kPinThetaBusOe >= 0) gpio_put(cfg::kPinThetaBusOe, 1);
    theta_->init(2);  // upstream: encoder setup, servo init, motor off; its driver begin()/enable() toggle STBY
    if (!safety().outputs_allowed()) gpio_put(cfg::kPinStby, 0);
    if (!theta_->encoder->is_connected()) return "error: theta encoder not found";
    theta_->servo_controller->set_motor_current_amplitude(amplitude_[2]);
    theta_->load_calibration();
    theta_homed_ = false;  // R17: θ motion refused until homed after every attach
    spin_lock_unsafe_blocking(joints_spin_lock);
    theta_attached_ = true;
    spin_unlock_unsafe(joints_spin_lock);
  } else {
    spin_lock_unsafe_blocking(joints_spin_lock);
    theta_attached_ = false;
    theta_->servo_controller->set_motor_enabled(false, false);
    spin_unlock_unsafe(joints_spin_lock);
    if (cfg::kPinThetaBusOe >= 0) gpio_put(cfg::kPinThetaBusOe, 0);
  }
  return fmt("theta attached=%d calibrated=%d homed=%d\n", theta_attached_, theta_->is_calibrated, theta_homed_);
}

std::string McoreRobot::soft_limits(bool set, const float v[4], bool save) {
  CartesianLimits l = cartesian_->limits();
  if (!std::isnan(v[0])) l.x_min_mm = v[0];
  if (!std::isnan(v[1])) l.x_max_mm = v[1];
  if (!std::isnan(v[2])) l.y_min_mm = v[2];
  if (!std::isnan(v[3])) l.y_max_mm = v[3];
  if (set) {
    if (!(l.x_min_mm < l.x_max_mm) || !(l.y_min_mm < l.y_max_mm)) return "error: min must be below max";
    cartesian_->set_limits(l);
  }
  if (save) {
    const float p[4] = {l.x_min_mm, l.x_max_mm, l.y_min_mm, l.y_max_mm};
    if (!calib_save(files::kLimits, header(CalibKind::Limits), p, 4)) return "error: flash write failed";
  }
  return fmt("X=%.3f U=%.3f Y=%.3f V=%.3f mm\n", static_cast<double>(l.x_min_mm), static_cast<double>(l.x_max_mm),
             static_cast<double>(l.y_min_mm), static_cast<double>(l.y_max_mm));
}

std::string McoreRobot::coarse_params(bool set, float k, float w_um, int d, bool save) {
  CoarseLoopParams p = coarse_[0]->loop().params();
  if (!std::isnan(k)) p.ki_rad_per_um_s = k;
  if (!std::isnan(w_um)) p.inpos_window_um = w_um;
  if (d >= 0) p.same_direction_approach = d == 1;
  if (set) {
    spin_lock_unsafe_blocking(joints_spin_lock);
    for (CoarseJoint* j : coarse_) j->loop().set_params(p);
    spin_unlock_unsafe(joints_spin_lock);
  }
  if (save) {
    const float s[3] = {p.ki_rad_per_um_s, p.inpos_window_um, p.same_direction_approach ? 1.0f : 0.0f};
    if (!calib_save(files::kCoarse, header(CalibKind::CoarseLoop), s, 3)) return "error: flash write failed";
  }
  return fmt("K=%.3f W=%.3f D=%d\n", static_cast<double>(p.ki_rad_per_um_s), static_cast<double>(p.inpos_window_um),
             p.same_direction_approach ? 1 : 0);
}

// board-A-only codes never reach these on board B (McodeHandler rejects them first)
std::string McoreRobot::force_enable(const ForceSetpoint&) { return "error: not on this board"; }
std::string McoreRobot::force_disable() { return "error: not on this board"; }
std::string McoreRobot::workspace_yaw(bool, float, bool) { return "error: not on this board"; }

#endif

}  // namespace mcore
