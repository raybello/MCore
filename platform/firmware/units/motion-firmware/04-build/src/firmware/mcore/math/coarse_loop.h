// FW-MOT (MCORE-52) · MIT. Coarse-axis dual loop (FW-MOT-R02, R11; design D3, §3.2, calc C3).
// The ballscrew sits between motor and carriage encoder, so the motor is never commutated from the encoder:
//   field angle  = G · x_target + theta_0 + theta_c          (feed-forward, open-loop microstepping)
//   theta_c     += Ki · (x_target − x_measured) · dt          (integral outer loop on the linear encoder)
// G = 2π · pole_pairs / lead [rad per mm]. The integrator is frozen while |e| < the in-position window (limit-cycle
// guard against backlash and stiction, R11). |theta_c| beyond its limit latches FollowingError (±4π = ±40 µm).
// theta_0 is fixed at enable so the field does not jump: the field keeps the angle it had.
#pragma once

#include "faults.h"

namespace mcore {

struct CoarseLoopParams {
  float lead_mm = 1.0f;             // ballscrew 0601 (PRS-CXY, owner decision 21)
  float pole_pairs = 50.0f;         // 1.8° stepper (upstream hw_config.h)
  float ki_rad_per_um_s = 79.0f;    // 40 Hz crossover, τ = 4 ms (calc C3); `M128 K`
  float inpos_window_um = 0.25f;    // R11 default; `M128 W`
  float theta_c_limit_rad = 12.566371f;  // 4π = 2 electrical periods = 40 µm (design §3.2)
  float overshoot_mm = 0.05f;       // same-direction approach (R11, PRS-CXY budget); `M128 D1` enables it
  bool same_direction_approach = false;
};

class CoarseLoop {
 public:
  explicit CoarseLoop(const CoarseLoopParams& p = CoarseLoopParams()) { set_params(p); }

  void set_params(const CoarseLoopParams& p);
  const CoarseLoopParams& params() const { return p_; }
  float gain_rad_per_mm() const { return g_; }

  // Enable: keep the present field angle (no jump); the target starts at the measured position.
  void engage(float x_measured_mm, float field_angle_now_rad);
  // One servo pass. Returns the field angle to command; latches fault() on the theta_c limit.
  float update(float x_target_mm, float x_measured_mm, float dt_s);

  float error_um() const { return e_um_; }
  float theta_c() const { return theta_c_; }
  bool in_position() const { return e_um_ < p_.inpos_window_um && e_um_ > -p_.inpos_window_um; }
  Fault fault() const { return fault_; }
  void clear_fault() { fault_ = Fault::None; }

 private:
  CoarseLoopParams p_;
  float g_ = 0.0f;
  float theta_0_ = 0.0f;
  float theta_c_ = 0.0f;
  float e_um_ = 0.0f;
  Fault fault_ = Fault::None;
};

// Same-direction final approach (R11): if a move on this axis ends travelling in −direction, return true and a via
// point `overshoot` below the end, so the last approach is always in +direction (backlash taken up the same way).
bool approach_via_point(float start_mm, float end_mm, float overshoot_mm, float* via_mm);

}  // namespace mcore
