# PRC-RCP · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | Cross-unit questions of [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/) outside SW-ORC folded: Q5 PRC-TVY-R01 (Kelvin joint, 1 × 1 mm windows), Q9 gate_check rule 8 + CODEOWNERS, Q10 SW-VIS gauge ≥ 50 µm, Q11 solvent count + refill rule, Q16 FMEA T-05/C-13/C-14. SW-ORC Q7, Q8, Q12, Q15 wait for PR #112 | yes: `02-design/design.md` §7 and §9 status notes after the gate | `tools/gate_check.py`, `.github/CODEOWNERS`, SAF-HAZ `02-design/fmea.md`, PRC-TVY `01-requirements/requirements.md` |
