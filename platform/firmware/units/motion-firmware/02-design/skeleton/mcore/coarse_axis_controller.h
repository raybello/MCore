// FW-MOT design skeleton (interface only). Requirements: FW-MOT-R02, R11, R18.
// Dual-loop control for a ballscrew axis whose encoder is on the carriage (design 3.2, calc C3):
//   field angle = G * x_target (feed-forward, open-loop microstepping)  +  theta_c
//   theta_c     = integral of Ki * (x_target - x_measured), frozen inside the in-position window
// G = 2*pi*pole_pairs / lead. The motor is never commutated from the carriage encoder, so screw
// backlash cannot corrupt commutation.
#pragma once

#include "hardware/TB6612_motor_driver.h"  // upstream driver (set_field_angle, set_amplitude)
#include "linear_encoder_axis.h"

class CoarseAxisController {
 public:
  struct Params {
    float lead_mm = 1.0f;              // ballscrew 0601 (owner decision 21)
    float pole_pairs = 50.0f;          // hw_config.h, 1.8 deg motor
    float ki_rad_per_um_s = 79.0f;     // 40 Hz crossover (calc C3); settable by M55-style command
    float kp_rad_per_um = 0.0f;        // optional proportional term, default off
    float inpos_window_um = 0.25f;     // integrator freeze window (R11)
    float theta_c_limit_rad = 12.6f;   // +-2 electrical turns (+-40 um) before fault
    float amplitude = 0.467f;          // R18 / ELC-MCB motor_current.py, until coil R is measured
    bool same_direction_approach = false;  // R11 option: 50 um overshoot-and-return from -X/-Y side
  };

  CoarseAxisController(TB6612MotorDriver& drv, LinearEncoderAxis& enc, const Params& p);

  // Core-1 servo pass (>= 25 kHz). Returns false on fault (encoder fault, theta_c limit).
  bool update(float x_target_mm, float v_target_mm_s, float dt, float one_over_dt);

  float following_error_um() const;    // telemetry (R06)
  bool in_position() const;
  void set_enabled(bool en);           // M17/M18 and the safety path (R05)
  void set_params(const Params& p);
};
