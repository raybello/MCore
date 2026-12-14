// FW-MOT (MCORE-52) · MIT; upstream parts see vendor/LICENSE-upstream. ICD-06 §6.2 MCore additions (FW-MOT-R16).
// * McodeHandler parses and validates M100–M128 per ICD-06 and calls a board backend; it owns the reply format
//   (one reply per command: optional report lines, then `ok`, or a single `error: …`). Host-tested with a fake
//   backend; the firmware backend is McoreRobot.
// * Async line formatting: `#T …` telemetry and `!F code=<n> msg=<text>` faults.
#pragma once
#include <cstdint>
#include <string>

#include "command_parser/command_parser.h"
#include "faults.h"
#include "force_loop.h"

namespace mcore {

enum class Board : uint8_t { A, B };

// Telemetry field mask (`M110 … P F E`)
enum TelemetryField : uint8_t { kFieldPos = 1, kFieldForce = 2, kFieldErr = 4 };

struct TelemetrySample {
  uint32_t t_us = 0;
  float pos[3] = {0, 0, 0};  // A: x y z [mm] · B: x y [mm], theta [deg]
  float err_um[3] = {0, 0, 0};  // following error; B: index 2 = theta error [deg]
  float force_mN = 0.0f;     // A only
  bool force_valid = false;
};

// `#T t=… x=… y=… z=|a=… f=… ex=… ey=… ez=|ea=…` with only the selected fields; ends in "\n". Returns length.
int format_telemetry(char* buf, int size, Board board, uint8_t fields, const TelemetrySample& s);
std::string format_fault(Fault f);  // "!F code=<n> msg=<text>\n"

// Backend actions. Each returns "" for success (or report lines ending in "\n"), a string starting with "error:"
// (without trailing newline) for a refusal, or exactly "busy" when the planner must drain first (host retries).
class IMcoreBackend {
 public:
  virtual ~IMcoreBackend() = default;
  virtual std::string force_enable(const ForceSetpoint& sp) = 0;                  // M100
  virtual std::string force_disable() = 0;                                        // M101
  virtual std::string telemetry_start(float rate_hz, uint8_t fields) = 0;         // M110
  virtual std::string telemetry_stop() = 0;                                       // M111
  virtual std::string lut_begin(int axis) = 0;                                    // M120 J B
  virtual std::string lut_add(int axis, float raw_mm, float true_mm) = 0;         // M120 J P Q
  virtual std::string lut_commit(int axis, bool save, uint32_t serial, float t0_c, uint32_t date) = 0;  // M120 J C
  virtual std::string lut_report(int axis) = 0;                                   // M120 J
  virtual std::string status_report() = 0;                                        // M121
  virtual std::string raw_position(int axis, int samples) = 0;                    // M122
  virtual std::string home_phase(int axis, bool commission) = 0;                  // M123
  virtual std::string theta_attach(bool attach) = 0;                              // M124
  virtual std::string workspace_yaw(bool set, float yaw_deg, bool save) = 0;      // M125
  // M126: NaN = keep. B: x_min x_max y_min y_max [mm]; A: guard lo hi [deg] in v[0], v[1].
  virtual std::string soft_limits(bool set, const float v[4], bool save) = 0;
  virtual std::string amplitude(int joint, bool set, float a, bool save) = 0;     // M127
  // M128: NaN = keep; d < 0 = keep
  virtual std::string coarse_params(bool set, float k, float w_um, int d, bool save) = 0;
};

class McodeHandler {
 public:
  McodeHandler(Board board, IMcoreBackend& backend) : board_(board), be_(backend) {}
  // True for M100–M128 codes this firmware defines (M100, M101, M110, M111, M120–M128).
  static bool is_mcore_code(const std::string& cmd);
  // Full reply including the trailing "ok\n" or "error: …\n".
  std::string handle(const GCodeCommand& cmd);

 private:
  std::string run(const GCodeCommand& cmd);
  Board board_;
  IMcoreBackend& be_;
};

}  // namespace mcore
