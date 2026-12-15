# WET-BNC calcs

Run with the shared CAD venv (`/Users/raybello/.venvs/mcore-cad/bin/python`), from this folder, after `../cad/bnc_cad.py`:

| Script | Output | What |
|---|---|---|
| `bnc_params.py` | — | every design number; imports `cts_params.py` (CTS-SPN) and `exh_params.py` (WET-EXH) |
| `bnc_arm_check.py` | `bnc_arm_check_output.txt`, `bnc_arm_check_summary.json` | hand-off path with the designed ARM-WEE fork on the ARM-INT model + WET-BNC bodies (~10 min) |
| `bnc_calcs.py` | `bnc_calcs_output.txt` | sections A–M (geometry, drive, chemical compatibility, dispense, segregation logic, rinse, rotating parts, bowl exhaust and LEL in every case the hardware allows (H), restraint and stability (N), pod purge, containment, electrical, mass/cost, cycle time) |
