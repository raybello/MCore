// FW-MOT design skeleton (interface only). Requirements: FW-MOT-R03, R09, R10, R14.
// Wraps one MT6835 reading a 6 mm-period magnet strip (PRS-CXY) into an unwrapped,
// calibrated carriage position. Called from the core-1 servo loop; no allocation, no blocking.
#pragma once
#include <cstdint>

#include "hardware/MT6835_encoder.h"   // upstream driver
#include "utilities/lookup_table.h"    // upstream uniform-grid LUT

class LinearEncoderAxis {
 public:
  struct Config {
    float period_mm = 6.0f;            // PRS-CXY: 3 mm magnet pitch, alternating
    int32_t counts_per_period = 1 << 21;
    int32_t centre_counts = 0;         // travel centre; float conversion is done relative to it (calc C2)
    uint8_t max_bad_samples = 3;       // R09: consecutive CRC/WEAKFIELD failures before fault
  };

  enum class Sample : uint8_t { Ok, HeldBadCrc, HeldWeakField, Fault };

  explicit LinearEncoderAxis(MT6835Encoder& enc, const Config& cfg);

  // Read, CRC-check, unwrap (period index from the sign of the raw delta, calc C2), apply the LUT.
  Sample update();

  int32_t raw_unwrapped_counts() const;   // int32, period_index * 2^21 + raw (calc C2)
  float raw_mm() const;                   // (counts - centre) * period / 2^21, before LUT
  float position_mm() const;              // raw_mm + LUT correction (calibrated, R03)
  uint32_t crc_errors() const;            // reported by M57 (R09)

  // Homing (R10, calc C9): after the stall at the hard stop, choose the period whose phase equals the
  // commissioned home phase, half a period away from the stop-contact phase.
  void set_home_phase(int32_t phase_counts);
  int32_t home_phase() const;
  void reference_at_home(int32_t home_period_index);

  // Glass-scale calibration (R03): host supplies (raw_mm, true_mm) pairs; resampled to a uniform
  // 0.1 mm grid with LookupTable::init_interpolating(). Correction stored in um.
  bool begin_calibration();
  bool add_calibration_point(float raw_mm, float true_mm);
  bool commit_calibration(float grid_step_mm = 0.1f);
  bool is_calibrated() const;
  const LookupTable& correction_lut() const;
  void set_correction_lut(const LookupTable& lut);
};
