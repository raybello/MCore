// FW-MOT (MCORE-52) · MIT. Linear encoder track (FW-MOT-R03, R09, R10).
#include "linear_encoder.h"

#include <cmath>

namespace mcore {

uint8_t mt6835_crc8(uint32_t angle, uint8_t status) {
  const uint8_t bytes[3] = {static_cast<uint8_t>((angle >> 13) & 0xFF), static_cast<uint8_t>((angle >> 5) & 0xFF),
                            static_cast<uint8_t>(((angle & 0x1F) << 3) | (status & 0x07))};
  uint8_t crc = 0;
  for (uint8_t b : bytes) {
    crc ^= b;
    for (int k = 0; k < 8; k++) crc = (crc & 0x80) ? static_cast<uint8_t>((crc << 1) ^ 0x07) : static_cast<uint8_t>(crc << 1);
  }
  return crc;
}

LinearEncoderTrack::Sample LinearEncoderTrack::update(int32_t raw, uint8_t status) {
  samples_++;
  const bool crc_bad = status & kMt6835CrcError;
  const bool weak = status & kMt6835StatusWeakField;
  if (crc_bad || weak || raw < 0 || raw >= kMt6835Cpr) {
    if (crc_bad || raw < 0 || raw >= kMt6835Cpr) crc_errors_++;
    else weak_errors_++;
    if (++bad_run_ >= cfg_.max_bad_samples && fault_ == Fault::None)
      fault_ = weak && !crc_bad ? Fault::EncoderWeakField : Fault::EncoderCrc;
    if (fault_ != Fault::None) return Sample::Fault;
    return crc_bad ? Sample::HeldBadCrc : Sample::HeldWeakField;
  }
  bad_run_ = 0;
  if (!init_) {
    init_ = true;
    counts_ = raw;
  } else {
    int32_t d = raw - last_raw_;
    if (d > kMt6835Cpr / 2) d -= kMt6835Cpr;
    else if (d < -kMt6835Cpr / 2) d += kMt6835Cpr;
    counts_ += d;
  }
  last_raw_ = raw;
  return fault_ == Fault::None ? Sample::Ok : Sample::Fault;
}

int32_t LinearEncoderTrack::mm_to_counts(float mm) const {
  return static_cast<int32_t>(std::lround(static_cast<double>(mm) * kMt6835Cpr / cfg_.period_mm));
}

namespace {
int32_t wrap_phase(int64_t c) {
  int64_t r = c % kMt6835Cpr;
  return static_cast<int32_t>(r < 0 ? r + kMt6835Cpr : r);
}
}  // namespace

int32_t home_phase_from_stall(int32_t stall_counts) {
  return wrap_phase(static_cast<int64_t>(stall_counts) + kMt6835Cpr / 2);
}

int32_t home_counts_from_stall(int32_t stall_counts, int32_t home_phase) {
  const int64_t aim = static_cast<int64_t>(stall_counts) + kMt6835Cpr / 2;
  // candidate in the same period as `aim`, then the neighbour that is closer
  int64_t c = aim - wrap_phase(aim) + wrap_phase(home_phase);
  if (c - aim > kMt6835Cpr / 2) c -= kMt6835Cpr;
  else if (aim - c > kMt6835Cpr / 2) c += kMt6835Cpr;
  return static_cast<int32_t>(c);
}

}  // namespace mcore
