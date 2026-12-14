// FW-MOT (MCORE-52) · MIT. TMAG5273A1 3-axis Hall sensor on J5 / I2C0 (FW-MOT-R04; design §3.4, calc C6).
// Register map and codes from TI TMAG5273 datasheet (SLYS045C): DEVICE_CONFIG_1 0x00 (CONV_AVG bits 4:2),
// DEVICE_CONFIG_2 0x01 (OPERATING_MODE bits 1:0, 2 = continuous), SENSOR_CONFIG_1 0x02 (MAG_CH_EN bits 7:4,
// 5 = Z+X), SENSOR_CONFIG_2 0x03 (X_Y_RANGE bit 1, Z_RANGE bit 0), MANUFACTURER_ID 0x0E/0x0F = 0x5449 ("TI"),
// X_MSB_RESULT 0x12 … Z_LSB_RESULT 0x17 (16-bit two's complement). Settings per PRS-T1S design: CONV_AVG 4×, Z+X,
// X on ±80 mT, Z on ±40 mT. All values UNVERIFIED until the first sensor is on the bench (PRS-T1S chooses the part).
//
// Non-blocking read: `start_read()` queues the whole transaction (register write, repeated start, 6 reads, stop) in
// the RP2350 I2C TX FIFO (16 entries) and returns; the controller runs it in hardware. `poll()` returns true once all
// 6 bytes are in the RX FIFO. The 4 kHz tick calls poll() then start_read(), so the force loop always uses the
// sample started one tick earlier and never waits on the bus (≈ 208 µs at 400 kHz, PRS-T1S [E]).
#pragma once
#include <cstdint>

namespace mcore {

class Tmag5273 {
 public:
  bool begin();             // core 0: J5 pins to I2C0, probe the ID, configure continuous Z+X
  void end();               // core 0: release the bus (pins go back to the caller)
  bool start_read();        // ISR-safe, non-blocking; false if a transfer is still running or the bus aborted
  bool poll();              // ISR-safe: true when a new sample was taken
  float bz_mT() const { return bz_; }
  float bx_mT() const { return bx_; }
  float ratio() const { return bx_ != 0.0f ? bz_ / bx_ : 0.0f; }
  uint32_t aborts() const { return aborts_; }

 private:
  bool write_reg(uint8_t reg, uint8_t value);
  bool read_regs(uint8_t reg, uint8_t* buf, int n);
  bool busy_ = false;
  float bx_ = 0.0f, bz_ = 0.0f;
  uint32_t aborts_ = 0;
};

}  // namespace mcore
