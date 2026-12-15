// Modbus RTU master framing for the feeders on RS-485 (FW-IO-R05, ICD-06 §6.6: 115200 8N1, addresses 1-6,
// registers 0 status, 1 advance, 2 peel, 3-4 count, 5 id/pitch; map TBD-FDR-TAP). Plane: MCORE-53 (FW-IO).
#pragma once
#include <stdint.h>

namespace iob {

uint16_t modbus_crc16(const uint8_t* p, int n);

// Builders return the frame length (with CRC).
int mb_read_holding(uint8_t* out, uint8_t addr, uint16_t reg, uint16_t count);   // fn 0x03
int mb_write_single(uint8_t* out, uint8_t addr, uint16_t reg, uint16_t value);   // fn 0x06

enum class MbResult : uint8_t { Ok, Incomplete, BadCrc, WrongAddr, Exception, Malformed };

// Parses a response to `fn`. For fn 0x03 copies up to `max_regs` registers into `regs`, `nregs` = count.
// `exc` gets the exception code for MbResult::Exception.
MbResult mb_parse(const uint8_t* p, int n, uint8_t addr, uint8_t fn, uint16_t* regs, int max_regs, int& nregs,
                  uint8_t& exc);

// RTU frame timing at `baud` 8N1 (11 bits per char): t3.5 and one frame of n bytes, in microseconds.
inline uint32_t mb_char_us(uint32_t baud) { return (11u * 1000000u + baud - 1) / baud; }
inline uint32_t mb_t35_us(uint32_t baud) { return baud > 19200 ? 1750u : (35u * mb_char_us(baud) + 9) / 10; }

}  // namespace iob
