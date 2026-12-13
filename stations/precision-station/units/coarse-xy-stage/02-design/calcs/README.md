# PRS-CXY calculations

| File | Covers | Run |
|---|---|---|
| `encoder_field.py` → `encoder_field_results.md` | magnet-array field at the MT6835 (R11), geometry choice, raw non-linearity, gap/lateral sensitivity, strip end effects, manufacturing Monte-Carlo, LUT residual, resolution/noise (R05, R07) | `pip install numpy magpylib` (magpylib 5.x), `python3 encoder_field.py` |
| `cxy_budgets.py` → `cxy_budgets_results.md` | moving-load budget (R03), thrust/speed/settle (R06), repeatability (R04), accuracy (R05) and homing (R08) budgets | `python3 cxy_budgets.py` (no dependencies; reads `../cad/parts.json`) |

Sources are cited inline in each script. Inputs that are estimates are marked UNVERIFIED with what verifies them.
