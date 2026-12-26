# FRM-ENC · Build plan

## Review revision · 25 December 2026

**Use the [frame build guide](../../enclosure/04-build/frame-guide.md) for this revision.** Reason recorded as “owner decision, 2026-12-25: no 4040, 2020 only”. Use the [qualification record](../../base-frame/04-build/calcs/qualification.md) for section acceptance, key fits, loading and the build-stage tests.

Retain the cage geometry, interlocks and 38 anchors. Use indexed carriers at ≤70 mm pitch and removable PC diaphragms with external 5052 shear facings. The opaque rear, left, fixed right front and roof fields preserve the clear door windows. R20 limits lateral movement to 0.80 mm with no reaction at the locks. R11 now includes 2 kg from the base for the carriers and skins. Fit captive spreading bars in both facing slots at every band fixing. Order 21 metre bars including one spare separately from the base. BOM CA$3,639.42 vs rounded current allocation CA$3,640.00 (cost-allocations.md), excluding the program spare. The revised allocation is CA$617.40 above the previous design. **Owner question** Can combined panel and amber film quotes recover the increase before purchase? No savings assumed.

## Earlier design record

The original frame sections, deck files, support hardware, pocket drawings and prices below are historical. Do not cut from them.

Plane: [MCORE-47](https://plane.raybello.com/voltpak/browse/MCORE-47/) (FRM-ENC). The enclosure is built together with
the frame as **assembly kit 1**; the single plan (freeze list, frozen interfaces, buy list, assembly order with
renders, Carvera jobs, hours) is `../../base-frame/04-build/build-plan.md`
([MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/)). Sourcing and prices:
`00-program/bom/frame-enclosure-canada.md`.

![Enclosure steps](img/kit1_enclosure_steps.png)

*Kit-1 enclosure steps E1–E5 (`img/kit1_step_E*.png`), rendered by `../../base-frame/04-build/cad/render_steps.py`
from `02-design/cad/export/FRM-ENC.step` with `tools/render.py`.*

## FRM-ENC items in the freeze (details in the FRM-BAS plan §1)
| # | Item | Verdict |
|---|---|---|
| F13 | ICD-10 as-designed values ([MCORE-173](https://plane.raybello.com/voltpak/browse/MCORE-173/)) | closed; one change (BD-03, M5 band bolts) to PGM-REQ |
| F14 | Q4 wet-door sensor risk time | non-blocking: part decided, value from the Pilz manual at order, IT-03 |
| F15 | Q7 UL 94 of the 6 mm two-wall | non-blocking purchase condition: buy only with a UL 94 rating at 6 mm in writing; else the PM fallback |
| F16 | P8 band-bolt head fit | closed: M5 × 30 ISO 7380 (BD-03) |
| F17 | P11 PSENmlock mini variant | non-blocking: kit 2, header holes drilled from the part |
| F18 | P5 HDPE frame near the CUR housing | non-blocking: CUR-HOT confirms ≤ 60 °C, else a 5052 strip |
| F19 | ELC-PWR S2 box and B18 (PR #57) | non-blocking: notch and roof holes cut at install |

## Kits
* **Kit 1** (now): cage, solid PC panels, HDPE seal frame, two-wall walls/roof/skirt, doors, hinges, gaskets, tape.
* **Kit 2** (with ELC-PWR wiring): 2 × PSENmlock mini, PSEN ma1.4p-59, FFU (H13 filter, plenum, 2 fans, SDP810), CUR
  canopy + vent flap, sensors, LEDs, amber film, bonding straps, glands. Safety parts are bought by exact part number.

## Schedule
| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| E1–E5 (kit 1) | hand tools, Carvera BAS-J01 / ENC-G01 | human | 15 | frame F1–F5 |
| Kit 2 FFU, locks, sensors | COTS + SendCutSend | human + ELC-PWR | TBD | ELC-PWR wiring |
