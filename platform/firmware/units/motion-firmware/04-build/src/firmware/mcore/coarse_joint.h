// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream. Board B coarse axis X or Y
// (FW-MOT-R02, R03, R09, R10, R11, R18): MT6835 on the 6 mm magnet strip + TB6612 + NEMA ballscrew motor.
// Core 1 calls update() every servo pass; everything else runs on core 0 with the servo pass held off (joints lock).
#pragma once
#include <cstdint>

#include "hardware/MT6835_encoder.h"
#include "hardware/TB6612_motor_driver.h"
#include "mcore/math/coarse_loop.h"
#include "mcore/math/linear_encoder.h"
#include "mcore/math/uniform_lut.h"
#include "servo_control/servo_controller.h"

namespace mcore {

class CoarseJoint {
 public:
  CoarseJoint(int axis, MT6835Encoder* encoder, TB6612MotorDriver* driver, float amplitude);

  bool init();  // core 0 at boot: encoder setup, CRC self-test (R09)
  // Core 1: one servo pass. Returns a fault (encoder or following error) or None.
  Fault update(float x_target_mm, float dt);

  // Core 0 (servo held off)
  void refresh() { sample(); }  // core 0 with the servo held off: re-read the encoder (e.g. after a LUT change)
  void engage();     // M17: field on at its present angle, loop closed at the measured position
  void disengage();  // M18 / fault: amplitude 0
  bool home(bool commission, int32_t* phase_out);  // G28 / M123 S: stall at the −stop, select the period, retract

  bool enabled() const { return enabled_; }
  bool homed() const { return homed_; }
  bool crc_ok() const { return crc_ok_; }
  float raw_mm() const { return track_.counts_to_mm(track_.counts() - centre_); }   // M122, before the LUT
  float position_mm() const { return position_mm_; }                              // after the LUT
  float error_um() const { return loop_.error_um(); }
  const LinearEncoderTrack& track() const { return track_; }
  CoarseLoop& loop() { return loop_; }
  UniformLut& lut() { return lut_; }
  void set_home_phase(int32_t phase, bool valid) { home_phase_ = phase; phase_valid_ = valid; }
  int32_t home_phase() const { return home_phase_; }
  bool home_phase_valid() const { return phase_valid_; }
  void set_amplitude(float a);
  float amplitude() const { return amplitude_; }
  void clear_faults() { track_.clear_fault(); loop_.clear_fault(); }

 private:
  void sample();  // read the encoder into the track (any core, called with the servo held off or from core 1)
  int axis_;
  MT6835Encoder* enc_;
  TB6612MotorDriver* drv_;
  ServoController servo_;  // only for the upstream HomingController (stall detection); never updated as a servo
  LinearEncoderTrack track_;
  CoarseLoop loop_;
  UniformLut lut_;
  int32_t centre_ = 0;     // counts at position 0 of the axis frame
  int32_t home_phase_ = 0;
  bool phase_valid_ = false;
  bool homed_ = false;
  bool enabled_ = false;
  bool crc_ok_ = false;
  float amplitude_;
  float position_mm_ = 0.0f;
};

}  // namespace mcore
