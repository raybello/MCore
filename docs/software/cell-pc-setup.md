# Cell PC setup

Plane: [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) (SW-ORC),
[MCORE-57](https://plane.raybello.com/voltpak/browse/MCORE-57/) (SW-UI),
[MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/) (FW-MOT),
[MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) (FW-IO).

How to provision the cell PC, run SW-ORC on it, build and flash the firmware of every board, install the operator
app and update or roll back. Today SW-ORC can only serve the **simulated** cell (`mcore-orc serve` requires `--sim`,
[`cli.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cli.py)); every step that needs the real
cell is marked **planned (04-build)** with the unit that owns it. Sizing: [system requirements](system-requirements.md).
Background: [architecture](architecture.md).

## 1. Status at a glance

| Step | State | Owner |
|---|---|---|
| OS install, Python 3.12, SW-ORC install, users | works today (§2–§4) | SW-ORC |
| SW-ORC as a service (simulator) | works today with the unit file of §5 (written in this guide; the repository ships no unit file yet) | SW-ORC |
| SW-ORC on the real cell: `Cell.real()`, serial ports by udev role, vendor SDKs | **planned (04-build)**, [SW-ORC design §17](../../platform/software/units/orchestrator/02-design/design.md) step 1, Q9 | [MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/) |
| udev rules `/dev/mcore/<role>` | **planned (04-build)**, roles fixed by [ICD-06 §6.1](../../00-program/interfaces/ICD-06-device-protocols.md) | SW-ORC |
| USB-C link with fixed link-local 169.254.42.1, mDNS name `mcore-cell.local` | **planned (04-build)**; the app already probes both ([`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts)) | SW-ORC, [SW-UI Q5](../../platform/software/units/operator-ui/02-design/design.md) |
| TLS with a pinned self-signed cell certificate | **planned (04-build)**, [SW-ORC design Q2](../../platform/software/units/orchestrator/02-design/design.md) | SW-ORC |
| FW-MOT on MCB-A, MCB-B | builds and flashes today (§7.1) | [MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/) |
| FW-IO on ELC-IOB | target build is a skeleton with a provisional pin map (§7.2) | [MCORE-53](https://plane.raybello.com/voltpak/browse/MCORE-53/) |
| MCB-C (prealigner), ELC-TMB firmware | **planned**; simulated in SW-ORC only (§7.3) | [MCORE-230](https://plane.raybello.com/voltpak/browse/MCORE-230/), [MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/) |
| Operator app installers (electron-builder) | **planned (04-build)**; run from source today (§8) | [SW-UI design §15](../../platform/software/units/operator-ui/02-design/design.md) |

## 2. Hardware and OS image

* **PC:** N100-class mini PC, powered from the cell's unswitched 12 V rail (PSU PS4 HDR-150-12), so it keeps running
  when the safety chain drops the motion, arm and heater rails ([plan.md §3.3](../../plan.md),
  [ICD-09 §9.1](../../00-program/interfaces/ICD-09-power-safety-signals.md)). Minimum and recommended specs:
  [system requirements](system-requirements.md).
* **OS image:** Ubuntu 24.04 LTS (64-bit, amd64), the server image is enough; Ubuntu 24.04 ships Python 3.12, the
  version SW-ORC requires (`requires-python = ">=3.12"`,
  [`pyproject.toml`](../../platform/software/units/orchestrator/02-design/orc/pyproject.toml); plan.md §3.3).
* **Install:** write the Ubuntu 24.04 server ISO to a USB stick, boot the PC from it, install to the internal disk
  with OpenSSH server enabled, create an admin user, then:

```sh
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y git python3.12 python3.12-venv python3-pip build-essential
```

To build the web app on the cell PC (§8.2) it also needs Node.js 24 and pnpm 12.8.1 (the CI versions); alternatively
copy a built `out/` folder from a build machine and skip Node. `build-essential` (g++) is needed because SW-ORC compiles the FW-IO host simulator from the firmware sources on its
first simulated start ([`build.py`](../../platform/firmware/units/io-firmware/02-design/sim/mcore_iob_sim/build.py)).

## 3. Install SW-ORC

SW-ORC is still in its design folder ([`orc/`](../../platform/software/units/orchestrator/02-design/orc/)); it moves to
`04-build/src/` in the build stage (SW-ORC design §17). It reads the cell layout and CAD from the repository
checkout (`paths.repo_root()`, override with `MCORE_ROOT`, [`paths.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/paths.py)),
so install it from a full clone:

```sh
sudo useradd --system --create-home --home-dir /opt/mcore --shell /usr/sbin/nologin mcore
sudo -u mcore git clone https://github.com/raybello/MCore.git /opt/mcore/MCore
sudo -u mcore python3.12 -m venv /opt/mcore/venv
sudo -u mcore /opt/mcore/venv/bin/pip install -e /opt/mcore/MCore/platform/software/units/orchestrator/02-design/orc
sudo -u mcore /opt/mcore/venv/bin/mcore-orc --help
# the full-resolution B601-DM link meshes (pinned, SHA-256 verified, ~20 MB, not in git): required on the cell
cd /opt/mcore/MCore/platform/software/units/orchestrator/02-design/calcs && sudo -u mcore /opt/mcore/venv/bin/python arm_selfcol_cache.py --fetch-only
```

**The vendor link meshes are required on the cell** ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/),
SW-ORC design 8.3).
- The twin re-measures every close link distance on the full-resolution vendor mesh.
- Without the meshes it falls back to the decimated mesh less its rigorous deviation bound (link2: 2.6 mm). That is
  conservative, but it refuses moves that clear on the real arm: the CUR-HOT hand-off is one.
- Re-run the fetch after every update; it only verifies when the files are already there.

The dependencies are PyYAML, NumPy, trimesh, SciPy, python-fcl, jsonschema, FastAPI, pydantic, uvicorn, websockets
and python-multipart ([`pyproject.toml`](../../platform/software/units/orchestrator/02-design/orc/pyproject.toml)).

## 4. Users

Logins live in `<data>/users.yaml` (PBKDF2-SHA256, 240 000 iterations, per-user salt,
[`auth.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/auth.py)). Create at least one engineer
and one operator; the command asks for the password:

```sh
sudo -u mcore mkdir -p /opt/mcore/data
cd /opt/mcore && sudo -u mcore /opt/mcore/venv/bin/mcore-orc add-user ray engineer --data /opt/mcore/data
cd /opt/mcore && sudo -u mcore /opt/mcore/venv/bin/mcore-orc add-user op1 operator --data /opt/mcore/data
```

Roles: `viewer` < `operator` < `engineer`. A server with no `users.yaml` starts, but nobody can log in.

## 5. SW-ORC as a service

The repository ships no service unit yet (packaging with the udev rules is planned (04-build)). This systemd unit
runs exactly the command the e2e tests run ([`e2e/orc-server.ts`](../../platform/software/units/operator-ui/02-design/app/e2e/orc-server.ts)),
with the web build mounted at `/`:

```ini
# /etc/systemd/system/mcore-orc.service
[Unit]
Description=MCore SW-ORC cell orchestrator (simulated cell)
After=network-online.target
Wants=network-online.target

[Service]
User=mcore
WorkingDirectory=/opt/mcore
ExecStart=/opt/mcore/venv/bin/mcore-orc serve --sim --host 0.0.0.0 --port 8000 --speed 1 --data /opt/mcore/data --ui-dir /opt/mcore/MCore/platform/software/units/operator-ui/02-design/app/out
Restart=on-failure
TimeoutStopSec=10
KillMode=mixed

[Install]
WantedBy=multi-user.target
```

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now mcore-orc
curl -s http://localhost:8000/api/v1/health        # {"ok":true,"version":"0.1.0"}
journalctl -u mcore-orc -f
```

* Start-up builds the twin and validates park and every stored transit against self-collision; a failure stops the
  engine with `TaughtPoseError` ([`cell.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cell.py)).
  The first start also compiles the FW-IO simulator. Wait for `/health` before connecting (the e2e harness allows
  up to 300 s).
* `TimeoutStopSec` and `KillMode=mixed`: uvicorn with open WebSocket streams can ignore SIGTERM; the e2e harness
  kills it after 5 s for the same reason ([`orc-server.ts`](../../platform/software/units/operator-ui/02-design/app/e2e/orc-server.ts) `stopCell`).
* `--ui-dir` needs the web build (`out/`), see §8.2. Without it the API still runs.
* On the real cell the same service will run `serve` without `--sim` once `Cell.real()` exists: **planned (04-build)**.

## 6. Network

| Interface | Configuration | Status |
|---|---|---|
| Ethernet (on-board) | DHCP or a fixed address on the site LAN (netplan) | works; SW-ORC binds all interfaces (`--host 0.0.0.0`) |
| Wi-Fi | netplan `wifis:` entry, or leave it off on the shop floor | works the same way |
| USB-C link | a USB-C Ethernet adapter on the cell PC (PM decision on SW-ORC Q2, program BOM [MCORE-231](https://plane.raybello.com/voltpak/browse/MCORE-231/)) with the fixed link-local address `169.254.42.1/16`; the laptop takes a link-local address on its side | **planned (04-build)**: SW-ORC fixes the address and the mDNS name ([SW-UI Q5](../../platform/software/units/operator-ui/02-design/design.md)). A netplan sketch for the adapter (name it after `ip link`): `ethernets: {usbc0: {match: {driver: "r8152"}, set-name: usbc0, addresses: [169.254.42.1/16]}}` (the driver depends on the adapter bought) |
| Firewall | allow TCP 8000 from the operator networks only: `sudo ufw allow from <lan-cidr> to any port 8000 proto tcp`, `sudo ufw allow in on usbc0 to any port 8000 proto tcp`, `sudo ufw enable` | works |
| TLS | none today: run the cell on a trusted network or the USB-C link | **planned (04-build)**, SW-ORC Q2 |

All traffic is HTTP and WebSocket on TCP 8000 ([architecture §3](architecture.md)).

## 7. Firmware: build and flash every board

| Board | MCU | Firmware | Link to the PC (ICD-06 §6.1) | Build | Flash | Verify |
|---|---|---|---|---|---|---|
| MCB-A fine stage (ELC-MCB) | RP2350 (Pico 2 on Rev A, chip-down RP2350A on Rev B) | FW-MOT `mcb_a*` | USB-CDC | §7.1 | UF2 via BOOTSEL | `M58` |
| MCB-B coarse X, Y, θ (ELC-MCB) | RP2350 | FW-MOT `mcb_b*` | USB-CDC | §7.1 | UF2 via BOOTSEL | `M58` |
| MCB-C prealigner (WIO-PAL) | ELC-MCB board | none yet | USB-CDC | **planned** | **planned** | — |
| ELC-IOB | RP2350B | FW-IO `iob` | USB-CDC through a USB isolator, USB-B (M-J17) | §7.2 | UF2 (target not released) | `hello` |
| ELC-TMB | not designed | none yet | USB-CDC | **planned** | **planned** | — |
| reBot B601-DM | Damiao drives | vendor firmware | USB-CAN | vendor | vendor | ARM-INT 04-build |
| Cameras ×3 | Basler USB3 | vendor firmware | USB3 | — | — | SW-VIS `m1` runners |

### 7.1 FW-MOT on MCB-A and MCB-B

Source: [`motion-firmware/04-build/src/firmware/`](../../platform/firmware/units/motion-firmware/04-build/src/firmware/)
([README](../../platform/firmware/units/motion-firmware/04-build/src/README.md)). Tool: PlatformIO 6.2.0, pinned
platform `maxgerhardt/platform-raspberrypi` @ b106a27, board `rpipico2`
([`platformio.ini`](../../platform/firmware/units/motion-firmware/04-build/src/firmware/platformio.ini)).

1. Build (or take the `.uf2` from the `firmware-ci` artefact `fw-mot-<sha>` of the commit, kept 30 days,
   [`firmware-ci.yml`](../../.github/workflows/firmware-ci.yml)):

```sh
python3 -m venv ~/.venvs/pio && ~/.venvs/pio/bin/pip install platformio==6.2.0
cd platform/firmware/units/motion-firmware/04-build/src/firmware
~/.venvs/pio/bin/python ../upstream_manifest.py --check    # vendored upstream unmodified (FW-MOT-R08)
~/.venvs/pio/bin/pio test -e native                         # host unit tests (FW-MOT-R19)
FW_MOT_BUILD=$(git rev-parse HEAD) ~/.venvs/pio/bin/pio run -e mcb_a_reva_ea -e mcb_b_reva_ea
ls .pio/build/*/firmware.uf2
```

2. Pick the environment for the board revision:

| Board | env A / env B |
|---|---|
| Rev A (v4 PCB), no adapter | `mcb_a`, `mcb_b` |
| Rev A + EA safety enable adapter ([MCORE-101](https://plane.raybello.com/voltpak/browse/MCORE-101/)) | `mcb_a_reva_ea`, `mcb_b_reva_ea` |
| Rev B (ELC-MCB v1.0) | `mcb_a_revb`, `mcb_b_revb` |

3. Flash: hold **BOOTSEL**, plug the board's USB into the PC, copy `firmware.uf2` of the board's env onto the RP2350
   drive that appears; the board reboots into the firmware ([README](../../platform/firmware/units/motion-firmware/04-build/src/README.md)).
   On Rev A the BOOTSEL button is the Pico 2 module's. How BOOTSEL is reached on the chip-down Rev B board is not stated
   in the ELC-MCB design yet.
4. Verify: open the board's serial port (Linux `/dev/ttyACM*`, later `/dev/mcore/mcb-a` / `mcb-b`), send `M58`: the reply is
   `<version> <board name> build <id>` then `ok` ([`mcore_robot.cpp`](../../platform/firmware/units/motion-firmware/04-build/src/firmware/mcore/mcore_robot.cpp));
   the build id is the commit (first 12 characters of `FW_MOT_BUILD`, else `git describe`,
   [`assemble_src.py`](../../platform/firmware/units/motion-firmware/04-build/src/firmware/scripts/assemble_src.py)).
   Then `M121` reports `enable=<0|1> fault=<code> crc=…` ([ICD-06 §6.2](../../00-program/interfaces/ICD-06-device-protocols.md)):
   `enable=0` until SAFETY-OK is present ([ICD-09 §9.3](../../00-program/interfaces/ICD-09-power-safety-signals.md)).

```sh
python3 -m pip install --user pyserial
python3 -m serial.tools.miniterm /dev/ttyACM0 115200     # type M58 <Enter>, then M121 <Enter>; Ctrl-] quits
```

### 7.2 FW-IO on ELC-IOB

Source: [`io-firmware/02-design/fw/`](../../platform/firmware/units/io-firmware/02-design/fw/), env `iob`
(`generic_rp2350`, `-D__PICO_RP2350A=0` for the RP2350B, earlephilhower core;
[`platformio.ini`](../../platform/firmware/units/io-firmware/02-design/fw/platformio.ini)). The target build is a
skeleton: the GPIO map `board_map.h` is provisional until the ELC-IOB schematic fixes it, and read-back bits that do
not exist yet are reported as unavailable, never assumed OK ([FW-IO design Q1, Q2](../../platform/firmware/units/io-firmware/02-design/design.md)).
Production flashing of the ELC-IOB is **planned (04-build)** in FW-IO.

```sh
cd platform/firmware/units/io-firmware/02-design/fw
~/.venvs/pio/bin/pio run -e iob            # → .pio/build/iob/firmware.uf2
```

Verify after flashing: on the IOB serial port send `{"id":1,"op":"hello"}`; the reply carries `fw`, `schema` (1),
`device` ("iob"), `serial` and `build` ([`protocol.cpp`](../../platform/firmware/units/io-firmware/02-design/fw/lib/iobcore/protocol.cpp));
SW-ORC refuses an unknown schema major ([`devices/iob.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/devices/iob.py)).
Send `{"id":2,"op":"ping"}` at least once a second or the IOB turns heaters and valves off after 2 s (FW-IO-R04,
[ICD-06 §6.3](../../00-program/interfaces/ICD-06-device-protocols.md)).

The same firmware core runs on the PC as the host simulator SW-ORC uses:

```sh
cd platform/firmware/units/io-firmware/02-design/sim
python3 -m mcore_iob_sim.build             # builds iob_sim and iob_tests with g++, runs the tests
```

### 7.3 Boards without firmware yet

* **MCB-C (WIO-PAL prealigner):** `M130` (scan, report `R DX DY FLAT`) and `M131` (state) are accepted as FW-MOT
  additions ([SW-ORC design Q4](../../platform/software/units/orchestrator/02-design/design.md),
  [MCORE-230](https://plane.raybello.com/voltpak/browse/MCORE-230/)); no build env exists. Planned.
* **ELC-TMB:** the unit is in requirements ([MCORE-51](https://plane.raybello.com/voltpak/browse/MCORE-51/)); SW-ORC
  speaks its ICD-06 §6.3 tree to `TmbSim`. Planned.

## 8. Operator app

### 8.1 Desktop (Electron), from source

Installers (electron-builder for Windows, macOS, Linux; code signing deferred, SW-UI Q1) are **planned (04-build)**
([SW-UI design §15](../../platform/software/units/operator-ui/02-design/design.md)). Today, on the operator machine
(Node 24 and pnpm 12.8.1 as in CI, [`code-units.yml`](../../.github/workflows/code-units.yml); `packageManager` in
[`package.json`](../../platform/software/units/operator-ui/02-design/app/package.json)):

```sh
git clone https://github.com/raybello/MCore.git && cd MCore/platform/software/units/operator-ui/02-design/app
corepack enable && corepack prepare pnpm@12.8.1 --activate
pnpm install --frozen-lockfile
pnpm electron:install                       # the Electron binary
MCORE_ORC_PY=/path/to/python-with-sw-orc pnpm build   # export (out/) + Electron shell (dist-electron/)
MCORE_CELL_URL=http://<cell-ip>:8000 pnpm electron
```

The build imports SW-ORC to precompile the validators from its schemas and action catalogue, so `MCORE_ORC_PY`
names a Python where SW-ORC is installed (§3; [`gen-validators.ts`](../../platform/software/units/operator-ui/02-design/app/scripts/gen-validators.ts)).
Without `MCORE_CELL_URL` the app uses the last cell it saved (`cell.json` in Electron's user-data folder), else
`http://localhost:8000`, and can discover `169.254.42.1:8000` and `mcore-cell.local:8000`
([`electron/main.ts`](../../platform/software/units/operator-ui/02-design/app/electron/main.ts)).

### 8.2 Web app, served by the cell PC

Build the export once on the cell PC (or copy `out/` from a build machine) and point `--ui-dir` at it (§5):

```sh
cd /opt/mcore/MCore/platform/software/units/operator-ui/02-design/app
pnpm install --frozen-lockfile && MCORE_ORC_PY=/opt/mcore/venv/bin/python pnpm build:web   # → out/
```

Operators then open `http://<cell-ip>:8000/` in a browser with WebGL. The web build gets no CSP header from SW-ORC
today ([architecture §7](architecture.md)).

## 9. Updates and rollback

No release tags exist yet (the units are in 04-build; tags come with 06-release), so a deployment is a **commit of
`main`**. Record the deployed commit (`git -C /opt/mcore/MCore rev-parse HEAD`) in the cell log.

**Update SW-ORC and the web build:**

```sh
sudo systemctl stop mcore-orc
sudo -u mcore git -C /opt/mcore/MCore fetch origin
sudo -u mcore git -C /opt/mcore/MCore checkout <commit>            # a reviewed commit of main
sudo -u mcore /opt/mcore/venv/bin/pip install -e /opt/mcore/MCore/platform/software/units/orchestrator/02-design/orc
(cd /opt/mcore/MCore/platform/software/units/operator-ui/02-design/app && sudo -u mcore pnpm install --frozen-lockfile && sudo -u mcore env MCORE_ORC_PY=/opt/mcore/venv/bin/python pnpm build:web)
sudo systemctl start mcore-orc && curl -s http://localhost:8000/api/v1/health
```

* The data directory (`/opt/mcore/data`: users, `runs.db`, uploaded recipes, run images) is outside the checkout and
  survives updates.
* Stored free transits (`twin/data/transits.json`) are keyed by two hashes. One covers the placements, the twin rules
  and the STEP cache; after a layout change the transits are re-planned and re-checked
  ([`cell.py`](../../platform/software/units/orchestrator/02-design/orc/mcore_orc/cell.py) `geometry_hash`,
  [design §8.5](../../platform/software/units/orchestrator/02-design/design.md)).
* The other is the plan-rules hash: the plan-rules version, the plan margins and the shipped clearance table
  `mcore_orc/config/plan_clearance.yaml` ([MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/), design
  8.3). A change to the table or the rules version also invalidates the stored legs.
  - The cell then plans each leg at its first use. That is slow under the table: minutes per leg, up to about 18 min
    for a wafer leg that needs its via.
  - So re-plan offline (`mcore-orc plan-transits --recipe <r>`) and ship `transits.json` with the change.
* The detector keep-out boxes (`keepout:` in `config/twin.yaml`, [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/))
  are part of the twin rules, so moving a roof detector changes the geometry hash and needs a re-plan too.
* The park holding-torque rule (`config/arm.yaml` `park_torque.off_when_seated`,
  [MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/)) ships `false`. Set it `true` on a cell only after
  bench check B-250 (SW-ORC design §7) has passed on that arm.
* The clearance table needs the vendor link meshes above. Without them, more pairs fall back to the conservative
  bound and fewer legs plan.
* If start-up fails with `TaughtPoseError`, the new geometry makes a taught pose collide: roll back.

**Roll back:** the same steps with the previously recorded commit. Firmware: flash the previous `.uf2` (keep a copy;
CI artefacts expire after 30 days) and check `M58` shows the old build id. The operator app: check out the matching
commit and `pnpm build` again (the app and SW-ORC share the JSON Schemas; `pnpm gen:types --check` fails on drift).

**Firmware update order:** park the arm, stop SW-ORC, flash, verify `M58` / `hello`, start SW-ORC (it refuses an
unknown IOB schema major at connect).
