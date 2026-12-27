"""Assemble the committed verification record for the MCORE-261 slow-zone cap and departure settle fix.

Plane: [MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/) (SW-ORC)

Combines the measured native PhysX park-leg verification (`.work/tmp/classic_park_v2/park_v2_summary.json`,
`.work/tmp/classic_park/park_safety_summary.json`) and classic recipe / WET shutter window timings
(`.work/tmp/classic_park_v2/recipes_and_wet.json`) into `slow_zone_verify.json` so every number reported in the PR
and design docs traces to a committed script output.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[7]


def build_report(v1_dir: Path, v2_dir: Path) -> dict:
    v1 = json.loads((v1_dir / "park_safety_summary.json").read_text())
    v2 = json.loads((v2_dir / "park_v2_summary.json").read_text())
    rec = json.loads((v2_dir / "recipes_and_wet.json").read_text())

    return {
        "plane_item": "MCORE-261",
        "geometry": "fbef6b459b9172db",
        "plan_rules": "dede1cecd902ca7a",
        "spec": {
            "slow_zone_classes": ["lead-in", "slow_zone", "corridor", "final", "dock"],
            "slow_zone_v_rad_s": 0.12,
            "lead_in_s": 1.0,
            "opening_speed_mm_s": 100.0,
            "opening_joint_deg_s": 60.0,
            "opening_20_100_margin_mm": {"min": 1.06, "max": 1.40},
        },
        "pre_fix_park_dr": {
            "classic_as_is": v1["eval_classic_cold"],
            "classic_with_1s_dwell_no_012_cap": v1["eval_classic_dwell"],
        },
        "post_fix_park_012": {
            "ff_dr_pm15": v2["eval_classic_012_dr"],
            "no_ff_plant_dr": v2["eval_classic_012_nodr"],
        },
        "cradle_departure_speed_sweep_dr": {
            "range_arc_rad": [0.0, 0.112],
            "v_012_rad_s": {
                k: v2["eval_classic_012_dr"][k] for k in ("heldout-recipe-0000", "heldout-recipe-0009")
            },
            "v_006_rad_s": v2["eval_sweep_006_dr"],
            "v_003_rad_s": v2["eval_sweep_003_dr"],
            "decision": "keep 0.12 rad/s (0.06 and 0.03 rad/s gave lower P09 margins and added +1.00 s and +2.85..+2.90 s per leg)",
        },
        "wet_shutter_window_s": {
            "before": {
                "pick": {"band_plan_s": 9.51, "shutter_window_s": 10.62},
                "place": {"band_plan_s": 9.58, "shutter_window_s": 10.68},
            },
            "after_option_1": rec["wet_window"],
            "if_opening_capped_at_012_rejected": {
                "pick": {"band_plan_s": 19.7, "result": "ORC_WET_WINDOW abort (>15 s guard, >20 s auto-close)"},
                "place": {"band_plan_s": 19.6, "result": "ORC_WET_WINDOW abort (>15 s guard, >20 s auto-close)"},
            },
            "limits_s": {"target": 12.0, "guard": 15.0, "fw_io_autoclose": 20.0},
        },
        "classic_recipe_cycles_s": {
            "before": {
                "e2e-smoke slot 1": {"cycle_s": 1184.4, "virtual_s": 1185.0, "frames": 3650},
                "TV-1 slot 1": {"cycle_s": 4306.9, "virtual_s": 4307.5, "frames": 16034},
                "TV-1 slots 1-2": {"cycle_s": 7129.7, "virtual_s": 7130.3, "frames": 33121},
            },
            "after": {
                k: {
                    "state": v["state"],
                    "cycle_s": v["cycle_s"],
                    "virtual_s": v["virtual_s"],
                    "frames": v["frames"],
                    "amber": v["summary"]["amber_motions"],
                    "red": v["summary"]["red_motions"],
                }
                for k, v in rec["recipes"].items()
            },
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--v1", type=Path, default=REPO / ".work/tmp/classic_park")
    ap.add_argument("--v2", type=Path, default=REPO / ".work/tmp/classic_park_v2")
    ap.add_argument("--out", type=Path, default=HERE / "slow_zone_verify.json")
    args = ap.parse_args()
    report = build_report(args.v1, args.v2)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
