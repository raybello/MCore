// FW-IO device core: control state machines + the ICD-06 §6.3 JSON-lines protocol (FW-IO-R01..R22).
// Portable C++17, no heap, no RTOS: the target calls tick() every 1 ms from the main loop and feed_line() for each
// received line; the host simulator does the same with a virtual clock. Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

#include "errors.h"
#include "hal.h"
#include "interlock.h"
#include "json.h"
#include "pid.h"
#include "profile.h"
#include "ramp.h"

namespace iob {

constexpr const char* kFwVersion = "0.1.0-design";
constexpr int kSchemaMajor = 1;

// ---- configuration (numbers and their sources: design.md §4, calcs/fw_io_calcs.out.md) ----
struct Config {
  uint32_t host_timeout_ms = 2000;      // R04: silent > 2.0 s (ICD-06 §6.3)
  float tach_ppr = 35.0f;               // CTS-SPN M09 35 slots; WET-BNC 35 pulses/rev (ELC-IOB calc C1)
  float spin_rpm_per_duty[2] = {8000.0f, 8000.0f};  // BLD-305S speed input full scale x pulley 2 (UNVERIFIED, OI-1)
  PidGains spin_gains{0.00010f, 0.25f, 0.0f, 0.01f}; // calcs D (duty per rpm, s)
  float spin_stop_rpm_s = 3000.0f;      // controlled stop deceleration (CTS-SPN-R01 ramp limit)
  float index_rpm = 60.0f;              // CTS-SPN §8 creep speed
  uint32_t brake_ms = 1000;
  float solvent_cap_rpm = 100.0f;       // R11 (WET-BNC 4.3; HB6 trips 117-123 rpm)
  uint32_t solvent_pulse_max_ms = 3500; // R11 (HB7 limiter 3.6-4.4 s)
  uint32_t airflow_holdoff_ms = 30000;  // WET-BNC-R07
  float heater_max_c = 200.0f;          // R12 setpoint limit (CUR-HOT software limit 200 degC)
  float heater_trip_c = 205.0f;         // R12 software trip (< HB3 208.1 degC)
  float heater_clear_c = 195.0f;        // E_OVERTEMP_SW clears below this
  float heater_min_c = 30.0f;           // lowest accepted non-zero setpoint
  bool heater_fitted[3] = {false, true, false};  // ICD-06: 0 and 2 spare, 1 = CUR-HOT
  PidGains heater_gains{0.074f, 132.0f, 0.0f, 1.0f, 3.0f}; // calcs C: SIMC, tau_c 30 s, theta 3 s (duty per K, s)
  float heater_c_j_k = 614.0f;          // CUR-HOT plant, calcs C (from CUR-HOT T3: 3.9 min 25->115 at 250 W)
  float heater_g_w_k = 0.303f;          // 53 W at 200 degC (CUR-HOT T3)
  float heater_p_w = 250.0f;            // CUR-HOT-R06
  float ambient_c = 25.0f;
  uint32_t ssr_period_ms = 1000;        // 1 Hz time-proportioning (CUR-HOT 4.1)
  float ffu_sp_pa = 3.5f;               // FRM-ENC R03/R18
  float ffu_high_duty = 0.91f;          // 0.30 m/s (calcs F; UNVERIFIED fan curve)
  uint32_t ffu_high_max_ms = 20000;     // FRM-ENC-R16 / WET-EXH-R16
  PidGains ffu_gains{0.09f, 2.0f, 0.0f, 1.0f};   // calcs F: SIMC, K 11 Pa/duty, tau 2 s
  float led_v_per_a = 6.0f;             // LDD-1000HS DIM 0-6 V for 0-1 A (UNVERIFIED, ICD-06 / ELC-IOB-R07)
  uint32_t shutter_open_max_ms = 20000; // WET-EXH-R16
  uint32_t lid_timeout_ms = 3000;       // 55 mm at ~50 mm/s = 1.1 s, x 2.7 (CTS-SPN §4)
  uint32_t shutter_timeout_ms = 2000;
  uint32_t lock_timeout_ms = 1000;
  uint32_t drain_confirm_ms = 1000;
  uint32_t feeder_timeout_ms = 20;      // calcs G
  int feeder_retries = 2;
};

// ---- faults ----
constexpr uint32_t kFaultHoldMs = 250;  // a condition not re-asserted for 250 ms is gone (covers the 10 Hz loops)
struct Fault {
  Err code = Err::OK;
  const char* path = "";
  const char* msg = "";
  bool active = false;   // condition present now
  bool latched = false;  // needs `fault clear` once the condition is gone
  uint32_t t_ms = 0;
  uint32_t seen_ms = 0;  // last time the condition was asserted; inactive after kFaultHoldMs without it
};

// ---- two-position pneumatic actuator with sensed ends (lids, shutter) ----
struct Actuator {
  enum class St : uint8_t { Closed, Opening, Open, Closing, Unknown, Fault };
  const char* path;
  Ch valve;
  bool energise_opens;   // CUR lid: de-energised = OPEN (CUR-HOT 4.1)
  Ch open_sensor;        // Ch::COUNT = none (open inferred from "not closed")
  Ch closed_sensor;
  Ch lock_out;           // lid-lock request (HB2 FET B) or Ch::COUNT
  Ch lock_sensor;        // true = locked, or Ch::COUNT
  int station;           // 0 CTS, 1 WET, -1 none (no spindle)
  St st = St::Unknown;
  int phase = 0;
  uint32_t t0 = 0;
  long pending_id = -1;  // deferred reply
  uint32_t open_since = 0;
};

// ---- spin station ----
struct Spin {
  enum class Mode : uint8_t { Idle, Run, Recipe, Stopping, Index, Brake, Fault };
  Mode mode = Mode::Idle;
  float rpm_set = 0, ramp = 1000, cmd = 0, meas = 0, duty = 0;
  Pid pid;
  SpinRecipe recipe;
  bool en = false, brake = false;
  uint32_t t_mode = 0, index_count0 = 0, stall_ms = 0;
  long pending_index_id = -1;
  uint32_t belt_ms = 0;
  uint32_t quiet_ms = 0, en_off_ms = 0;   // firmware zero-speed estimate (same rule as HB2)
  bool fw_zero() const { return quiet_ms >= 500 && en_off_ms >= 500; }
};

// ---- heater channel ----
struct Heater {
  enum class Mode : uint8_t { Off, Hold, Profile, Autotune, Fault };
  Mode mode = Mode::Off;
  float sp = 0, sp_user = 0, temp = 0, duty = 0;
  bool sensor_ok = false;
  Pid pid;
  Profile profile;
  RelayAutotune tune;
  uint32_t t_ctrl = 0;
  bool sw_trip = false;
};

// ---- feeder bus ----
struct FeederReq {
  long id = -1;
  uint8_t addr = 0;
  uint8_t fn = 0;        // 3 read, 6 write
  uint16_t reg = 0, val = 0, count = 0;
  const char* what = "";
};

struct Stream_ {
  char path[48] = {0};
  uint32_t period_ms = 0, next_ms = 0;
  bool used = false;
};

class Device;
// Extension hook for ops this core does not know (the host simulator registers `sim`).
using ExtHandler = bool (*)(Device& d, long id, const char* op, const JsonDoc& doc, void* ctx);

class Device {
 public:
  explicit Device(Hal& hal, const Config& cfg = Config());
  void power_up();                       // R07: everything off
  void tick();                           // 1 kHz
  void feed_line(const char* line, int n);
  void set_extension(ExtHandler h, void* ctx) { ext_ = h; ext_ctx_ = ctx; }

  // read access for tests and the simulator
  const Config& cfg() const { return cfg_; }
  Config& cfg_mut() { return cfg_; }
  bool out(Ch c) const { return dout_[static_cast<int>(c)]; }
  bool in(Ch c) const { return din_[static_cast<int>(c)]; }
  const Spin& spin(int s) const { return spin_[s]; }
  const Heater& heater(int h) const { return heat_[h]; }
  const WetModel& wet_model() const { return wet_; }
  bool watchdog_tripped() const { return wd_tripped_; }
  bool fault_active(Err e) const;
  int fault_count() const;
  Stream drain_selected() const { return drain_; }
  float ffu_duty() const { return ffu_duty_; }
  float led_a() const { return led_a_; }
  Actuator& actuator(int i) { return act_[i]; }
  uint32_t now() const { return now_; }

  // replies and events (public so the simulator extension can answer its own ops)
  void reply_ok_value_num(long id, double v);
  void reply_ok_raw(long id, const char* json_value);
  void reply_err(long id, Err e, const char* msg);
  void emit(const char* line, int n) { hal_.send_line(line, n); }

 private:
  // control
  void read_all();
  void write_all();
  void host_watchdog();
  void safety_monitor();
  void spin_tick(int s, float dt);
  void spin_stop(int s);
  void heater_tick(int h);
  void heater_off(int h);
  void actuator_tick(Actuator& a);
  void wet_tick(uint32_t dt_ms);
  void ffu_tick();
  void feeder_tick();
  Status feeder_queue(long id, uint8_t addr, uint8_t fn, uint16_t reg, uint16_t val, uint16_t count);
  void streams_tick();
  void all_off_for_watchdog();
  void raise(Err e, const char* path, const char* msg, bool latched);
  void sweep_faults();
  void clear_cond(Err e, const char* path);
  Status actuator_cmd(Actuator& a, bool open, long id);

  // protocol
  void dispatch(long id, const char* op, const char* path, const JsonDoc& doc);
  Status do_get(const char* path, char* val, int cap);
  Status do_set(long id, const char* path, const JsonDoc& doc, int vnode, bool& deferred);
  Status do_run(long id, const char* path, const JsonDoc& doc, int args, bool& deferred);
  void fault_list(char* val, int cap);
  Status fault_clear();
  void send_event_fault(const Fault& f);
  void send_safety_event();
  int find_actuator(const char* path);

  Hal& hal_;
  Config cfg_;
  ExtHandler ext_ = nullptr;
  void* ext_ctx_ = nullptr;

  bool din_[kNumCh] = {};
  bool din_prev_[kNumCh] = {};
  bool dout_[kNumCh] = {};
  HwStatus st_;
  I2cValues i2c_;
  uint32_t now_ = 0, last_tick_ = 0, last_rx_ = 0;
  bool wd_tripped_ = false;
  bool host_seen_ = false;

  Spin spin_[2];
  Heater heat_[3];
  Actuator act_[5];   // 0 CTS lid, 1 WET lid, 2 CUR lid, 3 WET shutter
  int n_act_ = 4;

  // WET
  WetModel wet_;
  EcRule ec_;
  Stream drain_ = Stream::NONE;
  uint32_t drain_cmd_t_ = 0;
  int disp_line_ = -1;         // active dispense line (WetLine) or -1
  uint32_t disp_end_ = 0, disp_t0_ = 0;
  bool di_quality_ok_ = false;
  float di_last_rho_ = 0;
  uint32_t airflow_lost_t_ = 0;
  bool airflow_holdoff_ = false;
  uint32_t mismatch_aqx_ = 0, mismatch_slv_ = 0;
  uint32_t knife_end_ = 0;

  // valves with timed pulses (general valves V1-V11)
  uint32_t pulse_end_[kNumCh] = {};

  // FFU
  Pid ffu_pid_;
  float ffu_sp_ = 3.5f, ffu_duty_ = 0;
  bool ffu_on_ = false, ffu_high_ = false;
  uint32_t ffu_high_t_ = 0, ffu_sat_ms_ = 0, ffu_t_ = 0, ffu_tach_ms_ = 0;

  // LED, guard unlock, tools
  float led_a_ = 0;
  uint32_t unlock_end_[2] = {0, 0};
  int atc_dir_ = 0;        // +1 opening, -1 closing, 0 idle (ARM-ATC H-bridge on atc_in1/atc_in2)
  uint32_t atc_t0_ = 0;
  long atc_id_ = -1;
  bool atc_permit_ = false;
  void atc_tick();

  // feeders
  FeederReq fq_[8];
  int fq_n_ = 0;
  int f_state_ = 0, f_try_ = 0;
  uint32_t f_t0_ = 0;
  uint8_t f_rx_[64];
  int f_rx_n_ = 0;

  // faults, streams
  Fault faults_[24];
  Stream_ streams_[16];
  char safety_sig_[kNumCh] = {};
  uint32_t safety_next_ = 0;
};

}  // namespace iob
