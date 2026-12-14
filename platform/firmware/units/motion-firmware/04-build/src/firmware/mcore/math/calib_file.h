// FW-MOT (MCORE-52) · MIT. Calibration file format (FW-MOT-R14; design §3.6, calc C4).
// File = 64-byte header + payload + CRC32 (IEEE 802.3, reflected 0xEDB88320) over header and payload.
// Header: magic "MCAL", schema, kind, firmware version, host-supplied date, scale serial, temperature T0, grid
// (min, step, count) and payload size. A file that fails any check is rejected as a whole: the axis stays
// uncalibrated and motion that needs it answers `error: not calibrated` (R14). Little-endian (RP2350 and hosts).
#pragma once
#include <cstdint>
#include <vector>

namespace mcore {

enum class CalibKind : uint16_t {
  LutX = 1, LutY = 2, HomePhase = 3, Workspace = 4, Limits = 5, Amplitude = 6, CoarseLoop = 7,
};

#pragma pack(push, 1)
struct CalibHeader {
  char magic[4];            // "MCAL"
  uint16_t schema;          // kCalibSchema
  uint16_t kind;            // CalibKind
  char fw_version[16];      // e.g. "v1.0.7-mcore.1", NUL padded
  uint32_t date_unix;       // M120 … D (host time), 0 if not given
  uint32_t scale_serial;    // M120 … N
  float t0_c;               // M120 … T
  float grid_min;           // LUT: first raw position [mm]
  float grid_step;          // LUT: grid step [mm]
  uint32_t count;           // number of payload floats
  uint32_t payload_bytes;
  uint8_t reserved[12];
};
#pragma pack(pop)
static_assert(sizeof(CalibHeader) == 64, "calibration header must stay 64 bytes");

constexpr uint16_t kCalibSchema = 1;

uint32_t crc32(const uint8_t* data, size_t n, uint32_t crc = 0);

// Build the file bytes for `count` floats of payload.
std::vector<uint8_t> calib_encode(CalibHeader header, const float* payload, uint32_t count);
// Parse and verify; on success fills header and payload. Rejects bad magic/schema/kind/size/CRC.
bool calib_decode(const uint8_t* data, size_t n, CalibKind expected, CalibHeader* header, std::vector<float>* payload);
CalibHeader calib_header(CalibKind kind, const char* fw_version);

}  // namespace mcore
