// FW-IO host unit tests, pure modules: JSON, PID + auto-tune, profile, ramp tables, Modbus, interlocks,
// WET latch model, EC rule (FW-IO-R19). Plane: MCORE-53 (FW-IO).
#include <math.h>
#include <string.h>

#include <initializer_list>

#include "interlock.h"
#include "json.h"
#include "modbus.h"
#include "pid.h"
#include "profile.h"
#include "ramp.h"
#include "tiny_test.h"

using namespace iob;

// ------------------------------------------------------------------ JSON
TEST(json_parses_request) {
  JsonDoc d;
  const char* l = "{\"id\": 44, \"op\":\"run\", \"path\":\"heater/1/profile\", \"args\":{\"steps\":[[115,60,90],[150,0,600]]}}";
  CHECK(d.parse(l, static_cast<int>(strlen(l))));
  long id = 0;
  CHECK(d.integer(d.get(0, "id"), id) && id == 44);
  CHECK(strcmp(d.str(d.get(0, "op")), "run") == 0);
  int steps = d.get(d.get(0, "args"), "steps");
  CHECK(d.size(steps) == 2);
  double v = 0;
  CHECK(d.num(d.child(d.child(steps, 1), 2), v) && v == 600);
}

TEST(json_rejects_bad_input) {
  JsonDoc d;
  const char* bad[] = {"", "[]", "{", "{\"id\":1,}", "{\"id\":01x}", "{\"a\":\"\\u0041\"}", "{\"id\":1} x", "{\"a\":tru}"};
  for (const char* b : bad) CHECK(!d.parse(b, static_cast<int>(strlen(b))));
  char big[kMaxLine + 10];
  memset(big, ' ', sizeof big);
  big[0] = '{';
  big[sizeof big - 1] = '}';
  CHECK(!d.parse(big, sizeof big));  // > 1024 bytes
}

TEST(json_escapes_and_types) {
  JsonDoc d;
  const char* l = "{\"s\":\"a\\\"b\\\\c\\n\",\"t\":true,\"f\":false,\"n\":null,\"x\":-1.5e2}";
  CHECK(d.parse(l, static_cast<int>(strlen(l))));
  CHECK(strcmp(d.str(d.get(0, "s")), "a\"b\\c\n") == 0);
  bool b = false;
  CHECK(d.boolean(d.get(0, "t"), b) && b);
  CHECK(d.boolean(d.get(0, "f"), b) && !b);
  CHECK(d.node(d.get(0, "n")).type == JType::Null);
  double x = 0;
  CHECK(d.num(d.get(0, "x"), x) && x == -150);
  long i = 0;
  CHECK(!d.integer(d.get(0, "x"), i) || i == -150);
}

TEST(json_writer_roundtrip) {
  char b[128];
  JsonWriter w(b, sizeof b);
  w.open_obj().key("a").num(1.5).key("s").str("q\"x").key("l").open_arr().integer(1).integer(2).close_arr().close_obj();
  CHECK(strcmp(b, "{\"a\":1.5,\"s\":\"q\\\"x\",\"l\":[1,2]}") == 0);
  JsonDoc d;
  CHECK(d.parse(b, w.len()));
  char tiny[8];
  JsonWriter t(tiny, sizeof tiny);
  t.str("0123456789");
  CHECK(!t.ok());
}

// ------------------------------------------------------------------ PID
// First-order plant y' = (K u - y) / tau
static float run_pid(Pid& p, float K, float tau, float sp, float secs, float dt, float* overshoot) {
  float y = 0, peak = 0;
  for (float t = 0; t < secs; t += dt) {
    float u = p.step(sp, y, 0, dt);
    y += (K * u - y) * dt / tau;
    if (y > peak) peak = y;
  }
  if (overshoot) *overshoot = peak - sp;
  return y;
}

TEST(pid_converges_without_overshoot) {
  Pid p;
  p.set_gains({0.5f, 1.0f, 0.0f, 0.1f});
  p.set_limits(0, 1);
  float ov = 0;
  float y = run_pid(p, 10.0f, 1.0f, 5.0f, 20.0f, 0.001f, &ov);
  CHECK_NEAR(y, 5.0, 0.01);
  CHECK(ov < 0.25f);
}

TEST(pid_anti_windup_limits_overshoot) {
  // Saturate for a long time (sp unreachable), then lower sp: with conditional integration the output leaves
  // saturation at once instead of unwinding a huge integral.
  Pid p;
  p.set_gains({0.2f, 2.0f, 0.0f, 0.1f});
  p.set_limits(0, 1);
  float y = 0;
  for (int i = 0; i < 60000; ++i) { float u = p.step(50.0f, y, 0, 0.001f); y += (10.0f * u - y) * 0.001f; }
  CHECK_NEAR(y, 10.0, 0.05);
  CHECK(p.integral() <= 1.0f + 1e-6f);
  float peak = 0;
  for (int i = 0; i < 30000; ++i) { float u = p.step(5.0f, y, 0, 0.001f); y += (10.0f * u - y) * 0.001f; peak = i > 5000 ? fmaxf(peak, y) : peak; }
  CHECK_NEAR(y, 5.0, 0.05);
  CHECK(peak < 5.5f);
}

TEST(pid_feedforward_and_derivative) {
  Pid p;
  p.set_gains({0.0f, 0.0f, 0.0f, 1.0f});
  p.set_limits(0, 1);
  CHECK_NEAR(p.step(10, 0, 0.3f, 0.1f), 0.3, 1e-6);  // pure feedforward
  Pid d;
  d.set_gains({1.0f, 0.0f, 1.0f, 0.01f});
  d.set_limits(-100, 100);
  d.reset(0);
  float u1 = d.step(0, 0, 0, 0.01f);
  float u2 = d.step(0, 1, 0, 0.01f);  // pv jumps up: derivative on measurement pushes down
  CHECK_NEAR(u1, 0.0, 1e-6);
  CHECK(u2 < -1.0f);
}

TEST(autotune_on_hotplate_model) {
  // CUR-HOT plant (calcs C): C 614 J/K, G 0.303 W/K, 250 W, sensor lag 5 s; relay around 150 degC.
  RelayAutotune at;
  at.start(150.0f, 0.5f, 0.0f, 1.0f, 3, 7200.0f);
  double T = 140, Ts = 140;
  float dt = 0.1f;
  for (int i = 0; i < 72000 && at.state() == RelayAutotune::State::Running; ++i) {
    float u = at.step(static_cast<float>(Ts), dt);
    T += (250.0 * u - 0.303 * (T - 25.0)) * dt / 614.0;
    Ts += (T - Ts) * dt / 5.0;
  }
  CHECK(at.state() == RelayAutotune::State::Done);
  CHECK(at.ku() > 0.05f && at.pu() > 5.0f);
  PidGains g = at.result();
  CHECK(g.kp > 0 && g.ti_s > 0);
  // the tuned PI holds 150 degC within 0.5 degC after settling
  Pid p;
  p.set_gains(g);
  p.set_limits(0, 1);
  p.reset(static_cast<float>(Ts), 0.26f);
  double err = 0;
  for (int i = 0; i < 36000; ++i) {
    float ff = static_cast<float>(0.303 * (150.0 - 25.0) / 250.0);
    float u = p.step(150.0f, static_cast<float>(Ts), ff, dt);
    T += (250.0 * u - 0.303 * (T - 25.0)) * dt / 614.0;
    Ts += (T - Ts) * dt / 5.0;
    if (i > 18000) err = fmax(err, fabs(Ts - 150.0));
  }
  CHECK(err < 0.5);
}

TEST(autotune_times_out_without_oscillation) {
  RelayAutotune at;
  at.start(150, 0.5f, 0, 1, 3, 10.0f);
  for (int i = 0; i < 200; ++i) at.step(25.0f, 0.1f);  // never reaches the setpoint
  CHECK(at.state() == RelayAutotune::State::Failed);
}

// ------------------------------------------------------------------ profile
TEST(profile_ramp_and_soak) {
  Profile p;
  ProfileStep s[] = {{115, 60, 90}, {150, 0, 30}};
  CHECK(p.load(s, 2, 200));
  p.start(25);
  float slope = 0, sp = 0;
  for (int i = 0; i < 300; ++i) sp = p.step(0.1f, slope);  // t = 30 s: half way up the ramp
  CHECK_NEAR(sp, 70.0, 0.2);
  CHECK_NEAR(slope, 1.5, 1e-3);
  for (int i = 0; i < 600; ++i) sp = p.step(0.1f, slope);  // t = 90 s: in the soak
  CHECK_NEAR(sp, 115.0, 1e-3);
  CHECK_NEAR(slope, 0.0, 1e-6);
  for (int i = 0; i < 700; ++i) sp = p.step(0.1f, slope);  // t = 160 s: step 2 (step change)
  CHECK_NEAR(sp, 150.0, 1e-3);
  CHECK(p.index() == 1);
  for (int i = 0; i < 400; ++i) sp = p.step(0.1f, slope);
  CHECK(p.done() && !p.running());
}

TEST(profile_rejects_above_software_limit) {
  Profile p;
  ProfileStep hot[] = {{201, 10, 10}};
  CHECK(!p.load(hot, 1, 200));
  ProfileStep neg[] = {{100, -1, 10}};
  CHECK(!p.load(neg, 1, 200));
  CHECK(!p.load(neg, 0, 200));
}

// ------------------------------------------------------------------ ramp tables
TEST(slew_limits_rate) {
  float x = 0;
  for (int i = 0; i < 500; ++i) x = slew(x, 3000, 3000, 0.001f);
  CHECK_NEAR(x, 1500, 0.5);
  for (int i = 0; i < 1000; ++i) x = slew(x, 3000, 3000, 0.001f);
  CHECK_NEAR(x, 3000, 1e-3);
}

TEST(spin_step_limits) {
  CHECK(check_step({4640, 3000, 30, DispenseAct::None, 0}, kCtsLimits, 1e9f) == nullptr);
  CHECK(check_step({200, 3000, 30, DispenseAct::None, 0}, kCtsLimits, 1e9f) != nullptr);   // < 300 rpm CTS
  CHECK(check_step({6500, 3000, 30, DispenseAct::None, 0}, kCtsLimits, 1e9f) != nullptr);  // > 6000
  CHECK(check_step({3000, 3500, 30, DispenseAct::None, 0}, kCtsLimits, 1e9f) != nullptr);  // ramp > 3000
  CHECK(check_step({60, 500, 60, DispenseAct::None, 0}, kWetLimits, 1e9f) == nullptr);     // WET puddle
  CHECK(check_step({110, 500, 10, DispenseAct::None, 0}, kWetLimits, 100) != nullptr);     // solvent cap
  CHECK(check_step({3100, 500, 10, DispenseAct::None, 0}, kWetLimits, 1e9f) != nullptr);
  CHECK(check_step({500, 500, 5, DispenseAct::V9_Resist, 0}, kCtsLimits, 1e9f) != nullptr);  // pulse 0
}

TEST(spin_recipe_timeline) {
  // CTS default recipe (CTS-SPN 4.2): 500 rpm 5 s -> 4640 rpm 30 s at 3000 rpm/s -> 1000 rpm EBR -> 2000 rpm 10 s
  SpinStep st[] = {{500, 1000, 5, DispenseAct::V9_Resist, 300}, {4640, 3000, 30, DispenseAct::None, 0},
                   {1000, 3000, 2, DispenseAct::V10_Ebr, 200}, {2000, 3000, 10, DispenseAct::None, 0}};
  SpinRecipe r;
  CHECK(r.load(st, 4, kCtsLimits, 1e9f) == nullptr);
  r.start(0);
  float rpm = 0, t = 0;
  int fires = 0, fired_first = -1;
  while (r.running() && t < 200) {
    int fire = -1;
    float cmd = r.step(0.001f, rpm, fire);
    rpm += (cmd - rpm) * 0.001f / 0.05f;  // fast plant
    if (fire >= 0) { ++fires; if (fired_first < 0) fired_first = fire; }
    t += 0.001f;
  }
  CHECK(r.done());
  CHECK(fires == 2 && fired_first == 0);
  // 0.5 + 5 + 1.38 + 30 + 1.21 + 2 + 0.33 + 10 = 50.4 s plus settling
  CHECK(t > 50.0f && t < 52.0f);
}

// ------------------------------------------------------------------ Modbus
TEST(modbus_crc_known_vector) {
  // Modbus over Serial Line spec example: 01 03 00 00 00 0A -> CRC C5 CD (low byte first)
  uint8_t f[8];
  int n = mb_read_holding(f, 1, 0, 10);
  CHECK(n == 8);
  CHECK(f[6] == 0xC5 && f[7] == 0xCD);
  uint8_t w[8];
  mb_write_single(w, 2, 1, 3);
  CHECK(modbus_crc16(w, 6) == (w[6] | w[7] << 8));
}

TEST(modbus_parse_responses) {
  uint8_t r[] = {0x01, 0x03, 0x04, 0x00, 0x01, 0x00, 0x2A, 0, 0};
  uint16_t c = modbus_crc16(r, 7);
  r[7] = c & 0xFF; r[8] = c >> 8;
  uint16_t regs[4];
  int nr = 0;
  uint8_t exc = 0;
  CHECK(mb_parse(r, 9, 1, 3, regs, 4, nr, exc) == MbResult::Ok);
  CHECK(nr == 2 && regs[0] == 1 && regs[1] == 42);
  CHECK(mb_parse(r, 5, 1, 3, regs, 4, nr, exc) == MbResult::Incomplete);
  CHECK(mb_parse(r, 9, 2, 3, regs, 4, nr, exc) == MbResult::WrongAddr);
  r[8] ^= 1;
  CHECK(mb_parse(r, 9, 1, 3, regs, 4, nr, exc) == MbResult::BadCrc);
  uint8_t e[] = {0x03, 0x86, 0x02, 0, 0};
  c = modbus_crc16(e, 3);
  e[3] = c & 0xFF; e[4] = c >> 8;
  CHECK(mb_parse(e, 5, 3, 6, regs, 4, nr, exc) == MbResult::Exception && exc == 2);
  CHECK(mb_t35_us(115200) == 1750);
  CHECK(mb_char_us(115200) == 96);
}

// ------------------------------------------------------------------ interlocks
struct Io {
  bool din[kNumCh] = {};
  HwStatus st;
  View v() { return View{din, &st}; }
  void set(Ch c, bool b) { din[static_cast<int>(c)] = b; }
};

static Io healthy() {
  Io io;
  for (Ch c : {Ch::main_ok, Ch::wet_permit, Ch::cts_vac_ok, Ch::cts_lid_closed, Ch::cts_lock_bolt, Ch::cts_chain,
               Ch::wet_vac_ok, Ch::wet_lid_closed, Ch::wet_lock_pin, Ch::wet_chain, Ch::shutter_closed, Ch::sbx_flow})
    io.set(c, true);
  io.st.aqx = io.st.slv = false;
  return io;
}

TEST(spin_start_interlocks) {
  Io io = healthy();
  CHECK(check_spin_start(Station::CTS, io.v(), false).ok());
  CHECK(check_spin_start(Station::WET, io.v(), false).ok());
  io.set(Ch::cts_vac_ok, false);
  CHECK(check_spin_start(Station::CTS, io.v(), false).code == Err::E_NOVAC);
  io = healthy();
  io.set(Ch::cts_lock_bolt, false);
  CHECK(check_spin_start(Station::CTS, io.v(), false).code == Err::E_INTERLOCK);
  io = healthy();
  io.set(Ch::main_ok, false);
  CHECK(check_spin_start(Station::CTS, io.v(), false).code == Err::E_SAFETY);
  io = healthy();
  CHECK(check_spin_start(Station::WET, io.v(), true).code == Err::E_INTERLOCK);  // 30 s purge
  io.st.overspeed_trip = true;
  CHECK(check_spin_start(Station::WET, io.v(), false).code == Err::E_OVERSPEED_HW);
  io = healthy();
  io.set(Ch::wet_permit, false);
  CHECK(check_spin_start(Station::WET, io.v(), false).code == Err::E_SAFETY);
}

TEST(lid_unlock_and_chuck_release) {
  Io io = healthy();
  io.st.zero_cts = true;
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, false, true).ok());
  CHECK(check_lid_unlock(Station::CTS, io.v(), 30, false, true).code == Err::E_INTERLOCK);
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, true, true).code == Err::E_INTERLOCK);
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, false, false).code == Err::E_INTERLOCK);  // not quiet 0.5 s yet
  io.st.zero_cts = false;  // firmware says 0, hardware not yet: wait for HB2
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, false, true).code == Err::E_INTERLOCK);
  io.st.valid = false;     // read-back not fitted: the firmware's own zero rule decides, HB2 still gates the coil
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, false, true).ok());
  CHECK(check_lid_unlock(Station::CTS, io.v(), 0, false, false).code == Err::E_INTERLOCK);
  CHECK(check_chuck_release(Station::WET, 50, false).code == Err::E_INTERLOCK);
  CHECK(check_chuck_release(Station::WET, 0, false).ok());
}

TEST(drain_segregation_hb4) {
  Io io = healthy();
  WetModel m;
  m.power_up();  // AQX and SLV set at power-up, like the hardware
  CHECK(check_drain(Stream::OX, io.v(), m).code == Err::E_NOTCLEAN);
  CHECK(check_drain(Stream::SOL, io.v(), m).code == Err::E_NOTCLEAN);
  CHECK(check_drain(Stream::AQ, io.v(), m).ok());
  io.set(Ch::level_AQ, true);
  CHECK(check_drain(Stream::AQ, io.v(), m).code == Err::E_NODRAIN);
}

TEST(wet_model_rinse_resets_latches) {
  Io io = healthy();
  bool dout[kNumCh] = {};
  WetModel m;
  m.power_up();
  // DI to the AQ drain for 24 s with EC OK -> both latches reset
  io.set(Ch::drain_AQ_open, true);
  dout[static_cast<int>(Ch::V23_disp_DI)] = true;
  for (int i = 0; i < 239; ++i) m.update(io.v(), dout, true, 100);
  CHECK(m.slv() && m.aqx());  // 23.9 s: not yet
  m.update(io.v(), dout, true, 100);
  CHECK(!m.slv() && !m.aqx());
  // without EC OK only SLV resets (AQX needs the timer AND the firmware EC check)
  m.power_up();
  for (int i = 0; i < 250; ++i) m.update(io.v(), dout, false, 100);
  CHECK(!m.slv() && m.aqx());
  // an interrupted rinse restarts the timer
  m.power_up();
  for (int i = 0; i < 200; ++i) m.update(io.v(), dout, true, 100);
  io.set(Ch::drain_AQ_open, false);
  m.update(io.v(), dout, true, 100);
  io.set(Ch::drain_AQ_open, true);
  for (int i = 0; i < 200; ++i) m.update(io.v(), dout, true, 100);
  CHECK(m.slv());
  // an OX drain sets AQX again, a SOL drain sets SLV
  m.power_up();
  for (int i = 0; i < 250; ++i) m.update(io.v(), dout, true, 100);
  io.set(Ch::drain_AQ_open, false);
  io.set(Ch::drain_OX_open, true);
  m.update(io.v(), dout, true, 100);
  CHECK(m.aqx() && !m.slv());
  CHECK(check_drain(Stream::SOL, io.v(), m).code == Err::E_NOTCLEAN);
  CHECK(check_drain(Stream::IOD, io.v(), m).ok());
}

TEST(hardware_bits_win_over_the_model) {
  Io io = healthy();
  WetModel m;
  bool dout[kNumCh] = {};
  io.set(Ch::drain_AQ_open, true);
  dout[static_cast<int>(Ch::V23_disp_DI)] = true;
  m.power_up();
  for (int i = 0; i < 250; ++i) m.update(io.v(), dout, true, 100);
  CHECK(!m.slv());
  io.st.slv = true;  // hardware latch still set (its timer is at the slow end of 21.6-26.4 s)
  CHECK(check_drain(Stream::OX, io.v(), m).code == Err::E_NOTCLEAN);
}

TEST(readback_unavailable_is_never_ok) {
  // Q2 (PM, PR #74): with no read-back the hardware fields are ignored, never read as "clean" or "OK"
  Io io = healthy();
  WetModel m;
  m.power_up();               // model: AQX, SLV set
  io.st.aqx = io.st.slv = false;
  io.st.valid = false;
  CHECK(check_drain(Stream::OX, io.v(), m).code == Err::E_NOTCLEAN);   // the model still refuses
  io.st.overspeed_trip = true;  // garbage in an unfitted bit must not refuse or permit anything
  CHECK(check_spin_start(Station::WET, io.v(), false).ok());
}

TEST(dispense_rules) {
  Io io = healthy();
  // OX needs the OX drain open
  CHECK(check_dispense(WetLine::OX, io.v(), Stream::NONE, true).code == Err::E_NODRAIN);
  io.set(Ch::drain_OX_open, true);
  CHECK(check_dispense(WetLine::OX, io.v(), Stream::OX, true).ok());
  CHECK(check_dispense(WetLine::ACE, io.v(), Stream::OX, true).code == Err::E_NODRAIN);
  io.set(Ch::shutter_closed, false);
  CHECK(check_dispense(WetLine::OX, io.v(), Stream::OX, true).code == Err::E_INTERLOCK);
  io = healthy();
  io.set(Ch::drain_SOL_open, true);
  CHECK(check_dispense(WetLine::IPA, io.v(), Stream::SOL, true).ok());
  io.st.limiter_tripped = true;
  CHECK(check_dispense(WetLine::IPA, io.v(), Stream::SOL, true).code == Err::E_INTERLOCK);
  io.st.limiter_tripped = false;
  io.set(Ch::sbx_flow, false);
  CHECK(check_dispense(WetLine::IPA, io.v(), Stream::SOL, true).code == Err::E_NODRAIN);
  io = healthy();
  io.set(Ch::drain_AQ_open, true);
  CHECK(check_dispense(WetLine::DI, io.v(), Stream::AQ, true).ok());
  CHECK(check_dispense(WetLine::OX, io.v(), Stream::AQ, false).code == Err::E_DI_QUALITY);
  io.set(Ch::bowl_level_high, true);
  CHECK(check_dispense(WetLine::DI, io.v(), Stream::AQ, true).code == Err::E_INTERLOCK);
  io = healthy();
  io.set(Ch::wet_permit, false);
  CHECK(check_dispense(WetLine::DI, io.v(), Stream::AQ, true).code == Err::E_SAFETY);
}

TEST(ec_rule_needs_five_seconds) {
  EcRule r;
  CHECK_NEAR(EcRule::rho25(0.8f, 25.0f), 1.25, 1e-4);   // air-equilibrated DI (WET-BNC F2)
  CHECK_NEAR(EcRule::rho25(0.88f, 30.0f), 1.25, 1e-3);  // 2 %/K compensation
  for (int i = 0; i < 49; ++i) r.update(0.8f, 25, true, true, 100);
  CHECK(!r.ok());
  r.update(0.8f, 25, true, true, 100);
  CHECK(r.ok());
  r.update(0.8f, 25, true, false, 100);  // AQ drain closed: drops at once
  CHECK(!r.ok());
  for (int i = 0; i < 60; ++i) r.update(0.9f, 25, true, true, 100);  // 1.11 MOhm cm: never
  CHECK(!r.ok());
  for (int i = 0; i < 60; ++i) r.update(0.1f, 25, false, true, 100);  // sensor fault: never
  CHECK(!r.ok());
}

TEST(tool_rules) {
  Io io = healthy();
  CHECK(check_atc_open(false, 0, io.v(), 1).code == Err::E_NOTPRESENT);
  CHECK(check_atc_open(true, 0, io.v(), 1).ok());
  CHECK(check_atc_open(true, 0, io.v(), 2).code == Err::E_NOTPRESENT);
  CHECK(check_atc_open(true, 3, io.v(), 0).code == Err::E_NOTPRESENT);
  io.set(Ch::rck_present_3, true);
  CHECK(check_atc_open(true, 3, io.v(), 0).ok());
  CHECK(check_atc_open(true, 6, io.v(), 0).code == Err::E_RANGE);
  CHECK(check_dock_rails(1, true).ok());
  CHECK(check_dock_rails(2, true).code == Err::E_NOTSEATED);
  CHECK(check_dock_rails(1, false).code == Err::E_SENSOR);
}

TEST(names_round_trip) {
  for (int i = 0; i < static_cast<int>(WetLine::COUNT); ++i) {
    WetLine l;
    CHECK(parse_line(line_name(static_cast<WetLine>(i)), l) && static_cast<int>(l) == i);
  }
  Stream s;
  CHECK(parse_stream("SOL", s) && s == Stream::SOL);
  CHECK(!parse_stream("XYZ", s));
  CHECK(!parse_line(nullptr, *reinterpret_cast<WetLine*>(&s)));
  CHECK(drain_valve(Stream::NONE) == Ch::COUNT);
  CHECK(line_valve(WetLine::DI) == Ch::V23_disp_DI);
}

TEST(error_names_complete) {
  for (int e = 0; e < static_cast<int>(Err::COUNT); ++e) CHECK(strlen(err_name(static_cast<Err>(e))) > 1);
  CHECK(strcmp(err_name(Err::E_NOTCLEAN), "E_NOTCLEAN") == 0);
}
