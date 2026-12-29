"""Build the committed PR 2 summary JSON from mcore-rl stores, training logs, split gates, parity and export checks.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Every number reported in PR 2 traces to ``benchmarks/p4_pr2_summary.json`` written by this script.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parents[6]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from mcore_isaac_rl.framework.hashes import current_twin_hashes  # noqa: E402

PARK_LEGS = ("heldout-recipe-0000", "heldout-recipe-0008", "heldout-recipe-0009")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _events_wall_s(events_path: Path, stage: str) -> float | None:
    if not events_path.is_file():
        return None
    cur_start: datetime | None = None
    total_s = 0.0
    found = False
    for ln in events_path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        ev = json.loads(ln)
        if ev.get("stage") != stage:
            continue
        ts = datetime.fromisoformat(ev["ts"])
        if ev.get("event") == "chunk_start":
            cur_start = ts
        elif ev.get("event") == "chunk_done" and cur_start is not None:
            total_s += (ts - cur_start).total_seconds()
            cur_start = None
            found = True
    return round(total_s, 1) if found else None


def _store_entry(store_dir: Path) -> dict[str, Any]:
    man = _load_json(store_dir / "manifest.json")
    summ_p = store_dir / "summary.json"
    summ = _load_json(summ_p) if summ_p.is_file() else {}
    groups = summ.get("groups") or {}
    min_margins = [g["min_margin_mm"] for g in groups.values() if g.get("min_margin_mm") is not None]
    return {
        "store_id": man["store_id"],
        "geometry": man["geometry"],
        "plan_rules": man["plan_rules"],
        "planner": man["planner"],
        "seeds": man["seeds"],
        "counts": man["counts"],
        "content_hash": man["content_hash"],
        "cpu_h_total": summ.get("cpu_h_total"),
        "min_margin_mm": min(min_margins) if min_margins else None,
        "groups": {
            k: {
                "pairs": v.get("pairs"),
                "ok": v.get("ok"),
                "plan_failed": (v.get("status") or {}).get("plan_failed", 0),
                "proof_failed": v.get("proof_failed", 0),
                "band": v.get("band", 0),
                "cpu_h": v.get("cpu_h"),
                "min_margin_mm": v.get("min_margin_mm"),
            }
            for k, v in groups.items()
        },
    }


def _gate_entry(split_path: Path, label: str, heldout_store: str, seed: int) -> dict[str, Any]:
    sg = _load_json(split_path)
    pol = sg["policy"]
    ctl = sg["control"]
    pg = sg["policy_gated"]
    cg = sg["control_gated"]
    pv = sg["policy_vacuum_loss"]
    cv = sg["control_vacuum_loss"]
    pr = sg["paired"]
    p_cyc = float(pol["cycle_s_mean"])
    c_cyc = float(ctl["cycle_s_mean"])
    return {
        "label": label,
        "gen": sg["gen"],
        "heldout_store": heldout_store,
        "seed": seed,
        "heldout_legs": sg["heldout_legs"],
        "episodes": pol["episodes"],
        "geometry": sg["geometry"],
        "plan_rules": sg["plan_rules"],
        "excluded_test_only": sg["excluded_test_only"],
        "gate_passed": bool(sg["gate_passed"]),
        "policy": {
            "gated_success": pg["final_success"],
            "total_success": pol["total_success"],
            "goal_deliveries": pol["goal_deliveries"],
            "goal_delivery_episodes": pol["goal_delivery_episodes"],
            "vac_loss_safe_stops": pol["vac_loss_safe_stops"],
            "vac_loss_episodes": pol["vac_loss_episodes"],
            "vac_safe_stop_held": pv["safe_stop_held"],
            "native_graded": pol["native"]["graded"],
            "native_intervals": pol["native"]["intervals"],
            "native_bisected": pol["native"]["bisected"],
            "native_red": pol["native"]["red"],
            "native_amber": pol["native"]["amber"],
            "drop": pol["drop"],
            "gpu_only_flags": pol["native"]["gpu_only_flags"],
            "min_margin_mm": pol["native"]["min_margin_mm"],
            "cycle_s_mean": p_cyc,
        },
        "control_topp_ra": {
            "gated_success": cg["final_success"],
            "total_success": ctl["total_success"],
            "goal_deliveries": ctl["goal_deliveries"],
            "goal_delivery_episodes": ctl["goal_delivery_episodes"],
            "vac_loss_safe_stops": ctl["vac_loss_safe_stops"],
            "vac_loss_episodes": ctl["vac_loss_episodes"],
            "vac_safe_stop_held": cv["safe_stop_held"],
            "native_graded": ctl["native"]["graded"],
            "native_red": ctl["native"]["red"],
            "native_amber": ctl["native"]["amber"],
            "drop": ctl["drop"],
            "gpu_only_flags": ctl["native"]["gpu_only_flags"],
            "min_margin_mm": ctl["native"]["min_margin_mm"],
            "cycle_s_mean": c_cyc,
        },
        "paired": {
            "both_ok": pr["both_ok"],
            "both_fail": pr["both_fail"],
            "policy_only_fail": pr["policy_only_fail"],
            "control_only_fail": pr["control_only_fail"],
            "cycle_delta_ms": round((p_cyc - c_cyc) * 1000.0, 1),
            "cycle_delta_pct": round(((p_cyc - c_cyc) / c_cyc) * 100.0, 2),
            "cycle_faster_than_control": p_cyc <= c_cyc,
        },
    }


def _park_leg_margins(native_path: Path) -> dict[str, dict[str, Any]]:
    if not native_path.is_file():
        return {}
    nat = _load_json(native_path)
    out: dict[str, dict[str, Any]] = {}
    for leg in PARK_LEGS:
        rows = [e for e in nat.get("episodes", []) if e.get("pair") == leg]
        if not rows:
            out[leg] = {"n_native_graded": 0}
            continue
        margins = [float(e["min_margin_mm"]) for e in rows if e.get("min_margin_mm") is not None]
        out[leg] = {
            "n_native_graded": len(rows),
            "min_margin_mm": round(min(margins), 3) if margins else None,
            "median_margin_mm": round(sorted(margins)[len(margins) // 2], 3) if margins else None,
            "red": sum(1 for e in rows if e.get("collision")),
            "amber": sum(1 for e in rows if e.get("violation")),
        }
    return out


def _native_under_1mm(native_paths: dict[str, Path]) -> list[dict[str, Any]]:
    by_pair: dict[str, dict[str, Any]] = {}
    for label, p in native_paths.items():
        if not p.is_file():
            continue
        nat = _load_json(p)
        for e in nat.get("episodes", []):
            m = e.get("min_margin_mm")
            if m is None or float(m) >= 1.0:
                continue
            pair = str(e.get("pair") or e.get("source"))
            cur = by_pair.get(pair)
            if cur is None or float(m) < cur["min_margin_mm"]:
                by_pair[pair] = {
                    "pair": pair,
                    "source": e.get("source"),
                    "min_margin_mm": round(float(m), 3),
                    "gpu_only_flag": bool(e.get("gpu_only_flag")),
                    "native_status": e.get("native_status"),
                    "gate": label,
                }
    return sorted(by_pair.values(), key=lambda r: (r["min_margin_mm"], r["pair"]))


def main() -> int:
    hashes = current_twin_hashes(REPO_ROOT)
    data_root = PKG_ROOT / "data/arm_transit"
    stores = {
        sid: _store_entry(data_root / sid)
        for sid in (
            "train_s266",
            "near_s1266",
            "heldout_gen3_s9266",
            "heldout_gen3_s29266",
            "heldout_gen4_s19266",
        )
    }

    g3_dir = PKG_ROOT / "runs/arm_transit/gen3_finetune/gen3_pr2"
    g4_dir = PKG_ROOT / "runs/arm_transit/gen4_finetune/gen4_pr2_it849"
    g3_state = _load_json(g3_dir / "state.json")
    g4_state = _load_json(g4_dir / "state.json")
    g3_card = _load_json(PKG_ROOT / "models/arm_transit/gen3/v1/model_card.json")
    g4_card = _load_json(PKG_ROOT / "models/arm_transit/gen4/v1/model_card.json")

    training = {
        "gen3": {
            "run_id": "gen3_pr2",
            "model_id": "arm_transit/gen3/v1",
            "checkpoint": "model_699.pt",
            "checkpoint_sha256": g3_card["checkpoint_sha256"],
            "parent_model": g3_card["parent_model"],
            "iterations": int(g3_state["iteration"]),
            "gpu_hours": round(float(g3_state["gpu_s"]) / 3600.0, 4),
            "wall_s": _events_wall_s(g3_dir / "events.log", "train"),
        },
        "gen4": {
            "run_id": "gen4_pr2_it849",
            "model_id": "arm_transit/gen4/v1",
            "checkpoint": "model_848.pt",
            "checkpoint_sha256": g4_card["checkpoint_sha256"],
            "parent_model": g4_card["parent_model"],
            "iterations": int(g4_state["iteration"]),
            "gpu_hours": round(float(g4_state["gpu_s"]) / 3600.0, 4),
            "wall_s": _events_wall_s(g4_dir / "events.log", "train"),
            "stopping_note": (
                "Stopped at iteration 849 (+150 Gen 4 Pareto fine-tune iterations, 3 chunks of 50). "
                "A prior 300-iteration trial (gen4_pr2 -> iter 1000) drifted after iter 948 as PPO "
                "entropy_coef drove action noise_std from 0.198 to 0.351, causing 381 timeouts."
            ),
        },
    }

    gates = {
        "gen3_s9266": _gate_entry(g3_dir / "gate_s9266/split_gate.json", "Gen 3 (s9266)", "heldout_gen3_s9266", 9266),
        "gen3_s29266_fresh": _gate_entry(
            g3_dir / "gate/split_gate.json", "Gen 3 (fresh s29266)", "heldout_gen3_s29266", 29266
        ),
        "gen4_s9266": _gate_entry(g4_dir / "gate_s9266/split_gate.json", "Gen 4 (s9266)", "heldout_gen3_s9266", 9266),
        "gen4_s19266_fresh": _gate_entry(
            g4_dir / "gate/split_gate.json", "Gen 4 (fresh s19266)", "heldout_gen4_s19266", 19266
        ),
    }

    classic_sz_p = (
        REPO_ROOT / "platform/software/units/orchestrator/04-build/src/twin-native/bench/slow_zone_verify.json"
    )
    classic_sz = _load_json(classic_sz_p)
    ff15 = classic_sz["post_fix_park_012"]["ff_dr_pm15"]
    park_legs = {
        "classic_sw_orc_pm15_ff": {
            leg: {
                "n": ff15[leg]["n"],
                "overall_min_margin_mm": ff15[leg]["overall_min_margin_mm"],
                "overall_median_margin_mm": ff15[leg]["overall_median_margin_mm"],
                "p09_min_margin_mm": ff15[leg]["p09_min_margin_mm"],
                "red": ff15[leg]["red"],
                "amber": ff15[leg]["amber"],
            }
            for leg in PARK_LEGS
        },
        "gen3_policy_s29266": _park_leg_margins(g3_dir / "gate/policy/native.json"),
        "gen4_policy_s9266": _park_leg_margins(g4_dir / "gate_s9266/policy/native.json"),
        "gen4_policy_s19266": _park_leg_margins(g4_dir / "gate/policy/native.json"),
        "topp_ra_control_s19266": _park_leg_margins(g4_dir / "gate/control/native.json"),
    }

    parity = _load_json(PKG_ROOT / "benchmarks/p3_clearance_parity.json")
    export_verify_p = PKG_ROOT / "benchmarks/p4_export_verify.json"
    export_verify = _load_json(export_verify_p) if export_verify_p.is_file() else {}

    summary = {
        "plane_item": "MCORE-266",
        "geometry": hashes["geometry"],
        "plan_rules": hashes["plan_rules"],
        "stores": stores,
        "training": training,
        "split_gates": gates,
        "park_leg_margins": park_legs,
        "native_graded_margins_under_1mm": _native_under_1mm({
            "gen3_s9266": g3_dir / "gate_s9266/policy/native.json",
            "gen3_s29266": g3_dir / "gate/policy/native.json",
            "gen4_s9266": g4_dir / "gate_s9266/policy/native.json",
            "gen4_s19266": g4_dir / "gate/policy/native.json",
        }),
        "trained_path_margins": export_verify.get("trained_path_margins"),
        "parity": {
            "geometry": parity.get("geometry"),
            "plan_rules": parity.get("plan_rules"),
            "false_negatives": parity.get("false_negatives"),
            "n_rule_mismatches": parity.get("n_rule_mismatches"),
            "n_missing_pairs": parity.get("n_missing_pairs"),
            "pass": parity.get("pass"),
        },
        "sw_orc_export": {
            "ok": export_verify.get("ok"),
            "slot": export_verify.get("slot"),
            "default_timing": export_verify.get("default_timing"),
            "paths_checked": export_verify.get("paths_checked"),
            "all_speed_clamps_hold": all(
                c.get("clamp_holds") and c.get("slow_zone_clamp_holds")
                for c in (export_verify.get("checks") or [])
            ),
            "whole_path_twin": export_verify.get("whole_path_twin"),
        },
    }

    out = PKG_ROOT / "benchmarks/p4_pr2_summary.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
