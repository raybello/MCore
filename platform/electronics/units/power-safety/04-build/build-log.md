# ELC-PWR · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-frm-enc | FRM-ENC interface changes (PM decisions Q9-Q11 on PR #56): S2 box y 470-530, B18 at (275, 485), FFU 24 V DC on a PS1 tap (F16 3 A), XS2 spare; power budget and arm check re-run | design change in 02-design (calc A, N; design.md R06, R16, R21) | PR [MCORE-48] |
| 2026-12-21 | agent:claude-pgm-req (PGM-REQ [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) | [MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/): hold time vs the arm Cat 1 ramp confirmed by calc with the constant-deceleration condition; mains-drop behaviour stated (no controlled stop, ≤ 40 ms drive power); design §4 note. Found: `calcs/pwr_arm_check.py` still checks detector clearance at the retired park [0, −75, −10, 70, 0, 0]; re-run at the seated park is an ELC-PWR follow-up (Plane intake) | yes: `02-design/design.md` §4 note after the gate; no hardware change | `00-program/requirements/calcs/arm_cat1_holdtime.out.txt`, `00-program/interfaces/ICD-09-power-safety-signals.md` |
