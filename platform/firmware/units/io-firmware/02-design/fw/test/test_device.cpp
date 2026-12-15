// FW-IO host tests on the whole core with the simulator HAL: power-up state, watchdog timing, heater control and
// limits, spin interlocks, the WET latch path and the hardware-block read-backs (FW-IO-R04, R07, R08, R10-R12).
// Plane: MCORE-53 (FW-IO).
#include <math.h>
#include <stdio.h>
#include <string.h>

#include <string>

#include "device.h"
#include "sim_hal.h"
#include "tiny_test.h"

using namespace iob;

namespace {

struct Rig {
  SimHal hal;
  Device dev{hal};
  long next_id = 1;
  Rig() { ms(5); }
  void ms(long n) { for (long i = 0; i < n; ++i) { hal.step_ms(); dev.tick(); } }
  // Runs `s` seconds pinging every 0.5 s (a live host).
  void live(double s) {
    long n = static_cast<long>(s * 1000);
    for (long i = 0; i < n; i += 500) { ping(); ms(n - i < 500 ? n - i : 500); }
  }
  void ping() { req("{\"op\":\"ping\"}"); }
  // Sends a request (the id is added) and returns the reply line for that id.
  std::string req(const std::string& body) {
    long id = next_id++;
    std::string l = "{\"id\":" + std::to_string(id) + "," + body.substr(1);
    hal.lines().clear();
    dev.feed_line(l.data(), static_cast<int>(l.size()));
    std::string key = "{\"id\":" + std::to_string(id) + ",";
    for (auto& s : hal.lines()) if (s.rfind(key, 0) == 0) return s;
    return "";
  }
  bool ok(const std::string& r) { return r.find("\"ok\":true") != std::string::npos; }
  bool code(const std::string& r, const char* c) { return r.find(std::string("\"code\":\"") + c + "\"") != std::string::npos; }
  double param(const char* n) { double v = 0; hal.get_param(n, v); return v; }
};

}  // namespace

TEST(power_up_every_output_off) {
  Rig r;
  for (int c = 0; c < kNumCh; ++c) {
    ChType t = kChannels[c].type;
    if (t == ChType::DOLS || t == ChType::DOSIG || t == ChType::RLY || t == ChType::DOHS || t == ChType::DOLOG || t == ChType::DOOC)
      CHECK(!r.hal.dout(static_cast<Ch>(c)));
  }
  CHECK(r.hal.pwm(Ch::cts_pwm) == 0 && r.hal.pwm(Ch::wet_pwm) == 0 && r.hal.pwm(Ch::ffu_pwm_1) == 0);
  CHECK(r.hal.ao_v(Ch::led_scope_dim) == 0);
  CHECK(r.dev.fault_count() == 0);
}

TEST(watchdog_trips_after_two_seconds_not_before) {
  Rig r;
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"valve/1/on\",\"value\":true}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":115}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"wet/fan_run\",\"value\":true}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"led/scope/current_a\",\"value\":0.3}")));
  r.ms(2000);
  CHECK(!r.dev.watchdog_tripped());
  CHECK(r.hal.dout(Ch::V1_prs_chuck));
  r.ms(2);
  CHECK(r.dev.watchdog_tripped());
  CHECK(!r.hal.dout(Ch::V1_prs_chuck));
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);
  CHECK(!r.hal.dout(Ch::heater1_ssr));
  CHECK(r.hal.dout(Ch::fan_run));                       // RQ1: extraction kept
  CHECK_NEAR(r.hal.ao_v(Ch::led_scope_dim), 1.8, 1e-4);  // RQ1: LED kept (0.30 A x 6 V/A)
  // commands are refused until the host clears the fault
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"valve/1/on\",\"value\":true}"), "E_WATCHDOG"));
  r.ms(300);
  CHECK(r.ok(r.req("{\"op\":\"fault\",\"path\":\"clear\"}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"valve/1/on\",\"value\":true}")));
}

TEST(watchdog_stops_spindle_in_a_controlled_way) {
  Rig r;
  r.ms(600);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/ramp_rpm_s\",\"value\":3000}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":3000}")));
  r.live(3.0);
  CHECK_NEAR(r.param("cts_rpm"), 3000, 30);   // +-1 % (CTS-SPN-R01)
  r.ms(1400);                                // host silent since the last ping (live() pinged 0.5 s before its end)
  CHECK(!r.dev.watchdog_tripped());
  int k = 0;
  while (!r.dev.watchdog_tripped() && k++ < 200) r.ms(1);
  CHECK(r.dev.watchdog_tripped());
  CHECK(k > 90 && k < 110);                  // 2.0 s after the last ping (+- the 1 ms tick)
  CHECK(r.dev.spin(0).mode == Spin::Mode::Stopping);
  r.ms(300);
  double mid = r.param("cts_rpm");
  CHECK(mid > 1000 && mid < 2800);           // ramped down at 3000 rpm/s, not cut
  r.ms(2000);
  CHECK(r.param("cts_rpm") < 5);
  CHECK(!r.hal.dout(Ch::cts_en));
}

TEST(spin_regulation_and_ramp) {
  Rig r;
  r.ms(600);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/ramp_rpm_s\",\"value\":3000}")));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":300}")));
  r.live(2.0);
  CHECK_NEAR(r.param("cts_rpm"), 300, 3);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":6000}")));
  r.ms(1000);
  double at1s = r.param("cts_rpm");
  CHECK(at1s > 2600 && at1s < 3400);  // ramp-limited: 300 + 3000 rpm/s minus the plant lag
  r.live(2.5);
  CHECK_NEAR(r.param("cts_rpm"), 6000, 60);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":6500}"), "E_RANGE"));
  CHECK(r.code(r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}"), "E_INTERLOCK"));
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"valve/8/on\",\"value\":true}"), "E_INTERLOCK"));  // chuck release
}

TEST(spin_refused_without_vacuum_and_stops_on_loss) {
  Rig r;
  r.ms(600);
  r.hal.force_input("cts_vac_ok", false);
  r.ms(2);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":1000}"), "E_NOVAC"));
  r.hal.release_input("cts_vac_ok");
  r.ms(2);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":1000}")));
  r.live(1.5);
  r.hal.force_input("cts_vac_ok", false);
  r.ms(5);
  CHECK(r.dev.fault_active(Err::E_NOVAC));
  CHECK(r.dev.spin(0).mode == Spin::Mode::Stopping || r.dev.spin(0).mode == Spin::Mode::Idle);
}

TEST(lid_cycle_with_lock_and_hb2) {
  Rig r;
  r.ms(600);
  std::string a = r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}");
  CHECK(a.empty());  // deferred until the lid is up
  r.ms(1500);
  CHECK(r.dev.actuator(0).st == Actuator::St::Open);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":1000}"), "E_INTERLOCK"));
  r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"close\"}}");
  r.ms(1500);
  CHECK(r.dev.actuator(0).st == Actuator::St::Closed);
  CHECK(r.dev.in(Ch::cts_lock_bolt));
  // spin, stop, and ask for the lid before HB2 ZERO: refused; after 0.5 s of quiet it opens
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":500}")));
  r.live(1.0);
  r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":0}");
  r.ms(400);
  CHECK(r.code(r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}"), "E_INTERLOCK"));
  r.live(1.0);
  std::string rep = r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}");
  CHECK(rep.empty());
  r.ms(1500);
  CHECK(r.dev.actuator(0).st == Actuator::St::Open);
}

TEST(lid_lock_stuck_reports_e_lid) {
  Rig r;
  r.ms(600);
  r.hal.force_input("cts_lock_bolt", true);  // bolt jammed
  r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}");
  r.ms(1100);
  bool got = false;
  for (auto& l : r.hal.lines()) got |= l.find("E_LID") != std::string::npos;
  CHECK(got);
  CHECK(!r.hal.dout(Ch::V20_cts_lid));
}

TEST(heater_tracks_profile_on_cur_hot_plant) {
  // CUR-HOT-R02: +-2 degC tracking; R05: +-0.5 degC at soak. 25 -> 115 at 10 degC/min, soak.
  Rig r;
  CHECK(r.ok(r.req("{\"op\":\"run\",\"path\":\"heater/1/profile\",\"args\":{\"steps\":[[115,540,600]]}}")));
  double worst_ramp = 0, worst_soak = 0;
  for (int s = 0; s < 1150; ++s) {
    r.live(1.0);
    double sp = r.dev.heater(1).sp, t = r.param("heater1_c");
    if (s > 60 && s < 540) worst_ramp = fmax(worst_ramp, fabs(t - sp));
    if (s > 840) worst_soak = fmax(worst_soak, fabs(t - 115.0));
  }
  printf("    heater: worst ramp error %.2f K, worst soak error %.3f K\n", worst_ramp, worst_soak);
  CHECK(worst_ramp < 2.0);
  CHECK(worst_soak < 0.5);
  CHECK(r.dev.heater(1).mode == Heater::Mode::Hold);
}

TEST(heater_limits_and_software_trip) {
  Rig r;
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":201}"), "E_RANGE"));
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"heater/0/setpoint_c\",\"value\":100}"), "E_RANGE"));  // spare
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":200}")));
  r.hal.set_param("heater1_c", 205.5);  // e.g. a stuck SSR: plate above the software trip
  r.ms(2);
  CHECK(r.dev.fault_active(Err::E_OVERTEMP_SW));
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":150}"), "E_OVERTEMP_SW"));
  r.hal.set_param("heater1_c", 190);
  r.ms(300);
  r.req("{\"op\":\"fault\",\"path\":\"clear\"}");
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":150}")));
}

TEST(hb3_latch_read_back) {
  Rig r;
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":150}")));
  r.hal.set_param("heater1_c", 210.5);  // the hardware comparator trips at 210 (its own sensor)
  r.ms(3);
  CHECK(r.dev.fault_active(Err::E_OVERTEMP_HW));
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);
  // clear refused while the plate is above the clear level (195 degC): the latch is not reset
  r.hal.set_param("heater1_c", 200);
  r.ms(300);
  r.req("{\"op\":\"fault\",\"path\":\"clear\"}");
  r.ms(3);
  CHECK(r.dev.fault_active(Err::E_OVERTEMP_HW));
  // cooled: clear resets the latch and the fault goes
  r.hal.set_param("heater1_c", 150);
  r.ms(300);
  r.req("{\"op\":\"fault\",\"path\":\"clear\"}");
  r.ms(3);
  CHECK(!r.dev.fault_active(Err::E_OVERTEMP_HW));
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);  // the host must command it again
}

TEST(heater_off_while_blowers_run) {
  Rig r;
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":150}")));
  r.live(2.0);
  CHECK(r.dev.heater(1).duty > 0.5f);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/fans\",\"value\":true}")));
  r.live(1.0);
  CHECK(r.dev.heater(1).duty == 0.0f);
  CHECK(!r.hal.dout(Ch::heater1_ssr));
}

TEST(heat_relay_off_drops_the_command) {
  Rig r;
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"heater/1/setpoint_c\",\"value\":150}")));
  r.hal.force_input("heat_ok", false);
  r.ms(2);
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);
  r.hal.release_input("heat_ok");
  r.ms(2);
  CHECK(r.dev.heater(1).mode == Heater::Mode::Off);  // no automatic restart
}

TEST(hb8_wd_ok_mismatch) {
  Rig r;
  r.hal.set_param("wd_fault", 1);
  r.ms(3);
  CHECK(r.dev.fault_active(Err::E_HWMISMATCH));
}

TEST(hb1_chain_mismatch_and_stall) {
  Rig r;
  r.ms(600);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":1000}")));
  r.live(1.0);
  r.hal.force_input("cts_chain", false);  // e.g. the lid switch opens: the hardware cuts EN
  r.ms(3);
  CHECK(r.dev.fault_active(Err::E_INTERLOCK));
  r.hal.release_input("cts_chain");
  r.live(3.0);
  r.req("{\"op\":\"fault\",\"path\":\"clear\"}");
  r.hal.set_param("cts_belt_broken", 1);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/0/rpm_set\",\"value\":1000}")));
  r.live(2.5);
  CHECK(r.dev.fault_active(Err::E_HWMISMATCH) || r.dev.fault_active(Err::E_STALL));
}

TEST(wet_solvent_cap_and_overspeed_readback) {
  Rig r;
  r.ms(600);
  // SLV is set at power-up (hardware and model): the WET spindle is capped at 100 rpm
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"spin/1/rpm_set\",\"value\":300}"), "E_RANGE"));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/1/rpm_set\",\"value\":100}")));
  r.live(2.0);
  CHECK_NEAR(r.param("wet_rpm"), 100, 2);
  CHECK(!r.dev.fault_active(Err::E_OVERSPEED_HW));
  // a plant overspeed (e.g. a driver fault) trips HB6; the firmware reports and stops
  r.hal.set_param("wet_rpm", 130);
  r.ms(5);
  CHECK(r.dev.fault_active(Err::E_OVERSPEED_HW));
  r.live(2.0);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"spin/1/rpm_set\",\"value\":50}"), "E_OVERSPEED_HW"));
  r.req("{\"op\":\"fault\",\"path\":\"clear\"}");
  r.ms(5);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"spin/1/rpm_set\",\"value\":50}")));
}

TEST(wet_rinse_clears_latches_and_unlocks_streams) {
  Rig r;
  r.ms(600);
  CHECK(r.code(r.req("{\"op\":\"set\",\"path\":\"wet/0/drain\",\"value\":\"OX\"}"), "E_NOTCLEAN"));
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"wet/0/drain\",\"value\":\"AQ\"}")));
  r.ms(5);
  CHECK(r.ok(r.req("{\"op\":\"run\",\"path\":\"wet/0/rinse\",\"args\":{\"ms\":30000}}")));
  r.live(26.0);
  r.ms(2);
  std::string l = r.req("{\"op\":\"get\",\"path\":\"wet/0/latch\"}");
  CHECK(l.find("\"slv\":false") != std::string::npos);
  CHECK(l.find("\"aqx\":false") != std::string::npos);
  CHECK(!r.dev.fault_active(Err::E_HWMISMATCH));
  r.live(5.0);
  CHECK(r.ok(r.req("{\"op\":\"set\",\"path\":\"wet/0/drain\",\"value\":\"OX\"}")));
  r.ms(200);
  CHECK(r.dev.in(Ch::drain_OX_open));
}

TEST(solvent_pulse_limit) {
  Rig r;
  CHECK(r.code(r.req("{\"op\":\"run\",\"path\":\"wet/0/dispense\",\"args\":{\"line\":\"ACE\",\"ms\":4000}}"), "E_RANGE"));
}

TEST(shutter_auto_close_and_dispense_rule) {
  Rig r;
  r.ms(600);
  r.req("{\"op\":\"run\",\"path\":\"wet/shutter\",\"args\":{\"action\":\"open\"}}");
  r.live(1.0);
  CHECK(r.dev.actuator(3).st == Actuator::St::Open);
  CHECK(r.code(r.req("{\"op\":\"run\",\"path\":\"wet/0/rinse\",\"args\":{\"ms\":1000}}"), "E_NODRAIN") ||
        r.code(r.req("{\"op\":\"run\",\"path\":\"wet/0/rinse\",\"args\":{\"ms\":1000}}"), "E_INTERLOCK"));
  r.req("{\"op\":\"set\",\"path\":\"wet/0/drain\",\"value\":\"AQ\"}");
  r.ms(5);
  CHECK(r.code(r.req("{\"op\":\"run\",\"path\":\"wet/0/rinse\",\"args\":{\"ms\":1000}}"), "E_INTERLOCK"));
  r.live(20.0);
  CHECK(!r.hal.dout(Ch::V22_wet_shutter));  // closed by the firmware after 20 s
  r.live(1.0);
  CHECK(r.dev.in(Ch::shutter_closed));
}

TEST(readback_unavailable_reported_not_assumed) {
  Rig r;
  r.hal.set_param("readback_valid", 0);
  r.hal.set_param("wd_fault", 1);  // even a real WD_OK fault cannot be seen without the bits
  r.ms(600);
  CHECK(r.dev.fault_active(Err::E_SENSOR));          // "hw/readback unavailable" stays listed
  CHECK(!r.dev.fault_active(Err::E_HWMISMATCH));     // no comparison against bits that do not exist
  std::string a = r.req("{\"op\":\"get\",\"path\":\"hw/readback\"}");
  CHECK(a.find("\"unavailable\"") != std::string::npos);
  a = r.req("{\"op\":\"get\",\"path\":\"spin/0/state\"}");
  CHECK(a.find("\"zero_hw\":\"unavailable\"") != std::string::npos);
  a = r.req("{\"op\":\"get\",\"path\":\"wet/0/latch\"}");
  CHECK(a.find("\"slv_hw\":\"unavailable\"") != std::string::npos);
  CHECK(a.find("\"slv\":true") != std::string::npos);  // the model's SLV (power-up set) still applies
  // the lid still opens on the firmware zero rule; HB2 keeps gating the coil in hardware
  r.hal.set_param("wd_fault", 0);
  r.ms(5);
  r.req("{\"op\":\"run\",\"path\":\"spin/0/lid\",\"args\":{\"action\":\"open\"}}");
  r.live(1.5);
  CHECK(r.dev.actuator(0).st == Actuator::St::Open);
}
