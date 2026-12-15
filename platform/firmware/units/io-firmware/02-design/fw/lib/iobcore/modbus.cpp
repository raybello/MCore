// Plane: MCORE-53 (FW-IO). See modbus.h.
#include "modbus.h"

namespace iob {

uint16_t modbus_crc16(const uint8_t* p, int n) {
  uint16_t crc = 0xFFFF;
  for (int i = 0; i < n; ++i) {
    crc ^= p[i];
    for (int b = 0; b < 8; ++b) crc = (crc & 1) ? (crc >> 1) ^ 0xA001 : crc >> 1;
  }
  return crc;
}

static int finish(uint8_t* out, int n) {
  uint16_t c = modbus_crc16(out, n);
  out[n] = static_cast<uint8_t>(c & 0xFF);
  out[n + 1] = static_cast<uint8_t>(c >> 8);
  return n + 2;
}

int mb_read_holding(uint8_t* out, uint8_t addr, uint16_t reg, uint16_t count) {
  out[0] = addr; out[1] = 0x03;
  out[2] = reg >> 8; out[3] = reg & 0xFF;
  out[4] = count >> 8; out[5] = count & 0xFF;
  return finish(out, 6);
}

int mb_write_single(uint8_t* out, uint8_t addr, uint16_t reg, uint16_t value) {
  out[0] = addr; out[1] = 0x06;
  out[2] = reg >> 8; out[3] = reg & 0xFF;
  out[4] = value >> 8; out[5] = value & 0xFF;
  return finish(out, 6);
}

MbResult mb_parse(const uint8_t* p, int n, uint8_t addr, uint8_t fn, uint16_t* regs, int max_regs, int& nregs,
                  uint8_t& exc) {
  nregs = 0;
  if (n < 5) return MbResult::Incomplete;
  int need;
  if (p[1] == (fn | 0x80)) need = 5;
  else if (fn == 0x03) need = 3 + p[2] + 2;
  else need = 8;
  if (n < need) return MbResult::Incomplete;
  uint16_t c = modbus_crc16(p, need - 2);
  if (p[need - 2] != (c & 0xFF) || p[need - 1] != (c >> 8)) return MbResult::BadCrc;
  if (p[0] != addr) return MbResult::WrongAddr;
  if (p[1] == (fn | 0x80)) { exc = p[2]; return MbResult::Exception; }
  if (p[1] != fn) return MbResult::Malformed;
  if (fn == 0x03) {
    int cnt = p[2] / 2;
    if (p[2] % 2) return MbResult::Malformed;
    for (int i = 0; i < cnt && i < max_regs; ++i) regs[i] = static_cast<uint16_t>(p[3 + 2 * i] << 8 | p[4 + 2 * i]);
    nregs = cnt < max_regs ? cnt : max_regs;
  }
  return MbResult::Ok;
}

}  // namespace iob
