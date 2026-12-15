// FW-IO error and fault codes (ICD-06 §6.3 common codes + the codes this unit adds, design.md §4.3).
// Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

namespace iob {

enum class Err : uint8_t {
  OK = 0,
  // ICD-06 §6.3 common codes
  E_BADREQ, E_PATH, E_RANGE, E_INTERLOCK, E_BUSY, E_OVERTEMP_HW, E_OVERTEMP_SW, E_NOVAC, E_WATCHDOG, E_SAFETY, E_LID,
  // WET-BNC design §6 / R22
  E_NOTCLEAN, E_NODRAIN, E_DI_QUALITY,
  // added by FW-IO (PGM-REQ change, design.md Q3)
  E_HWMISMATCH,   // a hardware safety block's read-back disagrees with the command or the firmware model
  E_OVERSPEED_HW, // HB6 solvent overspeed latch tripped
  E_SENSOR,       // RTD/I2C sensor open, short or not answering
  E_NOTSEATED,    // PRS dock not SEATED (ICD-02 §2.9)
  E_NOTPRESENT,   // ARM-ATC open refused: no SEATED/PRESENT (ARM-ATC R16)
  E_FEEDER,       // RS-485 feeder timeout / exception
  E_STALL,        // drive enabled, no tach
  COUNT
};

inline const char* err_name(Err e) {
  static const char* const n[] = {"OK", "E_BADREQ", "E_PATH", "E_RANGE", "E_INTERLOCK", "E_BUSY", "E_OVERTEMP_HW",
                                  "E_OVERTEMP_SW", "E_NOVAC", "E_WATCHDOG", "E_SAFETY", "E_LID", "E_NOTCLEAN",
                                  "E_NODRAIN", "E_DI_QUALITY", "E_HWMISMATCH", "E_OVERSPEED_HW", "E_SENSOR",
                                  "E_NOTSEATED", "E_NOTPRESENT", "E_FEEDER", "E_STALL"};
  static_assert(sizeof(n) / sizeof(n[0]) == static_cast<int>(Err::COUNT), "err_name table");
  return n[static_cast<int>(e)];
}

// A refusal or fault: code + short reason (static string, no allocation).
struct Status {
  Err code = Err::OK;
  const char* msg = "";
  bool ok() const { return code == Err::OK; }
  static Status Ok() { return {}; }
};
inline Status fail(Err e, const char* m) { return Status{e, m}; }

}  // namespace iob
