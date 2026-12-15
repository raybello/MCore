// Interlock checks and the firmware model of the WET hardware logic (FW-IO-R08..R11, R13, R16).
// Every function here is a *pre-check*: the firmware refuses before it commands, so the host gets a clear code.
// The hardware blocks (ELC-IOB HB1-HB8) enforce the same conditions independently; design.md §5 maps them.
// Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

#include "errors.h"
#include "hal.h"

namespace iob {

enum class Station : uint8_t { CTS = 0, WET = 1 };
enum class WetLine : uint8_t { OX, IOD, ACE, IPA, DI, COUNT };      // dispense pilots V12, V13, V14, V15, V23
enum class Stream : uint8_t { NONE, OX, IOD, SOL, AQ };             // drains V17, V18, V24, V25

const char* line_name(WetLine l);
const char* stream_name(Stream s);
bool parse_line(const char* s, WetLine& out);
bool parse_stream(const char* s, Stream& out);
inline bool is_solvent(WetLine l) { return l == WetLine::ACE || l == WetLine::IPA; }
Ch line_valve(WetLine l);
Ch drain_valve(Stream s);   // Ch::COUNT for NONE
Ch drain_reed(Stream s);
Ch waste_level(Stream s);
// Which drain a line's pilot air comes from (WET-BNC 4.2): OX->OX, IOD->IOD, ACE/IPA->SOL, DI->any.
Stream line_drain(WetLine l);

struct View {
  const bool* din;
  const HwStatus* st;
  bool in(Ch c) const { return din[static_cast<int>(c)]; }
  bool rb() const { return st->valid; }   // hardware read-back available (MCORE-222)
};

// SF-09, SF-04, HB1 (+ WET PERMIT, HB6 and the 30 s purge for the WET spindle).
Status check_spin_start(Station s, const View& v, bool airflow_holdoff);
// SF-04, HB2: the firmware asks for the unlock only with its own zero speed (tach and FG quiet 0.5 s, EN off 0.5 s:
// `fw_zero`) and, when the read-back exists, HB2 ZERO as well; HB2 decides either way.
Status check_lid_unlock(Station s, const View& v, float rpm_meas, bool en_cmd, bool fw_zero);
// Chuck release (V8 / V11 energise = release) while the spindle turns.
Status check_chuck_release(Station s, float rpm_meas, bool en_cmd);

// Firmware mirror of HB4/HB5 (AQX/SLV latches and the DI-flow timer). The hardware bits win: a request is
// refused if the model OR the read-back says it is unsafe; a disagreement longer than kMismatchMs is a fault.
class WetModel {
 public:
  static constexpr uint32_t kDiTimerMs = 24000;   // HB5 nominal (21.6-26.4 s, ELC-IOB calc / WET-BNC E1a)
  static constexpr uint32_t kMismatchMs = 3000;   // > the timer tolerance (2.4 s)
  void power_up() { aqx_ = slv_ = true; di_ms_ = 0; }
  // dout = commanded outputs; ec_ok = the firmware EC-OK output to HB5.
  void update(const View& v, const bool* dout, bool ec_ok, uint32_t dt_ms);
  bool aqx() const { return aqx_; }
  bool slv() const { return slv_; }
  uint32_t di_ms() const { return di_ms_; }

 private:
  bool aqx_ = true, slv_ = true;
  uint32_t di_ms_ = 0;
};

// HB4: may this drain be selected now?
Status check_drain(Stream s, const View& v, const WetModel& m);
// HB7 + lid/shutter/permit/drain rules: may this line be dispensed now? `selected` = the drain the firmware has
// selected; `shutter_closed` from the WET shutter actuator.
Status check_dispense(WetLine l, const View& v, Stream selected, bool di_quality_ok);

// EC-OK rule for HB5 (ELC-IOB Q1, PM approved): temperature-compensated resistivity >= 1.2 MOhm cm for 5 s with
// the AQ drain open.
class EcRule {
 public:
  static constexpr float kRhoMin = 1.2f;    // MOhm cm (WET-BNC-R04 end-point, ELC-IOB Q1)
  static constexpr uint32_t kHoldMs = 5000;
  static float rho25(float ec_us_cm, float temp_c);   // MOhm cm at 25 degC, 2 %/K linear compensation
  bool update(float ec_us_cm, float temp_c, bool sensor_ok, bool aq_drain_open, uint32_t dt_ms);
  bool ok() const { return ok_; }
  float last_rho() const { return rho_; }

 private:
  uint32_t held_ = 0;
  bool ok_ = false;
  float rho_ = 0;
};

// ATC open (ARM-ATC R16): host permit AND (dock SEATED or the named rack slot PRESENT).
Status check_atc_open(bool permit, int rack_slot, const View& v, uint8_t dock_state);
// Dock rails only on SEATED (ICD-02 §2.9, SW-ORC-R08).
Status check_dock_rails(uint8_t dock_state, bool dock_ok);

}  // namespace iob
