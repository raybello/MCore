// FW-MOT (MCORE-52) · MIT. Fault texts for `!F code=<n> msg=<text>` (ICD-06 §6.2).
#include "faults.h"

namespace mcore {

const char* fault_text(Fault f) {
  switch (f) {
    case Fault::None: return "none";
    case Fault::EnableLost: return "enable lost";
    case Fault::EncoderCrc: return "encoder crc";
    case Fault::EncoderWeakField: return "encoder weak field";
    case Fault::FollowingError: return "following error";
    case Fault::ForceLimit: return "force limit";
    case Fault::SoftLimit: return "soft limit";
    case Fault::CalibrationMissing: return "calibration missing";
    case Fault::VmUndervoltage: return "vm undervoltage";
  }
  return "unknown";
}

}  // namespace mcore
