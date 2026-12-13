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
| `opt_nikon_adapter.step` | OPT-NKA Nikon 20x inspection-objective adapter, fit B, at its assembly position (owner request, MCORE-79) |
| `opt_nikon_adapter_{A,B,C,T}.stl` | OPT-NKA print files (tight / default / loose / plain bore for tapping), print orientation |
| `opt_nikon_thread_coupon.stl` | thread test coupon: rings A, B, C (1, 2, 3 notches), print first |
| `prs_opt_assembly.step` | made parts + COTS envelopes (objective, tube train, camera, LED) + Ø100 wafer reference, at nominal focus |

The Nikon adapter has its own script and parameters (`nikon_adapter.py`, `nikon_adapter_params.py`, report
`nikon_adapter_report.md`): `.venv/bin/python nikon_adapter.py`. Its threads are true helical ISO 60° profiles; every
thread boolean is volume-checked against the analytic value and retried at another helix phase if OpenCascade drops
geometry.

Frame: origin on the optical axis at the focal plane, +Z up, +Y toward the bridge, +X toward the illuminator.
Do not mill before the receiving inspection in `../design.md` confirms the objective barrel dimensions.
