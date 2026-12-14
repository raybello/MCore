// FW-MOT (MCORE-52) · MIT. Board B coarse axis (FW-MOT-R02, R03, R09, R10, R11).
#include "coarse_joint.h"

#include <cmath>

#include "mcore/board_config.h"
#include "servo_control/homing_controller.h"
#include "utilities/logging.h"

namespace mcore {

CoarseJoint::CoarseJoint(int axis, MT6835Encoder* encoder, TB6612MotorDriver* driver, float amplitude)
    : axis_(axis), enc_(encoder), drv_(driver), servo_(*driver, *encoder, static_cast<int32_t>(CoarseLoopParams().pole_pairs)),
      amplitude_(amplitude) {}

bool CoarseJoint::init() {
  if (!enc_->init(0x5, 0x4)) LOG_ERROR("mcore: coarse axis %d encoder init failed", axis_);
  enc_->set_crc_enabled(true);  // R09: CRC on every linear read (upstream default is off)
  servo_.init(amplitude_);      // motor driver begin + amplitude cap; the upstream servo update is never called
  servo_.set_motor_enabled(false, false);
  // CRC self-test (R09, design F4): refuse an encoder that fails the CRC on > 90 % of 1000 reads
  const uint32_t before = enc_->get_crc_error_count(false);
  for (uint32_t i = 0; i < cfg::kCrcSelfTestReads; i++) enc_->read_abs_angle_raw();
  const uint32_t fails = enc_->get_crc_error_count(false) - before;
  crc_ok_ = crc_self_test_passed(cfg::kCrcSelfTestReads, fails);
  if (!crc_ok_) LOG_ERROR("mcore: axis %d encoder CRC unsupported (%u of %u reads failed)", axis_, fails,
                          cfg::kCrcSelfTestReads);
  sample();
  centre_ = track_.counts();
  return crc_ok_;
}

void CoarseJoint::sample() {
  const int32_t abs = enc_->read_abs_angle_raw();
  // the upstream driver unwraps every sample, good or bad; abs ≡ raw (mod CPR), so the raw angle is recovered here
  // and the MCore track does its own hold-last-good unwrap (linear_encoder.h)
  const int32_t raw = ((abs % kMt6835Cpr) + kMt6835Cpr) % kMt6835Cpr;
  track_.update(raw, enc_->get_status());
  position_mm_ = lut_.apply(raw_mm());
}

Fault CoarseJoint::update(float x_target_mm, float dt) {
  sample();
  if (track_.fault() != Fault::None) {
    if (enabled_) disengage();
    return track_.fault();
  }
  if (!enabled_) return Fault::None;
  drv_->set_field_angle(loop_.update(x_target_mm, position_mm_, dt));
  if (loop_.fault() != Fault::None) {
    disengage();
    return loop_.fault();
  }
  return Fault::None;
}

void CoarseJoint::engage() {
  sample();
  loop_.engage(position_mm_, drv_->get_field_angle());
  drv_->set_amplitude_smooth(amplitude_, 100);
  enabled_ = true;
}

void CoarseJoint::disengage() {
  enabled_ = false;
  drv_->set_amplitude(0.0f, true);
}

void CoarseJoint::set_amplitude(float a) {
  amplitude_ = a;
  servo_.set_motor_current_amplitude(a);  // patch 0003
  if (enabled_) drv_->set_amplitude(a, true);
}

bool CoarseJoint::home(bool commission, int32_t* phase_out) {
  if (!crc_ok_) return false;
  if (!commission && !phase_valid_) {
    LOG_ERROR("mcore: axis %d has no commissioned home phase (M123 J%d S)", axis_, axis_);
    return false;
  }
  enabled_ = false;
  const float g = loop_.gain_rad_per_mm();        // field rad per mm
  const float motor_rad_per_mm = g / loop_.params().pole_pairs;
  HomingController hc;
  // encoder angle → motor angle: one 6 mm encoder period = 6 motor turns (1 mm lead)
  const float enc_to_motor = track_.config().period_mm / loop_.params().lead_mm;
  hc.start(&servo_, cfg::kHomeDirection * cfg::kHomeVelocityMmS * motor_rad_per_mm, cfg::kHomeSearchMm * motor_rad_per_mm,
           cfg::kHomeCurrent, enc_to_motor, -1.0f);
  while (!hc.is_finished()) {
    hc.update();
    sample();  // keep the MCore track unwrapped while the carriage travels
  }
  if (!hc.is_successful()) {
    drv_->set_amplitude(0.0f, true);
    return false;
  }
  sample();
  const int32_t stall = track_.counts();
  if (commission) {
    home_phase_ = home_phase_from_stall(stall);
    phase_valid_ = true;
  }
  if (phase_out) *phase_out = home_phase_;
  const int32_t home = home_counts_from_stall(stall, home_phase_);
  centre_ = home - track_.mm_to_counts(cfg::kHomePositionMm);
  // retract open-loop from the stop to the home count (≈ half a period) at the homing speed
  const float retract_mm = track_.counts_to_mm(home - stall);
  drv_->set_amplitude_smooth(amplitude_, 100);
  drv_->rotate_field(-cfg::kHomeDirection * retract_mm * g, cfg::kHomeVelocityMmS * g, [this]() { sample(); });
  homed_ = true;
  engage();
  LOG_INFO("mcore: axis %d homed (stall %ld, home %ld, at %.4f mm)", axis_, static_cast<long>(stall),
           static_cast<long>(home), static_cast<double>(position_mm_));
  return true;
}

}  // namespace mcore
