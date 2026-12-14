# mcore-cam (design-stage skeleton)

SW-CAM design-to-toolpath for MCore ([MCORE-56](https://plane.raybello.com/voltpak/browse/MCORE-56/)).
Design: `../design.md`. Moves to `04-build/src/` after the design review.

```
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest --cov          # 58 tests on synthetic boards incl. TV-0 and TV-1
.venv/bin/python -m ruff check .
.venv/bin/mcore-cam --synth tv1 -o out --preview   # job.yaml, scribe.gcode, dft_map.yaml, preview.png
.venv/bin/mcore-cam board-F_Cu.gbr --paste board-F_Paste.gbr --pos board-pos.pos --cam cam.yaml -o out
```

`cam.yaml` (per board, optional): `cam:` overrides any `CamConfig` field (e.g. `scribe: {line_width_um: 4.2}`),
`loads:` supply/return pads and load currents for the R03 drop check, `functional:` extra probe tests.
