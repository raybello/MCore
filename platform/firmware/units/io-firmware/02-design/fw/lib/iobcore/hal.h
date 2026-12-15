// Hardware abstraction between the portable core and the board (target: fw/src/hal_rp2350.cpp; host simulator:
// fw/host/sim_hal.cpp). Channels are addressed by the census name (Ch, channels_gen.h). Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

#include "channels_gen.h"

namespace iob {

constexpr int kNumCh = static_cast<int>(Ch::COUNT);

// Logic-side read-back of the hardware safety blocks (ELC-IOB design §5). These are not field channels: they sit
// on the 74HC165 chains next to the inputs. Their bit positions are fixed at ELC-IOB schematic capture (04-build,
// design.md Q1); the firmware needs every one of them to "read back" each block (FW-IO-R08).
struct HwStatus {
  // false until the read-back bits exist on the board (ELC-IOB 04-build, MCORE-222; PM decision Q2 on PR #74):
  // the firmware then reports every read-back as "unavailable", skips the comparisons and never treats a missing
  // bit as OK. The other fields are meaningless while valid is false.
  bool valid = true;
  bool zero_cts = true;        // HB2 ZERO, CTS (tach quiet 0.5 s AND FG quiet 0.5 s AND EN off >= 0.5 s)
  bool zero_wet = true;        // HB2 ZERO, WET
  bool drive_en_cts = false;   // HB1 output: EN actually reaching the BLD-305S (opto LED current present)
  bool drive_en_wet = false;
  bool aqx = true;             // HB5 latches (power-up SET)
  bool slv = true;
  bool di_timer_done = false;  // HB5 DI-flow timer elapsed (24 s with V23 on and the AQ drain open)
  bool overspeed_trip = false; // HB6 latch
  bool limiter_tripped = false;// HB7 solvent dispense monostable timed out (blocks P-SOL, V14, V15)
  bool wd_ok = true;           // HB8 WD_OK
  bool dohs_fault[4] = {false, false, false, false};  // TPS1H100 / TPS2553 fault flags: dock_24v, dock_5v, atc 24/5
};

// Values read from the I2C segments (IOB-X TCA9548A).
struct I2cValues {
  float wet_dp_pa = 0, cell_dp_pa = 0;   // SDP810
  float ec_us_cm = 0;                    // EZO-EC conductivity (raw, uncompensated)
  float env_t1_c = 0, env_t2_c = 0, env_t3_c = 0, env_rh_pct = 0;
  uint8_t dock_state = 0;                // 0 EMPTY, 1 SEATED, 2 NOT SEATED (dock Hall, ICD-02 §2.9)
  bool ok_wet_dp = false, ok_cell_dp = false, ok_ec = false, ok_env = false, ok_dock = false;
};

class Hal {
 public:
  virtual ~Hal() = default;
  virtual uint32_t now_ms() = 0;
  // Digital: inputs (DI24, DIOD, OTC latch status) into din[] indexed by Ch; read-backs into st.
  virtual void read_inputs(bool* din, HwStatus& st) = 0;
  // Digital outputs (DOLS, DOSIG, RLY, DOHS, DOLOG, non-PWM DOOC) from dout[] indexed by Ch.
  virtual void write_outputs(const bool* dout) = 0;
  virtual void set_pwm(Ch ch, float duty) = 0;          // cts_pwm, wet_pwm, ffu_pwm_1/2 (0..1)
  virtual float tach_hz(Ch ch) = 0;                     // from the PIO period counter; 0 when no edge for 0.5 s
  virtual uint32_t tach_index_count(Ch ch) = 0;         // spindle index slot (solid tooth) events
  virtual bool rtd_c(Ch ch, float& c) = 0;              // MAX31865; false on fault
  virtual float ain_v(Ch ch) = 0;                       // AIP 0-10 V, AIID 0-3.3 V
  virtual void set_ao_v(Ch ch, float v) = 0;            // MCP4728 + x2.5 amplifier, 0-10.24 V
  virtual void read_i2c(I2cValues& v) = 0;              // non-blocking: last completed values
  virtual void set_ec_ok(bool ok) = 0;                  // HB5 firmware input (AQX reset qualifier)
  virtual void pulse_latch_reset() = 0;                 // HB3/HB6 latch reset line (only when the cause is gone)
  virtual void kick_hw_watchdog() = 0;                  // HB8 TPS3431 WDI
  // RS-485 (feeders): non-blocking. send() starts a frame (DE handled by the UART); recv() copies what arrived.
  virtual void rs485_send(const uint8_t* p, int n) = 0;
  virtual int rs485_recv(uint8_t* p, int cap) = 0;
  // Host link (USB-CDC): one complete line without '\n'.
  virtual void send_line(const char* s, int n) = 0;
  virtual const char* serial() { return "unknown"; }   // RP2350 unique id (ICD-06 §6.1 identity by serial)
};

}  // namespace iob
