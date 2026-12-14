# SAF-HAZ · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-arm-int (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | One hotplate (owner decision 38, ADR-0021): CTS-HOT dropped. FMEA T-01, T-02, T-03, F-04 and SF-08 name CUR-HOT only; calc 4 checks the one cutoff (215 °C, PASS); interlock diagram heater rail 500 W (plan ELC-PWR-R02) feeding CUR-HOT; depends_on drops CTS-HOT. Ratings and RPNs unchanged (49 rows, 0 HIGH after) | yes: `02-design/` edited after the 03-review gate by this scope change, no rating changed | `00-program/decisions/ADR-0021-one-hotplate-soft-bake-and-cure.md`, `02-design/fmea.md`, `02-design/interlocks.md`, `02-design/calcs/README.md` |
