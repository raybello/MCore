// FW-MOT (MCORE-52) · MIT. Calibration file encode/decode with CRC32 (FW-MOT-R14).
#include "calib_file.h"

#include <cstring>

namespace mcore {

uint32_t crc32(const uint8_t* data, size_t n, uint32_t crc) {
  crc = ~crc;
  for (size_t i = 0; i < n; i++) {
    crc ^= data[i];
    for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
  }
  return ~crc;
}

CalibHeader calib_header(CalibKind kind, const char* fw_version) {
  CalibHeader h;
  std::memset(&h, 0, sizeof(h));
  std::memcpy(h.magic, "MCAL", 4);
  h.schema = kCalibSchema;
  h.kind = static_cast<uint16_t>(kind);
  if (fw_version) std::strncpy(h.fw_version, fw_version, sizeof(h.fw_version) - 1);
  return h;
}

std::vector<uint8_t> calib_encode(CalibHeader h, const float* payload, uint32_t count) {
  h.count = count;
  h.payload_bytes = count * sizeof(float);
  std::vector<uint8_t> out(sizeof(h) + h.payload_bytes + 4);
  std::memcpy(out.data(), &h, sizeof(h));
  if (count) std::memcpy(out.data() + sizeof(h), payload, h.payload_bytes);
  const uint32_t c = crc32(out.data(), sizeof(h) + h.payload_bytes);
  std::memcpy(out.data() + sizeof(h) + h.payload_bytes, &c, 4);
  return out;
}

bool calib_decode(const uint8_t* data, size_t n, CalibKind expected, CalibHeader* h, std::vector<float>* payload) {
  if (n < sizeof(CalibHeader) + 4) return false;
  CalibHeader hd;
  std::memcpy(&hd, data, sizeof(hd));
  if (std::memcmp(hd.magic, "MCAL", 4) != 0 || hd.schema != kCalibSchema ||
      hd.kind != static_cast<uint16_t>(expected) || hd.payload_bytes != hd.count * sizeof(float) ||
      n != sizeof(hd) + hd.payload_bytes + 4)
    return false;
  uint32_t stored;
  std::memcpy(&stored, data + sizeof(hd) + hd.payload_bytes, 4);
  if (stored != crc32(data, sizeof(hd) + hd.payload_bytes)) return false;
  if (h) *h = hd;
  if (payload) {
    payload->resize(hd.count);
    if (hd.count) std::memcpy(payload->data(), data + sizeof(hd), hd.payload_bytes);
  }
  return true;
}

}  // namespace mcore
