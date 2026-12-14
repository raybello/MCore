# PRS-CXY CAD (parametric, CadQuery)

```
pip install cadquery pyyaml          # cadquery 2.x (tested 2.8.0, Python 3.12)
python3 cxy_parts.py                 # -> step/<part>.step, step/cxy_assembly.step, parts.json (bbox, mass)
python3 check_clearance.py           # interference check at the 9 travel corners; must print 0
CXY_GUIDE=mgn_addon python3 cxy_parts.py        # MGN rail add-on option -> step/mgn/, parts_mgn.json
CXY_GUIDE=mgn_addon python3 check_clearance.py  # must print 0 too
```

Last run (2026-12-14): `check_clearance_output.txt`, 0 interferences for both guide options.

* `stage_params.yaml` holds every input. Stage = PBC BE111S-B0601-50; its dimensions are **UNVERIFIED placeholders**
  until the receipt inspection (design.md 2.2); fix them there, regenerate, re-check both guide options, then set
  `verified:`. Nothing is milled before that (04-build rule).
* `guide:` selects `integral` (BE111S has its own carriage) or `mgn_addon` (2 × MGN9 rails per axis, design.md 3.1);
  the environment variable `CXY_GUIDE` overrides it for one run.
* Frame: optical axis at the granite top, both axes at mid-travel, X right, Y back, Z up.
* Tapped holes are modelled at tap-drill size; the thread callouts are in `cxy_parts.py` comments and design.md 3.
* `step/cxy_assembly.step` (and `step/mgn/cxy_assembly_mgn.step`) contain the made parts plus box envelopes of the two bought stages (body + motor; rails, risers and blocks in the MGN option), at mid-travel.
