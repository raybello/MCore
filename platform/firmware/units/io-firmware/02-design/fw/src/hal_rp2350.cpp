// Target HAL for ELC-IOB Rev A on the RP2350B (FW-IO-R20). Design-stage skeleton: the shift-register chains,
// USB-CDC lines, PWM, EN, tach period capture, RS-485 and the HB8 kick are real; the I2C sensor drivers, the
// MAX31865 setup and the ADS7828/MCP4728 transfers are minimal and marked TODO(04-build). Bring-up is 04-build.
// Plane: MCORE-53 (FW-IO).
#include "hal_rp2350.h"

#include <Arduino.h>
#include <SPI.h>
#include <Wire.h>

#include "board_map.h"
#include "hardware/pwm.h"
#include "pico/unique_id.h"

namespace iob {

namespace {
inline int I(Ch c) { return static_cast<int>(c); }

// ---- tach: edge-to-edge period by GPIO interrupt (PIO period counters in 04-build; <= 3.5 kHz here, calc C)
volatile uint32_t g_tach_last_us[6], g_tach_period_us[6], g_tach_edges[6], g_index[2];
template <int K>
void tach_isr() {
  uint32_t t = micros();
  uint32_t p = t - g_tach_last_us[K];
  // spindle index = the solid tooth: a gap > 1.6 x the running period (35 slots + 1 solid, CTS-SPN M09)
  if (K < 2 && g_tach_period_us[K] && p > g_tach_period_us[K] * 8 / 5) g_index[K] = g_index[K] + 1;
  else g_tach_period_us[K] = p;
  g_tach_last_us[K] = t;
  g_tach_edges[K] = g_tach_edges[K] + 1;
}
constexpr void (*kTachIsr[6])() = {tach_isr<0>, tach_isr<1>, tach_isr<2>, tach_isr<3>, tach_isr<4>, tach_isr<5>};

int tach_slot(Ch ch) {
  switch (ch) {
    case Ch::cts_tach: return 0;
    case Ch::wet_tach: return 1;
    case Ch::cts_fg: return 2;
    case Ch::wet_fg: return 3;
    case Ch::ffu_tach_1: return 4;
    case Ch::ffu_tach_2: return 5;
    default: return -1;
  }
}

void pwm_setup(uint8_t pin, uint32_t hz) {
  gpio_set_function(pin, GPIO_FUNC_PWM);
  uint slice = pwm_gpio_to_slice_num(pin);
  pwm_config c = pwm_get_default_config();
  // 150 MHz / div / 1000 counts
  pwm_config_set_clkdiv(&c, 150e6f / (hz * 1000.0f));
  pwm_config_set_wrap(&c, 999);
  pwm_init(slice, &c, true);
  pwm_set_gpio_level(pin, 0);
}

uint8_t pwm_pin(Ch ch) {
  switch (ch) {
    case Ch::cts_pwm: return pins::PWM_CTS;
    case Ch::wet_pwm: return pins::PWM_WET;
    case Ch::ffu_pwm_1: return pins::PWM_FFU1;
    case Ch::ffu_pwm_2: return pins::PWM_FFU2;
    default: return 0xFF;
  }
}

SPISettings kSr(8000000, MSBFIRST, SPI_MODE0);
}  // namespace

void Rp2350Hal::begin() {
  // R07: the 595 OE is pulled high on the board (outputs off) until the first chain write has cleared it.
  pinMode(pins::SR_OUT_OE, OUTPUT);
  digitalWrite(pins::SR_OUT_OE, HIGH);
  pinMode(pins::SR_IN_LOAD, OUTPUT);
  digitalWrite(pins::SR_IN_LOAD, HIGH);
  pinMode(pins::SR_OUT_LATCH, OUTPUT);
  pinMode(pins::X_CS_IN, OUTPUT);
  pinMode(pins::X_CS_OUT, OUTPUT);
  digitalWrite(pins::X_CS_IN, HIGH);
  digitalWrite(pins::X_CS_OUT, HIGH);
  for (uint8_t cs : pins::RTD_CS) { pinMode(cs, OUTPUT); digitalWrite(cs, HIGH); }
  pinMode(pins::EN_CTS, OUTPUT);
  pinMode(pins::EN_WET, OUTPUT);
  digitalWrite(pins::EN_CTS, LOW);
  digitalWrite(pins::EN_WET, LOW);
  pinMode(pins::WD_KICK, OUTPUT);
  pinMode(pins::LATCH_RESET, OUTPUT);
  digitalWrite(pins::LATCH_RESET, LOW);
  SPI.setSCK(pins::SPI0_SCK); SPI.setTX(pins::SPI0_MOSI); SPI.setRX(pins::SPI0_MISO);
  SPI.begin();
  SPI1.setSCK(pins::SPI1_SCK); SPI1.setTX(pins::SPI1_MOSI); SPI1.setRX(pins::SPI1_MISO);
  SPI1.begin();
  Wire.setSDA(pins::I2C0_SDA); Wire.setSCL(pins::I2C0_SCL); Wire.begin(); Wire.setClock(100000);
  Wire1.setSDA(pins::I2C1_SDA); Wire1.setSCL(pins::I2C1_SCL); Wire1.begin(); Wire1.setClock(100000);
  Serial1.setTX(pins::U0_TX); Serial1.setRX(pins::U0_RX); Serial1.begin(115200);  // ICD-06 §6.6 8N1
  pinMode(pins::U0_DE, OUTPUT);
  digitalWrite(pins::U0_DE, LOW);
  // BLD-305S speed input PWM (UNVERIFIED frequency, CTS-SPN OI-1: 1 kHz assumed); FFU fans 25 kHz (4-wire spec)
  pwm_setup(pins::PWM_CTS, 1000);
  pwm_setup(pins::PWM_WET, 1000);
  pwm_setup(pins::PWM_FFU1, 25000);
  pwm_setup(pins::PWM_FFU2, 25000);
  for (int k = 0; k < 6; ++k) {
    pinMode(pins::TACH[k], INPUT);
    attachInterrupt(digitalPinToInterrupt(pins::TACH[k]), kTachIsr[k], FALLING);
  }
  pinMode(pins::ARM_STOP_IRQ, INPUT);
  uint8_t out[kXOutBits / 8] = {};
  shift_out(out);  // all zeros into both 595 chains, then enable them
  digitalWrite(pins::SR_OUT_OE, LOW);
  pico_unique_board_id_t id;
  pico_get_unique_board_id(&id);
  for (int i = 0; i < 8; ++i) snprintf(serial_ + 2 * i, 3, "%02X", id.id[i]);
}

uint32_t Rp2350Hal::now_ms() { return millis(); }

void Rp2350Hal::shift_out(const uint8_t* xbytes) {
  // M chain: 4 bytes; X chain: 5 bytes. The first byte shifted ends up in the last register.
  SPI.beginTransaction(kSr);
  for (int i = kMOutBits / 8 - 1; i >= 0; --i) SPI.transfer(mout_[i]);
  SPI.endTransaction();
  digitalWrite(pins::SR_OUT_LATCH, HIGH);
  digitalWrite(pins::SR_OUT_LATCH, LOW);
  SPI1.beginTransaction(kSr);
  digitalWrite(pins::X_CS_OUT, LOW);
  for (int i = kXOutBits / 8 - 1; i >= 0; --i) SPI1.transfer(xbytes[i]);
  digitalWrite(pins::X_CS_OUT, HIGH);  // rising CS = RCLK on IOB-X
  SPI1.endTransaction();
}

static inline bool getbit(const uint8_t* b, int n) { return (b[n >> 3] >> (n & 7)) & 1; }
static inline void setbit(uint8_t* b, int n, bool v) { if (v) b[n >> 3] |= 1u << (n & 7); else b[n >> 3] &= ~(1u << (n & 7)); }

void Rp2350Hal::read_inputs(bool* din, HwStatus& st) {
  uint8_t m[kMInBits / 8], x[kXInBits / 8];
  digitalWrite(pins::SR_IN_LOAD, LOW);
  delayMicroseconds(1);
  digitalWrite(pins::SR_IN_LOAD, HIGH);
  SPI.beginTransaction(kSr);
  for (auto& b : m) b = SPI.transfer(0);
  SPI.endTransaction();
  SPI1.beginTransaction(kSr);
  digitalWrite(pins::X_CS_IN, LOW);  // IOB-X: CS low = parallel load, then shift
  for (auto& b : x) b = SPI1.transfer(0);
  digitalWrite(pins::X_CS_IN, HIGH);
  SPI1.endTransaction();
  for (int c = 0; c < kNumCh; ++c) {
    const ChannelInfo& ci = kChannels[c];
    if (ci.type == ChType::DI24) din[c] = getbit(ci.board == Board::M ? m : x, ci.index);
    else if (ci.type == ChType::DIOD) din[c] = getbit(x, xst::DIOD0 + ci.index);
    else if (ci.type == ChType::OTC) din[c] = getbit(m, mst::OTC0 + ci.index);
  }
  st.valid = kReadbackFitted;
  st.zero_cts = getbit(m, mst::ZERO_CTS);
  st.zero_wet = getbit(m, mst::ZERO_WET);
  st.drive_en_cts = getbit(m, mst::EN_CTS);
  st.drive_en_wet = getbit(m, mst::EN_WET);
  st.overspeed_trip = getbit(m, mst::OVERSPEED);
  st.wd_ok = getbit(m, mst::WD_OK);
  st.aqx = getbit(x, xst::AQX);
  st.slv = getbit(x, xst::SLV);
  st.di_timer_done = getbit(x, xst::DI_TIMER);
  st.limiter_tripped = getbit(x, xst::LIMITER);
  for (int k = 0; k < 4; ++k) st.dohs_fault[k] = getbit(x, xst::DOHS_FAULT0 + k);
}

void Rp2350Hal::write_outputs(const bool* dout) {
  uint8_t x[kXOutBits / 8] = {};
  for (auto& b : mout_) b = 0;
  for (int c = 0; c < kNumCh; ++c) {
    const ChannelInfo& ci = kChannels[c];
    bool v = dout[c];
    switch (ci.type) {
      case ChType::DOLS: if (ci.board == Board::M) setbit(mout_, mout::DOLS0 + ci.index, v); else setbit(x, xout::DOLS0 + ci.index, v); break;
      case ChType::DOSIG: setbit(mout_, mout::DOSIG0 + ci.index, v); break;
      case ChType::RLY: setbit(mout_, mout::RLY0 + ci.index, v); break;
      case ChType::DOHS: setbit(x, xout::DOHS0 + ci.index, v); break;
      case ChType::DOLOG: setbit(x, xout::DOLOG0 + ci.index, v); break;
      default: break;
    }
  }
  setbit(mout_, mout::BRK_CTS, dout[I(Ch::cts_brk)]);
  setbit(mout_, mout::BRK_WET, dout[I(Ch::wet_brk)]);
  setbit(x, xout::EC_OK, ec_ok_);
  digitalWrite(pins::EN_CTS, dout[I(Ch::cts_en)] ? HIGH : LOW);
  digitalWrite(pins::EN_WET, dout[I(Ch::wet_en)] ? HIGH : LOW);
  shift_out(x);
}

void Rp2350Hal::set_pwm(Ch ch, float duty) {
  uint8_t p = pwm_pin(ch);
  if (p == 0xFF) return;
  if (duty < 0) duty = 0;
  if (duty > 1) duty = 1;
  pwm_set_gpio_level(p, static_cast<uint16_t>(duty * 1000.0f));
}

float Rp2350Hal::tach_hz(Ch ch) {
  int k = tach_slot(ch);
  if (k < 0) return 0;
  noInterrupts();
  uint32_t last = g_tach_last_us[k], per = g_tach_period_us[k];
  interrupts();
  if (per == 0 || micros() - last > 500000) return 0;  // no edge for 0.5 s = stopped
  return 1e6f / per;
}

uint32_t Rp2350Hal::tach_index_count(Ch ch) { return ch == Ch::wet_tach ? g_index[1] : g_index[0]; }

bool Rp2350Hal::rtd_c(Ch ch, float& c) {
  // MAX31865 RTD register (0x01-0x02); 1-shot conversion setup and fault handling: TODO(04-build).
  int k = ch == Ch::heater0_rtd ? 0 : ch == Ch::heater1_rtd ? 1 : ch == Ch::heater2_rtd ? 2 : -1;
  if (k < 0) return false;  // wet_pt1000 on IOB-X: TODO(04-build)
  SPISettings s(1000000, MSBFIRST, SPI_MODE1);
  SPI.beginTransaction(s);
  digitalWrite(pins::RTD_CS[k], LOW);
  SPI.transfer(0x01);
  uint16_t raw = static_cast<uint16_t>(SPI.transfer(0) << 8);
  raw |= SPI.transfer(0);
  digitalWrite(pins::RTD_CS[k], HIGH);
  SPI.endTransaction();
  if (raw & 1) return false;  // fault bit
  float r = (raw >> 1) * 430.0f / 32768.0f;  // 430 R reference (ELC-IOB §4)
  // Callendar-Van Dusen, T >= 0 (PT100, A = 3.9083e-3, B = -5.775e-7)
  float a = 3.9083e-3f, b = -5.775e-7f;
  float disc = a * a - 4 * b * (1 - r / 100.0f);
  if (disc < 0) return false;
  c = (-a + sqrtf(disc)) / (2 * b);
  return r > 18.0f && r < 390.0f;  // open / short window
}

float Rp2350Hal::ain_v(Ch ch) {
  // ADS7828 on I2C0 (IOB-M AIP) / I2C1 (IOB-X); command byte single-ended, internal ref: TODO(04-build) mapping.
  const ChannelInfo& ci = info(ch);
  TwoWire& w = ci.board == Board::M ? Wire : Wire1;
  uint8_t chan = ci.index & 7;
  uint8_t cmd = static_cast<uint8_t>(0x8C | ((chan >> 1) | ((chan & 1) << 2)) << 4);
  w.beginTransmission(0x48);
  w.write(cmd);
  if (w.endTransmission() != 0 || w.requestFrom(0x48, 2) != 2) return 0;
  uint16_t raw = static_cast<uint16_t>(w.read() << 8);
  raw |= w.read();
  float v_adc = (raw & 0x0FFF) * 2.5f / 4096.0f;
  return ci.type == ChType::AIP ? v_adc * (39.0f + 13.0f) / 13.0f : v_adc;  // 39 k / 13 k divider (ELC-IOB calc F)
}

void Rp2350Hal::set_ao_v(Ch, float v) {
  // MCP4728 channel A (4.096 V ref) -> LM358 x 2.5 = 0-10.24 V (ELC-IOB calc E)
  float dac = v / 2.5f;
  uint16_t code = static_cast<uint16_t>(fminf(fmaxf(dac / 4.096f * 4095.0f, 0.0f), 4095.0f));
  Wire.beginTransmission(0x60);
  Wire.write(static_cast<uint8_t>(0x58));  // single write, channel A, Vref internal
  Wire.write(static_cast<uint8_t>(0x80 | (code >> 8)));
  Wire.write(static_cast<uint8_t>(code & 0xFF));
  Wire.endTransmission();
}

void Rp2350Hal::read_i2c(I2cValues& v) {
  // TCA9548A segments on IOB-X: SDP810 x 2, TMP117 x 2, SHT45, EZO-EC, dock Hall. Non-blocking state machine with
  // one transaction per tick: TODO(04-build). Until then every sensor reads "not answering" (fail safe: FFU at 0.5,
  // EC never OK, dock never SEATED).
  v = I2cValues{};
}

void Rp2350Hal::set_ec_ok(bool ok) { ec_ok_ = ok; }

void Rp2350Hal::pulse_latch_reset() {
  digitalWrite(pins::LATCH_RESET, HIGH);
  delayMicroseconds(10);
  digitalWrite(pins::LATCH_RESET, LOW);
}

void Rp2350Hal::kick_hw_watchdog() {
  wd_level_ = !wd_level_;
  digitalWrite(pins::WD_KICK, wd_level_ ? HIGH : LOW);  // TPS3431 WDI: any edge inside the window
}

void Rp2350Hal::rs485_send(const uint8_t* p, int n) {
  while (Serial1.available()) Serial1.read();
  digitalWrite(pins::U0_DE, HIGH);
  Serial1.write(p, n);
  Serial1.flush();  // 8 bytes = 0.77 ms at 115200 (calc G)
  digitalWrite(pins::U0_DE, LOW);
}

int Rp2350Hal::rs485_recv(uint8_t* p, int cap) {
  int n = 0;
  while (n < cap && Serial1.available()) p[n++] = static_cast<uint8_t>(Serial1.read());
  return n;
}

void Rp2350Hal::send_line(const char* s, int n) {
  Serial.write(reinterpret_cast<const uint8_t*>(s), n);
  Serial.write('\n');
}

}  // namespace iob
