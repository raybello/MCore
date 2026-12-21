#!/usr/bin/env python3
"""Gen 2 re-gate: the vacuum regime graded natively, and the slip measurement's positive control (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

The coordinator's Gen 2 re-gate (2026-12-20), on every wafer-on-fork leg of the fixed held-out set (lids static as the
leg needs them; the planner's 1 deg tilt margin), Gen 2 policy ``model_297``:

* **vacuum on** (the gate);
* **vacuum loss** at a uniform random point of 5-95 % of each leg (``p4_eval.py --vac-mode loss``);
* **gravity-only hold**, vacuum off from the start (``--vac-mode gravity``);
* **positive control:** gravity-only at mu_s 0.05 on 40 legs (``--mu 0.05``), so slip must show.

The vacuum-loss envelope:
* detection 50 ms (ARM-WEE-R03, ``p4_spec.VACUUM_DETECT_S``);
* slip limit 0.25 mm (Gen 2 spec, ``SLIP_LIMIT_P4_MM``), with ICD-03's 0.5 mm also enforced;
* task after a detected loss (``TransitCore``): the paddle under atan(mu) - 1 deg and the TCP under 5 mm/s, with no
  drop or slip failure;
* the measured limit ``benchmarks/p4_vacuum_envelope.json``: the Coulomb best response after the detection, per mu, tilt
  and tilt rate at the loss. Where even that slips past the limit, the episode is reported apart (``vac_limit``).

``--compact`` (RBPC) writes ``runs/p4/gen2_regate/summary.json`` from the four evaluation directories (native verdicts
where graded); the plot (CI cell-render) reads only that file.

    python scripts/p4_gen2_regate.py --compact <gen2 dir>     # gate2, gate2_loss, gate2_grav, slip_control
    python scripts/p4_gen2_regate.py
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PKG = Path(__file__).resolve().parents[1]
OUT = PKG / "runs" / "p4" / "gen2_regate" / "summary.json"
VARIANTS = (("gate2", "vacuum on"), ("gate2_loss", "vacuum loss at 5-95 %"), ("gate2_grav", "gravity-only hold"),
            ("slip_control", "control: gravity-only, mu 0.05"))


def _variant(d: Path) -> dict:
    E = json.loads((d / "episodes.json").read_text())["episodes"]
    nat = json.loads((d / "native.json").read_text()) if (d / "native.json").exists() else None
    rows = {r["env"]: r for r in nat["episodes"]} if nat and "episodes" in nat else {}
    eps = []
    for i, e in enumerate(E):
        o = e["outcome"]
        n = rows.get(e.get("env", i), {})
        crit = math.degrees(math.atan(e["mu_s"]))
        eps.append({"src": e["source"], "mu": round(e["mu_s"], 3), "vac": bool(e["vacuum"]),
                    "loss": e.get("t_loss") is not None, "slip_mm": round(float(o["max_slip"]), 4),
                    "tilt_max": round(float(o["max_tilt"]), 3), "tilt_at_loss": round(float(o["tilt_at_loss"]), 2),
                    "rate_at_loss": round(float(o.get("tilt_rate_at_loss") or 0.0), 1), "crit_deg": round(crit, 2),
                    "drop": bool(o["drop"] > 0), "slip_fail": bool(o["slip_fail"] > 0),
                    "gpu_success": bool(o["success"] > 0), "cause": o["cause"],
                    "native_status": n.get("native_status"), "native_success": n.get("success"),
                    "vac_limit": n.get("vac_limit"), "steps": o["steps"]})
    s = nat["summary"] if nat else None
    return {"episodes": eps, "native": None if s is None else {k: s.get(k) for k in (
        "episodes", "success", "collision", "violation", "drop", "slip_fail", "native_red", "native_amber",
        "intervals", "bisected_intervals", "misses", "min_margin_mm", "cycle_s_mean", "vac_loss", "gravity_only")}}


def compact(gen2: Path) -> None:
    out = {"plane_item": "MCORE-266", "policy": "gen2 model_297", "envelope": {
        "detect_s": 0.05, "detect_source": "ARM-WEE-R03 (p4_spec.VACUUM_DETECT_S)", "slip_limit_mm": 0.25,
        "slip_limit_source": "Gen 2 spec (p4_spec.SLIP_LIMIT_P4_MM); ICD-03 0.5 mm also enforced",
        "task_after_loss": "paddle tilt < atan(mu) - 1 deg and TCP < 5 mm/s, no drop or slip failure (TransitCore)",
        "measured_limit": "benchmarks/p4_vacuum_envelope.json (Coulomb best response after the detection)"},
        "variants": {}}
    for key, label in VARIANTS:
        d = gen2 / key
        if (d / "episodes.json").exists():
            out["variants"][key] = dict(label=label, **_variant(d))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(OUT)


def table(d: dict) -> list[dict]:
    rows = []
    for key, v in d["variants"].items():
        E = v["episodes"]
        sl = np.array([e["slip_mm"] for e in E])
        r = {"variant": key, "label": v["label"], "episodes": len(E), "drop": sum(e["drop"] for e in E),
             "slip_fail": sum(e["slip_fail"] for e in E), "slip_p50_mm": round(float(np.median(sl)), 3),
             "slip_max_mm": round(float(sl.max()), 3), "tilt_max_deg": round(max(e["tilt_max"] for e in E), 3),
             "gpu_success": round(float(np.mean([e["gpu_success"] for e in E])), 4)}
        if v["native"]:
            r.update(native_success=v["native"]["success"], native_red=v["native"]["native_red"],
                     native_amber=v["native"]["native_amber"], bisected=v["native"]["bisected_intervals"],
                     intervals=v["native"]["intervals"])
        if key == "gate2_loss":
            r["measured_limit"] = sum(bool(e["vac_limit"]) for e in E)
            r["settled_level_stopped"] = sum(e["gpu_success"] for e in E)
        if key == "gate2_grav":
            feas = [e for e in E if e["tilt_max"] < e["crit_deg"]]
            r["statically_feasible_legs"] = len(feas)
            r["success_on_feasible"] = round(float(np.mean([e["gpu_success"] for e in feas])), 3) if feas else None
        rows.append(r)
    return rows


def plot(out: Path) -> None:
    d = json.loads(OUT.read_text())
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.2))
    a = ax[0]
    cols = {"gate2": "#1565c0", "gate2_loss": "#e53935", "gate2_grav": "#fb8c00", "slip_control": "#8e24aa"}
    for key, v in d["variants"].items():
        sl = np.sort([e["slip_mm"] for e in v["episodes"]])
        a.plot(sl, np.linspace(0, 1, len(sl)), color=cols[key], label=f"{v['label']} ({len(sl)})")
    a.axvline(0.25, color="k", lw=0.8, ls="--", label="slip limit 0.25 mm")
    a.set_xscale("symlog", linthresh=0.01)
    a.set_xlabel("largest slip of the wafer on the paddle per episode [mm]")
    a.set_ylabel("share of episodes")
    a.set_title("slip per variant (positive control: slip shows)", fontsize=10)
    a.legend(fontsize=7)
    a.grid(alpha=0.3)
    a = ax[1]
    L = d["variants"].get("gate2_loss", {"episodes": []})["episodes"]
    for lim, c, lab in ((False, "#e53935", "inside the envelope (policy task)"), (True, "#9e9e9e", "measured limit")):
        pts = [(e["tilt_at_loss"] - e["crit_deg"], e["slip_mm"]) for e in L if bool(e["vac_limit"]) == lim]
        if pts:
            a.scatter([p[0] for p in pts], [p[1] for p in pts], s=10, color=c, label=lab, alpha=0.7)
    a.axhline(0.25, color="k", lw=0.8, ls="--")
    a.axvline(0.0, color="k", lw=0.6)
    a.set_xlabel("paddle tilt at the loss - friction angle atan(mu) [deg]")
    a.set_ylabel("largest slip [mm]")
    a.set_title("vacuum loss at 5-95 % of the leg: right of 0 the wafer slides at once", fontsize=10)
    a.legend(fontsize=7)
    a.grid(alpha=0.3)
    a = ax[2]
    G = d["variants"].get("gate2_grav", {"episodes": []})["episodes"]
    x = [e["tilt_max"] - e["crit_deg"] for e in G]
    y = [e["slip_mm"] for e in G]
    a.scatter(x, y, s=10, c=["#43a047" if e["gpu_success"] else "#fb8c00" for e in G])
    a.axhline(0.25, color="k", lw=0.8, ls="--")
    a.axvline(0.0, color="k", lw=0.6)
    a.set_xlabel("largest paddle tilt on the leg - friction angle [deg]")
    a.set_ylabel("largest slip [mm]")
    a.set_title("gravity-only hold: green = success; left of 0 statically feasible", fontsize=10)
    a.grid(alpha=0.3)
    fig.suptitle("Gen 2 re-gate: the vacuum regime on every wafer leg (fixed references, tilt <= 29 deg; "
                 f"{d['policy']})", fontsize=11)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out, json.dumps(table(d)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compact", type=Path, help="the gen2 run directory with the four evaluation directories")
    ap.add_argument("--out", type=Path, default=PKG / "img" / "p4_gen2_vacuum_regime.png")
    a = ap.parse_args()
    if a.compact:
        compact(a.compact)
    plot(a.out)


if __name__ == "__main__":
    main()
