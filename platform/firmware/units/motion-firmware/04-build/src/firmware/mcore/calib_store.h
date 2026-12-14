// FW-MOT (MCORE-52) · MIT. LittleFS persistence of MCore calibration (FW-MOT-R14; design §3.6). Core 0 only.
#pragma once
#include <vector>

#include "mcore/math/calib_file.h"

namespace mcore {

namespace files {
constexpr const char* kLutX = "mcore_lut_x.dat";
constexpr const char* kLutY = "mcore_lut_y.dat";
constexpr const char* kHome = "mcore_home.dat";
constexpr const char* kWorkspace = "mcore_wst.dat";
constexpr const char* kLimits = "mcore_limits.dat";
constexpr const char* kAmplitude = "mcore_amp.dat";
constexpr const char* kCoarse = "mcore_coarse.dat";
}  // namespace files

bool calib_save(const char* filename, CalibHeader header, const float* payload, uint32_t count);
// Missing or corrupt → false (the caller keeps defaults and reports "not calibrated" where R14 asks for it).
bool calib_load(const char* filename, CalibKind kind, CalibHeader* header, std::vector<float>* payload);

}  // namespace mcore
