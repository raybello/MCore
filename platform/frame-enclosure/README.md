# Frame and enclosure (FRM)

850 × 1000 mm base, deck grid, enclosure, doors, HEPA fan filter.

* Spec: plan.md section 7.1
* Plane epic: [MCORE-8]
* Units: `units/*` — each follows the lifecycle in plan.md 12.2. Station-level integration notes go in `integration.md` (created when the first unit reaches build).

## Frame build guide

Use the [2020 frame and enclosure guide](units/enclosure/04-build/frame-guide.md) for the machined bench top, base and cage. Run the base calculation in `platform/frame-enclosure/units/base-frame/04-build/calcs/frame2020.py`, regenerate stand CAD, then run `python3 tools/frame_guide.py --build` after any legacy base export. Omit `--build` to refresh pictures and tables from current exports. Run `python3 tools/frame_guide.py --companions` for the base comparison and stand step 10 including drawing B. It requires Matplotlib and the historical STEP at b9651fd. Run `qualification.py` next to the base calculation to regenerate the reserve table.
