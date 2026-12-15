// Plane: MCORE-53 (FW-IO). See interlock.h.
#include "interlock.h"

#include <math.h>
#include <string.h>

namespace iob {

static const char* const kLine[] = {"OX", "IOD", "ACE", "IPA", "DI"};
static const char* const kStream[] = {"none", "OX", "IOD", "SOL", "AQ"};

const char* line_name(WetLine l) { return kLine[static_cast<int>(l)]; }
const char* stream_name(Stream s) { return kStream[static_cast<int>(s)]; }

bool parse_line(const char* s, WetLine& out) {
  for (int i = 0; s && i < static_cast<int>(WetLine::COUNT); ++i)
    if (strcmp(s, kLine[i]) == 0) { out = static_cast<WetLine>(i); return true; }
  return false;
}

bool parse_stream(const char* s, Stream& out) {
  for (int i = 0; s && i < 5; ++i)
    if (strcmp(s, kStream[i]) == 0) { out = static_cast<Stream>(i); return true; }
  return false;
}

Ch line_valve(WetLine l) {
  switch (l) {
    case WetLine::OX: return Ch::V12_disp_OX;
    case WetLine::IOD: return Ch::V13_disp_IOD;
    case WetLine::ACE: return Ch::V14_disp_ACE;
    case WetLine::IPA: return Ch::V15_disp_IPA;
    default: return Ch::V23_disp_DI;
  }
}

Ch drain_valve(Stream s) {
  switch (s) {
    case Stream::OX: return Ch::V17_drain_OX;
    case Stream::IOD: return Ch::V18_drain_IOD;
    case Stream::SOL: return Ch::V24_drain_SOL;
    case Stream::AQ: return Ch::V25_drain_AQ;
    default: return Ch::COUNT;
  }
}

Ch drain_reed(Stream s) {
  switch (s) {
    case Stream::OX: return Ch::drain_OX_open;
    case Stream::IOD: return Ch::drain_IOD_open;
    case Stream::SOL: return Ch::drain_SOL_open;
    case Stream::AQ: return Ch::drain_AQ_open;
    default: return Ch::COUNT;
  }
}

Ch waste_level(Stream s) {
  switch (s) {
    case Stream::OX: return Ch::level_OX;
    case Stream::IOD: return Ch::level_IOD;
    case Stream::SOL: return Ch::level_SOL;
    case Stream::AQ: return Ch::level_AQ;
    default: return Ch::COUNT;
  }
}

Stream line_drain(WetLine l) {
  switch (l) {
    case WetLine::OX: return Stream::OX;
    case WetLine::IOD: return Stream::IOD;
    case WetLine::ACE:
    case WetLine::IPA: return Stream::SOL;
    default: return Stream::NONE;  // DI: any open drain
  }
}

Status check_spin_start(Station s, const View& v, bool airflow_holdoff) {
  if (!v.in(Ch::main_ok)) return fail(Err::E_SAFETY, "MAIN safety relay off");
  if (s == Station::CTS) {
    if (!v.in(Ch::cts_vac_ok)) return fail(Err::E_NOVAC, "CTS chuck vacuum switch open");
    if (!v.in(Ch::cts_lid_closed)) return fail(Err::E_INTERLOCK, "CTS lid not closed");
    if (!v.in(Ch::cts_lock_bolt)) return fail(Err::E_INTERLOCK, "CTS lid not locked");
    if (!v.in(Ch::cts_chain)) return fail(Err::E_INTERLOCK, "CTS drive chain open");
    return Status::Ok();
  }
  if (!v.in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off");
  if (airflow_holdoff) return fail(Err::E_INTERLOCK, "30 s purge after airflow loss");
  if (v.rb() && v.st->overspeed_trip) return fail(Err::E_OVERSPEED_HW, "solvent overspeed latch set");
  if (!v.in(Ch::wet_vac_ok)) return fail(Err::E_NOVAC, "WET chuck vacuum switch open");
  if (!v.in(Ch::wet_lid_closed)) return fail(Err::E_INTERLOCK, "WET lid not closed");
  if (!v.in(Ch::wet_lock_pin)) return fail(Err::E_INTERLOCK, "WET lid not locked");
  if (!v.in(Ch::wet_chain)) return fail(Err::E_INTERLOCK, "WET drive chain open");
  return Status::Ok();
}

Status check_lid_unlock(Station s, const View& v, float rpm_meas, bool en_cmd, bool fw_zero) {
  if (en_cmd) return fail(Err::E_INTERLOCK, "drive enabled");
  if (rpm_meas > 0.5f) return fail(Err::E_INTERLOCK, "spindle turning");
  if (!fw_zero) return fail(Err::E_INTERLOCK, "zero speed not yet held 0.5 s");
  if (v.rb()) {
    bool zero = s == Station::CTS ? v.st->zero_cts : v.st->zero_wet;
    if (!zero) return fail(Err::E_INTERLOCK, "hardware zero-speed not yet true");
  }
  return Status::Ok();
}

Status check_chuck_release(Station, float rpm_meas, bool en_cmd) {
  if (en_cmd || rpm_meas > 0.5f) return fail(Err::E_INTERLOCK, "spindle turning: chuck stays on vacuum");
  return Status::Ok();
}

void WetModel::update(const View& v, const bool* dout, bool ec_ok, uint32_t dt_ms) {
  if (v.in(Ch::drain_OX_open) || v.in(Ch::drain_IOD_open)) aqx_ = true;
  if (v.in(Ch::drain_SOL_open)) slv_ = true;
  bool flowing = dout[static_cast<int>(Ch::V23_disp_DI)] && v.in(Ch::drain_AQ_open);
  di_ms_ = flowing ? di_ms_ + dt_ms : 0;
  if (di_ms_ >= kDiTimerMs) {
    slv_ = false;
    if (ec_ok) aqx_ = false;
  }
}

Status check_drain(Stream s, const View& v, const WetModel& m) {
  if (s == Stream::NONE) return Status::Ok();
  if (!v.in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off");
  if (v.in(waste_level(s))) return fail(Err::E_NODRAIN, "waste bottle full");
  bool slv = m.slv() || (v.rb() && v.st->slv), aqx = m.aqx() || (v.rb() && v.st->aqx);
  if ((s == Stream::OX || s == Stream::IOD) && slv) return fail(Err::E_NOTCLEAN, "SLV set: solvent residue, rinse first");
  if (s == Stream::SOL) {
    if (aqx) return fail(Err::E_NOTCLEAN, "AQX set: oxidiser/iodide residue, rinse first");
    if (!v.in(Ch::sbx_flow)) return fail(Err::E_NODRAIN, "bowl flow switch S-BX open");
  }
  return Status::Ok();
}

Status check_dispense(WetLine l, const View& v, Stream selected, bool di_quality_ok) {
  if (!v.in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off");
  if (!v.in(Ch::wet_lid_closed)) return fail(Err::E_INTERLOCK, "WET lid not closed");
  if (!v.in(Ch::shutter_closed)) return fail(Err::E_INTERLOCK, "WET shutter not closed");
  if (v.in(Ch::bowl_level_high)) return fail(Err::E_INTERLOCK, "bowl level high");
  if (!di_quality_ok) return fail(Err::E_DI_QUALITY, "DI inlet check failed or not run");
  Stream need = line_drain(l);
  if (need == Stream::NONE) {
    if (selected == Stream::NONE || !v.in(drain_reed(selected))) return fail(Err::E_NODRAIN, "no drain open");
    return Status::Ok();
  }
  if (selected != need || !v.in(drain_reed(need))) return fail(Err::E_NODRAIN, "the line's drain is not open");
  if (is_solvent(l)) {
    if (!v.in(Ch::sbx_flow)) return fail(Err::E_NODRAIN, "bowl flow switch S-BX open");
    if (v.rb() && v.st->limiter_tripped) return fail(Err::E_INTERLOCK, "solvent dispense limiter tripped");
  }
  return Status::Ok();
}

float EcRule::rho25(float ec_us_cm, float temp_c) {
  float ec25 = ec_us_cm / (1.0f + 0.02f * (temp_c - 25.0f));
  if (!(ec25 > 1e-4f)) return 1e4f;
  return 1.0f / ec25;  // 1 / (uS/cm) = MOhm cm
}

bool EcRule::update(float ec_us_cm, float temp_c, bool sensor_ok, bool aq_drain_open, uint32_t dt_ms) {
  rho_ = sensor_ok ? rho25(ec_us_cm, temp_c) : 0.0f;
  bool good = sensor_ok && aq_drain_open && rho_ >= kRhoMin;
  held_ = good ? held_ + dt_ms : 0;
  ok_ = held_ >= kHoldMs;
  return ok_;
}

Status check_atc_open(bool permit, int rack_slot, const View& v, uint8_t dock_state) {
  if (!permit) return fail(Err::E_NOTPRESENT, "no host permit");
  if (rack_slot == 0) {
    if (dock_state != 1) return fail(Err::E_NOTPRESENT, "dock not SEATED");
    return Status::Ok();
  }
  static const Ch kRck[] = {Ch::rck_present_1, Ch::rck_present_2, Ch::rck_present_3, Ch::rck_present_4,
                            Ch::rck_present_5};
  if (rack_slot < 1 || rack_slot > 5) return fail(Err::E_RANGE, "rack slot 1..5");
  if (!v.in(kRck[rack_slot - 1])) return fail(Err::E_NOTPRESENT, "rack slot not PRESENT");
  return Status::Ok();
}

Status check_dock_rails(uint8_t dock_state, bool dock_ok) {
  if (!dock_ok) return fail(Err::E_SENSOR, "dock Hall not answering");
  if (dock_state != 1) return fail(Err::E_NOTSEATED, "dock not SEATED");
  return Status::Ok();
}

}  // namespace iob
