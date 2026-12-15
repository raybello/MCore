# FW-IO target build check (FW-IO-R20)

Plane: [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO). 2026-12-15, owner's workstation
(macOS, PlatformIO Core 6.2.0 in the shared venv `/Users/raybello/.venvs/mcore-cad`, the platform and toolchain
packages already cached in `~/.platformio` by FW-MOT).

```
cd platform/firmware/units/io-firmware/02-design/fw
pio run -e iob
```

| Item | Value |
|---|---|
| Platform | `maxgerhardt/platform-raspberrypi` @ `b106a2793bfc7d17ad6914f17bc8c8e2ddafb723` (the FW-MOT pin) |
| Core | arduino-pico 1.60400.0 (`framework-arduinopico`), Pico SDK inside |
| Board | `generic_rp2350` with `-D__PICO_RP2350A=0` = **RP2350B** (48 GPIO, ELC-IOB-R01) |
| Result | `[SUCCESS]`, no warnings in FW-IO sources |
| RAM | 25 664 B of 524 288 B (4.9 %) |
| Flash | 115 412 B of 16 773 120 B (0.7 %) |

The host build of the same core (`python3 -m mcore_iob_sim.build` in `../sim`) compiles with `-Wall -Wextra` clean
on Apple clang 21 and runs in CI on ubuntu (g++) through the `code-units` workflow.
