"""SW-ORC plan clearance margin from the measured DR tracking displacement (MCORE-266; SW-ORC design Q18).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

**Why.** References were planned to margin >= 0 (exact distances; rule + 0.5 mm only in the RRT). Under the Isaac Lab
domain randomisation (Gen 3 / 4: feedforward model error, plant mass and friction, latency), the executed arm left
the reference by millimetres:
- the TOPP-RA control collided natively 5 times on fork legs from the park cradle (-5.0 to -5.7 mm; commanded margin
  0.02-0.11 mm);
- policy and control breached the rule band in about 12 % of 2048 GPU episodes each.

**Owner decision 2026-12-21.** The ICD-03 / ICD-10 / design 8.3 clearance rules apply to the executed arm. The
commanded path keeps:

    d_commanded - rule >= base_mm + D(body, speed class)     (self pairs: D(a) + D(b))

**What D is** (coordinator option A2, 2026-12-21):
- D = the measured maximum executed-vs-reference displacement of the body: the nearest reference pose (cross-track,
  so lag along the path is not counted), the displacement over the corners of the body's bounding box (an upper
  bound for its closest-to-obstacle point; rigid-body displacement is convex in the point);
- recorded per TCP speed class on every moving step of the DR runs (``p4_eval.py --track-stats``,
  ``TransitCore._body_accumulate``);
- the maximum over the runs is used; p99.9 is reported beside it;
- a motion at a speed class takes the largest D over the classes up to its own (``Twin.tracking_margin_mm``).

**Kept as a documented upper bound (A1):** ``sum_j e_j l_j``, the largest joint error of each joint times the lever.
It takes every joint's maximum at once. The report shows its gap to the measured displacement and to the native
clearance loss (Gen 3 subset, max 5.7 mm).

**Convergence.** The report gives the running maximum of the per-episode largest displacement against the episode
count, and the same statistic on a fresh DR seed.

**Tracking assumption.**
- The PhysX drive model under the Phase 4 DR: feedforward error +-15 % on masses / inertias, +-10 % payload.
- It must match the measured B601-DM drive (MCORE-273). A drive that tracks better shrinks D: re-run this script on
  the new DR runs and re-plan. The plan-rules hash invalidates every stored transit and recipe-path cache.

    python 02-design/calcs/plan_clearance_margin.py      # .work/p4/track{,2}/*/track_stats.json -> yaml, md, data
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
REPO = UNIT.parents[3]
CFG = UNIT / "02-design" / "orc" / "mcore_orc" / "config" / "plan_clearance.yaml"
OUT_MD = HERE / "plan_clearance_margin.out.md"
OUT_DATA = HERE / "plan_clearance_margin.data.json"
WORK = REPO / ".work" / "p4"
# measured-displacement runs (body_disp_mm) and the joint-error runs (classes); the fresh-seed run checks convergence
BODY_RUNS = ["track4/g3_policy_s9266", "track4/g3_policy_s9366", "track4/g3_control_s9266", "track4/g3_policy_ff0.85",
             "track4/g3_policy_ff1.15", "track4/nom_0.03", "track4/nom_0.10"]
FRESH = "track4/g3_policy_s9366"
# the slow-zone study: the same slow motions with the settle integral kept on below a slow joint speed
# (without, with the integral), both with the first second of each episode skipped (the integral's settle-in from
# the DR start; a slow zone starts from a settled arm)
SLOW_INT_RUNS = {"track4/nom_0.10_s1": "track4/nom_0.10_int_s1", "track4/nom_0.03": "track4/nom_0.03_int_s1"}
JOINT_RUNS = ["track/g3_policy", "track/g3_control", "track/g4_policy"]
# drive mode (c) (coordinator 2026-12-21, sag control): the integral on at every speed with a leak, plus the online
# gravity-feedforward scale; the same 7 DR conditions (1 s rest before the leg, 1 s hold after it)
RUNS_C = ["sag/g3_s9266_vc_both", "sag/vc_s9366", "sag/vc_control", "sag/vc_ff0.85", "sag/vc_ff1.15",
          "sag/vc_nom_0.03", "sag/vc_nom_0.10"]
FRESH_C = "sag/vc_fresh_s9466"
# drive mode (c) slow zones: the constant slow motions (3 and 6 deg/s joint, <= 100 mm/s TCP) after a rest of the
# lead-in length at the start (the zone entry), the whole motion measured (no skip)
SLOW_C = {1.0: ["sag/vc_nom_0.03", "sag/vc_nom_0.10"], 0.5: ["sag/vc_nom_0.03_lead0.5", "sag/vc_nom_0.10_lead0.5"],
          0.3: ["sag/vc_nom_0.03_lead0.3", "sag/vc_nom_0.10_lead0.3"]}


def slow_zone_c(lead: float) -> dict | None:
    """Drive mode (c): the largest displacement per body and pair at <= 100 mm/s in the slow runs with this lead-in."""
    zb, zp = {}, {}
    for rel in SLOW_C[lead]:
        d = _load(rel)
        if d is None:
            return None
        for sp in ("<=20", "20-100"):
            for b, v in d["body_disp_mm"]["moving"].get(sp, {}).items():
                zb[b] = round(max(zb.get(b, 0.0), v["max"]), 2)
            for k, v in d.get("pair_disp_mm", {}).get(sp, {}).items():
                zp[k] = round(max(zp.get(k, 0.0), v["max"]), 2)
    return {"body": zb, "pair": zp}
BASE_MM = 0.5            # = twin.yaml rules.plan_margin_mm
NATIVE_LOSS_MAX_MM = 5.73   # Gen 3 native subset: commanded minus executed margin, max (p99 4.8 mm), 587 episodes
EXAMPLE_LEVER = [600.0, 450.0, 450.0, 150.0, 150.0, 150.0]   # mm/rad: a fork point in the cell (A1 example)


def _load(rel: str) -> dict | None:
    f = WORK / rel / "track_stats.json"
    return json.loads(f.read_text()) if f.exists() else None


def body_table(runs: list[str]) -> tuple[dict, dict, list, list]:
    mx: dict[str, dict[str, float]] = {}
    p999: dict[str, dict[str, float]] = {}
    n: dict[str, dict[str, int]] = {}
    names = edges = None
    for rel in runs:
        d = _load(rel)
        if d is None or "body_disp_mm" not in d:
            continue
        edges = d["speed_edges_mm_s"]
        names = list(d["body_disp_mm"]["moving"].keys()) if names is None else names
        for sp, rows in d["body_disp_mm"]["moving"].items():
            for b, s in rows.items():
                mx.setdefault(sp, {})[b] = max(mx.get(sp, {}).get(b, 0.0), s["max"])
                p999.setdefault(sp, {})[b] = max(p999.get(sp, {}).get(b, 0.0), s["p999"])
                n.setdefault(sp, {})[b] = n.get(sp, {}).get(b, 0) + s["n"]
    return mx, {"p999": p999, "n": n}, names, edges


def pair_table(runs: list[str]) -> dict:
    out: dict[str, dict[str, float]] = {}
    for rel in runs:
        d = _load(rel)
        if d is None or "pair_disp_mm" not in d:
            continue
        for sp, rows in d["pair_disp_mm"].items():
            for k, v in rows.items():
                out.setdefault(sp, {})[k] = round(max(out.get(sp, {}).get(k, 0.0), v["max"]), 2)
    return out


def slow_zone(pairs: dict[str, str]) -> dict:
    """Per body, the largest displacement at <= 100 mm/s without and with the slow-motion integral."""
    res = {}
    for base, integ in pairs.items():
        a, b = _load(base), _load(integ)
        if a is None or b is None:
            continue
        ra, rb, pa, pb = {}, {}, {}, {}
        for d, r, pr in ((a, ra, pa), (b, rb, pb)):
            for sp in ("<=20", "20-100"):
                for body, s in d["body_disp_mm"]["moving"].get(sp, {}).items():
                    r[body] = max(r.get(body, 0.0), s["max"])
                for k, s in d.get("pair_disp_mm", {}).get(sp, {}).items():
                    pr[k] = max(pr.get(k, 0.0), s["max"])
        m = b.get("meta") or {}
        res[base] = {"without_mm": {k: round(v, 2) for k, v in sorted(ra.items())},
                     "with_integral_mm": {k: round(v, 2) for k, v in sorted(rb.items())},
                     "without_pair_mm": {k: round(v, 2) for k, v in sorted(pa.items())},
                     "with_integral_pair_mm": {k: round(v, 2) for k, v in sorted(pb.items())},
                     "tcp_without": a.get("tcp_disp_mm", {}).get("all"), "tcp_with": b.get("tcp_disp_mm", {}).get("all"),
                     "settle_v_rad_s": m.get("settle_v_rad_s"), "track_skip_s": m.get("track_skip_s"),
                     "integral_run": integ}
    return res


def convergence(rel: str) -> dict | None:
    f = WORK / rel / "episodes.json"
    if not f.exists():
        return None
    E = sorted(json.loads(f.read_text())["episodes"], key=lambda e: e["k"])
    m = [float(e["outcome"].get("disp_max_mm", 0.0)) for e in E]
    cm = list(itertools.accumulate(m, max))
    pts = sorted({min(len(cm), x) for x in (16, 32, 64, 128, 256, 512, 1024, 1536, 2048, len(cm))})
    return {"run": rel, "episodes": len(m), "per_episode_max_mm": [round(x, 3) for x in m],
            "running_max_mm": {str(k): round(cm[k - 1], 3) for k in pts}}


def joint_bound(runs: list[str]) -> dict:
    e = [0.0] * 6
    for rel in runs:
        d = _load(rel)
        if d is None:
            continue
        a = d["classes"]["all"]
        for j in range(6):
            e[j] = max(e[j], float(a[f"J{j + 1}"]["max"]))
    m = BASE_MM + sum(math.radians(x) * lv for x, lv in zip(e, EXAMPLE_LEVER))
    return {"e_max_deg": e, "example_lever_mm_per_rad": EXAMPLE_LEVER, "example_margin_mm": round(m, 2)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", choices=("base", "c"), default="c",
                    help="c (default since 2026-12-21): drive mode (c), integral always + gravity scale; base: the "
                         "earlier drive (settle integral at rest only)")
    ap.add_argument("--lead-in", type=float, default=1.0, choices=(0.3, 0.5, 1.0), help="drive mode (c) slow-zone lead-in")
    a = ap.parse_args()
    global BODY_RUNS, FRESH
    if a.set == "c":
        BODY_RUNS = RUNS_C
        FRESH = FRESH_C if _load(FRESH_C) is not None else "sag/vc_s9366"
    mx, extra, names, edges = body_table(BODY_RUNS)
    if not mx:
        sys.exit("no body displacement runs (p4_eval.py --track-stats, .work/p4/track2)")
    used = [r for r in BODY_RUNS if _load(r) is not None]
    jb = joint_bound(JOINT_RUNS)
    conv = {r: convergence(r) for r in (BODY_RUNS[0], FRESH) if r in used}
    fastest = max(mx[names[-1]].values()) if mx.get(names[-1]) else max(max(v.values()) for v in mx.values())
    cfg = {"generated_by": "platform/software/units/orchestrator/02-design/calcs/plan_clearance_margin.py",
           "plane_item": "MCORE-266", "design_q": "SW-ORC Q18", "version": 2,
           "decision": "owner 2026-12-21: the clearance rules apply to the executed arm (on top)",
           "rule": "d_commanded - rule >= base_mm + D(body, speed classes up to the motion's); self pairs D(a) + D(b)",
           "statistic": "max executed-vs-reference displacement over the body's bounding-box corners under DR",
           "tracking_assumption": "PhysX drive model, Phase 4 DR (feedforward +-15 %, payload +-10 %); to be "
                                  "matched to the measured B601-DM drive (MCORE-273)",
           "drive_mode": "c: integral always (leak 0.5/s) + online gravity scale" if a.set == "c" else
           "base: settle integral at rest only",
           "base_mm": BASE_MM, "speed_edges_mm_s": edges, "speed_names": names,
           "sources": [f".work/p4/{r}" for r in used],
           "body_mm": {sp: {b: round(v, 2) for b, v in sorted(rows.items())} for sp, rows in mx.items()},
           "p999_mm": {sp: {b: round(v, 2) for b, v in sorted(rows.items())} for sp, rows in extra["p999"].items()},
           "pair_mm": pair_table(used)}
    # hand-off and transit slow zones (devices/arm.SLOW_ZONE_CLASSES = lead-in, slow_zone, corridor, final, dock,
    # after the 1.0 s lead-in): the measured D with the settle integral on and joint speed <= 0.12 rad/s, the larger of
    # the two slow runs (3 and 6 deg/s joint, <= 100 mm/s TCP). WET shutter "opening" (100 mm/s, 60 deg/s) is NOT in
    # SLOW_ZONE_CLASSES and is checked against the full 20-100 mm/s variation table above (passes by +1.06 to +1.40 mm,
    # keeping the WET shutter window at 10.74-10.80 s inside the 12 s target / 15 s guard; MCORE-261 2026-12-27).
    szs = None if a.set == "c" else slow_zone(SLOW_INT_RUNS)
    zc = slow_zone_c(a.lead_in) if a.set == "c" else None
    if zc:
        cfg["slow_zone"] = {"classes": ["lead-in", "slow_zone", "corridor", "final", "dock"], "lead_in_s": a.lead_in,
                            "settle_v_rad_s": 0.12, "runs": SLOW_C[a.lead_in], "drive_mode": "c"}
        cfg["slow_zone_mm"] = zc["body"]
        cfg["slow_zone_pair_mm"] = zc["pair"]
    spl = HERE / "self_pair_lever.json"   # self pairs: the lever at the closest point (calcs/self_pair_lever.py)
    if spl.exists():
        cfg["pair_closest_mm"] = {k: v["need_mm"] for k, v in json.loads(spl.read_text())["pairs"].items()}
    if szs:
        zb, zp = {}, {}
        for v in szs.values():
            for k, x in v["with_integral_mm"].items():
                zb[k] = round(max(zb.get(k, 0.0), x), 2)
            for k, x in v["with_integral_pair_mm"].items():
                zp[k] = round(max(zp.get(k, 0.0), x), 2)
        cfg["slow_zone"] = {"classes": ["lead-in", "slow_zone", "corridor", "final", "dock"], "lead_in_s": 1.0,
                            "settle_v_rad_s": 0.12, "runs": [v["integral_run"] for v in szs.values()]}
        cfg["slow_zone_mm"] = zb
        cfg["slow_zone_pair_mm"] = zp
    CFG.write_text("# generated: do not edit by hand (02-design/calcs/plan_clearance_margin.py)\n" +
                   yaml.safe_dump(cfg, sort_keys=False, width=120))
    OUT_DATA.write_text(json.dumps({"plane_item": "MCORE-266", "body_mm": cfg["body_mm"], "p999_mm": cfg["p999_mm"],
                                    "n": extra["n"], "speed_names": names, "speed_edges_mm_s": edges,
                                    "joint_bound": jb, "native_loss_max_mm": NATIVE_LOSS_MAX_MM,
                                    "convergence": conv, "fresh_seed_run": FRESH, "pair_mm": cfg["pair_mm"],
                                    "slow_zone": slow_zone(SLOW_INT_RUNS)}, indent=1))
    bodies = sorted({b for rows in mx.values() for b in rows})
    L = ["# Plan clearance margin from the measured DR tracking displacement (generated)", "",
         f"Runs: {', '.join(used)}. D [mm] = the largest displacement of the body (bounding-box corners, nearest "
         "reference pose) on every moving step, per TCP speed class; p99.9 in brackets. Margin = 0.5 mm + D (self "
         "pairs D(a) + D(b)); a motion takes the largest D over the classes up to its own.", "",
         "| Body | " + " | ".join(f"{s} mm/s" for s in names) + " |", "|---|" + "---|" * len(names)]
    for b in bodies:
        L.append(f"| {b} | " + " | ".join(
            (f"{mx[s][b]:.2f} ({extra['p999'][s][b]:.2f})" if b in mx.get(s, {}) else "n/a") for s in names) + " |")
    L += ["", "**Joint-max upper bound (A1, documented, not used):** sum_j e_j l_j with e = "
          f"{[round(x, 3) for x in jb['e_max_deg']]} deg and levers {EXAMPLE_LEVER} mm/rad gives "
          f"{jb['example_margin_mm']} mm at a fork point, against a measured fork displacement of "
          f"{max(mx[s].get('fork-tines', 0.0) for s in mx):.2f} mm ({jb['example_margin_mm'] / max(1e-9, max(mx[s].get('fork-tines', 0.0) for s in mx)):.1f}x) "
          f"and a native clearance loss of at most {NATIVE_LOSS_MAX_MM} mm "
          f"({jb['example_margin_mm'] / NATIVE_LOSS_MAX_MM:.1f}x).", "", "**Convergence (running max of the "
          "per-episode largest displacement):**", ""]
    for r, c in conv.items():
        if c:
            L.append(f"- {r}: " + ", ".join(f"{k} ep {v:.2f} mm" for k, v in c["running_max_mm"].items()))
    sz = slow_zone(SLOW_INT_RUNS)
    if sz:
        L += ["", "**Slow-zone study** (largest displacement at <= 100 mm/s, constant slow nominal speed under DR; "
              "without / with the settle integral kept on below the slow joint speed):", "",
              "| Run | " + " | ".join(bodies) + " |", "|---|" + "---|" * len(bodies)]
        for r, v in sz.items():
            L.append(f"| {r} | " + " | ".join(f"{v['without_mm'].get(b, float('nan')):.2f} / "
                                              f"{v['with_integral_mm'].get(b, float('nan')):.2f}" for b in bodies) + " |")
    OUT_MD.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
