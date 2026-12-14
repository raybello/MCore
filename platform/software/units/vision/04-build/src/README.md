# mcore_vision · SW-VIS vision and metrology (build stage)

The SW-VIS library (MCORE-55), built from the approved design (`../../02-design/design.md`, review
`../../03-review/review.md`). Python 3.12, NumPy core, PyYAML; `pypylon` is an optional extra for the Basler
camera. Licence: MIT (ADR-0007). The design-stage skeleton in `02-design/skeleton/` stays as the frozen design
record; this package is where the code lives from 04-build on.

```sh
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python -e ".[dev,plots]"
.venv/bin/python -m pytest --cov          # all tests on synthetic images, ~4 min, >= 80 % line coverage required
.venv/bin/ruff check .
.venv/bin/python ../calcs/rf_rotation_mc.py   # R-f root cause -> ../calcs/rf_rotation_mc_results.md (~1.5 min)
.venv/bin/python ../calcs/build_evidence.py   # every M1 procedure on the simulator + plots in ../img (~5 min)
```

CI (`.github/workflows/code-units.yml`) runs ruff and pytest with coverage (fail under 80 %) for every package
with a `pyproject.toml` and a `tests/` folder.

## Layers

| Layer | Modules | What |
|---|---|---|
| Devices | `camera.py` (`Camera` protocol, `SimCamera`, `open_camera`), `pylon.py` (Basler over pypylon), `config.py` + `config/cameras.yaml` (ICD-06 6.4), `stage.py` (`Stage` protocol, `SimStage`) | the same procedures run on the simulator and on the bench |
| Primitives | `subpixel.py`, `fiducial.py` (`locate_cross`, `find_cross`), `phasecorr.py`, `autofocus.sharpness` | sub-pixel edges, cross locator, phase correlation |
| Procedures | `calibration.py` (micrometer pixel scale over sections, rotation over grid locations, calibration file), `tracker.py` (N-frame tracking, tracking noise), `registration.py` (4 global fiducials, acquisition search, local re-acquire), `autofocus.py` (autofocus, flatness map, runout separation), `timeseries.py` (drift, vibration, steps) | M1 evidence plan and run-time services |
| Runners | `m1.py` (`python -m mcore_vision.m1 tracking|drift|autofocus --sim`) | JSON records, drift CSV + 16-bit PNG once a minute (R12) |

The camera driver is tested against a fake pypylon (`tests/fake_pylon.py`); the real-camera checks are
build-plan B4 (checklist in `../build-log.md`).
