// FW-IO device core, control side (state machines, safety monitor, watchdog). Protocol side: protocol.cpp.
// Plane: MCORE-53 (FW-IO). Design: 02-design/design.md §4-§6.
#include "device.h"
#include "modbus.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

namespace iob {

namespace {
inline int I(Ch c) { return static_cast<int>(c); }
constexpr Ch kSpinPwm[2] = {Ch::cts_pwm, Ch::wet_pwm};
constexpr Ch kSpinEn[2] = {Ch::cts_en, Ch::wet_en};
constexpr Ch kSpinBrk[2] = {Ch::cts_brk, Ch::wet_brk};
constexpr Ch kSpinTach[2] = {Ch::cts_tach, Ch::wet_tach};
constexpr Ch kSpinFg[2] = {Ch::cts_fg, Ch::wet_fg};
constexpr Ch kSpinVac[2] = {Ch::cts_vac_ok, Ch::wet_vac_ok};
constexpr Ch kSpinChain[2] = {Ch::cts_chain, Ch::wet_chain};
constexpr const char* kSpinPath[2] = {"spin/0", "spin/1"};
constexpr Ch kHeatRtd[3] = {Ch::heater0_rtd, Ch::heater1_rtd, Ch::heater2_rtd};
constexpr Ch kHeatOt[3] = {Ch::heater0_ot, Ch::heater1_ot, Ch::heater2_ot};
constexpr Ch kHeatSsr[3] = {Ch::heater0_ssr, Ch::heater1_ssr, Ch::heater2_ssr};
constexpr const char* kHeatPath[3] = {"heater/0", "heater/1", "heater/2"};
}  // namespace

Device::Device(Hal& hal, const Config& cfg) : hal_(hal), cfg_(cfg) {
  act_[0] = Actuator{"spin/0/lid", Ch::V20_cts_lid, true, Ch::COUNT, Ch::cts_lid_closed, Ch::cts_lock, Ch::cts_lock_bolt, 0};
  act_[1] = Actuator{"wet/0/lid", Ch::V27_wet_lid, true, Ch::COUNT, Ch::wet_lid_closed, Ch::wet_lock_V26, Ch::wet_lock_pin, 1};
  act_[2] = Actuator{"heater/1/lid", Ch::V21_cur_lid, false, Ch::cur_lid_open, Ch::cur_lid_closed, Ch::COUNT, Ch::COUNT, -1};
  act_[3] = Actuator{"wet/shutter", Ch::V22_wet_shutter, true, Ch::shutter_open, Ch::shutter_closed, Ch::COUNT, Ch::COUNT, -1};
  power_up();
}

void Device::power_up() {
  // R07: every output de-energised; nothing restored from flash.
  memset(dout_, 0, sizeof dout_);
  memset(pulse_end_, 0, sizeof pulse_end_);
  for (int s = 0; s < 2; ++s) {
    spin_[s] = Spin{};
    spin_[s].pid.set_gains(cfg_.spin_gains);
    spin_[s].pid.set_limits(0.0f, 1.0f);
    hal_.set_pwm(kSpinPwm[s], 0);
  }
  for (int h = 0; h < 3; ++h) {
    heat_[h] = Heater{};
    heat_[h].pid.set_gains(cfg_.heater_gains);
    heat_[h].pid.set_limits(0.0f, 1.0f);
  }
  for (int i = 0; i < n_act_; ++i) { act_[i].st = Actuator::St::Unknown; act_[i].phase = 0; act_[i].pending_id = -1; }
  wet_.power_up();
  ec_ = EcRule{};
  drain_ = Stream::NONE;
  disp_line_ = -1;
  di_quality_ok_ = false;
  airflow_holdoff_ = false;
  ffu_pid_.set_gains(cfg_.ffu_gains);
  ffu_pid_.set_limits(0.15f, 1.0f);
  ffu_on_ = ffu_high_ = false;
  ffu_duty_ = 0;
  hal_.set_pwm(Ch::ffu_pwm_1, 0);
  hal_.set_pwm(Ch::ffu_pwm_2, 0);
  led_a_ = 0;
  hal_.set_ao_v(Ch::led_scope_dim, 0);
  hal_.set_ec_ok(false);
  fq_n_ = 0;
  f_state_ = 0;
  for (auto& f : faults_) f = Fault{};
  for (auto& s : streams_) s = Stream_{};
  now_ = last_tick_ = last_rx_ = hal_.now_ms();
  wd_tripped_ = false;
  host_seen_ = false;
  hal_.write_outputs(dout_);
  hal_.read_inputs(din_, st_);
  memcpy(din_prev_, din_, sizeof din_);
}

// ------------------------------------------------------------------ faults
void Device::raise(Err e, const char* path, const char* msg, bool latched) {
  for (auto& f : faults_)
    if (f.code == e && strcmp(f.path, path) == 0) {
      if (!f.active) send_event_fault(f);  // a latched fault that comes back is reported again
      f.active = true;
      f.seen_ms = now_;
      return;
    }
  for (auto& f : faults_) {
    if (f.code == Err::OK) {
      f = Fault{e, path, msg, true, latched, now_, now_};
      send_event_fault(f);
      return;
    }
  }
}

void Device::clear_cond(Err e, const char* path) {
  for (auto& f : faults_) {
    if (f.code == e && strcmp(f.path, path) == 0) {
      f.active = false;
      if (!f.latched) f = Fault{};
    }
  }
}

void Device::sweep_faults() {
  for (auto& f : faults_) {
    if (f.code == Err::OK || !f.active || now_ - f.seen_ms <= kFaultHoldMs) continue;
    f.active = false;
    if (!f.latched) f = Fault{};
  }
}

bool Device::fault_active(Err e) const {
  for (const auto& f : faults_)
    if (f.code == e && (f.active || f.latched)) return true;
  return false;
}

int Device::fault_count() const {
  int n = 0;
  for (const auto& f : faults_) n += f.code != Err::OK;
  return n;
}

Status Device::fault_clear() {
  for (auto& f : faults_) {
    if (f.code == Err::OK || f.active) continue;  // a fault whose cause is present stays
    f = Fault{};
  }
  // HB3 / HB6 latch reset: only when every cause is gone (temperature below the clear level, WET spindle stopped).
  bool hot = false;
  for (int h = 0; h < 3; ++h) hot |= heat_[h].temp > cfg_.heater_clear_c;
  if (!hot && spin_[1].meas < 0.5f && !spin_[1].en) {
    // Reset the HB3/HB6 latches and forget their faults; if a latch stays set it is raised again next tick.
    hal_.pulse_latch_reset();
    for (auto& f : faults_)
      if (f.code == Err::E_OVERTEMP_HW || f.code == Err::E_OVERSPEED_HW) f = Fault{};
  }
  if (wd_tripped_) wd_tripped_ = false;
  return Status::Ok();
}

// ------------------------------------------------------------------ main tick
void Device::tick() {
  uint32_t t = hal_.now_ms();
  uint32_t dt_ms = t - last_tick_;
  if (dt_ms == 0) return;
  last_tick_ = t;
  now_ = t;
  float dt = dt_ms * 1e-3f;
  read_all();
  host_watchdog();
  safety_monitor();
  for (int s = 0; s < 2; ++s) spin_tick(s, dt);
  for (int i = 0; i < n_act_; ++i) actuator_tick(act_[i]);
  wet_tick(dt_ms);
  for (int h = 0; h < 3; ++h) heater_tick(h);
  ffu_tick();
  feeder_tick();
  atc_tick();
  // timed pulses of the general valves, guard unlock
  for (int c = 0; c < kNumCh; ++c)
    if (pulse_end_[c] && static_cast<int32_t>(now_ - pulse_end_[c]) >= 0) { dout_[c] = false; pulse_end_[c] = 0; }
  for (int k = 0; k < 2; ++k)
    if (unlock_end_[k] && static_cast<int32_t>(now_ - unlock_end_[k]) >= 0) {
      dout_[I(k ? Ch::guard_unlock_R : Ch::guard_unlock_L)] = false;
      unlock_end_[k] = 0;
    }
  write_all();
  sweep_faults();
  streams_tick();
  // HB8: kick the hardware watchdog only from a completed tick (a hung loop lets WD_OK drop all outputs).
  hal_.kick_hw_watchdog();
}

void Device::read_all() {
  memcpy(din_prev_, din_, sizeof din_);
  hal_.read_inputs(din_, st_);
  hal_.read_i2c(i2c_);
  for (int s = 0; s < 2; ++s) spin_[s].meas = hal_.tach_hz(kSpinTach[s]) * 60.0f / cfg_.tach_ppr;
  for (int h = 0; h < 3; ++h) {
    float c = 0;
    heat_[h].sensor_ok = hal_.rtd_c(kHeatRtd[h], c);
    if (heat_[h].sensor_ok) heat_[h].temp = c;
  }
}

void Device::write_all() {
  for (int s = 0; s < 2; ++s) {
    dout_[I(kSpinEn[s])] = spin_[s].en;
    dout_[I(kSpinBrk[s])] = spin_[s].brake;
    hal_.set_pwm(kSpinPwm[s], spin_[s].en ? spin_[s].duty : 0.0f);
  }
  hal_.set_pwm(Ch::ffu_pwm_1, ffu_duty_);
  hal_.set_pwm(Ch::ffu_pwm_2, ffu_duty_);
  hal_.set_ao_v(Ch::led_scope_dim, led_a_ * cfg_.led_v_per_a);
  hal_.set_ec_ok(ec_.ok());
  hal_.write_outputs(dout_);
}

// ------------------------------------------------------------------ R04 host watchdog (SF-10)
void Device::host_watchdog() {
  if (wd_tripped_ || !host_seen_) return;
  if (now_ - last_rx_ > cfg_.host_timeout_ms) {
    wd_tripped_ = true;
    all_off_for_watchdog();
    raise(Err::E_WATCHDOG, "host", "host silent > 2 s: heaters, valves off, spindles stopping", true);
  }
}

void Device::all_off_for_watchdog() {
  // RQ1: heaters, valves, lock requests, tool rails and the changer off; spindles to a controlled stop.
  // Kept: extraction fan relay, FFU loop, LED current, ARM OFF request (the safety chain owns the arm).
  for (int h = 0; h < 3; ++h) heater_off(h);
  for (int s = 0; s < 2; ++s) spin_stop(s);
  for (int c = 0; c < kNumCh; ++c) {
    const ChannelInfo& ci = kChannels[c];
    bool keep = c == I(Ch::fan_run) || c == I(Ch::arm_off_request);
    if (keep) continue;
    if (ci.type == ChType::DOLS || ci.type == ChType::DOHS || ci.type == ChType::DOLOG || ci.type == ChType::RLY ||
        ci.type == ChType::DOSIG)
      dout_[c] = false;
    pulse_end_[c] = 0;
  }
  unlock_end_[0] = unlock_end_[1] = 0;
  disp_line_ = -1;
  drain_ = Stream::NONE;
  knife_end_ = 0;
  for (int i = 0; i < n_act_; ++i) {
    Actuator& a = act_[i];
    if (a.pending_id >= 0) { reply_err(a.pending_id, Err::E_WATCHDOG, "host watchdog"); a.pending_id = -1; }
    a.phase = 0;
    a.st = Actuator::St::Unknown;
  }
  if (ffu_high_) ffu_high_ = false;
  if (atc_id_ >= 0) { reply_err(atc_id_, Err::E_WATCHDOG, "host watchdog"); atc_id_ = -1; }
  atc_dir_ = 0;
  for (int i = 0; i < fq_n_; ++i) reply_err(fq_[i].id, Err::E_WATCHDOG, "host watchdog");
  fq_n_ = 0;
  f_state_ = 0;
}

// ------------------------------------------------------------------ safety monitor: inputs, HB read-backs
void Device::safety_monitor() {
  bool main_ok = in(Ch::main_ok), heat_ok = in(Ch::heat_ok), permit = in(Ch::wet_permit);
  if (!main_ok) {
    // The MAIN relay has removed motion and heater power (ELC-PWR). Drop the commands too, so that nothing
    // restarts by itself when the relay is reset (no automatic restart).
    for (int s = 0; s < 2; ++s)
      if (spin_[s].en || spin_[s].mode != Spin::Mode::Idle) {
        spin_[s].recipe.stop();
        spin_[s].mode = Spin::Mode::Idle;
        spin_[s].en = false;
        spin_[s].duty = 0;
        spin_[s].cmd = 0;
      }
    raise(Err::E_SAFETY, "safety/main_ok", "MAIN relay off", false);
  } else {
    clear_cond(Err::E_SAFETY, "safety/main_ok");
  }
  if (!heat_ok) {
    for (int h = 0; h < 3; ++h)
      if (heat_[h].mode != Heater::Mode::Off) heater_off(h);
    raise(Err::E_SAFETY, "safety/heat_ok", "HEAT relay off", false);
  } else {
    clear_cond(Err::E_SAFETY, "safety/heat_ok");
  }
  if (!permit) {
    // WET valve rail is off in hardware; drop the WET commands so that nothing reopens on the permit's return.
    disp_line_ = -1;
    drain_ = Stream::NONE;
    knife_end_ = 0;
  }
  // WET-BNC-R07: 30 s purge after an airflow loss before spin or dispense.
  if (!in(Ch::airflow)) {
    airflow_lost_t_ = now_;
    airflow_holdoff_ = true;
  } else if (airflow_holdoff_ && now_ - airflow_lost_t_ >= cfg_.airflow_holdoff_ms) {
    airflow_holdoff_ = false;
  }
  // Q2 (PM, PR #74): without the read-back bits every comparison below is skipped and reported as unavailable,
  // never assumed OK.
  if (!st_.valid) raise(Err::E_SENSOR, "hw/readback", "HB read-back unavailable (bits not fitted, MCORE-222)", false);
  else clear_cond(Err::E_SENSOR, "hw/readback");
  // HB8 read-back: WD_OK low while this loop runs = the window watchdog disagrees with us.
  if (st_.valid && !st_.wd_ok) raise(Err::E_HWMISMATCH, "hb8/wd_ok", "WD_OK low while firmware runs", true);
  // HB3 read-back: OT latch set -> heater off, latched fault. A commanded SSR with the latch set is expected
  // (the series FET blocks it) but the firmware drops it anyway.
  for (int h = 0; h < 3; ++h) {
    if (in(kHeatOt[h])) {
      if (heat_[h].mode != Heater::Mode::Off) heater_off(h);
      raise(Err::E_OVERTEMP_HW, kHeatPath[h], "SF-08 comparator latch set", true);
    } else {
      clear_cond(Err::E_OVERTEMP_HW, kHeatPath[h]);
    }
  }
  // HB6 read-back.
  if (st_.valid && st_.overspeed_trip) {
    if (spin_[1].en) spin_stop(1);
    raise(Err::E_OVERSPEED_HW, "spin/1", "solvent overspeed latch (HB6) set", true);
  } else {
    clear_cond(Err::E_OVERSPEED_HW, "spin/1");
  }
  // HB7 read-back: the firmware keeps solvent pulses <= 3.5 s, so a limiter trip is a mismatch.
  if (st_.valid && st_.limiter_tripped) raise(Err::E_HWMISMATCH, "hb7/limiter", "solvent dispense limiter tripped", true);
  // DOHS fault flags.
  static const char* const kDohs[4] = {"dock/rails 24V", "dock/rails 5V", "atc/rails 24V", "atc/rails 5V"};
  for (int k = 0; k < 4; ++k) {
    if (st_.valid && st_.dohs_fault[k]) raise(Err::E_HWMISMATCH, kDohs[k], "switched supply current limit / fault flag", true);
    else clear_cond(Err::E_HWMISMATCH, kDohs[k]);
  }
  // Safety status events (R17): on every change of a safety input; arm_stop has priority (<= 20 ms).
  bool changed = false;
  for (int c = 0; c < kNumCh; ++c) {
    if (strncmp(kChannels[c].icd, "safety/inputs", 13) != 0) continue;
    if (din_[c] != din_prev_[c]) changed = true;
  }
  if (changed) send_safety_event();
}

// ------------------------------------------------------------------ spin (R03, R10, R11)
void Device::spin_stop(int s) {
  Spin& sp = spin_[s];
  sp.recipe.stop();
  if (sp.en) {
    sp.mode = Spin::Mode::Stopping;
    sp.t_mode = now_;
  } else if (sp.mode != Spin::Mode::Brake) {
    sp.mode = Spin::Mode::Idle;
  }
  if (sp.pending_index_id >= 0) { reply_err(sp.pending_index_id, Err::E_INTERLOCK, "stopped"); sp.pending_index_id = -1; }
  // stop any dispense of this station
  if (s == 0) { dout_[I(Ch::V9_resist)] = dout_[I(Ch::V10_ebr)] = false; }
}

void Device::spin_tick(int s, float dt) {
  Spin& sp = spin_[s];
  View v{din_, &st_};
  uint32_t dms = static_cast<uint32_t>(dt * 1000 + 0.5f);
  bool quiet = sp.meas < 0.5f && hal_.tach_hz(kSpinFg[s]) < 0.5f;
  sp.quiet_ms = quiet ? sp.quiet_ms + dms : 0;
  sp.en_off_ms = sp.en ? 0 : sp.en_off_ms + dms;
  bool running = sp.mode == Spin::Mode::Run || sp.mode == Spin::Mode::Recipe || sp.mode == Spin::Mode::Index;
  if (running) {
    // SF-09 vacuum and HB1 chain while running: the hardware has already cut EN; the firmware reports and stops.
    if (!in(kSpinVac[s])) { raise(Err::E_NOVAC, kSpinPath[s], "chuck vacuum lost while spinning", true); spin_stop(s); }
    else if (!in(kSpinChain[s])) { raise(Err::E_INTERLOCK, kSpinPath[s], "drive chain opened while spinning", true); spin_stop(s); }
  }
  float target = 0, ramp = sp.ramp;
  switch (sp.mode) {
    case Spin::Mode::Idle:
      sp.en = false; sp.duty = 0; sp.cmd = 0; sp.brake = false;
      sp.pid.reset(sp.meas);
      return;
    case Spin::Mode::Run: target = sp.rpm_set; break;
    case Spin::Mode::Recipe: {
      int fire = -1;
      target = sp.recipe.step(dt, sp.meas, fire);
      ramp = 1e9f;  // the recipe already rate-limits
      if (fire >= 0 && s == 0) {
        const SpinStep& st = sp.recipe.at(fire);
        Ch vch = st.act == DispenseAct::V9_Resist ? Ch::V9_resist : Ch::V10_ebr;
        if (in(Ch::wet_permit) && in(Ch::cts_lid_closed)) { dout_[I(vch)] = true; pulse_end_[I(vch)] = now_ + st.pulse_ms; }
        else raise(Err::E_INTERLOCK, "spin/0/recipe", "dispense skipped: WET PERMIT or lid", false);
      }
      if (sp.recipe.done()) { sp.rpm_set = target; sp.mode = target > 0 ? Spin::Mode::Run : Spin::Mode::Stopping; sp.t_mode = now_; }
      break;
    }
    case Spin::Mode::Stopping: target = 0; ramp = cfg_.spin_stop_rpm_s; break;
    case Spin::Mode::Index: target = cfg_.index_rpm; break;
    case Spin::Mode::Brake:
      sp.en = false; sp.duty = 0; sp.cmd = 0; sp.brake = true;
      if (now_ - sp.t_mode >= cfg_.brake_ms) { sp.brake = false; sp.mode = Spin::Mode::Idle; }
      return;
    case Spin::Mode::Fault:
      sp.en = false; sp.duty = 0; sp.cmd = 0;
      return;
  }
  // R11: WET solvent cap when solvent may be present (SLV set in the model or read-back, SOL drain or a solvent
  // pilot on). HB6 trips at 117-123 rpm; the firmware never commands above 100.
  if (s == 1) {
    bool solvent = wet_.slv() || (st_.valid && st_.slv) || drain_ == Stream::SOL || out(Ch::V14_disp_ACE) || out(Ch::V15_disp_IPA) ||
                   out(Ch::P_SOL);
    if (solvent && target > cfg_.solvent_cap_rpm) target = cfg_.solvent_cap_rpm;
  }
  sp.cmd = slew(sp.cmd, target, ramp, dt);
  float ff = sp.cmd / cfg_.spin_rpm_per_duty[s];
  sp.duty = sp.cmd > 0 ? sp.pid.step(sp.cmd, sp.meas, ff, dt) : 0.0f;
  sp.en = true;
  (void)v;
  // HB1 read-back: EN commanded but no EN at the driver (chain open or overspeed latch) for 50 ms.
  bool hw_en = s == 0 ? st_.drive_en_cts : st_.drive_en_wet;
  if (!st_.valid) {
    // read-back unavailable: no HB1 comparison (the stall check below still catches a drive that does not run)
  } else if (sp.en && !hw_en && now_ - sp.t_mode > 50) raise(Err::E_HWMISMATCH, kSpinPath[s], "EN commanded, driver not enabled (HB1)", false);
  else if (hw_en || !sp.en) clear_cond(Err::E_HWMISMATCH, kSpinPath[s]);
  // Stall: commanded >= 100 rpm, no tach for 2 s.
  sp.stall_ms = (sp.cmd >= 100 && sp.meas < 1) ? sp.stall_ms + static_cast<uint32_t>(dt * 1000) : 0;
  if (sp.stall_ms > 2000) { raise(Err::E_STALL, kSpinPath[s], "no tach with the drive enabled", true); spin_stop(s); sp.stall_ms = 0; }
  // Belt / FG plausibility: motor FG running, spindle tach zero for 1 s (HB2 relies on both channels).
  float fg = hal_.tach_hz(kSpinFg[s]);
  sp.belt_ms = (fg > 5 && sp.meas < 1 && sp.cmd > 100) ? sp.belt_ms + static_cast<uint32_t>(dt * 1000) : 0;
  if (sp.belt_ms > 1000) { raise(Err::E_HWMISMATCH, kSpinPath[s], "motor FG turns, spindle tach zero (belt?)", true); spin_stop(s); }
  // Index: stop at the index edge with the brake (CTS-SPN §8).
  if (sp.mode == Spin::Mode::Index && hal_.tach_index_count(kSpinTach[s]) != sp.index_count0 && sp.meas > 0.5f * cfg_.index_rpm) {
    sp.mode = Spin::Mode::Brake;
    sp.t_mode = now_;
    sp.en = false; sp.duty = 0; sp.brake = true;
    if (sp.pending_index_id >= 0) { reply_ok_raw(sp.pending_index_id, "\"indexed\""); sp.pending_index_id = -1; }
  }
  // Stopping complete: command at zero and the spindle below 30 rpm (or 2 s after the command reached zero) ->
  // EN off; the spindle coasts the rest (0.74 s from full speed, CTS-SPN C8).
  if (sp.mode == Spin::Mode::Stopping && sp.cmd > 0) sp.t_mode = now_;
  if (sp.mode == Spin::Mode::Stopping && sp.cmd == 0 && (sp.meas < 30 || now_ - sp.t_mode > 2000)) {
    sp.mode = Spin::Mode::Idle;
    sp.en = false;
    sp.duty = 0;
  }
}

// ------------------------------------------------------------------ actuators (R13)
Status Device::actuator_cmd(Actuator& a, bool open, long id) {
  if (wd_tripped_) return fail(Err::E_WATCHDOG, "watchdog tripped: clear faults first");
  if (a.pending_id >= 0) return fail(Err::E_BUSY, "actuator moving");
  if (open && a.station >= 0) {
    View v{din_, &st_};
    const Spin& sp = spin_[a.station];
    Status s = check_lid_unlock(static_cast<Station>(a.station), v, sp.meas, sp.en, sp.fw_zero());
    if (!s.ok()) return s;
  }
  if (&a == &act_[3] && open && disp_line_ >= 0) return fail(Err::E_INTERLOCK, "dispense running");
  a.phase = open ? 1 : 10;
  a.t0 = now_;
  a.pending_id = id;
  a.st = open ? Actuator::St::Opening : Actuator::St::Closing;
  return Status::Ok();
}

void Device::actuator_tick(Actuator& a) {
  auto drive = [&](bool open) { dout_[I(a.valve)] = a.energise_opens ? open : !open; };
  auto done = [&](Actuator::St st, Err e, const char* msg) {
    a.st = st;
    a.phase = 0;
    if (a.pending_id >= 0) {
      if (e == Err::OK) reply_ok_raw(a.pending_id, st == Actuator::St::Open ? "\"open\"" : "\"closed\"");
      else reply_err(a.pending_id, e, msg);
      a.pending_id = -1;
    }
    if (e != Err::OK) raise(e, a.path, msg, false);
    else clear_cond(Err::E_LID, a.path);
    if (st == Actuator::St::Open) a.open_since = now_;
  };
  bool closed = in(a.closed_sensor);
  bool opened = a.open_sensor == Ch::COUNT ? !closed : in(a.open_sensor);
  uint32_t el = now_ - a.t0;
  switch (a.phase) {
    case 0:  // idle: track the sensed state
      if (a.st != Actuator::St::Fault) a.st = closed ? Actuator::St::Closed : (opened ? Actuator::St::Open : Actuator::St::Unknown);
      // WET shutter: never open longer than 20 s (WET-EXH-R16)
      if (&a == &act_[3] && out(a.valve) && now_ - a.open_since > cfg_.shutter_open_max_ms) {
        drive(false);
        a.phase = 11; a.t0 = now_; a.pending_id = -1;
        raise(Err::E_INTERLOCK, a.path, "shutter open > 20 s: closed by firmware", false);
      }
      break;
    // ---- opening
    case 1:
      if (a.lock_out != Ch::COUNT) { dout_[I(a.lock_out)] = true; a.phase = 2; a.t0 = now_; }
      else { drive(true); a.phase = 3; a.t0 = now_; }
      break;
    case 2:  // wait for the bolt to retract (HB2 FET A must also agree)
      if (!in(a.lock_sensor)) { drive(true); a.phase = 3; a.t0 = now_; }
      else if (el > cfg_.lock_timeout_ms) { dout_[I(a.lock_out)] = false; done(Actuator::St::Fault, Err::E_LID, "lock did not release (HB2 zero-speed?)"); }
      break;
    case 3:
      if (opened && !closed) done(Actuator::St::Open, Err::OK, "");
      else if (el > (&a == &act_[3] ? cfg_.shutter_timeout_ms : cfg_.lid_timeout_ms)) { drive(false); done(Actuator::St::Fault, Err::E_LID, "did not reach open"); }
      break;
    // ---- closing
    case 10: drive(false); a.phase = 11; a.t0 = now_; break;
    case 11:
      if (closed) {
        if (a.lock_out != Ch::COUNT) { dout_[I(a.lock_out)] = false; a.phase = 12; a.t0 = now_; }
        else done(Actuator::St::Closed, Err::OK, "");
      } else if (el > (&a == &act_[3] ? cfg_.shutter_timeout_ms : cfg_.lid_timeout_ms)) {
        done(Actuator::St::Fault, Err::E_LID, "did not reach closed");
      }
      break;
    case 12:
      if (in(a.lock_sensor)) done(Actuator::St::Closed, Err::OK, "");
      else if (el > cfg_.lock_timeout_ms) done(Actuator::St::Fault, Err::E_LID, "lock did not engage");
      break;
    default: a.phase = 0;
  }
}

// ------------------------------------------------------------------ WET logic (R11)
void Device::wet_tick(uint32_t dt_ms) {
  View v{din_, &st_};
  bool aq_open = in(Ch::drain_AQ_open);
  float t = 25.0f;
  bool tok = hal_.rtd_c(Ch::wet_pt1000, t);
  ec_.update(i2c_.ec_us_cm, t, i2c_.ok_ec && tok, aq_open, dt_ms);
  wet_.update(v, dout_, ec_.ok(), dt_ms);
  // HB5 read-back vs the model
  mismatch_aqx_ = (st_.valid && wet_.aqx() != st_.aqx) ? mismatch_aqx_ + dt_ms : 0;
  mismatch_slv_ = (st_.valid && wet_.slv() != st_.slv) ? mismatch_slv_ + dt_ms : 0;
  if (mismatch_aqx_ > WetModel::kMismatchMs) raise(Err::E_HWMISMATCH, "wet/0/latch aqx", "AQX read-back differs from the model", true);
  if (mismatch_slv_ > WetModel::kMismatchMs) raise(Err::E_HWMISMATCH, "wet/0/latch slv", "SLV read-back differs from the model", true);
  // drain outputs: exactly one selected (HB4 decoder); confirm the reed
  static const Stream kStreams[4] = {Stream::OX, Stream::IOD, Stream::SOL, Stream::AQ};
  for (Stream s : kStreams) dout_[I(drain_valve(s))] = (s == drain_);
  if (drain_ != Stream::NONE) {
    if (!check_drain(drain_, v, wet_).ok()) {
      raise(Err::E_NODRAIN, "wet/0/drain", "drain enable lost: drain closed", false);
      drain_ = Stream::NONE;
    } else if (!in(drain_reed(drain_)) && now_ - drain_cmd_t_ > cfg_.drain_confirm_ms) {
      raise(Err::E_HWMISMATCH, "wet/0/drain", "drain valve commanded, reed not open (HB4?)", false);
    } else if (in(drain_reed(drain_))) {
      clear_cond(Err::E_HWMISMATCH, "wet/0/drain");
    }
  }
  // dispense: end of pulse, or an interlock dropping during it
  if (disp_line_ >= 0) {
    WetLine l = static_cast<WetLine>(disp_line_);
    Status ok = check_dispense(l, v, drain_, true);
    if (!ok.ok() || static_cast<int32_t>(now_ - disp_end_) >= 0) {
      if (!ok.ok()) raise(ok.code, "wet/0/dispense", ok.msg, false);
      dout_[I(line_valve(l))] = false;
      if (l == WetLine::OX) dout_[I(Ch::P_OX)] = false;
      if (l == WetLine::IOD) dout_[I(Ch::P_IOD)] = false;
      if (is_solvent(l)) dout_[I(Ch::P_SOL)] = false;
      if (l == WetLine::DI) dout_[I(Ch::P_AQ)] = false;
      disp_line_ = -1;
    }
  }
  if (knife_end_ && static_cast<int32_t>(now_ - knife_end_) >= 0) { dout_[I(Ch::V16_knife)] = false; knife_end_ = 0; }
}

// ------------------------------------------------------------------ heaters (R02, R12)
void Device::heater_off(int h) {
  Heater& ht = heat_[h];
  ht.mode = Heater::Mode::Off;
  ht.profile.stop();
  ht.tune.abort();
  ht.duty = 0;
  dout_[I(kHeatSsr[h])] = false;
}

void Device::heater_tick(int h) {
  Heater& ht = heat_[h];
  // Software trip (R12): latched, below the HB3 comparator (208.1 degC minimum).
  if (ht.sensor_ok && ht.temp >= cfg_.heater_trip_c) {
    if (ht.mode != Heater::Mode::Off) heater_off(h);
    ht.sw_trip = true;
    raise(Err::E_OVERTEMP_SW, kHeatPath[h], "software trip 205 degC", true);
  } else if (ht.sw_trip && ht.temp < cfg_.heater_clear_c) {
    ht.sw_trip = false;
    clear_cond(Err::E_OVERTEMP_SW, kHeatPath[h]);
  }
  if (cfg_.heater_fitted[h] && !ht.sensor_ok) {
    if (ht.mode != Heater::Mode::Off) heater_off(h);
    raise(Err::E_SENSOR, kHeatPath[h], "RTD fault", false);
  } else {
    clear_cond(Err::E_SENSOR, kHeatPath[h]);
  }
  if (ht.mode == Heater::Mode::Off) { dout_[I(kHeatSsr[h])] = false; return; }
  // 10 Hz control
  if (now_ - ht.t_ctrl >= 100) {
    float dt = (now_ - ht.t_ctrl) * 1e-3f;
    if (dt > 1.0f) dt = 0.1f;
    ht.t_ctrl = now_;
    float slope = 0;
    if (ht.mode == Heater::Mode::Profile) {
      ht.sp = ht.profile.step(dt, slope);
      if (ht.profile.done()) { ht.mode = Heater::Mode::Hold; ht.sp_user = ht.sp; }
    } else if (ht.mode == Heater::Mode::Hold) {
      ht.sp = ht.sp_user;
    }
    if (ht.mode == Heater::Mode::Autotune) {
      ht.duty = ht.tune.step(ht.temp, dt);
      if (ht.tune.state() == RelayAutotune::State::Done) {
        PidGains g = ht.tune.result();
        g.i_band = cfg_.heater_gains.i_band;
        ht.pid.set_gains(g);
        ht.mode = Heater::Mode::Hold;
        ht.pid.reset(ht.temp, 0);
      } else if (ht.tune.state() == RelayAutotune::State::Failed) {
        raise(Err::E_RANGE, kHeatPath[h], "auto-tune failed (no oscillation in time)", false);
        heater_off(h);
      }
    } else {
      // feedforward: hold power G (sp - ambient) + ramp power C dsp/dt (calcs C)
      float ff = (cfg_.heater_g_w_k * (ht.sp - cfg_.ambient_c) + cfg_.heater_c_j_k * slope) / cfg_.heater_p_w;
      if (ff < 0) ff = 0;
      ht.duty = ht.pid.step(ht.sp, ht.temp, ff, dt);
    }
    // CUR-HOT 4.1: heater duty 0 while the blowers run
    if (h == 1 && (out(Ch::cur_blower_1) || out(Ch::cur_blower_2))) ht.duty = 0;
  }
  // 1 Hz SSR time-proportioning
  uint32_t ph = now_ % cfg_.ssr_period_ms;
  dout_[I(kHeatSsr[h])] = ph < static_cast<uint32_t>(ht.duty * cfg_.ssr_period_ms);
}

// ------------------------------------------------------------------ FFU loop (R14)
void Device::ffu_tick() {
  if (!ffu_on_) { ffu_duty_ = 0; return; }
  if (ffu_high_ && now_ - ffu_high_t_ > cfg_.ffu_high_max_ms) {
    ffu_high_ = false;
    raise(Err::E_INTERLOCK, "ffu/speed", "high > 20 s: back to the loop", false);
  }
  if (now_ - ffu_t_ < 100) return;
  float dt = (now_ - ffu_t_) * 1e-3f;
  if (dt > 1) dt = 0.1f;
  ffu_t_ = now_;
  if (ffu_high_) { ffu_duty_ = cfg_.ffu_high_duty; ffu_pid_.reset(i2c_.cell_dp_pa, ffu_duty_); return; }
  if (!i2c_.ok_cell_dp) { raise(Err::E_SENSOR, "ain/cell_dp/pa", "SDP810 not answering: FFU at 0.5", false); ffu_duty_ = 0.5f; return; }
  clear_cond(Err::E_SENSOR, "ain/cell_dp/pa");
  ffu_duty_ = ffu_pid_.step(ffu_sp_, i2c_.cell_dp_pa, 0.0f, dt);
  ffu_sat_ms_ = (ffu_duty_ >= 0.999f) ? ffu_sat_ms_ + static_cast<uint32_t>(dt * 1000) : 0;
  if (ffu_sat_ms_ > 10000) raise(Err::E_RANGE, "ffu/speed", "loop saturated 10 s (leak or filter)", false);
  else if (ffu_sat_ms_ == 0) clear_cond(Err::E_RANGE, "ffu/speed");
  bool no_tach = ffu_duty_ > 0.2f && (hal_.tach_hz(Ch::ffu_tach_1) < 1 || hal_.tach_hz(Ch::ffu_tach_2) < 1);
  ffu_tach_ms_ = no_tach ? ffu_tach_ms_ + static_cast<uint32_t>(dt * 1000) : 0;
  bool tach_lost = ffu_tach_ms_ > 2000;  // fans spin up in < 2 s
  if (tach_lost) raise(Err::E_STALL, "ffu/speed", "FFU fan tach lost", false);
  else clear_cond(Err::E_STALL, "ffu/speed");
}

// ------------------------------------------------------------------ feeders (R05): one Modbus transaction at a time
void Device::feeder_tick() {
  if (fq_n_ == 0) return;
  FeederReq& r = fq_[0];
  uint8_t tx[16];
  auto pop = [&]() {
    for (int i = 1; i < fq_n_; ++i) fq_[i - 1] = fq_[i];
    --fq_n_;
    f_state_ = 0;
    f_try_ = 0;
  };
  if (f_state_ == 0) {
    int n = r.fn == 3 ? mb_read_holding(tx, r.addr, r.reg, r.count) : mb_write_single(tx, r.addr, r.reg, r.val);
    hal_.rs485_send(tx, n);
    f_rx_n_ = 0;
    f_t0_ = now_;
    f_state_ = 1;
    return;
  }
  f_rx_n_ += hal_.rs485_recv(f_rx_ + f_rx_n_, static_cast<int>(sizeof f_rx_) - f_rx_n_);
  uint16_t regs[4];
  int nr = 0;
  uint8_t exc = 0;
  MbResult res = mb_parse(f_rx_, f_rx_n_, r.addr, r.fn, regs, 4, nr, exc);
  if (res == MbResult::Ok) {
    char v[64];
    if (r.fn == 6) snprintf(v, sizeof v, "%u", r.val);
    else if (r.count == 2) snprintf(v, sizeof v, "%lu", static_cast<unsigned long>(regs[0]) << 16 | regs[1]);
    else snprintf(v, sizeof v, "%u", regs[0]);
    reply_ok_raw(r.id, v);
    pop();
  } else if (res == MbResult::Exception) {
    reply_err(r.id, Err::E_FEEDER, "feeder exception");
    pop();
  } else if (now_ - f_t0_ > cfg_.feeder_timeout_ms || res == MbResult::BadCrc) {
    if (++f_try_ > cfg_.feeder_retries) {
      reply_err(r.id, Err::E_FEEDER, res == MbResult::BadCrc ? "bad CRC" : "no answer");
      pop();
    } else {
      f_state_ = 0;
    }
  }
}

// ------------------------------------------------------------------ tool changer (R16, ARM-ATC R16)
void Device::atc_tick() {
  if (atc_dir_ == 0) { dout_[I(Ch::atc_in1)] = dout_[I(Ch::atc_in2)] = false; return; }
  dout_[I(Ch::atc_in1)] = atc_dir_ > 0;
  dout_[I(Ch::atc_in2)] = atc_dir_ < 0;
  bool at_end = atc_dir_ > 0 ? in(Ch::atc_open) : in(Ch::atc_locked);
  if (at_end || now_ - atc_t0_ > 2000) {
    if (atc_id_ >= 0) {
      if (at_end) reply_ok_raw(atc_id_, atc_dir_ > 0 ? "\"open\"" : "\"locked\"");
      else reply_err(atc_id_, Err::E_LID, "changer did not reach its end Hall in 2 s");
    }
    atc_id_ = -1;
    atc_dir_ = 0;
    dout_[I(Ch::atc_in1)] = dout_[I(Ch::atc_in2)] = false;
  }
}

Status Device::feeder_queue(long id, uint8_t addr, uint8_t fn, uint16_t reg, uint16_t val, uint16_t count) {
  if (addr < 1 || addr > 6) return fail(Err::E_RANGE, "feeder address 1..6");
  if (fq_n_ >= 8) return fail(Err::E_BUSY, "feeder queue full");
  FeederReq& r = fq_[fq_n_++];
  r = FeederReq{};
  r.id = id; r.addr = addr; r.fn = fn; r.reg = reg; r.val = val; r.count = count;
  return Status::Ok();
}

}  // namespace iob
