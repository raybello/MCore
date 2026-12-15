// Plane: MCORE-53 (FW-IO). See sim_hal.h. Plant numbers: design.md §6 and calcs/fw_io_calcs.out.md.
#include "sim_hal.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "modbus.h"

namespace iob {

namespace {
inline int I(Ch c) { return static_cast<int>(c); }
int find(const char* name) {
  for (int c = 0; c < kNumCh; ++c)
    if (strcmp(kChannels[c].name, name) == 0) return c;
  return -1;
}
// Healthy defaults of the field inputs (contacts closed = healthy, leaks / levels / detectors off).
const char* const kTrueAtStart[] = {
    "arm_stop", "main_ok", "wet_permit", "heat_ok", "fault_mcb_a", "fault_mcb_b", "fault_mcb_c", "fault_arm",
    "estop_front", "estop_wet", "door_L", "door_R", "door_wet", "guard_lock_L", "guard_lock_R", "airflow",
    "cts_vac_ok", "wet_vac_ok", "sbx_flow", "wio_carrier_seated", "wio_bar_parked", "arm_power",
};
// Inputs computed by the plant every ms (they can still be forced).
}  // namespace

SimHal::SimHal() {
  memset(forced_, -1, sizeof forced_);
  for (const char* n : kTrueAtStart) din_[find(n)] = true;
  // AIP: 1-5 V sensors. Vacuum -70 kPa (ICD-07) on the chuck sensors, air 500 kPa, pot 30 kPa.
  auto vac = [](double kpa) { return static_cast<float>(1.0 + 4.0 * kpa / -101.3); };
  for (Ch c : {Ch::S1_vac_supply, Ch::S3_prs_chuck, Ch::S4_nozzle, Ch::S5_paddle, Ch::S6_prealign, Ch::S7_coater, Ch::S8_wet_chuck})
    ain_v_[I(c)] = vac(-70.0);
  ain_v_[I(Ch::S2_air_supply)] = 1.0f + 4.0f * 500.0f / 1000.0f;
  ain_v_[I(Ch::S9_wet_pot)] = 1.0f + 4.0f * 30.0f / 100.0f;
  ain_v_[I(Ch::dock_id)] = 3.3f;
  ain_v_[I(Ch::atc_id)] = 3.3f;
  i2c_.ok_wet_dp = i2c_.ok_cell_dp = i2c_.ok_ec = i2c_.ok_env = i2c_.ok_dock = true;
  i2c_.wet_dp_pa = 15.0f;
  i2c_.env_t1_c = i2c_.env_t2_c = i2c_.env_t3_c = 22.0f;
  i2c_.env_rh_pct = 45.0f;
  for (int a = 1; a <= 3; ++a) feeder_regs_[a][5] = static_cast<uint16_t>(0x0400 + a);  // id/pitch 4 mm
}

bool SimHal::force_input(const char* name, bool v) {
  int c = find(name);
  if (c < 0) return false;
  forced_[c] = v ? 1 : 0;
  return true;
}

bool SimHal::release_input(const char* name) {
  int c = find(name);
  if (c < 0) return false;
  forced_[c] = -1;
  return true;
}

void SimHal::read_inputs(bool* din, HwStatus& st) {
  for (int c = 0; c < kNumCh; ++c) din[c] = forced_[c] >= 0 ? forced_[c] != 0 : din_[c];
  st = hw_;
}

void SimHal::write_outputs(const bool* dout) { memcpy(dout_, dout, sizeof dout_); }

float SimHal::tach_hz(Ch ch) {
  if (ch == Ch::cts_tach || ch == Ch::wet_tach) {
    const SpinPlant& p = spin_[ch == Ch::wet_tach];
    if (p.belt_broken) return 0;
    return p.rpm > 1.0 ? static_cast<float>(p.rpm * 35.0 / 60.0) : 0.0f;
  }
  if (ch == Ch::cts_fg || ch == Ch::wet_fg) {
    const SpinPlant& p = spin_[ch == Ch::wet_fg];
    double motor = p.belt_broken ? (pwm_[I(ch == Ch::wet_fg ? Ch::wet_pwm : Ch::cts_pwm)] * 4000.0) : p.rpm / 2.0;
    return motor > 1 ? static_cast<float>(motor * 4.0 / 60.0) : 0.0f;  // 4 pole pairs (UNVERIFIED)
  }
  if (ch == Ch::ffu_tach_1 || ch == Ch::ffu_tach_2) return pwm_[I(Ch::ffu_pwm_1)] > 0.05f ? pwm_[I(Ch::ffu_pwm_1)] * 100.0f : 0.0f;
  return 0;
}

bool SimHal::rtd_c(Ch ch, float& c) {
  if (ch == Ch::wet_pt1000) { c = 25.0f; return true; }
  int h = ch == Ch::heater0_rtd ? 0 : ch == Ch::heater1_rtd ? 1 : ch == Ch::heater2_rtd ? 2 : -1;
  if (h < 0) return false;
  if (h == 1 && forced_[I(Ch::heater1_rtd)] == 0) return false;  // RTD open (force heater1_rtd false)
  c = static_cast<float>(heat_c_[h]);
  return true;
}

void SimHal::pulse_latch_reset() {
  for (int h = 0; h < 3; ++h)
    if (heat_c_[h] < ot_trip_c_) ot_latch_[h] = false;
  if (spin_[1].rpm < 1) hw_.overspeed_trip = false;
}

void SimHal::rs485_send(const uint8_t* p, int n) {
  rx_.clear();
  if (n < 8 || modbus_crc16(p, n - 2) != (p[n - 2] | p[n - 1] << 8)) return;
  uint8_t a = p[0], fn = p[1];
  if (a > 6 || !feeder_online_[a]) return;  // no answer
  uint16_t reg = static_cast<uint16_t>(p[2] << 8 | p[3]), v = static_cast<uint16_t>(p[4] << 8 | p[5]);
  uint8_t r[32];
  int k = 0;
  r[k++] = a;
  if (fn == 0x03 && reg + v <= 6) {
    r[k++] = 3;
    r[k++] = static_cast<uint8_t>(2 * v);
    for (int i = 0; i < v; ++i) { r[k++] = feeder_regs_[a][reg + i] >> 8; r[k++] = feeder_regs_[a][reg + i] & 0xFF; }
  } else if (fn == 0x06 && reg < 6 && reg != 0) {
    feeder_regs_[a][reg] = v;
    if (reg == 1) {  // advance: count up, status bit 0 = done
      uint32_t cnt = (static_cast<uint32_t>(feeder_regs_[a][3]) << 16 | feeder_regs_[a][4]) + v;
      feeder_regs_[a][3] = cnt >> 16;
      feeder_regs_[a][4] = cnt & 0xFFFF;
      feeder_regs_[a][0] = 1;
    }
    memcpy(r, p, 6);
    k = 6;
  } else {
    r[k++] = static_cast<uint8_t>(fn | 0x80);
    r[k++] = 2;  // illegal data address
  }
  uint16_t c = modbus_crc16(r, k);
  r[k++] = c & 0xFF;
  r[k++] = c >> 8;
  rx_.assign(r, r + k);
  rx_ready_ms_ = t_ms_ + 3;  // 8 bytes at 115200 = 0.76 ms + feeder turnaround
}

int SimHal::rs485_recv(uint8_t* p, int cap) {
  if (rx_.empty() || t_ms_ < rx_ready_ms_) return 0;
  int n = static_cast<int>(rx_.size()) < cap ? static_cast<int>(rx_.size()) : cap;
  memcpy(p, rx_.data(), n);
  rx_.erase(rx_.begin(), rx_.begin() + n);
  return n;
}

void SimHal::spin_plant(int s) {
  SpinPlant& p = spin_[s];
  bool chain = s == 0 ? (eff(Ch::cts_vac_ok) && eff(Ch::cts_lid_closed) && eff(Ch::cts_lock_bolt))
                      : (eff(Ch::wet_vac_ok) && eff(Ch::wet_lid_closed) && eff(Ch::wet_lock_pin) && eff(Ch::wet_permit));
  if (forced_[I(s ? Ch::wet_chain : Ch::cts_chain)] < 0) din_[I(s ? Ch::wet_chain : Ch::cts_chain)] = chain;
  chain = forced_[I(s ? Ch::wet_chain : Ch::cts_chain)] >= 0 ? forced_[I(s ? Ch::wet_chain : Ch::cts_chain)] != 0 : chain;
  // HB1: EN reaches the driver only through the chain (and the HB6 latch for WET) and the MCU EN; MAIN cuts power.
  bool en = dout_[I(s ? Ch::wet_en : Ch::cts_en)] && chain && eff(Ch::main_ok) && hw_.wd_ok && !(s == 1 && hw_.overspeed_trip);
  (s ? hw_.drive_en_wet : hw_.drive_en_cts) = en;
  double dt = 1e-3;
  double target = en ? pwm_[I(s ? Ch::wet_pwm : Ch::cts_pwm)] * 8000.0 : 0.0;
  double tau = en ? 0.25 : (dout_[I(s ? Ch::wet_brk : Ch::cts_brk)] ? 0.05 : 0.30);  // coast 0.74 s to stop (CTS-SPN C8)
  p.rpm += (target - p.rpm) * dt / tau;
  if (!en) p.rpm -= 300.0 * dt;  // bearing + seal friction: the tail of the coast ends (CTS-SPN C8: 0.74 s from 6000)
  if (!en && p.rpm < 2) p.rpm = 0;
  double rev_before = floor(p.pos);
  p.pos += p.rpm / 60.0 * dt;
  if (floor(p.pos) != rev_before) ++p.index;
  // HB2: ZERO = tach quiet 0.5 s AND FG quiet 0.5 s AND EN off >= 0.5 s
  bool quiet = tach_hz(s ? Ch::wet_tach : Ch::cts_tach) < 0.5f && tach_hz(s ? Ch::wet_fg : Ch::cts_fg) < 0.5f;
  p.quiet_ms = quiet ? p.quiet_ms + 1 : 0;
  p.en_off_ms = en ? 0 : p.en_off_ms + 1;
  (s ? hw_.zero_wet : hw_.zero_cts) = p.quiet_ms >= 500 && p.en_off_ms >= 500;
}

void SimHal::lid_plant(Lid& l, bool energised_open, int lock_coil, double travel_s) {
  // lock: the coil retracts the bolt only with HB2 ZERO (FET A) AND the MCU request (FET B)
  if (lock_coil >= 0) l.bolt = !(lock_coil != 0);
  bool can_move = lock_coil < 0 || !l.bolt || l.pos > 0.05;
  double target = energised_open ? 1.0 : 0.0;
  if (can_move || target < l.pos) {
    double step = 1e-3 / travel_s;
    l.pos = l.pos < target ? fmin(target, l.pos + step) : fmax(target, l.pos - step);
  }
}

void SimHal::step_ms() {
  ++t_ms_;
  // HB8: WD_OK drops when the firmware has not kicked for 1.6 s (TPS3431 UNVERIFIED) or by injection.
  hw_.wd_ok = !wd_fault_ && (t_ms_ - wd_kick_ms_) < 1600;
  bool gate = hw_.wd_ok;
  for (int s = 0; s < 2; ++s) spin_plant(s);
  // lids
  bool cts_coil = gate && dout_[I(Ch::cts_lock)] && hw_.zero_cts;
  bool wet_coil = gate && dout_[I(Ch::wet_lock_V26)] && hw_.zero_wet;
  lid_plant(cts_lid_, gate && dout_[I(Ch::V20_cts_lid)], cts_coil, 1.1);
  lid_plant(wet_lid_, gate && dout_[I(Ch::V27_wet_lid)], wet_coil, 1.1);
  lid_plant(cur_lid_, !(gate && dout_[I(Ch::V21_cur_lid)]), -1, 1.0);  // CUR: de-energised = OPEN
  lid_plant(shutter_, gate && dout_[I(Ch::V22_wet_shutter)], -1, 0.5);
  auto set = [&](Ch c, bool v) { if (forced_[I(c)] < 0) din_[I(c)] = v; };
  set(Ch::cts_lid_closed, cts_lid_.pos < 0.02);
  set(Ch::cts_lock_bolt, cts_lid_.bolt);
  set(Ch::wet_lid_closed, wet_lid_.pos < 0.02);
  set(Ch::wet_lock_pin, wet_lid_.bolt);
  set(Ch::cur_lid_closed, cur_lid_.pos < 0.02);
  set(Ch::cur_lid_open, cur_lid_.pos > 0.98);
  set(Ch::shutter_closed, shutter_.pos < 0.02);
  set(Ch::shutter_open, shutter_.pos > 0.98);
  // chucks: energise = release (V8, V11)
  set(Ch::cts_vac_ok, !(gate && dout_[I(Ch::V8_coater_chuck)]) && ain_v_[I(Ch::S1_vac_supply)] > 1.5f);
  set(Ch::wet_vac_ok, !(gate && dout_[I(Ch::V11_wet_chuck)]) && ain_v_[I(Ch::S1_vac_supply)] > 1.5f);
  // heaters + HB3 (SF-08 comparator on its own sensor, latched)
  heat_rail_ = eff(Ch::heat_ok) && eff(Ch::main_ok);
  for (int h = 0; h < 3; ++h) {
    Ch ssr = h == 0 ? Ch::heater0_ssr : h == 1 ? Ch::heater1_ssr : Ch::heater2_ssr;
    Ch ot = h == 0 ? Ch::heater0_ot : h == 1 ? Ch::heater1_ot : Ch::heater2_ot;
    if (h == 1) {
      bool on = gate && dout_[I(ssr)] && !ot_latch_[h] && heat_rail_;
      double fans = (dout_[I(Ch::cur_blower_1)] ? 1.0 : 0.0) * 2.0;  // fan-assisted cool-down (CUR-HOT T4)
      double g = cur_g_ * (1.0 + fans) * (cur_lid_.pos > 0.5 ? 1.6 : 1.0);
      heat_c_[h] += ((on ? cur_p_ : 0.0) - g * (heat_c_[h] - amb_)) * 1e-3 / cur_c_;
      if (heat_c_[h] >= ot_trip_c_) ot_latch_[h] = true;
    }
    set(ot, ot_latch_[h]);
  }
  // ---- WET hardware: rail, HB4 decoder + enables, HB5 latches, HB6 overspeed, HB7 limiter
  bool rail = eff(Ch::wet_permit) && gate;
  bool lvl[4] = {eff(Ch::level_OX), eff(Ch::level_IOD), eff(Ch::level_SOL), eff(Ch::level_AQ)};
  Ch dv[4] = {Ch::V17_drain_OX, Ch::V18_drain_IOD, Ch::V24_drain_SOL, Ch::V25_drain_AQ};
  bool en[4] = {!slv_ && !lvl[0], !slv_ && !lvl[1], !aqx_ && eff(Ch::sbx_flow) && !lvl[2], !lvl[3]};
  int selected = -1;  // 2-to-4 decoder: one at a time (first commanded wins)
  for (int i = 0; i < 4; ++i) if (dout_[I(dv[i])] && selected < 0) selected = i;
  for (int i = 0; i < 4; ++i) reed_[i] = rail && i == selected && en[i];
  set(Ch::drain_OX_open, reed_[0]);
  set(Ch::drain_IOD_open, reed_[1]);
  set(Ch::drain_SOL_open, reed_[2]);
  set(Ch::drain_AQ_open, reed_[3]);
  bool lid_ok = eff(Ch::wet_lid_closed), bowl_hi = eff(Ch::bowl_level_high);
  bool solvent_cmd = dout_[I(Ch::V14_disp_ACE)] || dout_[I(Ch::V15_disp_IPA)] || dout_[I(Ch::P_SOL)];
  solvent_on_ms_ = solvent_cmd ? solvent_on_ms_ + 1 : 0;
  limiter_ = solvent_on_ms_ >= 4000;  // HB7 monostable 3.6-4.4 s, nominal 4.0
  hw_.limiter_tripped = limiter_;
  auto coil = [&](Ch c, bool solvent) {
    return rail && dout_[I(c)] && lid_ok && !bowl_hi && (!solvent || (eff(Ch::sbx_flow) && !limiter_));
  };
  bool di_on = coil(Ch::V23_disp_DI, false) && (reed_[0] || reed_[1] || reed_[2] || reed_[3]);
  bool ace = coil(Ch::V14_disp_ACE, true) && reed_[2], ipa = coil(Ch::V15_disp_IPA, true) && reed_[2];
  // HB5
  if (reed_[0] || reed_[1]) aqx_ = true;
  if (reed_[2]) slv_ = true;
  di_ms_ = (di_on && reed_[3]) ? di_ms_ + 1 : 0;
  if (di_ms_ >= di_timer_ms_) { slv_ = false; if (ec_ok_in_) aqx_ = false; }
  hw_.aqx = aqx_;
  hw_.slv = slv_;
  hw_.di_timer_done = di_ms_ >= di_timer_ms_;
  // conductivity at the cell: chemistry drained -> high; DI rinse to AQ -> decays to the DI floor (tau 2.7 s)
  if (reed_[0] || reed_[1] || ((coil(Ch::V12_disp_OX, false) || coil(Ch::V13_disp_IOD, false)))) ec_us_cm_ = 1000.0;
  if (di_on && reed_[3]) ec_us_cm_ = di_ec_ + (ec_us_cm_ - di_ec_) * exp(-1e-3 / 2.7);
  i2c_.ec_us_cm = static_cast<float>(ec_us_cm_);
  // HB6: tach > 120 rpm AND (SLV OR SOL drain OR solvent pilot) -> latched trip
  if (spin_[1].rpm > 120.0 && (slv_ || reed_[2] || ace || ipa)) hw_.overspeed_trip = true;
  // ---- FFU and cell dp (FRM-ENC calc: 3.47 Pa at 0.2 m/s with the estimated leakage)
  double v = 0.33 * pwm_[I(Ch::ffu_pwm_1)];
  double dp_ss = 86.75 * v * v / leak_ - (shutter_.pos > 0.5 ? 3.0 : 0.0);
  cell_dp_ += (dp_ss - cell_dp_) * 1e-3 / 2.0;
  i2c_.cell_dp_pa = static_cast<float>(cell_dp_);
  // ATC changer (H-bridge, end Halls after 0.5 s)
  static uint32_t atc_ms = 0;
  bool in1 = gate && dout_[I(Ch::atc_in1)], in2 = gate && dout_[I(Ch::atc_in2)];
  atc_ms = (in1 || in2) ? atc_ms + 1 : 0;
  if (in1 && atc_ms > 500) { set(Ch::atc_open, true); set(Ch::atc_locked, false); }
  if (in2 && atc_ms > 500) { set(Ch::atc_open, false); set(Ch::atc_locked, true); }
}

bool SimHal::set_param(const char* n, double v) {
  if (!strcmp(n, "dock_state")) { i2c_.dock_state = static_cast<uint8_t>(v); return true; }
  if (!strcmp(n, "di_ec_us_cm")) { di_ec_ = v; return true; }
  if (!strcmp(n, "ec_us_cm")) { ec_us_cm_ = v; return true; }
  if (!strcmp(n, "di_timer_ms")) { di_timer_ms_ = v; return true; }
  if (!strcmp(n, "leak")) { leak_ = v; return true; }
  if (!strcmp(n, "ambient_c")) { amb_ = v; return true; }
  if (!strcmp(n, "heater1_c")) { heat_c_[1] = v; return true; }
  if (!strcmp(n, "cts_belt_broken")) { spin_[0].belt_broken = v != 0; return true; }
  if (!strcmp(n, "wet_rpm")) { spin_[1].rpm = v; return true; }
  if (!strcmp(n, "readback_valid")) { hw_.valid = v != 0; return true; }
  if (!strcmp(n, "wd_fault")) { wd_fault_ = v != 0; return true; }
  if (!strcmp(n, "ec_sensor_ok")) { i2c_.ok_ec = v != 0; return true; }
  if (!strcmp(n, "cell_dp_ok")) { i2c_.ok_cell_dp = v != 0; return true; }
  if (!strcmp(n, "dock_ok")) { i2c_.ok_dock = v != 0; return true; }
  if (!strcmp(n, "vac_supply_kpa")) { ain_v_[I(Ch::S1_vac_supply)] = static_cast<float>(1.0 + 4.0 * v / -101.3); return true; }
  if (!strncmp(n, "feeder_online_", 14)) { int a = n[14] - '0'; if (a < 1 || a > 6) return false; feeder_online_[a] = v != 0; return true; }
  if (!strcmp(n, "dohs_fault_dock24")) { hw_.dohs_fault[0] = v != 0; return true; }
  return false;
}

bool SimHal::get_param(const char* n, double& v) const {
  if (!strcmp(n, "heater1_c")) { v = heat_c_[1]; return true; }
  if (!strcmp(n, "cts_rpm")) { v = spin_[0].rpm; return true; }
  if (!strcmp(n, "wet_rpm")) { v = spin_[1].rpm; return true; }
  if (!strcmp(n, "cell_dp_pa")) { v = cell_dp_; return true; }
  if (!strcmp(n, "ec_us_cm")) { v = ec_us_cm_; return true; }
  return false;
}

std::string SimHal::state_json() const {
  char b[900];
  snprintf(b, sizeof b,
           "{\"t_ms\":%u,\"cts_rpm\":%.1f,\"wet_rpm\":%.1f,\"heater1_c\":%.2f,\"cts_lid\":%.2f,\"wet_lid\":%.2f,"
           "\"cur_lid\":%.2f,\"shutter\":%.2f,\"aqx\":%s,\"slv\":%s,\"overspeed\":%s,\"limiter\":%s,\"wd_ok\":%s,"
           "\"ot_latch\":%s,\"cell_dp_pa\":%.2f,\"ec_us_cm\":%.3f,\"led_dim_v\":%.3f,\"zero_cts\":%s,\"zero_wet\":%s}",
           t_ms_, spin_[0].rpm, spin_[1].rpm, heat_c_[1], cts_lid_.pos, wet_lid_.pos, cur_lid_.pos, shutter_.pos,
           aqx_ ? "true" : "false", slv_ ? "true" : "false", hw_.overspeed_trip ? "true" : "false",
           limiter_ ? "true" : "false", hw_.wd_ok ? "true" : "false", ot_latch_[1] ? "true" : "false", cell_dp_,
           ec_us_cm_, ao_v_[I(Ch::led_scope_dim)], hw_.zero_cts ? "true" : "false", hw_.zero_wet ? "true" : "false");
  return b;
}

}  // namespace iob
