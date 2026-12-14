# FRM-BAS · Design review

| Field | Value |
|---|---|
| Design | 02-design as passed (PR #9) plus the 03-review changes below, branch `MCORE-46-frm-bas-saf-haz-review` |
| Plane | [MCORE-46](https://plane.raybello.com/voltpak/browse/MCORE-46/) (FRM-BAS); owner review item [MCORE-90](https://plane.raybello.com/voltpak/browse/MCORE-90/) |
| Reviewers | raybello (Project Manager under owner delegation); agent pre-review by agent:claude-frm-bas |
| Date | 2026-12-14 |
| Pull request | see `03-review/GATE.md` evidence (one PR for FRM-BAS and SAF-HAZ, titled `[MCORE-46]`) |

**Design review approved on 2026-12-14** by the Project Manager under the owner's delegation. The decisions below
were applied in this PR; the 03-review gate is passed and the unit moves to build.

## Decisions (2026-12-14) and what changed

| # | Decision | Applied in |
|---|---|---|
| D1 | **Deck tapping:** cut the grid and hold-down holes at Ø5.0 (M6 tap drill) and tap by hand per station, unless the SendCutSend quote shows that tapping all 1 043 adds < ≈ $250. Quote is an owner item: [MCORE-130](https://plane.raybello.com/voltpak/browse/MCORE-130/) (none existed). | `layout.py` `TAP_AT_SENDCUTSEND = False`, `D_GRID = 5.0`; `build.py` writes `deck_plate_N.dxf` (Ø5.0) and `deck_plate_N_tapped.dxf` (Ø5.16) for the quote; R02, design.md R02, bom P01/P02, ICD-01 open item 01-1 closed |
| D2 | **SendCutSend order drafted (LL-15):** decks, pedestal, foot brackets, 76 corner brackets, HDPE cover in one order. Placing it is the owner's: [MCORE-131](https://plane.raybello.com/voltpak/browse/MCORE-131/). | `00-program/bom/orders/ORD-017-sendcutsend-deck-plates.md` (status draft); master BOM LL-15 → ORD-017, LL-14 note |
| D3 | **Under-deck height 139.8 mm nominal kept** (compressor off the cell, ADR-0017). | C2 unchanged (129.8 mm with the feet fully down); R05 open question 4 closed |
| D4 | **Frame ↔ enclosure interface is ICD-10** (plan.md 8), not "proposed ICD-08" (ICD-08 is the PRS stack). Existing intake [MCORE-76](https://plane.raybello.com/voltpak/browse/MCORE-76/) retitled to the PGM-REQ request to draft ICD-10 (no other one existed). | requirements.md interfaces + Q5, design.md R13, FRM-ENC bullet, risk 5 |
| D5 | **ICD-01 WIO extent x 0–330** per plan.md 3.1. | `00-program/interfaces/ICD-01-station-deck.md` §1.3 table and sketch, change log; requirements Q2 closed |
| D6 | **BAS-2 corner brackets ≤ 25 g:** chosen FRM-BAS-P07, a bent 5052-H32 0.125" angle from SendCutSend (40 × 40 legs, 36 wide, Ø6.6 hole per leg 20 mm from the other leg's outer face), **23.0 g** from its geometry (CadQuery volume of `cad/step/corner_bracket.step` 22.95 g); one part for the 40 structural brackets and the 36 hold-downs, so the 40 mm hold-down offset is now set by the part, not assumed. Hold-down screw M6 × 8 (4.8 mm engagement, C6). | `layout.py` `CB_*`, `HOLD_OFFSET`; `build.py` corner bracket DXF/STEP; bom P07 (C05 cast bracket deleted), C08 |
| D7 | **R10 joint stiffness re-checked** with the light bracket: every R10 verdict already uses the pinned-joint bound; the largest joint shear (189 N, 170 kg bounding case) is 3.2× under the 600 N slip resistance of a joint, so the bound holds. | calcs C4c |
| D8 | **Mass roll-up re-run:** FRM-BAS 33.1 → **32.2 kg** (brackets 1.74 kg + their fasteners 1.52 kg booked separately; Elesa feet 0.17 kg); cell 147.9–163.0 kg vs 170 kg. | calcs C3; `00-program/requirements/calcs/mass_rollup.*` (BAS-2 note) |
| D9 | **Levelling foot:** Elesa base LS.A-40-8.5-AS (code 340229, NBR 70 Sh A no-slip disk, D 40, h3 20 mm, max limit static load 7000 N = 714 kg, 23 g) on an M6 stem + jam nut; ≥ 150 kg met with factor 13.4 on the worst foot (53.2 kg). Height fixed in `layout.py`: 20 + 5 mm exposed stem = 25 mm, ±10 adjustment. | `layout.py` `FOOT_*`; calcs C2, C9; bom C13, C16 |
| D10 | **Vacuum-pump isolation is FRM-BAS's (G-10), noise goes to FRM-ENC (G-15):** new FRM-BAS-R15 (pump on ≥ 4 elastomer mounts on the bench, f_n ≤ 0.4 × running frequency). FRM-ENC noise intake [MCORE-132](https://plane.raybello.com/voltpak/browse/MCORE-132/). | requirements R15, design.md R15, bom C15 |
| D11 | **Under-deck reservations:** waste containment (25–325 × 560–805), vacuum pump (345–485 × 600–800), air inlet group (800–975 × 620–820: push-in inlet, lockout valve, 5 µm filter, S2, regulator), each ≤ 125 mm high, clear of legs, brackets and ELC placeholders. | new FRM-BAS-R16; `layout.py` `UNDER_DECK`; deck layout PNG/DXF; `02-design/img/under_deck_layout.png` |
| D12 | **C4b/C4c reads the loaded PRS station** from the PRS-MFR budget (`budgets_results.md`, the figure ICD-01 §1.3 cites): **34.74 kg** → removal change **0.297 mm** (pinned) ≤ 0.30, PASS with 0.003 mm margin (0.36 kg of PRS growth left). | calcs C4c |
| D13 | **[MCORE-127](https://plane.raybello.com/voltpak/browse/MCORE-127/) fixed:** the foot brackets' up-flange sat on the leg's outer Y face (y −4.83 … 854.83). It now bolts to the leg face towards X = 500; the frame is 1000 × 850 exactly. | `build.py`; `cad/export/FRM-BAS.step` bbox (0, 0, 0)…(1000, 850, 192.5); `02-design/img/frm_bas_footprint_diff.png`; cell report 0 warnings |
| D14 | **Black plate below the deck at front right** in `docs/img/mcore-cell.png`: it is **ELC-MCB's tray** (`platform/electronics/units/motion-controllers/02-design/cad/mcb_tray.step`, 156 × 141 × 11 mm) at its placeholder placement (850, 150, 0) on the bench, bbox (772, 80, 0)…(928, 220, 11): inside the footprint and clear of the legs and foot brackets. It is drawn as intended by `placements.yaml`, not a model or FRM-BAS error; it looks as if it hangs in front of the frame because it sits on the bench, 140 mm below the grid, in the isometric view. Its final position is ELC-MCB's. | no change; cell report |
| D15 | **ADR-0018 export:** FRM-BAS now writes `02-design/cad/export/FRM-BAS.step` + `.glb`; its `placements.yaml` entry uses it; material pattern for the foot stem added. | `build.py`, `00-program/layout/placements.yaml`, `materials.yaml` (FRM-BAS lines only) |

## 04-build entry conditions
1. Deck variant chosen from the quotes of [MCORE-130](https://plane.raybello.com/voltpak/browse/MCORE-130/); if tapped,
   set `TAP_AT_SENDCUTSEND = True` and rebuild before ORD-017 is placed ([MCORE-131](https://plane.raybello.com/voltpak/browse/MCORE-131/)).
2. Elesa M6 stem code confirmed against the base/stem combination table before the feet are ordered.
3. P07 brackets weighed on receipt (≤ 25 g); fastener masses replace the 0.01 kg estimate.
4. The PRS margin under R10 is 0.36 kg: any PRS growth past 35.1 kg loaded comes back to FRM-BAS before it is built.

## Headline numbers
| Item | Result | Limit |
|---|---|---|
| Footprint (export bbox) | 1000 × 850 × 192.5 mm | 1000 × 850 (SYS-001, R01) |
| Under-deck clear height | 139.8 nominal / 129.8 feet down | ≥ 120 (R05) |
| R10 station removal, loaded PRS 34.74 kg | 0.297 mm (pinned) | ≤ 0.30 mm |
| R10 static, 170 kg cap | 0.650 mm | ≤ 1.0 mm |
| Corner bracket P07 | 23.0 g | ≤ 25 g (BAS-2) |
| Joint shear vs slip | 189 N vs 600 N | — |
| Foot rating (Elesa limit) | 714 kg; worst foot 53.2 kg | ≥ 150 kg (R04) |
| FRM-BAS mass | 32.2 kg | ≤ 34 kg (R12) |
| Cell roll-up | 147.9–163.0 kg | ≤ 170 kg (SYS-024) |

## Renders (AGENTS.md 6a, `02-design/img/`)
* `frm_bas_assembly.png`: frame, deck, pedestal, feet (iso, front, right, top).
* `frm_bas_footprint_diff.png`: before (origin/main, bbox 1000.2 × 859.8) and after (1000.2 × 850.2) the MCORE-127 fix.
* `under_deck_layout.png`: bottom and iso-back view; blue = waste containment, red = vacuum pump, green = air inlet
  group, purple = ELC placeholders.
* `corner_bracket_P07.png`: the new bracket. `cell_context.png`: the unit in the cell (0 placement warnings).

## Pre-review findings (agent)
| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| P1 | Foot brackets 4.83 mm outside the footprint (MCORE-127) | M | D13 | this PR |
| P2 | Cast-bracket mass 50 g and 40 mm hole offset were assumptions | M | D6 (designed part, offset by construction) | this PR |
| P3 | Loaded PRS station 34.74 kg is within 0.36 kg of the R10 limit | M | accepted (D12); entry condition 4 | this PR |
| P4 | ICD-01 WIO 0–300 contradicted plan.md 3.1 | L | D5 | this PR |
| P5 | Hold-down M6 × 10 would protrude 0.5 mm above the deck with a 3.175 mm bracket leg | L | M6 × 8 (C6) | this PR |
