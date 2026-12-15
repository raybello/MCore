// FW-IO device core, protocol side: ICD-06 §6.3 JSON-lines framing, resource tree, replies, events, streams
// (FW-IO-R01, R09, R13-R17, R21, R22). Plane: MCORE-53 (FW-IO). Table of paths: design.md §3.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "device.h"

namespace iob {

namespace {
inline int I(Ch c) { return static_cast<int>(c); }

// "heater/1/temp_c": prefix "heater/", index 1, rest "temp_c". Returns false when the pattern does not match.
bool split_idx(const char* path, const char* prefix, int& idx, const char*& rest) {
  size_t n = strlen(prefix);
  if (strncmp(path, prefix, n) != 0) return false;
  const char* p = path + n;
  if (*p < '0' || *p > '9') return false;
  char* e = nullptr;
  long v = strtol(p, &e, 10);
  if (!e || (*e != '/' && *e != 0)) return false;
  idx = static_cast<int>(v);
  rest = *e == '/' ? e + 1 : e;
  return true;
}

bool eq(const char* a, const char* b) { return strcmp(a, b) == 0; }

const char* act_state(const Actuator& a) {
  switch (a.st) {
    case Actuator::St::Closed: return "closed";
    case Actuator::St::Opening: return "opening";
    case Actuator::St::Open: return "open";
    case Actuator::St::Closing: return "closing";
    case Actuator::St::Fault: return "fault";
    default: return "unknown";
  }
}

const char* spin_state(const Spin& s) {
  static const char* const n[] = {"idle", "run", "recipe", "stopping", "index", "brake", "fault"};
  return n[static_cast<int>(s.mode)];
}

const char* heater_state(const Heater& h, bool fitted) {
  if (!fitted) return "spare";
  static const char* const n[] = {"off", "hold", "profile", "autotune", "fault"};
  return n[static_cast<int>(h.mode)];
}

// General valves the host may switch directly (ICD-07 §7.5). Lid, shutter, purge and WET coils go through their
// own resources so that their interlocks always apply.
struct ValveMap { int n; Ch ch; int chuck_station; };  // chuck_station: energise = release while spinning
constexpr ValveMap kValves[] = {
    {1, Ch::V1_prs_chuck, -1}, {2, Ch::V2_dispense, -1}, {3, Ch::V3_suckback, -1}, {4, Ch::V4_nozzle_vac, -1},
    {5, Ch::V5_nozzle_blow, -1}, {6, Ch::V6_paddle_vac, -1}, {7, Ch::V7_prealign_vac, -1},
    {8, Ch::V8_coater_chuck, 0}, {9, Ch::V9_resist, -1}, {10, Ch::V10_ebr, -1}, {11, Ch::V11_wet_chuck, 1},
};

const ValveMap* find_valve(int n) {
  for (const auto& v : kValves)
    if (v.n == n) return &v;
  return nullptr;
}

// AIP sensors S1-S9 (ICD-07 §7.5): 1-5 V transmitters into the 0-10 V input. Ranges UNVERIFIED (ZSE10 class
// vacuum -101.3..0 kPa, ISE class air 0..1000 kPa, pot 0..100 kPa); 04-build sets them from the bought parts.
struct AinMap { int n; Ch ch; float kpa_at_1v; float kpa_at_5v; };
constexpr AinMap kAin[] = {
    {1, Ch::S1_vac_supply, 0, -101.3f}, {2, Ch::S2_air_supply, 0, 1000}, {3, Ch::S3_prs_chuck, 0, -101.3f},
    {4, Ch::S4_nozzle, 0, -101.3f}, {5, Ch::S5_paddle, 0, -101.3f}, {6, Ch::S6_prealign, 0, -101.3f},
    {7, Ch::S7_coater, 0, -101.3f}, {8, Ch::S8_wet_chuck, 0, -101.3f}, {9, Ch::S9_wet_pot, 0, 100},
};

int find_ch(const char* name) {
  for (int c = 0; c < kNumCh; ++c)
    if (eq(kChannels[c].name, name)) return c;
  return -1;
}

bool is_input_name(int c) {
  ChType t = kChannels[c].type;
  return t == ChType::DI24 || t == ChType::DIOD;
}
}  // namespace

// ------------------------------------------------------------------ replies
void Device::reply_ok_raw(long id, const char* json_value) {
  char b[kMaxLine + 64];
  int n = snprintf(b, sizeof b, "{\"id\":%ld,\"ok\":true,\"value\":%s}", id, json_value);
  if (n >= static_cast<int>(sizeof b) || n > kMaxLine) { reply_err(id, Err::E_RANGE, "reply too long"); return; }
  hal_.send_line(b, n);
}

void Device::reply_ok_value_num(long id, double v) {
  char t[40];
  JsonWriter w(t, sizeof t);
  w.num(v);
  reply_ok_raw(id, t);
}

void Device::reply_err(long id, Err e, const char* msg) {
  char b[256];
  JsonWriter w(b, sizeof b);
  w.open_obj().key("id");
  if (id < 0) w.raw("null"); else w.integer(id);
  w.key("ok").boolean(false).key("err").open_obj().key("code").str(err_name(e)).key("msg").str(msg).close_obj().close_obj();
  hal_.send_line(w.c_str(), w.len());
}

void Device::send_event_fault(const Fault& f) {
  char b[256];
  JsonWriter w(b, sizeof b);
  w.open_obj().key("evt").str("fault").key("path").str(f.path).key("code").str(err_name(f.code)).key("msg").str(f.msg)
      .key("t_ms").integer(static_cast<long>(f.t_ms)).close_obj();
  hal_.send_line(w.c_str(), w.len());
}

static void safety_obj(JsonWriter& w, const bool* din, bool main_ok, bool permit) {
  w.key("state").str(!main_ok ? "tripped" : (permit ? "ok" : "ok_no_wet_permit"));
  w.key("inputs").open_obj();
  for (int c = 0; c < kNumCh; ++c) {
    if (strncmp(kChannels[c].icd, "safety/inputs", 13) != 0) continue;
    w.key(kChannels[c].name);
    if (c == I(Ch::fault_arm)) w.str("not_wired");   // strapped until ARM-INT names a source (ELC-IOB §5, MCORE-218)
    else w.boolean(din[c]);
  }
  w.close_obj();
}

void Device::send_safety_event() {
  char b[kMaxLine + 64];
  JsonWriter w(b, sizeof b);
  w.open_obj().key("evt").str("safety").key("t_ms").integer(static_cast<long>(now_));
  safety_obj(w, din_, in(Ch::main_ok), in(Ch::wet_permit));
  w.close_obj();
  hal_.send_line(w.c_str(), w.len());
}

// ------------------------------------------------------------------ framing
void Device::feed_line(const char* line, int n) {
  while (n > 0 && (line[n - 1] == '\n' || line[n - 1] == '\r')) --n;
  if (n == 0) return;
  static JsonDoc doc;  // one parse at a time; static keeps it off the stack (~3 kB)
  if (n > kMaxLine) { reply_err(-1, Err::E_BADREQ, "line > 1024 bytes"); return; }
  if (!doc.parse(line, n)) { reply_err(-1, Err::E_BADREQ, "not a JSON object"); return; }
  long id = -1;
  if (!doc.integer(doc.get(0, "id"), id)) { reply_err(-1, Err::E_BADREQ, "missing integer id"); return; }
  const char* op = doc.str(doc.get(0, "op"));
  if (!op) { reply_err(id, Err::E_BADREQ, "missing op"); return; }
  const char* path = doc.str(doc.get(0, "path"));
  if (!eq(op, "sim")) { last_rx_ = now_ = hal_.now_ms(); host_seen_ = true; }
  dispatch(id, op, path ? path : "", doc);
}

void Device::dispatch(long id, const char* op, const char* path, const JsonDoc& doc) {
  char val[kMaxLine];
  if (eq(op, "ping")) { reply_ok_raw(id, "\"pong\""); return; }
  if (eq(op, "hello")) {
    snprintf(val, sizeof val, "{\"fw\":\"%s\",\"schema\":%d,\"device\":\"iob\",\"serial\":\"%s\",\"build\":\"%s\"}",
             kFwVersion, kSchemaMajor, hal_.serial(), __DATE__);
    reply_ok_raw(id, val);
    return;
  }
  if (eq(op, "fault")) {
    if (eq(path, "list") || eq(path, "")) { fault_list(val, sizeof val); reply_ok_raw(id, val); return; }
    if (eq(path, "clear")) { fault_clear(); fault_list(val, sizeof val); reply_ok_raw(id, val); return; }
    reply_err(id, Err::E_PATH, "fault list | clear");
    return;
  }
  if (eq(op, "get")) {
    int a = 0;
    const char* rest = nullptr;
    if (split_idx(path, "feeder/", a, rest) && (eq(rest, "status") || eq(rest, "count"))) {
      Status s = feeder_queue(id, static_cast<uint8_t>(a), 3, eq(rest, "status") ? 0 : 3, 0, eq(rest, "status") ? 1 : 2);
      if (!s.ok()) reply_err(id, s.code, s.msg);
      return;
    }
    Status s = do_get(path, val, sizeof val);
    if (s.ok()) reply_ok_raw(id, val); else reply_err(id, s.code, s.msg);
    return;
  }
  if (eq(op, "stream")) {
    double hz = 0;
    if (!doc.num(doc.get(0, "rate_hz"), hz) || hz < 0.1 || hz > 100) { reply_err(id, Err::E_RANGE, "rate_hz 0.1..100"); return; }
    Status s = do_get(path, val, sizeof val);
    if (!s.ok()) { reply_err(id, s.code, s.msg); return; }
    Stream_* slot = nullptr;
    for (auto& st : streams_) if (st.used && eq(st.path, path)) slot = &st;
    for (auto& st : streams_) if (!slot && !st.used) slot = &st;
    if (!slot || strlen(path) >= sizeof slot->path) { reply_err(id, Err::E_BUSY, "16 streams max"); return; }
    double total = hz;  // calcs H: total stream rate <= 400 lines/s (USB FS CDC floor 64 kB/s at ~110 B a line)
    for (auto& st : streams_) if (st.used && &st != slot) total += 1000.0 / st.period_ms;
    if (total > 400.0 + 1e-6) { reply_err(id, Err::E_BUSY, "total stream rate > 400 lines/s"); return; }
    slot->used = true;
    snprintf(slot->path, sizeof slot->path, "%s", path);
    slot->period_ms = static_cast<uint32_t>(1000.0 / hz + 0.5);
    slot->next_ms = now_;
    reply_ok_value_num(id, 1000.0 / slot->period_ms);
    return;
  }
  if (eq(op, "stop")) {
    bool found = false;
    for (auto& st : streams_) if (st.used && eq(st.path, path)) { st = Stream_{}; found = true; }
    if (found) reply_ok_raw(id, "true"); else reply_err(id, Err::E_PATH, "no such stream");
    return;
  }
  if (eq(op, "set") || eq(op, "run")) {
    if (wd_tripped_) { reply_err(id, Err::E_WATCHDOG, "host watchdog tripped: send fault clear"); return; }
    bool deferred = false;
    Status s = eq(op, "set") ? do_set(id, path, doc, doc.get(0, "value"), deferred)
                             : do_run(id, path, doc, doc.get(0, "args"), deferred);
    if (!s.ok()) { reply_err(id, s.code, s.msg); return; }
    if (deferred) return;
    s = do_get(path, val, sizeof val);
    if (s.ok()) reply_ok_raw(id, val); else reply_ok_raw(id, "true");
    return;
  }
  if (ext_ && ext_(*this, id, op, doc, ext_ctx_)) return;
  reply_err(id, Err::E_BADREQ, "unknown op");
}

void Device::fault_list(char* val, int cap) {
  JsonWriter w(val, cap);
  w.open_arr();
  for (const auto& f : faults_) {
    if (f.code == Err::OK) continue;
    w.open_obj().key("code").str(err_name(f.code)).key("path").str(f.path).key("active").boolean(f.active)
        .key("latched").boolean(f.latched).close_obj();
  }
  w.close_arr();
  if (!w.ok()) snprintf(val, cap, "\"too many faults\"");
}

void Device::streams_tick() {
  char val[kMaxLine], b[kMaxLine + 96];
  for (auto& st : streams_) {
    if (!st.used || static_cast<int32_t>(now_ - st.next_ms) < 0) continue;
    st.next_ms += st.period_ms;
    if (static_cast<int32_t>(now_ - st.next_ms) > 0) st.next_ms = now_ + st.period_ms;  // never burst after a stall
    if (!do_get(st.path, val, sizeof val).ok()) continue;
    int n = snprintf(b, sizeof b, "{\"evt\":\"stream\",\"path\":\"%s\",\"t_ms\":%lu,\"v\":%s}", st.path,
                     static_cast<unsigned long>(now_), val);
    if (n > 0 && n <= kMaxLine) hal_.send_line(b, n);
  }
}

int Device::find_actuator(const char* path) {
  for (int i = 0; i < n_act_; ++i)
    if (eq(act_[i].path, path)) return i;
  if (eq(path, "spin/1/lid")) return 1;  // alias: spin/1 = WET-BNC
  return -1;
}

// ------------------------------------------------------------------ get
Status Device::do_get(const char* path, char* val, int cap) {
  JsonWriter w(val, cap);
  int k = 0;
  const char* rest = nullptr;
  char alias[64];
  if (strncmp(path, "wet/0/", 6) == 0) {  // wet/0/<spin resource> = spin/1/<spin resource>
    const char* r = path + 6;
    if (eq(r, "rpm") || eq(r, "rpm_set") || eq(r, "ramp_rpm_s") || eq(r, "state") || eq(r, "recipe")) {
      snprintf(alias, sizeof alias, "spin/1/%s", r);
      path = alias;
    }
  }
  if (split_idx(path, "heater/", k, rest)) {
    if (k < 0 || k > 2) return fail(Err::E_PATH, "heater 0..2");
    const Heater& h = heat_[k];
    if (eq(rest, "temp_c")) { if (!h.sensor_ok && cfg_.heater_fitted[k]) return fail(Err::E_SENSOR, "RTD fault"); w.num(roundf(h.temp * 100) / 100); }
    else if (eq(rest, "setpoint_c")) w.num(h.mode == Heater::Mode::Off ? 0 : h.sp);
    else if (eq(rest, "state")) {
      w.open_obj().key("state").str(heater_state(h, cfg_.heater_fitted[k])).key("temp_c").num(roundf(h.temp * 100) / 100)
          .key("setpoint_c").num(h.sp).key("duty").num(roundf(h.duty * 1000) / 1000).key("ot_hw").boolean(in(k == 0 ? Ch::heater0_ot : k == 1 ? Ch::heater1_ot : Ch::heater2_ot))
          .key("ot_sw").boolean(h.sw_trip).key("profile_step").integer(h.profile.index()).close_obj();
    } else if (eq(rest, "autotune")) {
      static const char* const ts[] = {"idle", "running", "done", "failed"};
      w.open_obj().key("state").str(ts[static_cast<int>(h.tune.state())]).key("kp").num(h.pid.gains().kp)
          .key("ti_s").num(h.pid.gains().ti_s).key("ku").num(h.tune.ku()).key("pu_s").num(h.tune.pu()).close_obj();
    } else if (k == 1 && eq(rest, "lid")) w.str(act_state(act_[2]));
    else if (k == 1 && eq(rest, "fans")) w.boolean(out(Ch::cur_blower_1));
    else if (k == 1 && eq(rest, "purge")) w.boolean(out(Ch::V19_cur_purge));
    else return fail(Err::E_PATH, "unknown heater resource");
    return Status::Ok();
  }
  if (split_idx(path, "spin/", k, rest)) {
    if (k < 0 || k > 1) return fail(Err::E_PATH, "spin 0..1");
    const Spin& s = spin_[k];
    if (eq(rest, "rpm")) w.num(roundf(s.meas * 10) / 10);
    else if (eq(rest, "rpm_set")) w.num(s.rpm_set);
    else if (eq(rest, "ramp_rpm_s")) w.num(s.ramp);
    else if (eq(rest, "state")) {
      w.open_obj().key("state").str(spin_state(s)).key("rpm").num(roundf(s.meas * 10) / 10).key("cmd").num(roundf(s.cmd))
          .key("en").boolean(s.en).key("vac").boolean(in(k ? Ch::wet_vac_ok : Ch::cts_vac_ok))
          .key("zero_fw").boolean(s.fw_zero()).key("zero_hw");
      if (st_.valid) w.boolean(k ? st_.zero_wet : st_.zero_cts); else w.str("unavailable");
      w.key("step").integer(s.recipe.index()).close_obj();
    } else if (eq(rest, "lid")) w.str(act_state(act_[k]));
    else if (eq(rest, "index")) w.str(s.mode == Spin::Mode::Index ? "indexing" : "idle");
    else if (eq(rest, "recipe")) w.open_obj().key("steps").integer(s.recipe.size()).key("running").boolean(s.mode == Spin::Mode::Recipe)
        .key("step").integer(s.recipe.index()).key("done").boolean(s.recipe.done()).close_obj();
    else return fail(Err::E_PATH, "unknown spin resource");
    return Status::Ok();
  }
  if (eq(path, "wet/0/latch")) {
    bool rb = st_.valid;
    w.open_obj().key("aqx").boolean(wet_.aqx() || (rb && st_.aqx)).key("slv").boolean(wet_.slv() || (rb && st_.slv));
    w.key("aqx_hw");
    if (rb) w.boolean(st_.aqx); else w.str("unavailable");
    w.key("slv_hw");
    if (rb) w.boolean(st_.slv); else w.str("unavailable");
    w.key("di_timer_s").num(wet_.di_ms() / 1000.0)
        .key("ec_mohm_cm").num(roundf(ec_.last_rho() * 1000) / 1000).key("ec_ok").boolean(ec_.ok())
        .key("di_quality_ok").boolean(di_quality_ok_).close_obj();
    return Status::Ok();
  }
  if (eq(path, "wet/0/drain")) { w.str(stream_name(drain_)); return Status::Ok(); }
  if (eq(path, "hw/readback")) {
    // Q2: every HB read-back, or "unavailable" while the bits are not fitted (never reported as OK)
    if (!st_.valid) { w.str("unavailable"); return Status::Ok(); }
    w.open_obj().key("zero_cts").boolean(st_.zero_cts).key("zero_wet").boolean(st_.zero_wet)
        .key("en_cts").boolean(st_.drive_en_cts).key("en_wet").boolean(st_.drive_en_wet).key("aqx").boolean(st_.aqx)
        .key("slv").boolean(st_.slv).key("di_timer").boolean(st_.di_timer_done).key("overspeed").boolean(st_.overspeed_trip)
        .key("limiter").boolean(st_.limiter_tripped).key("wd_ok").boolean(st_.wd_ok).close_obj();
    return Status::Ok();
  }
  if (eq(path, "wet/0/dispense")) { w.str(disp_line_ < 0 ? "idle" : line_name(static_cast<WetLine>(disp_line_))); return Status::Ok(); }
  if (eq(path, "wet/fan_run")) { w.boolean(out(Ch::fan_run)); return Status::Ok(); }
  int ai = find_actuator(path);
  if (ai >= 0) { w.str(act_state(act_[ai])); return Status::Ok(); }
  if (split_idx(path, "ain/", k, rest) && eq(rest, "kpa")) {
    for (const auto& a : kAin)
      if (a.n == k) {
        float v = hal_.ain_v(a.ch);
        float kpa = a.kpa_at_1v + (v - 1.0f) * (a.kpa_at_5v - a.kpa_at_1v) / 4.0f;
        w.num(roundf(kpa * 100) / 100);
        return Status::Ok();
      }
    return fail(Err::E_PATH, "ain 1..9");
  }
  if (eq(path, "ain/wet_dp/pa")) { if (!i2c_.ok_wet_dp) return fail(Err::E_SENSOR, "SDP810"); w.num(roundf(i2c_.wet_dp_pa * 100) / 100); return Status::Ok(); }
  if (eq(path, "ain/cell_dp/pa")) { if (!i2c_.ok_cell_dp) return fail(Err::E_SENSOR, "SDP810"); w.num(roundf(i2c_.cell_dp_pa * 100) / 100); return Status::Ok(); }
  if (split_idx(path, "valve/", k, rest) && eq(rest, "on")) {
    const ValveMap* v = find_valve(k);
    if (!v) return fail(Err::E_PATH, "valve not switchable directly (ICD-07 §7.5)");
    w.boolean(out(v->ch));
    return Status::Ok();
  }
  if (strncmp(path, "din/", 4) == 0) {
    int c = find_ch(path + 4);
    if (c < 0) for (int i = 0; i < kNumCh; ++i) if (eq(kChannels[i].icd, path)) { c = i; break; }  // census ICD alias
    if (c < 0 || !is_input_name(c)) return fail(Err::E_PATH, "unknown input");
    w.boolean(din_[c]);
    return Status::Ok();
  }
  if (eq(path, "safety/state")) { w.str(!in(Ch::main_ok) ? "tripped" : (in(Ch::wet_permit) ? "ok" : "ok_no_wet_permit")); return Status::Ok(); }
  if (eq(path, "safety/inputs")) { w.open_obj(); safety_obj(w, din_, in(Ch::main_ok), in(Ch::wet_permit)); w.close_obj(); return Status::Ok(); }
  if (eq(path, "safety/arm_off_request")) { w.boolean(!out(Ch::arm_off_request)); return Status::Ok(); }
  if (eq(path, "safety/guard_unlock")) { w.open_obj().key("L").boolean(out(Ch::guard_unlock_L)).key("R").boolean(out(Ch::guard_unlock_R)).close_obj(); return Status::Ok(); }
  if (eq(path, "ffu/speed")) {
    w.open_obj().key("on").boolean(ffu_on_).key("high").boolean(ffu_high_).key("setpoint_pa").num(ffu_sp_)
        .key("duty").num(roundf(ffu_duty_ * 1000) / 1000).key("cell_dp_pa").num(roundf(i2c_.cell_dp_pa * 100) / 100).close_obj();
    return Status::Ok();
  }
  if (eq(path, "led/scope/current_a")) { w.num(led_a_); return Status::Ok(); }
  if (eq(path, "env/T1/temp_c")) { w.num(i2c_.env_t1_c); return Status::Ok(); }
  if (eq(path, "env/T2/temp_c")) { w.num(i2c_.env_t2_c); return Status::Ok(); }
  if (eq(path, "env/T3/temp_c")) { w.num(i2c_.env_t3_c); return Status::Ok(); }
  if (eq(path, "env/rh_pct")) { w.num(i2c_.env_rh_pct); return Status::Ok(); }
  if (eq(path, "env/light")) { w.boolean(out(Ch::cell_led)); return Status::Ok(); }
  if (eq(path, "dock/state")) {
    static const char* const ds[] = {"EMPTY", "SEATED", "NOT_SEATED"};
    w.open_obj().key("state").str(i2c_.ok_dock ? ds[i2c_.dock_state % 3] : "UNKNOWN").key("id_v").num(roundf(hal_.ain_v(Ch::dock_id) * 1000) / 1000)
        .key("rails").boolean(out(Ch::dock_24v)).close_obj();
    return Status::Ok();
  }
  if (eq(path, "dock/rails")) { w.boolean(out(Ch::dock_24v)); return Status::Ok(); }
  if (eq(path, "atc/state") || eq(path, "atc/run")) {
    w.open_obj().key("locked").boolean(in(Ch::atc_locked)).key("open").boolean(in(Ch::atc_open))
        .key("moving").boolean(atc_dir_ != 0).key("id_v").num(roundf(hal_.ain_v(Ch::atc_id) * 1000) / 1000).close_obj();
    return Status::Ok();
  }
  return fail(Err::E_PATH, "unknown path");
}

// ------------------------------------------------------------------ set
Status Device::do_set(long id, const char* path, const JsonDoc& doc, int vn, bool& deferred) {
  View v{din_, &st_};
  int k = 0;
  const char* rest = nullptr;
  double x = 0;
  bool b = false;
  char alias[64];
  if (strncmp(path, "wet/0/", 6) == 0) {
    const char* r = path + 6;
    if (eq(r, "rpm_set") || eq(r, "ramp_rpm_s") || eq(r, "recipe")) { snprintf(alias, sizeof alias, "spin/1/%s", r); path = alias; }
  }
  if (split_idx(path, "heater/", k, rest)) {
    if (k < 0 || k > 2) return fail(Err::E_PATH, "heater 0..2");
    Heater& h = heat_[k];
    if (eq(rest, "setpoint_c")) {
      if (!doc.num(vn, x)) return fail(Err::E_BADREQ, "value: number");
      if (x == 0) { heater_off(k); return Status::Ok(); }
      if (!cfg_.heater_fitted[k]) return fail(Err::E_RANGE, "spare channel: no heater fitted");
      if (x < cfg_.heater_min_c || x > cfg_.heater_max_c) return fail(Err::E_RANGE, "setpoint 0 (off) or 30..200 degC");
      if (!in(Ch::heat_ok)) return fail(Err::E_SAFETY, "HEAT relay off");
      if (fault_active(Err::E_OVERTEMP_HW) || h.sw_trip) return fail(Err::E_OVERTEMP_SW, "over-temperature latched: clear first");
      if (!h.sensor_ok) return fail(Err::E_SENSOR, "RTD fault");
      if (h.mode == Heater::Mode::Off) { h.pid.reset(h.temp, 0); h.t_ctrl = now_; }
      h.profile.stop();
      h.sp_user = h.sp = static_cast<float>(x);
      h.mode = Heater::Mode::Hold;
      return Status::Ok();
    }
    if (k == 1 && eq(rest, "fans")) {
      if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
      dout_[I(Ch::cur_blower_1)] = dout_[I(Ch::cur_blower_2)] = b;
      return Status::Ok();
    }
    if (k == 1 && eq(rest, "purge")) {
      if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
      dout_[I(Ch::V19_cur_purge)] = b;
      return Status::Ok();
    }
    return fail(Err::E_PATH, "heater resource not settable");
  }
  if (split_idx(path, "spin/", k, rest)) {
    if (k < 0 || k > 1) return fail(Err::E_PATH, "spin 0..1");
    Spin& s = spin_[k];
    const SpinLimits& lim = k ? kWetLimits : kCtsLimits;
    if (eq(rest, "ramp_rpm_s")) {
      if (!doc.num(vn, x) || x <= 0 || x > lim.ramp_max) return fail(Err::E_RANGE, "ramp 0..3000 rpm/s");
      s.ramp = static_cast<float>(x);
      return Status::Ok();
    }
    if (eq(rest, "rpm_set")) {
      if (!doc.num(vn, x)) return fail(Err::E_BADREQ, "value: number");
      if (x == 0) { s.rpm_set = 0; spin_stop(k); return Status::Ok(); }
      SpinStep st{static_cast<float>(x), s.ramp, 0, DispenseAct::None, 0};
      bool solvent = k == 1 && (wet_.slv() || (st_.valid && st_.slv) || drain_ == Stream::SOL);
      const char* why = check_step(st, lim, solvent ? cfg_.solvent_cap_rpm : 1e9f);
      if (why) return fail(Err::E_RANGE, why);
      if (s.mode == Spin::Mode::Idle || s.mode == Spin::Mode::Stopping) {
        Status ok = check_spin_start(static_cast<Station>(k), v, airflow_holdoff_);
        if (!ok.ok()) return ok;
        if (act_[k].phase != 0) return fail(Err::E_BUSY, "lid moving");
        if (s.mode == Spin::Mode::Idle) s.pid.reset(s.meas, 0);
        s.t_mode = now_;
      }
      s.rpm_set = static_cast<float>(x);
      s.mode = Spin::Mode::Run;
      return Status::Ok();
    }
    if (eq(rest, "recipe")) {
      // value: [[rpm, ramp_rpm_s, hold_s, "V9"|"V10"|null, pulse_ms], ...] (CTS-SPN-R19; PRC-RCP owns the content)
      int nst = doc.size(vn);
      if (nst < 1 || nst > SpinRecipe::kMaxSteps || doc.node(vn).type != JType::Arr) return fail(Err::E_BADREQ, "value: 1..16 steps");
      SpinStep steps[SpinRecipe::kMaxSteps];
      for (int i = 0; i < nst; ++i) {
        int e = doc.child(vn, i);
        double r = 0, a = 0, hld = 0, pms = 0;
        if (!doc.num(doc.child(e, 0), r) || !doc.num(doc.child(e, 1), a) || !doc.num(doc.child(e, 2), hld))
          return fail(Err::E_BADREQ, "step: [rpm, ramp, hold, act, pulse_ms]");
        const char* act = doc.str(doc.child(e, 3));
        doc.num(doc.child(e, 4), pms);
        DispenseAct da = DispenseAct::None;
        if (act && eq(act, "V9")) da = DispenseAct::V9_Resist;
        else if (act && eq(act, "V10")) da = DispenseAct::V10_Ebr;
        else if (act) return fail(Err::E_BADREQ, "act: V9, V10 or null");
        if (da != DispenseAct::None && k != 0) return fail(Err::E_BADREQ, "WET dispense goes through wet/0/dispense");
        steps[i] = SpinStep{static_cast<float>(r), static_cast<float>(a), static_cast<float>(hld), da, static_cast<uint16_t>(pms)};
      }
      bool solvent = k == 1 && (wet_.slv() || (st_.valid && st_.slv) || drain_ == Stream::SOL);
      const char* why = s.recipe.load(steps, nst, lim, solvent ? cfg_.solvent_cap_rpm : 1e9f);
      if (why) return fail(Err::E_RANGE, why);
      return Status::Ok();
    }
    return fail(Err::E_PATH, "spin resource not settable");
  }
  if (eq(path, "wet/0/drain")) {
    Stream st;
    if (!parse_stream(doc.str(vn), st)) return fail(Err::E_BADREQ, "value: none, OX, IOD, SOL, AQ");
    if (disp_line_ >= 0) return fail(Err::E_BUSY, "dispense running");
    Status ok = check_drain(st, v, wet_);
    if (!ok.ok()) return ok;
    drain_ = st;
    drain_cmd_t_ = now_;
    return Status::Ok();
  }
  if (eq(path, "wet/fan_run")) {
    if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
    dout_[I(Ch::fan_run)] = b;
    return Status::Ok();
  }
  if (split_idx(path, "valve/", k, rest) && eq(rest, "on")) {
    const ValveMap* vm = find_valve(k);
    if (!vm) return fail(Err::E_PATH, "valve not switchable directly: use its station resource");
    if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
    if (b && vm->chuck_station >= 0) {
      Status ok = check_chuck_release(static_cast<Station>(vm->chuck_station), spin_[vm->chuck_station].meas, spin_[vm->chuck_station].en);
      if (!ok.ok()) return ok;
    }
    if (b && (vm->ch == Ch::V9_resist || vm->ch == Ch::V10_ebr)) {
      if (!in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off (V9/V10 on the WET rail)");
      if (!in(Ch::cts_lid_closed)) return fail(Err::E_INTERLOCK, "CTS lid not closed");
    }
    dout_[I(vm->ch)] = b;
    pulse_end_[I(vm->ch)] = 0;
    return Status::Ok();
  }
  if (eq(path, "ffu/speed")) {
    if (doc.node(vn).type != JType::Obj) return fail(Err::E_BADREQ, "value: {on, setpoint_pa, high}");
    if (doc.boolean(doc.get(vn, "on"), b)) { ffu_on_ = b; if (b) { ffu_pid_.reset(i2c_.cell_dp_pa, 0.5f); ffu_t_ = now_; } }
    if (doc.num(doc.get(vn, "setpoint_pa"), x)) {
      if (x < 0 || x > 10) return fail(Err::E_RANGE, "setpoint 0..10 Pa");
      ffu_sp_ = static_cast<float>(x);
    }
    if (doc.boolean(doc.get(vn, "high"), b)) {
      if (b && !ffu_on_) return fail(Err::E_INTERLOCK, "FFU off");
      ffu_high_ = b;
      ffu_high_t_ = now_;
    }
    return Status::Ok();
  }
  if (eq(path, "led/scope/current_a")) {
    if (!doc.num(vn, x) || x < 0 || x > 1.0) return fail(Err::E_RANGE, "0..1.0 A");
    led_a_ = static_cast<float>(x);
    return Status::Ok();
  }
  if (eq(path, "safety/arm_off_request")) {
    // ICD-06: true = drop the request line (24 V = keep the arm on). Power-up state = dropped (R07, fail safe).
    if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
    dout_[I(Ch::arm_off_request)] = !b;
    return Status::Ok();
  }
  if (eq(path, "env/light")) {
    if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
    dout_[I(Ch::cell_led)] = b;
    return Status::Ok();
  }
  if (eq(path, "dock/rails")) {
    if (!doc.boolean(vn, b)) return fail(Err::E_BADREQ, "value: bool");
    if (b) { Status ok = check_dock_rails(i2c_.dock_state, i2c_.ok_dock); if (!ok.ok()) return ok; }
    dout_[I(Ch::dock_24v)] = dout_[I(Ch::dock_5v)] = b;
    return Status::Ok();
  }
  if (split_idx(path, "feeder/", k, rest) && eq(rest, "peel")) {
    if (!doc.num(vn, x) || x < 0 || x > 65535) return fail(Err::E_RANGE, "peel 0..65535");
    Status s = feeder_queue(id, static_cast<uint8_t>(k), 6, 2, static_cast<uint16_t>(x), 0);
    if (s.ok()) deferred = true;
    return s;
  }
  return fail(Err::E_PATH, "not settable");
}

// ------------------------------------------------------------------ run
Status Device::do_run(long id, const char* path, const JsonDoc& doc, int args, bool& deferred) {
  View v{din_, &st_};
  int k = 0;
  const char* rest = nullptr;
  double x = 0;
  auto action = [&]() -> const char* {
    const char* a = doc.str(doc.get(args, "action"));
    return a ? a : doc.str(doc.get(0, "value"));
  };
  int ai = find_actuator(path);
  if (ai >= 0) {
    const char* a = action();
    if (!a || (!eq(a, "open") && !eq(a, "close"))) return fail(Err::E_BADREQ, "action: open | close");
    Status s = actuator_cmd(act_[ai], eq(a, "open"), id);
    if (s.ok()) deferred = true;
    return s;
  }
  char alias[64];
  if (eq(path, "wet/0/recipe")) { snprintf(alias, sizeof alias, "spin/1/recipe"); path = alias; }
  if (split_idx(path, "heater/", k, rest)) {
    if (k < 0 || k > 2) return fail(Err::E_PATH, "heater 0..2");
    Heater& h = heat_[k];
    if (!cfg_.heater_fitted[k]) return fail(Err::E_RANGE, "spare channel: no heater fitted");
    if (!in(Ch::heat_ok)) return fail(Err::E_SAFETY, "HEAT relay off");
    if (h.sw_trip || in(k == 1 ? Ch::heater1_ot : k == 0 ? Ch::heater0_ot : Ch::heater2_ot)) return fail(Err::E_OVERTEMP_SW, "over-temperature latched");
    if (!h.sensor_ok) return fail(Err::E_SENSOR, "RTD fault");
    if (eq(rest, "profile")) {
      int steps = doc.get(args, "steps");
      int n = doc.size(steps);
      if (n < 1 || n > Profile::kMaxSteps) return fail(Err::E_BADREQ, "args.steps: 1..16 x [degC, ramp s, soak s]");
      ProfileStep ps[Profile::kMaxSteps];
      for (int i = 0; i < n; ++i) {
        int e = doc.child(steps, i);
        double c = 0, r = 0, s = 0;
        if (!doc.num(doc.child(e, 0), c) || !doc.num(doc.child(e, 1), r) || !doc.num(doc.child(e, 2), s)) return fail(Err::E_BADREQ, "step: [degC, ramp s, soak s]");
        ps[i] = ProfileStep{static_cast<float>(c), static_cast<float>(r), static_cast<float>(s)};
      }
      if (!h.profile.load(ps, n, cfg_.heater_max_c)) return fail(Err::E_RANGE, "profile step above 200 degC or negative time");
      if (h.mode == Heater::Mode::Off) { h.pid.reset(h.temp, 0); h.t_ctrl = now_; }
      h.profile.start(h.mode == Heater::Mode::Off ? h.temp : h.sp);
      h.mode = Heater::Mode::Profile;
      return Status::Ok();
    }
    if (eq(rest, "autotune")) {
      double sp = 0, hy = 1.0, cyc = 3;
      if (!doc.num(doc.get(args, "setpoint_c"), sp) || sp < cfg_.heater_min_c || sp > cfg_.heater_max_c - 10)
        return fail(Err::E_RANGE, "args.setpoint_c 30..190 degC");
      doc.num(doc.get(args, "hyst_c"), hy);
      doc.num(doc.get(args, "cycles"), cyc);
      h.tune.start(static_cast<float>(sp), static_cast<float>(hy), 0.0f, 1.0f, static_cast<int>(cyc), 7200.0f);
      h.mode = Heater::Mode::Autotune;
      h.t_ctrl = now_;
      return Status::Ok();
    }
    return fail(Err::E_PATH, "heater: run profile | autotune");
  }
  if (split_idx(path, "spin/", k, rest)) {
    if (k < 0 || k > 1) return fail(Err::E_PATH, "spin 0..1");
    Spin& s = spin_[k];
    if (eq(rest, "recipe")) {
      if (s.recipe.size() == 0) return fail(Err::E_BADREQ, "set a recipe first");
      if (s.mode != Spin::Mode::Idle) return fail(Err::E_BUSY, "spindle not idle");
      Status ok = check_spin_start(static_cast<Station>(k), v, airflow_holdoff_);
      if (!ok.ok()) return ok;
      s.pid.reset(s.meas, 0);
      s.recipe.start(s.meas);
      s.mode = Spin::Mode::Recipe;
      s.t_mode = now_;
      return Status::Ok();
    }
    if (eq(rest, "index")) {
      if (s.mode != Spin::Mode::Idle) return fail(Err::E_BUSY, "spindle not idle");
      Status ok = check_spin_start(static_cast<Station>(k), v, airflow_holdoff_);
      if (!ok.ok()) return ok;
      s.pid.reset(s.meas, 0);
      s.mode = Spin::Mode::Index;
      s.t_mode = now_;
      s.index_count0 = hal_.tach_index_count(k ? Ch::wet_tach : Ch::cts_tach);
      s.pending_index_id = id;
      deferred = true;
      return Status::Ok();
    }
    return fail(Err::E_PATH, "spin: run recipe | index | lid");
  }
  if (eq(path, "wet/0/dispense") || eq(path, "wet/0/rinse")) {
    WetLine l = WetLine::DI;
    double ms = 0;
    if (eq(path, "wet/0/dispense") && !parse_line(doc.str(doc.get(args, "line")), l)) return fail(Err::E_BADREQ, "args.line: OX IOD ACE IPA DI");
    if (!doc.num(doc.get(args, "ms"), ms) || ms <= 0 || ms > 60000) return fail(Err::E_RANGE, "args.ms 1..60000");
    if (is_solvent(l) && ms > cfg_.solvent_pulse_max_ms) return fail(Err::E_RANGE, "solvent pulse <= 3500 ms (HB7 limiter 3.6-4.4 s)");
    if (eq(path, "wet/0/rinse") && drain_ != Stream::AQ) return fail(Err::E_NODRAIN, "rinse goes to the AQ drain");
    if (disp_line_ >= 0) return fail(Err::E_BUSY, "dispense running");
    if (airflow_holdoff_) return fail(Err::E_INTERLOCK, "30 s purge after airflow loss");
    if (!in(Ch::shutter_closed) || act_[3].phase != 0) return fail(Err::E_INTERLOCK, "WET shutter not closed");
    Status ok = check_dispense(l, v, drain_, di_quality_ok_ || l == WetLine::DI);
    if (!ok.ok()) return ok;
    disp_line_ = static_cast<int>(l);
    disp_t0_ = now_;
    disp_end_ = now_ + static_cast<uint32_t>(ms);
    dout_[I(line_valve(l))] = true;
    if (l == WetLine::OX) dout_[I(Ch::P_OX)] = true;
    if (l == WetLine::IOD) dout_[I(Ch::P_IOD)] = true;
    if (is_solvent(l)) dout_[I(Ch::P_SOL)] = true;
    if (l == WetLine::DI) dout_[I(Ch::P_AQ)] = true;
    return Status::Ok();
  }
  if (eq(path, "wet/0/dry")) {
    double ms = 0;
    if (!doc.num(doc.get(args, "ms"), ms) || ms <= 0 || ms > 120000) return fail(Err::E_RANGE, "args.ms 1..120000");
    if (!in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off");
    if (!in(Ch::wet_lid_closed)) return fail(Err::E_INTERLOCK, "WET lid not closed");
    dout_[I(Ch::V16_knife)] = true;
    knife_end_ = now_ + static_cast<uint32_t>(ms);
    return Status::Ok();
  }
  if (eq(path, "wet/0/di_check")) {
    // WET-BNC 4.2: rinse to the AQ drain with no wafer, read the DI at the conductivity cell.
    if (disp_line_ != static_cast<int>(WetLine::DI) || drain_ != Stream::AQ) return fail(Err::E_INTERLOCK, "run wet/0/rinse to AQ first");
    di_last_rho_ = ec_.last_rho();
    di_quality_ok_ = di_last_rho_ >= 5.0f;
    if (!di_quality_ok_) return fail(Err::E_DI_QUALITY, "DI below 5 MOhm cm at 25 degC");
    reply_ok_value_num(id, roundf(di_last_rho_ * 100) / 100);
    deferred = true;
    return Status::Ok();
  }
  if (split_idx(path, "valve/", k, rest) && eq(rest, "pulse_ms")) {
    const ValveMap* vm = find_valve(k);
    if (!vm) return fail(Err::E_PATH, "valve not switchable directly");
    if (!doc.num(doc.get(args, "ms"), x) && !doc.num(doc.get(0, "value"), x)) return fail(Err::E_BADREQ, "args.ms");
    if (x < 1 || x > 10000) return fail(Err::E_RANGE, "1..10000 ms");
    if (vm->chuck_station >= 0) {
      Status ok = check_chuck_release(static_cast<Station>(vm->chuck_station), spin_[vm->chuck_station].meas, spin_[vm->chuck_station].en);
      if (!ok.ok()) return ok;
    }
    if (vm->ch == Ch::V9_resist || vm->ch == Ch::V10_ebr) {
      if (!in(Ch::wet_permit)) return fail(Err::E_SAFETY, "WET PERMIT off");
      if (!in(Ch::cts_lid_closed)) return fail(Err::E_INTERLOCK, "CTS lid not closed");
    }
    dout_[I(vm->ch)] = true;
    pulse_end_[I(vm->ch)] = now_ + static_cast<uint32_t>(x);
    return Status::Ok();
  }
  if (eq(path, "safety/guard_unlock")) {
    const char* side = doc.str(doc.get(args, "side"));
    double s = 5;
    doc.num(doc.get(args, "s"), s);
    if (!side || (!eq(side, "L") && !eq(side, "R"))) return fail(Err::E_BADREQ, "args.side L | R");
    if (s <= 0 || s > 30) return fail(Err::E_RANGE, "args.s 0..30");
    // SF-11: the lock supply passes K5A/K5B NC first; the firmware also checks the arm is unpowered.
    if (in(Ch::arm_power)) return fail(Err::E_INTERLOCK, "arm powered: park and drop the ARM OFF request first");
    int sd = eq(side, "R");
    dout_[I(sd ? Ch::guard_unlock_R : Ch::guard_unlock_L)] = true;
    unlock_end_[sd] = now_ + static_cast<uint32_t>(s * 1000);
    return Status::Ok();
  }
  if (eq(path, "atc/run")) {
    const char* a = action();
    bool permit = false;
    double slot = 0;
    doc.boolean(doc.get(args, "permit"), permit);
    doc.num(doc.get(args, "slot"), slot);
    if (!a || (!eq(a, "open") && !eq(a, "close"))) return fail(Err::E_BADREQ, "action: open | close");
    if (atc_dir_ != 0) return fail(Err::E_BUSY, "changer moving");
    if (eq(a, "open")) {
      Status ok = check_atc_open(permit, static_cast<int>(slot), v, i2c_.dock_state);
      if (!ok.ok()) return ok;
    }
    atc_dir_ = eq(a, "open") ? 1 : -1;
    atc_t0_ = now_;
    atc_id_ = id;
    deferred = true;
    return Status::Ok();
  }
  if (split_idx(path, "feeder/", k, rest) && eq(rest, "advance")) {
    double pockets = 0;
    if (!doc.num(doc.get(args, "pockets"), pockets) || pockets < 1 || pockets > 100) return fail(Err::E_RANGE, "args.pockets 1..100");
    Status s = feeder_queue(id, static_cast<uint8_t>(k), 6, 1, static_cast<uint16_t>(pockets), 0);
    if (s.ok()) deferred = true;
    return s;
  }
  return fail(Err::E_PATH, "not runnable");
}

}  // namespace iob
