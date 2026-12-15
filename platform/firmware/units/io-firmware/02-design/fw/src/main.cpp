// FW-IO target entry point (ELC-IOB Rev A, RP2350B). Core 0: USB-CDC line reader + the 1 kHz control tick.
// Plane: MCORE-53 (FW-IO). Design: 02-design/design.md §2.
#include <Arduino.h>

#include "device.h"
#include "hal_rp2350.h"

static iob::Rp2350Hal g_hal;
static iob::Device* g_dev = nullptr;
static char g_line[iob::kMaxLine + 2];
static int g_len = 0;
static bool g_overflow = false;
static uint32_t g_next_tick = 0;

void setup() {
  g_hal.begin();                       // R07: outputs off before anything else
  static iob::Device dev(g_hal);       // power_up() in the constructor
  g_dev = &dev;
  Serial.begin(115200);                // USB-CDC (baud ignored)
  g_next_tick = millis();
}

void loop() {
  // host lines (R01): never block; a line > 1024 bytes is answered E_BADREQ once and dropped (R21)
  while (Serial.available()) {
    char c = static_cast<char>(Serial.read());
    if (c == '\n') {
      if (g_overflow) g_dev->feed_line(g_line, iob::kMaxLine + 1);
      else g_dev->feed_line(g_line, g_len);
      g_len = 0;
      g_overflow = false;
    } else if (g_len < iob::kMaxLine + 1) {
      g_line[g_len++] = c;
    } else {
      g_overflow = true;
    }
  }
  // 1 kHz control tick (R21)
  uint32_t now = millis();
  if (static_cast<int32_t>(now - g_next_tick) >= 0) {
    g_next_tick = now + 1;
    g_dev->tick();
  }
}
