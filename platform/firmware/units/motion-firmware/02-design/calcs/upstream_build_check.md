# Upstream build check (FW-MOT-R07, R08 evidence for the CI recipe)

Run 2026-12-13 by agent:claude-fw-mot on macOS (arm64), in a scratch directory outside the repo.

## Procedure
```sh
python3 -m venv venv && ./venv/bin/pip install platformio          # PlatformIO Core 6.2.0
git clone https://github.com/0x23/MicroManipulatorStepper.git up && git -C up checkout 552f773
cd up/firmware/MotionControllerRP
PLATFORMIO_CORE_DIR=<scratch>/core pio run -e pico                  # upstream platformio.ini, unmodified
```

## Result: SUCCESS (exit 0, 322 s cold, incl. toolchain download)

| Item | Value |
|---|---|
| Platform | `maxgerhardt/platform-raspberrypi` HEAD `b106a2793bfc7d17ad6914f17bc8c8e2ddafb723` (platform.json 1.20.0) |
| Framework | `framework-arduinopico` 1.60400.0 |
| Toolchain | `toolchain-rp2040-earlephilhower` 5.160100.260719; picotool 5.160100.260719 |
| Board | `rpipico2` (RP2350) |
| Libraries | `NeoPixelConnect` 1.4.0 (upstream `^1.4.0`), `littlefs` (framework built-in) |
| RAM | 25 960 B of 524 288 B (5.0 %) |
| Flash | 128 032 B of 3 665 920 B (3.5 %) |
| Artefacts | `firmware.elf` 1 419 972 B, `firmware.uf2` 281 088 B |
| Warnings | 23, all `-Wvolatile` (C++20 deprecation of `++`/`--` on volatile) in `utilities/ringbuffer.h` (22) and `motion_control/motion_controller.cpp:41` (1); no other warnings |

## Consequences for the design
* The CI recipe in `../ci/firmware-ci.yml` works as written on a clean machine; the cold run is dominated by the
  platform/toolchain download → the workflow caches `~/.platformio`.
* Upstream's `platformio.ini` points at the moving `platform-raspberrypi` HEAD; the fork pins the SHA above
  (`../ci/platformio.ini`) so a platform update cannot break CI silently. Bumping the pin is a separate PR.
* Memory headroom is large: the MCore additions (LUTs 4.5 KiB, calc C4; modules estimated < 40 KiB code) keep RAM
  < 10 % and flash < 5 %.
* The `-Wvolatile` warnings are upstream's; the fork does not add `-Werror` to upstream files, only to `src/mcore/`
  (`build_src_flags` per directory), so upstream syncs stay clean.
