// FW-MOT (MCORE-52) · MIT. Linear magnet-strip encoder track for the coarse axes (FW-MOT-R03, R09, R10; calc C2, C9).
// Input per servo pass: the MT6835 21-bit angle and status bits (upstream driver; CRC flag set by the driver when its
// CRC check is on). Output: an int32 unwrapped count (period index · 2^21 + raw) that never jumps on a bad sample.
//  * a sample with CRC error or WEAKFIELD is discarded and the last good count is held (R09);
//  * 3 consecutive bad samples latch a fault (EncoderCrc / EncoderWeakField, whichever came last);
//  * unwrap takes the shortest raw difference, valid while the carriage moves < half a period (3 mm) per pass
//    (90 m/s at 30 kHz, calc C2).
// Positions in mm are formed from (counts - centre) so the float conversion stays exact (|Δ| < 2^24, calc C2).
#pragma once
#include <cstdint>

#include "faults.h"

namespace mcore {

constexpr int32_t kMt6835Cpr = 1 << 21;
constexpr uint8_t kMt6835StatusOverspeed = 0x01;  // MT6835 status bits (upstream MT6835_encoder.h)
constexpr uint8_t kMt6835StatusWeakField = 0x02;
constexpr uint8_t kMt6835StatusUndervolt = 0x04;
constexpr uint8_t kMt6835CrcError = 0x08;         // set by the upstream driver on CRC mismatch

// CRC-8 (poly 0x07, init 0) over angle[20:13], angle[12:5], angle[4:0]<<3 | status — same as upstream
// MT6835Encoder::calc_crc (MT6835 datasheet SPI frame); used by the host tests and the CRC self-test.
uint8_t mt6835_crc8(uint32_t angle21, uint8_t status3);

struct LinearEncoderConfig {
  float period_mm = 6.0f;       // 3 mm magnet pitch, alternating poles (PRS-CXY)
  uint8_t max_bad_samples = 3;  // R09
};

class LinearEncoderTrack {
 public:
  using Config = LinearEncoderConfig;
  enum class Sample : uint8_t { Ok, HeldBadCrc, HeldWeakField, Fault };

  explicit LinearEncoderTrack(const Config& cfg = Config()) : cfg_(cfg) {}

  // First good sample initialises the track (count = raw, period index 0).
  Sample update(int32_t raw21, uint8_t status);

  int32_t counts() const { return counts_; }
  bool initialised() const { return init_; }
  Fault fault() const { return fault_; }
  void clear_fault() { fault_ = Fault::None; bad_run_ = 0; }
  uint32_t crc_errors() const { return crc_errors_; }
  uint32_t weak_field_errors() const { return weak_errors_; }
  uint32_t samples() const { return samples_; }

  // Shift the whole count frame so the current position reads `new_counts` (homing, R10).
  void rebase(int32_t new_counts) { counts_ = new_counts; }

  float counts_to_mm(int32_t counts_from_centre) const {
    return static_cast<float>(counts_from_centre) * (cfg_.period_mm / static_cast<float>(kMt6835Cpr));
  }
  int32_t mm_to_counts(float mm) const;
  const Config& config() const { return cfg_; }

 private:
  Config cfg_;
  bool init_ = false;
  int32_t last_raw_ = 0;
  int32_t counts_ = 0;
  uint8_t bad_run_ = 0;
  Fault fault_ = Fault::None;
  uint32_t crc_errors_ = 0, weak_errors_ = 0, samples_ = 0;
};

// Homing by hard stop + commissioned phase (R10, calc C9): the stall picks the period, the commissioned home phase
// (stored at `M123 J S` as stop phase + half a period) picks the exact count. Returns the count c with
// c ≡ home_phase (mod CPR) nearest to stall_counts + CPR/2, so a stall scatter of up to ±CPR/2 (±3 mm) cannot pick a
// different period.
int32_t home_counts_from_stall(int32_t stall_counts, int32_t home_phase);
// Commissioning: home phase = stall phase + half a period, wrapped to [0, CPR).
int32_t home_phase_from_stall(int32_t stall_counts);

// CRC self-test (R09, design F4): some MT6835 lots report CRC 0 always. After `n` boot reads, if more than 90 % failed
// the CRC, the axis refuses to run (`error: encoder CRC unsupported`) instead of silently ignoring CRC.
inline bool crc_self_test_passed(uint32_t reads, uint32_t crc_failures) {
  return reads > 0 && crc_failures * 10u <= reads * 9u;
}

}  // namespace mcore
