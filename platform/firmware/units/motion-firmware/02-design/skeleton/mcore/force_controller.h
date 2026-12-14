// FW-MOT design skeleton (interface only). Requirement: FW-MOT-R04 (board A only).
// Integral admittance loop: dz += Ki_f * (F_set - F) * dt, Ki_f = 2*pi*bw / k_flex (calc C6).
// Runs at 4 kHz from a core-0 repeating timer; the Hall read is an interrupt/DMA I2C transfer
// started one tick earlier, so the loop uses the previous sample and never blocks.
#pragma once
#include <cstdint>

class IForceSensor {  // TMAG5273-class Hall sensor on the J5 I2C header (PRS-T1S)
 public:
  virtual ~IForceSensor() = default;
  virtual bool start_read() = 0;                 // non-blocking
  virtual bool result_ready() const = 0;
  virtual float force_mN() const = 0;            // k_flex * deflection, PRS-T1S calibration
};

class ForceController {
 public:
  struct Setpoint {
    float force_mN;        // M100 S
    float limit_mN;        // M100 L  (abort above this)
    float k_flex_N_per_m;  // M100 K  (PRS-T1S-R03: 50..200)
    float bandwidth_hz = 20.0f;
    float dz_limit_mm = 0.5f;
  };

  explicit ForceController(IForceSensor& sensor);

  bool enable(const Setpoint& sp);  // M100; refuses if the Hall sensor is absent or not zeroed
  void disable();                   // M101: hold the current Z (dz frozen, then folded into the pose)
  // Called at 4 kHz. Returns false on limit violation -> caller retracts Z 0.2 mm and raises !F code=20.
  bool tick(float dt);
  float z_offset_mm() const;        // added to the planner Z target via the Jacobian (design 3.4)
  float last_force_mN() const;      // telemetry field f (R06)
};
