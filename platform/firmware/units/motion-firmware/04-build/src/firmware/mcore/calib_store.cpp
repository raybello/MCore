// FW-MOT (MCORE-52) · MIT. LittleFS persistence (FW-MOT-R14).
#include "calib_store.h"

#include <LittleFS.h>

#include "utilities/logging.h"

namespace mcore {

bool calib_save(const char* filename, CalibHeader header, const float* payload, uint32_t count) {
  const std::vector<uint8_t> bytes = calib_encode(header, payload, count);
  File f = LittleFS.open(filename, "w");
  if (!f) {
    LOG_ERROR("mcore: cannot write %s", filename);
    return false;
  }
  const size_t n = f.write(bytes.data(), bytes.size());
  f.close();
  return n == bytes.size();
}

bool calib_load(const char* filename, CalibKind kind, CalibHeader* header, std::vector<float>* payload) {
  if (!LittleFS.exists(filename)) return false;
  File f = LittleFS.open(filename, "r");
  if (!f) return false;
  std::vector<uint8_t> bytes(f.size());
  const size_t n = f.read(bytes.data(), bytes.size());
  f.close();
  if (n != bytes.size() || !calib_decode(bytes.data(), bytes.size(), kind, header, payload)) {
    LOG_ERROR("mcore: %s is corrupt (header/size/CRC32), ignored", filename);
    return false;
  }
  return true;
}

}  // namespace mcore
