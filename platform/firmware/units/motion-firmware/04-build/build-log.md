# FW-MOT · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-fw-mot | Imported upstream `firmware/MotionControllerRP` @ `552f773` verbatim into `src/vendor/` with `LICENSE-upstream`, `UPSTREAM.md` (65-file sha256 manifest) and `sync_upstream.sh`; PlatformIO project `src/firmware/` with envs `pico`, `mcb_a`, `mcb_b`, `native`; CI workflow `.github/workflows/firmware-ci.yml` | Layout: upstream in a vendor folder + build-time patches instead of edits in place (build-plan.md). Upstream declares `IKinematicModel::get_joint_count()` without a definition, so the host build gets a shim in `native_support/`. Local `pio run`: pico / mcb_a / mcb_b SUCCESS, RAM 25 960 B, flash 127 936 B each (no MCore code yet); `pio test -e native` 3/3 | `src/UPSTREAM.md`, `src/firmware/platformio.ini`, PR 1 CI run |
