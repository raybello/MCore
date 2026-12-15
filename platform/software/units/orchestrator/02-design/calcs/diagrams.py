"""SW-ORC design diagrams (design.md §4, §5): PackML state model, wafer/tool/station state machines, the sequence of
one wafer hand-off, and the Gantt timelines of the simulated runs.

    /Users/raybello/.venvs/mcore-cad/bin/python calcs/diagrams.py [--runs]    # writes 02-design/img/*.png

`--runs` also runs the simulated e2e-smoke (1 wafer) and TV-1 (1 and 2 wafers) and draws their timelines from the
run records. Flat colours, no gradients (owner UI standard).
"""
from __future__ import annotations

import asyncio
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
sys.path.insert(0, str(HERE.parent / "orc"))

INK, ACT, WAIT, ACC = "#1f2937", "#dbeafe", "#ffffff", "#2563eb"


def box(ax, x, y, text, fill=WAIT, w=1.25, h=0.5, edge=INK):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fill, ec=edge, lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=9, color=INK)


BOX = [1.25, 0.5]  # current box size used to clip arrows at the box edges


def _edge(c, o, w, h):
    dx, dy = o[0] - c[0], o[1] - c[1]
    if dx == 0 and dy == 0:
        return c
    t = min((w / 2 + 0.04) / abs(dx) if dx else 1e9, (h / 2 + 0.04) / abs(dy) if dy else 1e9)
    return (c[0] + dx * t, c[1] + dy * t)


def arrow(ax, a, b, label="", rad=0.0, color=INK, dy=0.0):
    w, h = BOX
    pa, pb = _edge(a, b, w, h), _edge(b, a, w, h)
    ax.add_patch(FancyArrowPatch(pa, pb, arrowstyle="-|>", mutation_scale=11, lw=1.0, color=color,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        ax.text((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 0.1 + dy, label, ha="center", fontsize=7.5,
                color="#4b5563", bbox=dict(fc="white", ec="none", pad=0.5))


def packml() -> Path:
    BOX[:] = [1.25, 0.5]
    P = {"Idle": (0, 3), "Starting": (1.6, 3), "Execute": (3.2, 3), "Completing": (4.8, 3), "Complete": (6.4, 3),
         "Resetting": (0, 1.5), "Holding": (2.2, 4.3), "Held": (3.2, 5.2), "Unholding": (4.2, 4.3),
         "Suspending": (2.2, 1.5), "Suspended": (3.2, 0.6), "Unsuspending": (4.2, 1.5),
         "Stopped": (0, 0), "Stopping": (1.6, -1.3), "Clearing": (3.2, -1.3), "Aborted": (4.8, -1.3),
         "Aborting": (6.4, -1.3)}
    acting = {"Starting", "Execute", "Completing", "Resetting", "Holding", "Unholding", "Suspending", "Unsuspending",
              "Stopping", "Clearing", "Aborting"}
    fig, ax = plt.subplots(figsize=(11, 6.6), dpi=120)
    for n, (x, y) in P.items():
        box(ax, x, y, n, ACT if n in acting else WAIT)
    E = [("Idle", "Starting", "Start"), ("Starting", "Execute", "SC"), ("Execute", "Completing", "SC"),
         ("Completing", "Complete", "SC"), ("Complete", "Resetting", "Reset"), ("Resetting", "Idle", "SC"),
         ("Stopped", "Resetting", "Reset"), ("Execute", "Holding", "Hold"), ("Holding", "Held", "SC"),
         ("Held", "Unholding", "Unhold"), ("Unholding", "Execute", "SC"), ("Execute", "Suspending", "Suspend"),
         ("Suspending", "Suspended", "SC"), ("Suspended", "Unsuspending", "Unsuspend"),
         ("Unsuspending", "Execute", "SC"), ("Stopping", "Stopped", "SC"), ("Aborting", "Aborted", "SC"),
         ("Aborted", "Clearing", "Clear"), ("Clearing", "Stopped", "SC")]
    for a, b, lab in E:
        arrow(ax, P[a], P[b], lab if a != "Complete" else "", rad=0.32 if a == "Complete" else 0.0)
    ax.text(5.6, 4.75, "Reset", fontsize=7.5, color="#4b5563")
    ax.text(6.4, 0.1, "Stop: any state except\nStopped, Stopping,\nAborting, Aborted, Clearing", fontsize=8,
            color="#4b5563", ha="center")
    ax.text(6.4, -2.2, "Abort: any state except\nAborting, Aborted", fontsize=8, color="#4b5563", ha="center")
    ax.text(-0.7, 6.9, "SW-ORC cell unit: ISA-TR88.00.02 (PackML) base state model", fontsize=12, color=INK,
            weight="bold", ha="left")
    ax.text(-0.7, 6.5, "Blue = acting state (ends with SC from the engine); white = wait state (needs a command).\n"
            "Modes: Production = guided recipe workflow; Manual = advanced (validated actions, moves, sequences); "
            "Maintenance = SYS-016\ndevelopment mode (key switch, hold-to-run, arm ≤ 250 mm/s, no WET). Manual and "
            "Maintenance have no Suspend/Complete branch.", fontsize=8, color="#4b5563", ha="left", va="top")
    ax.set_xlim(-0.9, 7.3)
    ax.set_ylim(-2.7, 7.1)
    ax.axis("off")
    return save(fig, "packml_state_model.png")


def cell_machines() -> Path:
    BOX[:] = [1.5, 0.66]
    fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), dpi=120)
    ax = axs[0]
    W = {"Loaded\n(carrier slot)": (0, 4), "Paddle": (1.6, 2.6), "WIO-PAL\n(flat aligned)": (0, 1.2),
         "Station seat\nCTS / CUR / WET": (3.2, 4), "PRS chuck": (3.2, 1.2), "Done\n(back in slot)": (1.6, -0.2),
         "Empty slot\n(touch check)": (-0.6, 2.6)}
    for n, (x, y) in W.items():
        box(ax, x, y, n, ACT if n == "Paddle" else WAIT, w=1.45, h=0.62)
    for a, b, lab in [("Loaded\n(carrier slot)", "Paddle", "first pick → WIO-PAL"),
                      ("Paddle", "WIO-PAL\n(flat aligned)", "place"), ("WIO-PAL\n(flat aligned)", "Paddle", ""),
                      ("Paddle", "Station seat\nCTS / CUR / WET", "place"),
                      ("Station seat\nCTS / CUR / WET", "Paddle", "pick (process done)"),
                      ("Paddle", "PRS chuck", "flat-critical only\nfrom WIO-PAL"), ("PRS chuck", "Paddle", ""),
                      ("Paddle", "Done\n(back in slot)", "3 mm short"),
                      ("Loaded\n(carrier slot)", "Empty slot\n(touch check)", "S5 empty")]:
        arrow(ax, W[a], W[b], lab, rad=0.15)
    ax.set_title("Wafer (SW-ORC-R03, R13, R16)", loc="left", fontsize=10, color=INK)
    ax = axs[1]
    T = {"Rack slot n\n(PRESENT)": (0, 4.0), "Flange\n(LOCKED, ID ok)": (2, 1.2), "PRS dock\n(SEATED, rails on)": (4, 4.0)}
    for n, (x, y) in T.items():
        box(ax, x, y, n, ACT if n.startswith("Flange") else WAIT, w=1.6, h=0.7)
    arrow(ax, T["Rack slot n\n(PRESENT)"], T["Flange\n(LOCKED, ID ok)"], "", rad=0.25)
    arrow(ax, T["Flange\n(LOCKED, ID ok)"], T["Rack slot n\n(PRESENT)"], "", rad=0.25)
    arrow(ax, T["Flange\n(LOCKED, ID ok)"], T["PRS dock\n(SEATED, rails on)"], "", rad=-0.25)
    arrow(ax, T["PRS dock\n(SEATED, rails on)"], T["Flange\n(LOCKED, ID ok)"], "", rad=-0.25)
    for x, y, t in ((-0.9, 2.2, "couple: descend ≤ 2 mm/s,\nLOCK, ID check"), (1.0, 3.1, "release: OPEN\nonly on PRESENT"),
                    (2.9, 3.1, "side slide-in,\nOPEN on SEATED,\nrails on, WP check"),
                    (4.1, 2.0, "LOCK, ID, rock 3°,\n5 mm tilted,\n≥ 30 mm up")):
        ax.text(x, y, t, fontsize=7.5, color="#4b5563", ha="center")
    ax.text(0, -0.6, "5 tools in 5 slots (ICD-02 §2.7 codes 1-5);\ncode 6 = teach pin tool, Manual/Maintenance "
            "only.\nPRS wafer hand-off only with the dock EMPTY.", fontsize=8, color="#4b5563")
    ax.set_title("Tool (SW-ORC-R08, R19, R20)", loc="left", fontsize=10, color=INK)
    ax = axs[2]
    S = {"Idle": (0, 4), "Prepared\n(lid/shutter open)": (2.2, 4), "Loaded": (2.2, 2.4),
         "Processing\n(background)": (2.2, 0.8), "Done": (0, 0.8), "Fault / Held": (4.1, 2.4)}
    for n, (x, y) in S.items():
        box(ax, x, y, n, ACT if n.startswith("Processing") or n.startswith("Prepared") else WAIT, w=1.5, h=0.62)
    for a, b, lab in [("Idle", "Prepared\n(lid/shutter open)", "interlocks ok"),
                      ("Prepared\n(lid/shutter open)", "Loaded", "place"), ("Loaded", "Processing\n(background)",
                                                                             "lid closed"),
                      ("Processing\n(background)", "Done", "SC"), ("Done", "Idle", "pick"),
                      ("Processing\n(background)", "Fault / Held", "device fault"),
                      ("Fault / Held", "Idle", "clear")]:
        arrow(ax, S[a], S[b], lab, rad=0.12)
    ax.set_title("Station (CTS, CUR, WET; SW-ORC-R10-R12, R22-R24)", loc="left", fontsize=10, color=INK)
    for a in axs:
        a.axis("off")
        a.set_xlim(-1.6, 5.0)
        a.set_ylim(-1.0, 4.8)
    return save(fig, "cell_state_machines.png")


def sequence() -> Path:
    BOX[:] = [1.9, 0.6]
    lanes = ["SW-UI / script", "SW-ORC engine", "Twin", "IOB (FW-IO)", "Arm", "Station"]
    msgs = [(0, 1, "POST /runs (Production, recipe, slots, wafer_d_mm)"), (1, 2, "dry run: every path + transit"),
            (2, 1, "ok / amber / red per step, pairs, parts"), (1, 3, "interlocks: safety, read-back, carrier, CUR lid"),
            (3, 1, "values (read-back 'unavailable' = refuse)"), (1, 4, "transit to WIO-CAS (validated)"),
            (1, 3, "valve/6 on at the seat; S5 ≤ −50 kPa?"), (1, 4, "lift, retreat, place at WIO-PAL"),
            (1, 3, "MCB-C prealign; |R − R_lot| ≤ 0.1"), (1, 3, "spin/0/lid open"), (1, 4, "hand-off at CTS"),
            (1, 5, "coat (background: recipe, index, lid)"), (1, 3, "heater/1 setpoint 115 + 2.1"),
            (1, 4, "CTS → CUR hand-off"), (1, 5, "soft bake 75 s, purge 1 l/min"),
            (1, 4, "CUR → WIO-PAL (re-prealign), → PRS"), (1, 4, "park + hold; PRS fiducial scan"),
            (1, 3, "FFU high, shutter open, wait shutter_open"), (1, 4, "WET hand-off, back to park"),
            (1, 3, "shutter close, FFU normal (≤ 20 s)"), (1, 5, "etch, strip, dry (background)"),
            (1, 4, "WET → WIO-CAS slot (3 mm short)"), (1, 0, "WS: state 30-60 Hz, events, run record")]
    fig, ax = plt.subplots(figsize=(13, 9), dpi=120)
    xs = [i * 2.2 for i in range(len(lanes))]
    top = len(msgs) + 1
    for x, n in zip(xs, lanes):
        box(ax, x, top, n, ACT, w=1.9, h=0.6)
        ax.plot([x, x], [top - 0.4, 0.2], color="#9ca3af", lw=1, ls="--")
    for i, (a, b, t) in enumerate(msgs):
        y = top - 1 - i
        ax.annotate("", xy=(xs[b], y), xytext=(xs[a], y), arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.1))
        ax.text((xs[a] + xs[b]) / 2, y + 0.15, t, ha="center", fontsize=7.6, color=INK)
    ax.set_title("One wafer through the e2e-smoke flow (WIO → PAL → CTS → CUR → PAL → PRS → WET → back)",
                 loc="left", fontsize=11, color=INK)
    ax.set_xlim(-1.3, xs[-1] + 1.3)
    ax.set_ylim(0, top + 0.6)
    ax.axis("off")
    return save(fig, "wafer_sequence.png")


def save(fig, name: str) -> Path:
    IMG.mkdir(parents=True, exist_ok=True)
    p = IMG / name
    fig.tight_layout()
    fig.savefig(p)
    plt.close(fig)
    print("wrote", p.relative_to(HERE.parent))
    return p


def runs() -> None:
    from mcore_orc.cli import simulate
    from mcore_orc.timeline import gantt
    for recipe, slots, name in (("e2e-smoke", [1], "gantt_e2e_smoke.png"), ("tv1", [1], "gantt_tv1_1wafer.png"),
                                ("tv1", [1, 2], "gantt_tv1_2wafers.png")):
        d = Path(tempfile.mkdtemp())
        out = asyncio.run(simulate(recipe, slots, d, save_transits=True))
        print(recipe, slots, out["state"], out["virtual_s"], out["error"])
        t = (f"{recipe}, {len(slots)} wafer{'s' if len(slots) > 1 else ''}: {out['state']}, "
             f"{out['virtual_s'] / 60:.0f} min simulated (steps solid, station processes light)")
        gantt(d, out["run_id"], IMG / name, t)
        print("wrote", name)
        import json
        from mcore_orc.record import Recorder
        rec = Recorder(d)
        for st in rec.steps(out["run_id"]):
            if st["action"] == "transfer" and st["status"] == "done":
                r = json.loads(st["result_json"])
                for kind in ("pick", "place"):
                    if r.get(kind, {}).get("station") == "WET-BNC":
                        print(f"WET window {recipe} {slots} {st['step_id']} {kind}: {r[kind]['shutter_window_s']} s "
                              f"(planned in-band motion {r[kind].get('band_plan_s')} s)")
        rec.close()


if __name__ == "__main__":
    packml()
    cell_machines()
    sequence()
    if "--runs" in sys.argv:
        runs()
