// FW-MOT (MCORE-52) · MIT. TMAG5273 non-blocking reader (FW-MOT-R04).
#include "tmag5273.h"

#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "mcore/board_config.h"

namespace mcore {

namespace {
i2c_inst_t* const kBus = i2c0;
constexpr uint8_t kRegConfig1 = 0x00, kRegConfig2 = 0x01, kRegSensor1 = 0x02, kRegSensor2 = 0x03;
constexpr uint8_t kRegManufacturer = 0x0E, kRegXMsb = 0x12;
constexpr float kLsbPerMt80 = 32768.0f / 80.0f;  // ±80 mT range (410 LSB/mT, PRS-T1S [D])
constexpr float kLsbPerMt40 = 32768.0f / 40.0f;  // ±40 mT range (820 LSB/mT)
}  // namespace

bool Tmag5273::write_reg(uint8_t reg, uint8_t value) {
  const uint8_t b[2] = {reg, value};
  return i2c_write_blocking(kBus, cfg::kTmagAddress, b, 2, false) == 2;
}

bool Tmag5273::read_regs(uint8_t reg, uint8_t* buf, int n) {
  if (i2c_write_blocking(kBus, cfg::kTmagAddress, &reg, 1, true) != 1) return false;
  return i2c_read_blocking(kBus, cfg::kTmagAddress, buf, n, false) == n;
}

bool Tmag5273::begin() {
  i2c_init(kBus, cfg::kI2cHz);
  gpio_set_function(cfg::kPinI2cSda, GPIO_FUNC_I2C);  // GPIO16 = I2C0 SDA (MCORE-99: v4 label says SCL)
  gpio_set_function(cfg::kPinI2cScl, GPIO_FUNC_I2C);  // GPIO17 = I2C0 SCL (v4 label says SDA)
  uint8_t id[2] = {0, 0};
  if (!read_regs(kRegManufacturer, id, 2) || id[0] != 0x49 || id[1] != 0x54) return false;
  // CONV_AVG = 4× (code 2 in bits 4:2), continuous mode, channels Z+X, X ±80 mT / Z ±40 mT
  if (!write_reg(kRegConfig1, 2u << 2) || !write_reg(kRegSensor1, 5u << 4) || !write_reg(kRegSensor2, 1u << 1) ||
      !write_reg(kRegConfig2, 2u))
    return false;
  kBus->hw->enable = 0;
  kBus->hw->tar = cfg::kTmagAddress;
  kBus->hw->enable = 1;
  busy_ = false;
  return true;
}

void Tmag5273::end() {
  i2c_deinit(kBus);
  busy_ = false;
}

bool Tmag5273::start_read() {
  if (busy_) return false;
  auto* hw = kBus->hw;
  if (hw->raw_intr_stat & I2C_IC_RAW_INTR_STAT_TX_ABRT_BITS) {
    (void)hw->clr_tx_abrt;
    aborts_++;
  }
  while (hw->rxflr) (void)hw->data_cmd;  // drop stale bytes
  hw->data_cmd = kRegXMsb;
  for (int i = 0; i < 6; i++) {
    hw->data_cmd = I2C_IC_DATA_CMD_CMD_BITS | (i == 0 ? I2C_IC_DATA_CMD_RESTART_BITS : 0) |
                   (i == 5 ? I2C_IC_DATA_CMD_STOP_BITS : 0);
  }
  busy_ = true;
  return true;
}

bool Tmag5273::poll() {
  if (!busy_) return false;
  auto* hw = kBus->hw;
  if (hw->raw_intr_stat & I2C_IC_RAW_INTR_STAT_TX_ABRT_BITS) {  // NACK etc.: the transfer is gone
    (void)hw->clr_tx_abrt;
    aborts_++;
    busy_ = false;
    return false;
  }
  if (hw->rxflr < 6) return false;
  uint8_t b[6];
  for (uint8_t& v : b) v = static_cast<uint8_t>(hw->data_cmd & 0xFF);
  bx_ = static_cast<int16_t>((b[0] << 8) | b[1]) / kLsbPerMt80;
  bz_ = static_cast<int16_t>((b[4] << 8) | b[5]) / kLsbPerMt40;
  busy_ = false;
  return true;
}

}  // namespace mcore
