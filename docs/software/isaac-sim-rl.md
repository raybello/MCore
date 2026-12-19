# Isaac Sim & Isaac Lab RL arm motion (`isaac-rl`)

Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (Phase 0),
[MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (Phase 1),
[MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) (Phase 2) ·
Epic: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) ·
Decision: [ADR-0025](../../00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md)

This page is an index for the NVIDIA Isaac Sim + Isaac Lab RL arm-motion pipeline that ships in
`platform/software/units/orchestrator/04-build/src/isaac-rl/`
([README](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md)).
Full technical detail lives there; this page links the key artefacts and summarises the
current status of each phase.

---

## Purpose and safety invariant

Isaac Sim + Isaac Lab add three capabilities that the deterministic geometric twin alone cannot
provide:

1. **PhysX 5 wafer-on-fork contact physics** — slip, tilt, vacuum retention/release, seat-pin capture.
2. **RTX camera simulation** — physically based `PRS-OPT`, `FDR-UPC`, and `cam-spare` sensors
   synchronised with the USD cell scene.
3. **CMDP RL arm-motion policies** — vectorised PPO / Lagrangian CMDP training with progressive
   curriculum (Phases 3–7).

**Hard safety invariant (ADR-0025):** No RL policy output ever reaches the `reBot B601-DM` without
passing through the authoritative `mcore_orc.twin` / C++ `mcore_twin_native` collision/clearance
shield (`SIM_EXCLUSIONS = ()`, `SW-ORC-R37`, `SW-ORC-R38`). Hardware interlocks (`ELC-PWR`, `SAF-HAZ`,
ADR-0014, ADR-0019) are strictly independent of both SW-ORC and any RL policy.

---

## Phase status

| Phase | Plane | Merged | Scope |
|---|---|---|---|
| **Phase 0** | [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) | PR #99 | RBPC provisioning & ADR-0025 baseline |
| **Phase 1** | [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) | PR #100 | Deterministic CAD-to-USD pipeline, articulated 30-unit cell, 100-pose FK parity |
| **Phase 2** | [MCORE-264](https://plane.raybello.com/voltpak/browse/MCORE-264/) | PR #101 | PhysX 5 TGS wafer-on-fork slip/tilt, dual-regime vacuum retention, B601-DM dynamics |
| **Phase 2b** | [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) | — | Realtime RTX camera sim (`PRS-OPT`, `FDR-UPC`, `cam-spare`) & SW-ORC/SW-VIS bridge |
| **Phase 3** | [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) | — | Hard safety constraints, GPU clearance engine & CMDP |
| **Phase 4** | [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) | — | Isaac Lab training harness, Gen 0–4 curriculum & full DR |
| **Phase 5** | [MCORE-267](https://plane.raybello.com/voltpak/browse/MCORE-267/) | — | Model registry, generation versioning & reproducibility manifests |
| **Phase 6** | [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) | — | Independent validation harness, 10k MC stress & C++ twin parity |
| **Phase 7** | [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) | — | Runtime safety shield, SW-ORC/SW-UI ONNX integration & sim-to-real calibration |

---

## Key files

| File | What it is |
|---|---|
| [`README.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md) | Full technical documentation for all merged phases |
| [`benchmarks/p0_rbpc_baseline.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p0_rbpc_baseline.md) | Phase 0 RBPC provisioning & benchmark report |
| [`benchmarks/p1_fk_parity.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p1_fk_parity.md) | Phase 1 FK parity: 100/100 poses, 4/4 articulated mechanisms |
| [`benchmarks/p2_physics_validation.md`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/benchmarks/p2_physics_validation.md) | Phase 2 PhysX 5 wafer contact validation report |
| [`mcore_isaac_rl/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/mcore_isaac_rl/) | Pure-Python config/manifest package (GPU-free; tested in core CI) |
| [`scripts/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/scripts/) | Reproducible RBPC scripts: USD export, FK verify, physics validate, renders |
| [`tests/`](../../platform/software/units/orchestrator/04-build/src/isaac-rl/tests/) | GPU-free CI tests run in `code-units.yml` |

---

## Phase 1 renders

Phase 1 rendered on RBPC with Isaac Sim 5.1.0 RTX:

![Cell ISO closed](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_cell_iso_closed.png)
*30-unit cell, all lids closed.*

![Cell ISO open lids](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_cell_iso_open_lids.png)
*Cell with station lids open.*

![ARM-WEE fork close-up](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p1_arm_wee_closeup.png)
*`ARM-WEE` vacuum fork in the articulated USD assembly.*

---

## Phase 2 renders

![P2 tilt-slip validation](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2_tilt_slip_validation.png)
*PhysX 5 wafer slip/tilt onset vs. analytical prediction (Test A, B).*

![P2 wafer-fork contact](../../platform/software/units/orchestrator/04-build/src/isaac-rl/img/p2_wafer_fork_contact.png)
*Wafer settled on three separate ESD-PEEK pad colliders (WEE-P01..P03).*

---

## CI and RBPC split

Core CI (`code-units.yml`) is GPU-free and Isaac-free: it runs `mcore_isaac_rl` unit tests
from `tests/` on Linux/macOS. GPU simulation and RL training run on the RBPC workstation
(Windows 11 Pro, RTX 5070 Ti, `C:\venvs\mcore-isaac`), driven by the scripts in `scripts/`.
See the [README](../../platform/software/units/orchestrator/04-build/src/isaac-rl/README.md) for
exact run commands.
