// Host-side IOB simulator HAL (FW-IO-R18): plant models of the stations plus an *independent* emulation of the
// ELC-IOB hardware safety blocks HB1-HB8, so tests show that the firmware refusals agree with what the hardware
// would allow, and that the firmware reports when the hardware disagrees. Virtual clock. Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

#include <string>
#include <vector>

#include "hal.h"

namespace iob {

class SimHal : public Hal {
 public:
  SimHal();
  // --- Hal
  uint32_t now_ms() override { return t_ms_; }
  void read_inputs(bool* din, HwStatus& st) override;
  void write_outputs(const bool* dout) override;
  void set_pwm(Ch ch, float duty) override { pwm_[static_cast<int>(ch)] = duty; }
  float tach_hz(Ch ch) override;
  uint32_t tach_index_count(Ch ch) override { return ch == Ch::wet_tach ? spin_[1].index : spin_[0].index; }
  bool rtd_c(Ch ch, float& c) override;
  float ain_v(Ch ch) override { return ain_v_[static_cast<int>(ch)]; }
  void set_ao_v(Ch ch, float v) override { ao_v_[static_cast<int>(ch)] = v; }
  void read_i2c(I2cValues& v) override { v = i2c_; }
  void set_ec_ok(bool ok) override { ec_ok_in_ = ok; }
  void pulse_latch_reset() override;
  void kick_hw_watchdog() override { wd_kick_ms_ = t_ms_; }
  void rs485_send(const uint8_t* p, int n) override;
  int rs485_recv(uint8_t* p, int cap) override;
  void send_line(const char* s, int n) override { out_.emplace_back(s, n); }
  const char* serial() override { return "SIM-IOB-0001"; }

  // --- simulation
  void step_ms();                                  // advance the plant by 1 ms
  // Force a field input (census name) to a value until released; returns false for an unknown name.
  bool force_input(const char* name, bool v);
  bool release_input(const char* name);
  bool set_param(const char* name, double v);      // plant / fault-injection parameters
  bool get_param(const char* name, double& v) const;
  std::vector<std::string>& lines() { return out_; }
  bool dout(Ch c) const { return dout_[static_cast<int>(c)]; }
  float ao_v(Ch c) const { return ao_v_[static_cast<int>(c)]; }
  float pwm(Ch c) const { return pwm_[static_cast<int>(c)]; }
  std::string state_json() const;

  struct SpinPlant { double rpm = 0, pos = 0; uint32_t index = 0, quiet_ms = 10000, en_off_ms = 10000; bool belt_broken = false; };
  struct Lid { double pos = 0; bool bolt = true; };  // pos 0 closed .. 1 open; bolt = extended (locked)
  SpinPlant spin_[2];
  double heat_c_[3] = {0.0, 25.0, 0.0};
  bool ot_latch_[3] = {false, false, false};
  HwStatus hw_;

 private:
  void spin_plant(int s);
  bool eff(Ch c) const { int i = static_cast<int>(c); return forced_[i] >= 0 ? forced_[i] != 0 : din_[i]; }
  void lid_plant(Lid& l, bool energised_open, int lock_coil, double travel_s);

  uint32_t t_ms_ = 0;
  bool din_[kNumCh] = {};
  int8_t forced_[kNumCh];
  bool dout_[kNumCh] = {};
  float pwm_[kNumCh] = {};
  float ao_v_[kNumCh] = {};
  float ain_v_[kNumCh] = {};
  I2cValues i2c_;
  Lid cts_lid_, wet_lid_, cur_lid_, shutter_;
  bool ec_ok_in_ = false;
  uint32_t wd_kick_ms_ = 0;
  // WET hardware (HB4-HB7)
  bool aqx_ = true, slv_ = true;
  uint32_t di_ms_ = 0, solvent_on_ms_ = 0;
  bool limiter_ = false;
  double ec_us_cm_ = 0.8, di_ec_ = 0.1;  // 0.1 uS/cm = 10 MOhm cm DI
  double di_timer_ms_ = 24000;
  bool reed_[4] = {false, false, false, false};
  // CUR plant
  double cur_c_ = 614, cur_g_ = 0.303, cur_p_ = 250, amb_ = 25, ot_trip_c_ = 210;
  bool heat_rail_ = true;
  // FFU / cell
  double cell_dp_ = 0, leak_ = 1.0;
  // feeders
  uint16_t feeder_regs_[7][6] = {};
  bool feeder_online_[7] = {false, true, true, true, false, false, false};
  std::vector<uint8_t> rx_;
  uint32_t rx_ready_ms_ = 0;
  std::vector<std::string> out_;
  bool wd_fault_ = false;
};

}  // namespace iob
