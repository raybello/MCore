# mcore_vision · SW-VIS design-stage skeleton

The design-stage code for SW-VIS (MCORE-55). It shows that the algorithms in `../design.md` meet the requirements
on synthetic images. After the 03-review gate it moves to `04-build/src/` (plan.md 12.2). Licence: MIT (ADR-0007).

```sh
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python numpy pyyaml pytest pytest-cov ruff
.venv/bin/python -m pytest --cov      # 45 tests, ~80 s
.venv/bin/ruff check src tests
.venv/bin/python ../calcs/vis_calcs.py   # regenerates ../calcs/vis_calcs_results.md (~70 s)
```

The camera driver needs `pip install .[camera]` (pypylon) and a Basler a2A2448-75umBAS. It has not been tested yet.

Module map and requirement traceability: `../design.md` § "Module map".
