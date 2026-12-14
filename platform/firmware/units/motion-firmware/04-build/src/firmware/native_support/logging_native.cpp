// FW-MOT (MCORE-52) host-test support, MIT. Upstream utilities/logging.cpp writes to the Arduino Serial port;
// on the host the same Logger interface prints to stderr so upstream sources (delta3d, ...) link in tests.
#include <cstdio>
#include <cstdlib>

#include "utilities/logging.h"

Logger& Logger::instance() {
  static Logger logger;
  return logger;
}

void Logger::begin(unsigned long, bool) {}
void Logger::set_level(ELogLevel level) { current_level = level; }

const char* Logger::log_prefix(ELogLevel level) {
  switch (level) {
    case ELogLevel::DEBUG: return "[DEBUG] ";
    case ELogLevel::INFO: return "[INFO] ";
    case ELogLevel::WARN: return "[WARNING] ";
    case ELogLevel::ERROR: return "[ERROR] ";
    default: return "";
  }
}

void Logger::log(ELogLevel level, const char* fmt, va_list args) {
  if (level < current_level || std::getenv("MCORE_TEST_QUIET")) return;
  std::fputs(log_prefix(level), stderr);
  std::vfprintf(stderr, fmt, args);
  std::fputc('\n', stderr);
}

#define MCORE_LOG_FN(name, lvl)              \
  void Logger::name(const char* fmt, ...) {  \
    va_list a;                               \
    va_start(a, fmt);                        \
    log(lvl, fmt, a);                        \
    va_end(a);                               \
  }
MCORE_LOG_FN(debug, ELogLevel::DEBUG)
MCORE_LOG_FN(info, ELogLevel::INFO)
MCORE_LOG_FN(warn, ELogLevel::WARN)
MCORE_LOG_FN(error, ELogLevel::ERROR)
MCORE_LOG_FN(raw, ELogLevel::NONE)

void error_trap(const char* message) {
  std::fprintf(stderr, "error_trap: %s\n", message);
  std::abort();
}
