"""Gantt-style timeline of a run from its record (visual for the design and the run report)."""
from __future__ import annotations

import json
from pathlib import Path

ROW = {"transfer": "Arm", "couple_tool": "Arm", "dock_tool": "Arm", "undock_tool": "Arm", "park": "Arm",
       "move_joints": "Arm", "prealign": "WIO-PAL", "coat": "CTS-SPN", "hotplate": "CUR-HOT",
       "soft_bake": "CUR-HOT", "cure": "CUR-HOT", "di_check": "WET-BNC", "wet_process": "WET-BNC",
       "prs_scan": "PRS", "scribe": "PRS", "inspect": "PRS", "dispense": "PRS", "place_parts": "PRS",
       "probe_test": "PRS", "fan_proof_test": "WET-BNC", "lid": "IO", "set_io": "IO", "wait": "IO",
       "wait_station": "IO"}
ROWS = ["Arm", "WIO-PAL", "PRS", "CTS-SPN", "CUR-HOT", "WET-BNC", "IO"]
COLORS = ["#2563eb", "#d97706", "#059669", "#7c3aed", "#dc2626", "#0891b2"]  # flat colours, one per wafer


def bars(data: Path, run_id: str) -> list[dict]:
    from .record import Recorder
    rec = Recorder(data)
    out = []
    for s in rec.steps(run_id):
        if s["status"] != "done":
            continue
        out.append({"row": ROW.get(s["action"], "IO"), "t0": s["started"], "t1": s["ended"], "wafer": s["wafer"],
                    "label": s["action"], "kind": "step"})
    for e in rec.table("events", run_id):
        if e["kind"] == "process":
            p = json.loads(e["data_json"])
            row = {"CTS-SPN": "CTS-SPN", "CUR-HOT": "CUR-HOT", "WET-BNC": "WET-BNC"}.get(p["station"], "IO")
            out.append({"row": row, "t0": p["t0"], "t1": p.get("t1", p["t0"]), "wafer": p.get("wafer"),
                        "label": p["name"], "kind": "process"})
    rec.close()
    return out


def gantt(data: Path, run_id: str, png: Path, title: str = "") -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    bs = bars(data, run_id)
    wafers = sorted({b["wafer"] for b in bs if b["wafer"]})
    col = {w: COLORS[i % len(COLORS)] for i, w in enumerate(wafers)}
    fig, ax = plt.subplots(figsize=(14, 4.6), dpi=110)
    for b in bs:
        y = ROWS.index(b["row"])
        c = col.get(b["wafer"], "#6b7280")
        h = 0.36 if b["kind"] == "process" else 0.7
        off = 0.22 if b["kind"] == "process" else 0
        ax.barh(y + off, (b["t1"] - b["t0"]) / 60, left=b["t0"] / 60, height=h, color=c,
                alpha=0.45 if b["kind"] == "process" else 0.95, edgecolor="white", linewidth=0.4)
    ax.set_yticks(range(len(ROWS)), ROWS)
    ax.invert_yaxis()
    ax.set_xlabel("time in the run (min, simulated clock)")
    ax.grid(axis="x", color="#e5e7eb")
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=col[w]) for w in wafers]
    ax.legend(handles, wafers, loc="upper right", frameon=False, ncol=len(wafers) or 1)
    ax.set_title(title or f"Run {run_id}: steps (solid) and station processes (light)", loc="left", fontsize=11)
    fig.tight_layout()
    png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png)
    plt.close(fig)
    return png
