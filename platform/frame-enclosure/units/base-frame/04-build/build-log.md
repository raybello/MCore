# FRM-BAS · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-frm-bas | Build freeze for kit 1 (`build-plan.md` §1): deck cut files rev B generated (`sendcutsend/deck_rev_b.py`) | **BD-01** grid origin 12.5 mm (ICD-01 §1.2; 02-design had multiples of 25, missing every CTS/CUR station hole) | `sendcutsend/deck_rev_b_report.md` (CTS 5/5, CUR 5/5 vs 0/5 rev A) |
| 2026-12-14 | agent:claude-frm-bas | Hold-down rows moved between grid rows | **BD-02** HOLD_Y 112.5/312.5/537.5/762.5 → 100/300/525/750; arm hold-downs x 337.5/637.5 → 350/625, y 360/440; no grid hole lost, 36 kept, same P07 | `sendcutsend/deck_rev_b_report.md` |
| 2026-12-14 | agent:claude-frm-bas | Pass-throughs re-placed for the merged stations ([MCORE-137](https://plane.raybello.com/voltpak/browse/MCORE-137/)) | **BD-05** PRS (680, 500) → (675, 340) off the cone seat; CUR (125, 325) → (160, 525) under the CUR-HOT harness opening; FDR (680, 250) → (675, 250) for R09 ≥ 15 mm; CTS Ø40 (ICD-01 §1.6) not cut (over the seam member), hole-sawn at CTS install | `sendcutsend/deck_rev_b_report.md`, `calcs/prs_recheck.md` |
| 2026-12-14 | agent:claude-frm-bas | Levelling foot part number fixed | **BD-04** Elesa LS.A-40-8.5 has no M6 stud (M8/M10/M12 only; DR-09 M2–M6) → Ganter GN 343.2-25-M6-63-KR, 7.5 kN static, nominal height 25 mm kept | `build-plan.md` F09; `00-program/bom/frame-enclosure-canada.md` |
| 2026-12-14 | agent:claude-frm-bas | R10 re-run with the PRS on its 3 pucks at (790, 640) | none (frame unchanged); removal change 0.161 / 0.231 mm ≤ 0.30 | `calcs/prs_recheck.md` |
