// FW-MOT design skeleton (interface only). Requirements: FW-MOT-R05, R06, R16.
#pragma once
#include <cstdint>

// ---- Safety (R05, calc C8) ----------------------------------------------------------
// Enable input: Rev B GPIO26 (opto from ELC-PWR safety-OK); Rev A optional adapter on the same pin (Q1).
// A falling edge raises a GPIO IRQ armed on both cores: STBY (GPIO18) low and all 12 PWM compares to 0.
// The core-1 servo pass also polls the pin (backup, <= 33 us). Re-enable only by M17 after the input is high.
class SafetyMonitor {
 public:
  enum class Fault : uint16_t {
    None = 0, EnableLost = 1, EncoderCrc = 10, EncoderWeakField = 11, FollowingError = 12,
    ForceLimit = 20, SoftLimit = 30, CalibrationMissing = 40, VmUndervoltage = 50  // Rev B GPIO28
  };
  void init(int enable_pin, int fault_out_pin /* Rev B GPIO27, -1 on Rev A */);
  bool outputs_allowed() const;      // checked by every servo pass
  void latch(Fault f);               // from any core; ISR-safe
  bool clear();                      // M17; false if the enable input is still low
  Fault active() const;
  // Core 0: emits `!F code=<n> msg=<text>` once per latched fault (queued <= 1 ms after the edge).
  void service_core0();
};

// ---- Telemetry (R06, calc C7) ---------------------------------------------------------
// Core 1 publishes a snapshot every servo pass under a sequence counter (no lock held by core 1);
// a core-0 timer at the stream rate copies a consistent snapshot and prints one `#T ...` line.
struct TelemetrySnapshot {
  uint32_t seq;
  uint32_t t_us;
  float pos[3];        // stage axes: x, y, z (A) or x, y, theta_deg (B)
  float err_um[3];     // following error
  float force_mN;      // A only, NaN when force control is off
};

class TelemetryStreamer {
 public:
  enum Field : uint8_t { P = 1, F = 2, E = 4 };
  bool start(float rate_hz, uint8_t fields);  // M110 R.. [P F E]; rate 1..1000 Hz
  void stop();                                // M111
  void publish_core1(const TelemetrySnapshot& s);
  void service_core0();                       // prints when due; never inside a reply
};
