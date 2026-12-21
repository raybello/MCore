# PRC-RCP calcs

Run from the repo root with the shared venv (`/Users/raybello/.venvs/mcore-cad/bin/python`, AGENTS.md 7a):

| Script | Output | What it does |
|---|---|---|
| `prc_calcs.py` | `prc_calcs_output.txt`, `prc_results.json`, `../doe/doe-matrix.csv` | windows, budgets, DOE matrix, consumables (sections A–I) |
| `validate_recipes.py` | `validate_recipes_output.txt` | `../recipes/prc-tv1.yaml` through SW-ORC's loader, window limits, R11 setpoints, twin dry run (~2 min) |
| `prc_visuals.py` | `../img/*.png` | process flow and window plots from the recipe, the windows file and `prc_results.json` |

Recipe path and motion visuals: `python3 tools/generate_doc_visuals.py --only recipes,gifs --out "$PWD/platform/process/units/recipes/02-design/img/recipe-paths"`.
Re-run all four after any change to a window, a recipe or an input source.
