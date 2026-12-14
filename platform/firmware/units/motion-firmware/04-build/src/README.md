# FW-MOT · Motion firmware source ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/))

One source tree builds both motion controller boards (FW-MOT-R08). Upstream stays byte-identical; every MCore change
is a separate file or a patch.

```
src/
├── UPSTREAM.md            upstream URL, commit 552f773, licence, sha256 manifest of vendor/, sync log
├── upstream_manifest.py   --check: vendor/ matches the manifest (CI) · --write: after a re-sync
├── sync_upstream.sh       scripted re-sync to a newer upstream commit (own PR)
├── vendor/                verbatim upstream — never edited
│   ├── LICENSE-upstream   upstream MIT licence
│   └── MotionControllerRP/  firmware/MotionControllerRP @ 552f773 (with upstream's own platformio.ini)
└── firmware/              the PlatformIO project (run pio here)
    ├── platformio.ini     envs pico (upstream reference), mcb_a, mcb_b (+ _revb), native (host tests)
    ├── scripts/assemble_src.py  builds .pio/gen/src = vendor src + patches/ + mcore/ for mcb_a/mcb_b/native
    ├── patches/           the only edits to upstream files (unified diffs, applied in name order)
    ├── mcore/             MCore code, MIT; mcore/math/ = pure C++ (no Pico SDK), unit-tested on the host
    ├── native_support/    host-only shims so upstream pure sources link in tests
    └── test/              Unity host tests (FW-MOT-R19)
```

## Build and test
```sh
pip install platformio==6.2.0
cd firmware
pio test -e native                 # host unit tests
pio run -e pico -e mcb_a -e mcb_b -e mcb_a_revb -e mcb_b_revb  # → .pio/build/<env>/firmware.uf2
python3 ../upstream_manifest.py --check
```
CI: `.github/workflows/firmware-ci.yml` runs the same on every PR touching this folder and uploads the `.uf2` files.
Flashing: hold BOOTSEL, plug USB, copy `firmware.uf2` of the board's env to the RP2350 drive.

## MCore code map
| File | What | Req |
|---|---|---|
| `patches/0001…0004` | include guard, `Robot` members protected, servo amplitude setter, `main.cpp` → `mcore::McoreRobot` | R08 |
| `mcore/mcore_robot.*` | board A/B integration: G-code gate, M100–M128 backend, 4 kHz force ISR (A), coarse servo pass (B), telemetry | all |
| `mcore/coarse_joint.*` | board B X/Y: linear encoder + dual loop + homing by stop and phase | R02, R03, R09–R11 |
| `mcore/safety_monitor.*` | GPIO26 enable IRQ + poll, STBY, fault latch, Rev B fault out / VM sense | R05 |
| `mcore/tmag5273.*` | non-blocking I²C0 read on J5 (SDA = GPIO16, MCORE-99) | R04 |
| `mcore/calib_store.*` | LittleFS files with header + CRC32 | R14 |
| `mcore/board_config.h` | pins and defaults with their sources | R05, R18 |
| `mcore/math/*` | pure C++: kinematics, transform, encoder track, LUT, loops, calib file, protocol | host-tested |
