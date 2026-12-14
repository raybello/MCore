// FW-MOT (MCORE-52) · MCore additions to the Open Micro-Manipulator firmware. MIT licence (ADR-0007); upstream
// parts: see ../../../vendor/LICENSE-upstream. Fault codes of ICD-06 §6.2 (FW-MOT-R05, R09, R11, R12, R14).
#pragma once
#include <cstdint>

namespace mcore {

enum class Fault : uint16_t {
  None = 0,
  EnableLost = 1,           // safety-enable input low (GPIO26)
  EncoderCrc = 10,          // 3 consecutive CRC errors on a linear encoder
  EncoderWeakField = 11,    // 3 consecutive WEAKFIELD samples
  FollowingError = 12,      // coarse loop correction beyond its limit
  ForceLimit = 20,          // |F| > M100 L or |dz| > 0.5 mm
  SoftLimit = 30,           // a target crossed a soft limit while running (force loop)
  CalibrationMissing = 40,  // motion needs a calibration that is missing or corrupt
  VmUndervoltage = 50,      // Rev B only, GPIO28 sense
};

const char* fault_text(Fault f);

}  // namespace mcore
