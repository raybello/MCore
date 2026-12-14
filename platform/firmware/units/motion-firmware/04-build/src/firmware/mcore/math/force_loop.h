// FW-MOT (MCORE-52) · MIT. Scribe force loop on board A (FW-MOT-R04; design §3.4, calc C6).
// Integral admittance: dz −= Ki · (F_set − F) · dt with Ki = 2π · bw / k_flex, so the crossover stays at `bw`
// (20 Hz) for any flexure stiffness given in `M100 K`. Units: F in mN, dz in mm, k in N/m → Ki in mm/(mN·s)
// numerically = 2π·bw/k (k = 50 N/m: 2.51 mm/(mN·s) = 2.51e3 mm/(N·s), calc C6). Pressing harder means moving
// down (−Z), so a force deficit lowers dz.
// Limits: |F| > L or |dz| > dz_limit → ForceLimit, then dz ramps up by `retract` at `retract_speed` and holds.
#pragma once

#include "faults.h"

namespace mcore {

struct ForceSetpoint {
  float force_mN = 1.0f;        // M100 S
  float limit_mN = 5.0f;        // M100 L
  float k_N_per_m = 100.0f;     // M100 K (PRS-T1S: 77..140 N/m measured per tool)
  float bandwidth_hz = 20.0f;   // design §3.4
  float dz_limit_mm = 0.5f;     // design §3.4
  float retract_mm = 0.2f;      // design §3.4
  float retract_speed_mm_s = 10.0f;
};

class ForceLoop {
 public:
  enum class State { Off, Regulating, Holding, Retracting, Retracted };

  // M100. Rejects nonsense set-points (S ≤ 0, L ≤ S, K ≤ 0). dz continues from its present value.
  bool enable(const ForceSetpoint& sp);
  // M101: freeze dz (the caller folds it into the planner pose when the planner is idle).
  void hold();
  void reset() { state_ = State::Off; dz_ = 0.0f; fault_ = Fault::None; retract_left_ = 0.0f; }

  // 4 kHz tick with the latest force sample (`fresh` = a new sample since the last tick).
  void tick(float force_mN, bool fresh, float dt_s);

  float dz_mm() const { return dz_; }
  float ki() const { return ki_; }
  State state() const { return state_; }
  Fault fault() const { return fault_; }
  const ForceSetpoint& setpoint() const { return sp_; }
  void take_dz(float dz) { dz_ = dz; }

 private:
  void trip();
  ForceSetpoint sp_;
  State state_ = State::Off;
  float ki_ = 0.0f;
  float dz_ = 0.0f;
  float retract_left_ = 0.0f;
  Fault fault_ = Fault::None;
};

}  // namespace mcore
