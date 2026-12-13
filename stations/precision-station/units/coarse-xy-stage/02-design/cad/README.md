# PRS-CXY CAD (parametric, CadQuery)

```
pip install cadquery pyyaml          # cadquery 2.x (tested 2.8.0, Python 3.12)
python3 cxy_parts.py                 # -> step/<part>.step, step/cxy_assembly.step, parts.json (bbox, mass)
python3 check_clearance.py           # interference check at the 9 travel corners; must print 0
```

* `stage_params.yaml` holds every input. Stage dimensions are **UNVERIFIED placeholders** until the receipt
  inspection (design.md 2.2); fix them there, regenerate, re-check, then set `verified:`.
* Frame: optical axis at the granite top, both axes at mid-travel, X right, Y back, Z up.
* Tapped holes are modelled at tap-drill size; the thread callouts are in `cxy_parts.py` comments and design.md 3.
* `step/cxy_assembly.step` contains the made parts plus box envelopes of the two bought stages (body + motor).
