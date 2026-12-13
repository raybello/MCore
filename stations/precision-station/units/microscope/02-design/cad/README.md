# PRS-OPT CAD

Parametric CadQuery source. All dimensions are in `prs_opt_params.py` (one place, with sources and
UNVERIFIED flags). Regenerate the STEP files and `cad_report.md`:

```sh
python3 -m venv .venv && .venv/bin/pip install cadquery   # tested with CadQuery 2.8.0
.venv/bin/python build_cad.py
```

| File | Content |
|---|---|
| `opt_body.step` | OPT-BODY, 6061, Carvera |
| `opt_backplate.step` | OPT-BP, 6061, Carvera |
| `opt_bs_insert.step` | OPT-BSI, black PETG, AD5M |
| `prs_opt_assembly.step` | made parts + COTS envelopes (objective, tube train, camera, LED) + Ø100 wafer reference, at nominal focus |

Frame: origin on the optical axis at the focal plane, +Z up, +Y toward the bridge, +X toward the illuminator.
Do not mill before the receiving inspection in `../design.md` confirms the objective barrel dimensions.
