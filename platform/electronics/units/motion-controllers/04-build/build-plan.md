# ELC-MCB · Build plan

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|

## Entry conditions (design review 2026-12-14, `../03-review/review.md`)
1. Rev A boards from **ORD-009** only (one JLC cart; the old `02-design/long-lead-order-draft.md` is retired). The
   owner checks the CPL preview before paying ([MCORE-81](https://plane.raybello.com/voltpak/browse/MCORE-81/)).
2. Owner procedure after delivery: ORD-009 "Owner procedure after delivery" (scribe harness: sensor SDA on the J5 pin
   labelled SCL, [MCORE-97](https://plane.raybello.com/voltpak/browse/MCORE-97/)).
3. MCB-B amplitude caps: re-run `../02-design/calcs/motor_current.py` with the PBC coil data ([MCORE-83](https://plane.raybello.com/voltpak/browse/MCORE-83/)) before the first
   coarse-stage move; MCB-A runs at the fixed 0.4.
4. θ on the dock waits for the ICD-02 CS contact and the tool-port buffer ([MCORE-125](https://plane.raybello.com/voltpak/browse/MCORE-125/)); bench θ runs on a direct cable.
5. Rev B (v1.0, before M3): schematic and layout after ICD-09 ([MCORE-124](https://plane.raybello.com/voltpak/browse/MCORE-124/)); R15 VM sense, buffer, chip-down RP2350A + ADuM3160.
