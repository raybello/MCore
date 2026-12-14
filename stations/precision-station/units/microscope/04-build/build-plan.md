# PRS-OPT · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|

## Entry conditions (design review 2026-12-14, `../03-review/review.md`)
1. **Before milling OPT-BP / OPT-BODY:** receiving inspection of the objective (design.md "Receiving inspection" §1) and
   PRS-MFR has moved its face pattern to ICD-08 8.6 (centre H_w + 120, dowels at x 0, z H_w + 70 / H_w + 167;
   PRS-MFR `02-design/calcs/params.py` `OPT_PAT_ZC`, `OPT_DOWELS`), [MCORE-22](https://plane.raybello.com/voltpak/browse/MCORE-22/).
2. Optics from ORD-003 / ORD-004 / ORD-005 ([MCORE-79](https://plane.raybello.com/voltpak/browse/MCORE-79/)); ORD-004 orders the AC254-200-A and the illuminator list, the
   LDD-1000HS separately; TTL200-A only if the USAF corner test fails.
3. LED current from ELC-IOB (ICD-06 `led/scope/current_a`, intake [MCORE-123](https://plane.raybello.com/voltpak/browse/MCORE-123/)); until ELC-IOB exists, set the DIM voltage
   from a bench supply (DC, never PWM).
4. Calibration grid ([MCORE-126](https://plane.raybello.com/voltpak/browse/MCORE-126/)) before 05-verification R06.
5. Nikon 20x adapter: owner barrel check and print on [MCORE-95](https://plane.raybello.com/voltpak/browse/MCORE-95/).

## Verification hooks carried from the review
* R16 flatness map with PRS-CHK and SW-VIS (3 maps at 0/120/240°); R07 on the seat-face crosses (fit the outer edges).
