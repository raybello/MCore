// Target HAL for ELC-IOB Rev A on the RP2350B (FW-IO-R20). Plane: MCORE-53 (FW-IO).
#pragma once
#include "board_map.h"
#include "hal.h"

namespace iob {

class Rp2350Hal : public Hal {
 public:
  void begin();
  uint32_t now_ms() override;
  void read_inputs(bool* din, HwStatus& st) override;
  void write_outputs(const bool* dout) override;
  void set_pwm(Ch ch, float duty) override;
  float tach_hz(Ch ch) override;
  uint32_t tach_index_count(Ch ch) override;
  bool rtd_c(Ch ch, float& c) override;
  float ain_v(Ch ch) override;
  void set_ao_v(Ch ch, float v) override;
  void read_i2c(I2cValues& v) override;
  void set_ec_ok(bool ok) override;
  void pulse_latch_reset() override;
  void kick_hw_watchdog() override;
  void rs485_send(const uint8_t* p, int n) override;
  int rs485_recv(uint8_t* p, int cap) override;
  void send_line(const char* s, int n) override;
  const char* serial() override { return serial_; }

 private:
  void shift_out(const uint8_t* xbytes);
  uint8_t mout_[kMOutBits / 8] = {};
  bool ec_ok_ = false, wd_level_ = false;
  char serial_[17] = "0000000000000000";
};

}  // namespace iob
