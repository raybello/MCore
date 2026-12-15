// ELC-IOB Rev A board map for the target HAL (FW-IO-R06, R20). Plane: MCORE-53 (FW-IO).
//
// PROVISIONAL (design.md Q1): ELC-IOB fixes the GPIO numbers and the shift-register bit order at schematic
// capture (ELC-IOB 04-build). This file follows the ELC-IOB design §3 pin budget (46 of 48 GPIO) and §4 channel
// circuits: DI24/DIOD and the hardware-block read-backs on 74HC165 chains, DOLS/DOSIG/RLY/DOHS/DOLOG and the slow
// DOOC (brakes) on 74HC595 chains, EN and PWM on GPIO. Only this file changes when ELC-IOB fixes the map; the
// channel order itself comes from the census (channels_gen.h).
#pragma once
#include <stdint.h>

#include "channels_gen.h"

namespace iob {
namespace pins {
// SPI0: on-board chains + MAX31865 x 3
constexpr uint8_t SPI0_SCK = 18, SPI0_MOSI = 19, SPI0_MISO = 16;
constexpr uint8_t SR_IN_LOAD = 17;     // 74HC165 PL (parallel load, active low)
constexpr uint8_t SR_OUT_LATCH = 20;   // 74HC595 RCLK
constexpr uint8_t SR_OUT_OE = 21;      // 74HC595 OE (active low); pulled high on the board = outputs off at reset
constexpr uint8_t RTD_CS[3] = {22, 23, 24};
// SPI1 to IOB-X (chains + MAX31865 #4)
constexpr uint8_t SPI1_SCK = 10, SPI1_MOSI = 11, SPI1_MISO = 12;
constexpr uint8_t X_CS_IN = 13, X_CS_OUT = 14, X_CS_RTD = 15;
// I2C0 on board (ADS7828 AIP, MCP4728 AO); I2C1 to IOB-X (TCA9548A mux, ADS7828 #2)
constexpr uint8_t I2C0_SDA = 4, I2C0_SCL = 5, I2C1_SDA = 6, I2C1_SCL = 7;
// RS-485 (UART0 feeders, UART1 spare)
constexpr uint8_t U0_TX = 0, U0_RX = 1, U0_DE = 2, U1_TX = 8, U1_RX = 9, U1_DE = 3;
// PWM: CTS speed, WET speed, FFU 1, FFU 2
constexpr uint8_t PWM_CTS = 26, PWM_WET = 27, PWM_FFU1 = 28, PWM_FFU2 = 29;
// drive EN (the MCU FET in HB1)
constexpr uint8_t EN_CTS = 30, EN_WET = 31;
// tach (period counters): spindle CTS, WET, FG CTS, WET, FFU 1, 2 (+2 spare)
constexpr uint8_t TACH[6] = {32, 33, 34, 35, 36, 37};
// misc
constexpr uint8_t ARM_STOP_IRQ = 38, X_INT = 39, WD_KICK = 25, LATCH_RESET = 47;
// ADC (RP2350B: GPIO40-47): 24 V in, 5 V, board temperature
constexpr uint8_t ADC_24V = 40, ADC_5V = 41, ADC_TEMP = 42;
}  // namespace pins

// Chain lengths in bits (74HC165 / 74HC595 x 8). M in: 34 DI24 + 6 status + 3 OTC latches -> 6 x 165.
// X in: 32 DI24 + 10 DIOD + 9 status -> 7 x 165. M out: 18 DOLS + 6 DOSIG + 3 RLY + 2 brakes -> 4 x 595.
// X out: 28 DOLS + 6 DOHS + 4 DOLOG + EC_OK -> 5 x 595.
constexpr int kMInBits = 48, kXInBits = 56, kMOutBits = 32, kXOutBits = 40;

// The status bits below exist only once ELC-IOB fits them (MCORE-222). Until then the HAL reports the read-back as
// unavailable (HwStatus::valid = false) and the firmware never treats it as OK (PM decision Q2, PR #74).
constexpr bool kReadbackFitted = false;

// Status bit positions on the input chains (read-backs of HB1-HB8, hal.h HwStatus).
namespace mst { constexpr int ZERO_CTS = 34, ZERO_WET = 35, EN_CTS = 36, EN_WET = 37, OVERSPEED = 38, WD_OK = 39, OTC0 = 40; }
namespace xst { constexpr int DIOD0 = 32, AQX = 42, SLV = 43, DI_TIMER = 44, LIMITER = 45, DOHS_FAULT0 = 46; }
// Output chain offsets per type.
namespace mout { constexpr int DOLS0 = 0, DOSIG0 = 18, RLY0 = 24, BRK_CTS = 27, BRK_WET = 28; }
namespace xout { constexpr int DOLS0 = 0, DOHS0 = 28, DOLOG0 = 34, EC_OK = 38; }

}  // namespace iob
