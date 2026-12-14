# mcore_vision · SW-VIS vision and metrology (build stage)

The SW-VIS library (MCORE-55), built from the approved design (`../../02-design/design.md`, review
`../../03-review/review.md`). Python 3.12, NumPy core, PyYAML; `pypylon` is an optional extra for the Basler
camera. Licence: MIT (ADR-0007). The design-stage skeleton in `02-design/skeleton/` stays as the frozen design
record; this package is where the code lives from 04-build on.

```sh
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python -e ".[dev,plots]"
.venv/bin/python -m pytest --cov          # all tests on synthetic images, ~1.5 min, >= 80 % line coverage required
.venv/bin/ruff check .
```

CI (`.github/workflows/code-units.yml`) runs ruff and pytest with coverage (fail under 80 %) for every package
with a `pyproject.toml` and a `tests/` folder.

## Layers

| Layer | Modules | What |
|---|---|---|
| Devices | `camera.py` (`Camera` protocol, `SimCamera`, `open_camera`), `pylon.py` (Basler over pypylon), `config.py` + `config/cameras.yaml` (ICD-06 6.4), `stage.py` (`Stage` protocol, `SimStage`) | the same procedures run on the simulator and on the bench |
| Primitives | `subpixel.py`, `fiducial.py` (`locate_cross`), `phasecorr.py`, `autofocus.sharpness` | sub-pixel edges, cross locator, phase correlation |
| Procedures | `calibration.py`, `tracker.py`, `registration.py`, `autofocus.py`, `timeseries.py`, `metrology.py` | as designed (02-design); the M1 procedures follow in the next build PR |

The camera driver is tested against a fake pypylon (`tests/fake_pylon.py`); the real-camera checks are
build-plan B4 (checklist in `../build-log.md`).
