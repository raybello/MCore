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
    ├── platformio.ini     envs pico (upstream reference), mcb_a, mcb_b, native (host tests)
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
pio run -e pico -e mcb_a -e mcb_b  # upstream reference + both boards → .pio/build/<env>/firmware.uf2
python3 ../upstream_manifest.py --check
```
CI: `.github/workflows/firmware-ci.yml` runs the same on every PR touching this folder and uploads the `.uf2` files.
Flashing: hold BOOTSEL, plug USB, copy `firmware.uf2` of the board's env to the RP2350 drive.
