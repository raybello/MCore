#!/usr/bin/env python3
"""Phase 4 report, MkDocs page and Plane update files, generated from the committed run summaries (MCORE-266).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Reads ``runs/p4/gen<g>/`` (``p4_publish_run.py``), ``benchmarks/p4_vacuum_envelope.json`` and ``p4_spec`` and
writes, never by hand:

* ``benchmarks/p4_gates.json`` and ``benchmarks/p4_gates.md`` - the Gen 0-4 gate results;
* ``docs/software/isaac-sim-rl-training.md`` - the MkDocs page (Software guides, synced to Plane as
  "MCore · Software · Isaac Sim RL training" by ``plane-docs-sync``);
* ``docs/plane-updates/MCORE-266/comment.html`` and ``wiki_page.html`` - the MCORE-266 comment and the
  "MCore · Isaac Sim RL training" page body, images as raw.githubusercontent URLs on main, full width.

    python scripts/p4_report.py
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from mcore_isaac_rl import p4_spec as S  # noqa: E402
from mcore_isaac_rl.sources import find_repo_root  # noqa: E402

ROOT = find_repo_root()
REL = PKG.relative_to(ROOT).as_posix()
RAW = "https://raw.githubusercontent.com/raybello/MCore/main/"
PLANE = "https://plane.raybello.com/voltpak/browse/{}/"
RUNS = PKG / "runs" / "p4"
DECISIONS: tuple[tuple[str, str, str], ...] = (
    ("Environment", "Isaac Lab ManagerBasedRLEnv `MCoreArmTransit-v0`, 2048 envs, PhysX B601-DM + GPU twin rules",
     "MCORE-266 scope (1,024-2,048 envs)"),
    ("Policy rate", "20 Hz (12 PhysX substeps of 1/240 s)", "a transit is 2-8 s; 60 Hz tripled the evaluator cost "
     "per second of motion without a gain in path quality (the native check samples at 4 mm anyway)"),
    ("Action", "planner-guided residual, 7 outputs: the speed along the SW-ORC planner reference (0 to the 60 deg/s "
     "joint cap, Chebyshev arc) and 6 joint offsets from the reference point, both first-order filtered (0.5); the "
     "commanded position is reference(s) + offset, so with no offset it lies on the proven polyline; each step is "
     "scaled to the joint cap and 0.95 x the TCP cap (FK of the target). After a detected vacuum loss the 6 outputs "
     "command joint velocities (Phase 3 action) to level the paddle", "coordinator decision C+A (2026-12-20) after "
     "the Gen 0 stall (56 % vs 64 % for the straight line alone at 92 deg). Exact path following, not filtered joint "
     "velocities: the planner's references keep 0.15-2.2 mm to their rules, and a velocity filter rounding the corners "
     "put 41 of 49 flagged nominal Gen 1 executions under a rule natively; on the polyline: 0 of 512 (kinematic)"),
    ("Margin gate (a bound at the profile points only)", "offset <= min over the reference ahead of max(0, min(m - "
     "gap - DR, (m_self - "
     "gap_self) / 2)) / S + k d; S = 3596 mm/rad (sum of the joints' largest radii over every configuration, all tool "
     "bodies; chord inequality), gaps 0.1 / 0 mm (GPU over the twin's exact model distances, MCORE-274; the first "
     "bench's 16.4 / 4.8 mm compared against the twin's hull lower bounds), DR 0.5 mm, k = 0.19, horizon 15.7 deg",
     "the first Gen 1 policy failed (88.1 %, 2.5 % red): offsets broke the 0.2-2 mm reference margins; a 10 mm "
     "heuristic gate passed with one amber (the heuristic, not a zone mismatch); coordinator options C then A"),
    ("Path inside a step", "the drive follows the reference polyline through every corner a step crosses; "
     "evaluation records the paths at 240 Hz", "the margin-gate check found the 20 Hz chords cutting reference "
     "corners (35 sub-samples in 22 episodes, offsets <= 0.0013 deg)"),
    ("Residual bound", "3 deg per joint about the reference point, tapering to 0 within 3 deg of arc of both ends "
     "(the start and the goal are exact)", "one control step of travel at the joint speed cap (60 deg/s x 50 ms): "
     "room to cut a corner or lead / lag the point by a step; small enough that the policy stays in the "
     "reference's corridor and cannot take another route around an obstacle. The bound is not the safety "
     "argument: the twin cost terminates any violation and every executed path is graded by the native proof"),
    ("Drive model", "as a servo drive (B601-DM MIT mode) follows a segment: the position target ramps over the 12 "
     "PhysX substeps, the velocity target is the segment's velocity, and an inverse-dynamics feedforward (gravity, "
     "Coriolis, the inertial torque of each velocity change; PhysX's model, clipped to the URDF effort limits) "
     "carries the arm; reference corners limit the joint-velocity jump to 0.10 rad/s", "Gen 1 tracking study "
     "(simulation, PhysX; coordinator: the executed path must stay inside the 0.5 mm SW-ORC plan margin): a 50 ms "
     "step target left the commanded path by up to 8 mm; ramp + velocity target 5.8 mm; feedforward 0.12 mm; with "
     "the acceleration limits 0.028 mm. Gen 3 / 4 give the feedforward model errors (+-15 % masses / inertias, "
     "+-10 % payload): 5.9 mm, static (the same at 25 % speed). The real-cell interface is open (ARM-INT Q10)"),
    ("Feedforward model error (Gen 3, 4)", "the drive's feedforward model is randomised independently of the plant: "
     "masses / inertias +-15 %, payload +-10 % (per-joint torque-space proxy)", "coordinator 2026-12-20. Simulation "
     "result: the executed path leaves the commanded one by up to 5.9 mm, statically. The policy's tracking under it "
     "is reported but not counted toward the 0.5 mm plan margin until the bench measures the real drive (MCORE-273)"),
    ("Drive mode (c) (Gen 3, 4 and the baseline; default since 2026-12-21)", "the integral on at every speed with "
     "a 0.5/s leak and an anti-windup clamp, plus an online per-joint scale on the gravity feedforward learned from "
     "the "
     "integral at rest or slow (transit_env DRIVE_C_*)", "coordinator 2026-12-21 (MCORE-266; bench confirmation "
     "MCORE-273). Under the +-15 % DR: the largest executed-vs-reference displacement 10.8 -> 2.4 mm over 7 DR runs, "
     "no anti-windup saturation, lower settle overshoot"),
    ("Planner margin", "twin.yaml rules.plan_margin_mm (0.5 mm) plus, in plan mode, the measured tracking "
     "displacement per body and speed class (SW-ORC config/plan_clearance.yaml; the rules apply to the executed arm, "
     "owner decision 2026-12-21)", "SW-ORC design 8.3 and Q18; calcs/plan_clearance_margin.py re-derives it when "
     "MCORE-273 measures the drive"),
    ("Command integration", "each command steps from the previous commanded position, not the measured one",
     "a position-controlled B601-DM holds its pose; stepping from the measured joints turned the PD's gravity sag "
     "(~5 deg at the shoulder, Kp 180 N m/rad) into a standing 15 deg offset (Gen 0 PhysX check)"),
    ("Goal / success", "every joint within 0.5 deg and the TCP within 2 mm of the taught pose; SW-ORC runs the "
     "hand-off from it", "a transit leg ends at a taught joint pose"),
    ("Start / goal sets", "Gen 0: random minimal-cell pairs whose straight joint line passes the native twin with "
     "the interval proof (distance curriculum from 30 deg). Gen 1-4: random collision-free starts to the hub with a "
     "reference from `Cell.plan_transit` (direct move, lift / retract / swing candidates, `rrt_connect` + shortcut, "
     "the cell's code and settings, empty transit store), proven by the native interval proof; both directions, "
     "30 % starting part-way along the reference", "coordinator decision C+A. Held out, never trained on: random "
     "pairs of another seed, every stored transit leg and every recipe transit leg (the top-level `plan_transit` "
     "calls of each recipe's dry run), references planned fresh at evaluation"),
    ("Costs", "twin violation (any amber or red, incl. the 30 deg paddle tilt with a wafer), shutter band, TCP "
     "speed, friction cone, slip > 0.25 mm; KE off (cap UNVERIFIED)", "Phase 3 CMDP + MCORE-266 Gen 2 slip"),
    ("Cost limit / lambda", "limit 0 (any violation also terminates); lambda = leaky PI on the share of episodes "
     "with a cost: 0.5 + 5 c + 0.5 I, I <- 0.95 I + c, cap 10", "the first rule (lambda += 0.02 x summed cost) "
     "could only grow (cost >= 0, limit 0) and scaled with episode length: flat cost 5.5, lambda +0.1 per "
     "iteration at the stall. The rate rule follows the violation rate and returns to the floor as it goes to 0"),
    ("PPO", f"lr {S.PPO['learning_rate']}, adaptive KL {S.PPO['desired_kl']}, gamma {S.PPO['gamma']}, lambda "
     f"{S.PPO['lam']}, clip {S.PPO['clip_param']}, {S.PPO['num_steps_per_env']} steps x 2048 envs, "
     f"{S.PPO['num_learning_epochs']} epochs x {S.PPO['num_mini_batches']} mini-batches, actor "
     f"{S.PPO['actor_hidden']}, critic {S.PPO['critic_hidden']}, ELU, init noise {S.PPO['init_noise_std']}",
     "RSL-RL defaults for manipulators, noise lowered for a residual policy"),
    ("Observations", "actor: joint state, goal (pose + joint error), tool, wafer, lids, door, vacuum, the twin's "
     "per-class margins, the reference point and the points 6 and 15 deg ahead (relative to the joints), progress, "
     "remaining arc, last speed; critic: + slip, friction-cone use, tilt margin, DR parameters, time left",
     "the margins are what SW-ORC's shield computes from the joint read-back at run time; cameras are not used"),
    ("Gates", "native-checked batch: Gen 0 95 %, Gen 1 97 %, Gen 2 98 %, Gen 3 99 %, Gen 4 99.5 % success; 0 "
     "collision, 0 drop at every gate", "MCORE-266 exit for Gen 4; earlier gates keep the curriculum on a "
     "collision-free policy"),
    ("Evaluation", "deterministic policy (actor mean) on the held-out set (references planned fresh), first "
     "episode of each env; every *executed* path checked by mcore_twin_native + the interval proof (bisection to "
     "0.05 mm of arc; self pairs bounded by their relative motion)", "coordinator exit criterion and decision C+A, "
     "2026-12-20"),
    ("Gen 4 against the planner", "per held-out leg: executed time (20 Hz steps to the goal tolerance) against the "
     "planner reference's time with the cell's timing law (`ArmDriver.estimate_s`, speed class free: TCP 250 mm/s, "
     "joints 60 deg/s, no acceleration limit); planning time stated separately", "coordinator decision C+A"),
    ("Rollout video", "16 deterministic episodes after every 50 iterations (GIF, plan view), and per generation the "
     "evaluation GIF", "automated periodic rollouts (MCORE-266)"),
)


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _delivery_counts(e: dict | None, sp: dict | None) -> tuple[int | None, int | None, int | None, int | None]:
    if sp:
        pb = sp.get("policy") or {}
        return (
            pb.get("goal_deliveries"),
            pb.get("goal_delivery_episodes"),
            pb.get("vac_loss_safe_stops"),
            pb.get("vac_loss_episodes"),
        )
    if not e:
        return (None, None, None, None)
    s = e.get("summary") or {}
    if s.get("goal_deliveries") is not None:
        return (
            s.get("goal_deliveries"),
            s.get("goal_delivery_episodes"),
            s.get("vac_loss_safe_stops"),
            s.get("vac_loss_episodes"),
        )
    eps = [r for r in (e.get("episodes") or []) if not r.get("vac_limit")]
    if not eps:
        return (None, None, None, None)
    goal_eps = [r for r in eps if not r.get("vac_loss")]
    vac_eps = [r for r in eps if r.get("vac_loss")]
    return (
        sum(bool(r.get("success")) for r in goal_eps),
        len(goal_eps),
        sum(bool(r.get("success")) for r in vac_eps),
        len(vac_eps),
    )


def gens() -> list[dict]:
    out = []
    for g in S.GENERATIONS:
        d = RUNS / f"gen{g.gen}"
        ev, man, sp = _j(d / "eval_summary.json"), _j(d / "manifest.json"), _j(d / "split_gate.json")
        mp = d / "metrics.jsonl"
        rows = [json.loads(x) for x in mp.read_text().splitlines()] if mp.exists() else []
        out.append({"gen": g.gen, "name": g.name, "spec": g, "eval": ev, "manifest": man, "split": sp,
                    "metrics": rows, "gif": f"img/p4_gen{g.gen}_rollouts.gif"})
    return out


def fmt(v, nd=3, pct=False):
    if v is None:
        return "–"
    return f"{100 * v:.{max(0, nd - 2)}f} %" if pct else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def gate_rows(G: list[dict]) -> list[dict]:
    rows = []
    for g in G:
        e = g["eval"]
        sp = g.get("split")
        s = e["summary"] if e else {}
        m = g["manifest"] or {}
        g_spec = m.get("generation") or {}
        ctrl = "speed-only" if not g["spec"].residual else "residual"
        regime = "DR" if g["spec"].dr else "nominal"
        scenario = f"Gen {g['gen']} · {g['name']} ({ctrl}, {regime})"
        gd, gde, vs, vse = _delivery_counts(e, sp)
        if sp:
            pb = sp.get("policy") or {}
            pg = sp.get("policy_gated") or {}
            episodes = pb.get("episodes")
            success_rate = pg.get("final_success", pg.get("gpu_success"))
            total_success = pb.get("total_success")
            cycle_s = pb.get("cycle_s_mean")
        else:
            episodes = s.get("episodes")
            success_rate = s.get("success")
            total_success = s.get("success")
            cycle_s = s.get("cycle_s_mean")
        rows.append({"gen": g["gen"], "name": g["name"], "status": ("PASS" if e and e["gate_passed"] else
                                                                   ("FAIL" if e else "pending")),
                     "run_id": m.get("run_id") or (f"gen{g['gen']}" if m else None),
                     "source_commit": (m.get("git_commit") or "")[:12] or None,
                     "scenario": scenario if m else g_spec.get("name"),
                     "geometry": m.get("geometry") or (e or {}).get("geometry"),
                     "plan_rules": m.get("plan_rules") or (e or {}).get("plan_rules"),
                     "checkpoint": m.get("checkpoint"),
                     "gate": S.GATES[g["gen"]], "episodes": episodes, "success": success_rate,
                     "total_success": total_success,
                     "goal_deliveries": gd, "goal_delivery_episodes": gde,
                     "vac_loss_safe_stops": vs, "vac_loss_episodes": vse,
                     "collision": s.get("collision"), "violation": s.get("violation"), "drop": s.get("drop"),
                     "slip_fail": s.get("slip_fail"), "min_margin_mm": s.get("min_margin_mm"),
                     "cycle_s": cycle_s, "intervals": s.get("intervals"),
                     "bisected": s.get("bisected_intervals"), "misses": s.get("misses"), "breaches": s.get("breaches"),
                     "unresolved": s.get("unresolved"),
                     "gpu_hours": m.get("gpu_hours"),
                     "iterations": m.get("iterations")})
    return rows


def md_provenance_table(rows: list[dict]) -> list[str]:
    """Run provenance table (run ID, source commit, scenario, twin hashes, checkpoint; docs rec #2)."""
    L = ["| Gen | run ID | scenario | source commit | twin hashes (geom / rules) | checkpoint |",
         "|---|---|---|---|---|---|"]
    for r in rows:
        if not r.get("run_id"):
            continue
        hashes = (f"`{r['geometry']}` / `{r['plan_rules']}`"
                  if r.get("geometry") or r.get("plan_rules") else "pre-stamp")
        commit = f"`{r['source_commit']}`" if r.get("source_commit") else "–"
        ckpt = f"`{r['checkpoint']}`" if r.get("checkpoint") else "–"
        L.append(f"| {r['gen']} | `{r['run_id']}` | {r.get('scenario') or r['name']} | {commit} | {hashes} | {ckpt} |")
    return L


def _count_pair(num: int | None, den: int | None) -> str:
    if num is None or den is None:
        return "–"
    return f"{num} / {den}"


def md_gate_table(rows: list[dict]) -> list[str]:
    L = ["| Gen | | gate | status | episodes | success | goal deliveries | vac-loss safe stops | collision | "
         "violation | drop | slip > 0.25 mm | smallest margin [mm] | cycle [s] | intervals / bisected | GPU-h |",
         "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for r in rows:
        L.append(f"| {r['gen']} | {r['name']} | {100 * r['gate']['success']:.1f} % | **{r['status']}** | "
                 f"{fmt(r['episodes'])} | {fmt(r['success'], 3, True)} | "
                 f"{_count_pair(r.get('goal_deliveries'), r.get('goal_delivery_episodes'))} | "
                 f"{_count_pair(r.get('vac_loss_safe_stops'), r.get('vac_loss_episodes'))} | "
                 f"{fmt(r['collision'], 3, True)} | {fmt(r['violation'], 3, True)} | {fmt(r['drop'], 3, True)} | "
                 f"{fmt(r['slip_fail'], 3, True)} | {fmt(r['min_margin_mm'], 2)} | {fmt(r['cycle_s'], 2)} | "
                 f"{fmt(r['intervals'])} / {fmt(r['bisected'])} | {fmt(r['gpu_hours'], 2)} |")
    return L


def envelope_rows() -> list[str]:
    env = _j(PKG / "benchmarks" / "p4_vacuum_envelope.json")
    if not env:
        return []
    L = ["| mu_s | friction angle | largest tilt at loss the best response saves (rate 0 / +60 deg/s) | share of "
         "the map |", "|---:|---:|---|---:|"]
    for mu, g in env["grid"].items():
        L.append(f"| {mu} | {g['friction_angle_deg']} deg | {g['max_tilt_ok_at_rate0_deg']} / "
                 f"{g['max_tilt_ok_at_rate+60_deg']} deg | {100 * g['share_ok']:.0f} % |")
    return L


def stall_section(img_prefix: str) -> list[str]:
    st = RUNS / "gen0_stall" / "metrics.jsonl"
    base = _j(PKG / "benchmarks" / "p4_straight_baseline.json")
    if not st.exists():
        return []
    rows = [json.loads(x) for x in st.read_text().splitlines() if x.strip()]
    last = rows[-1]
    L = ["## Gen 0 stall and the planner-guided residual (decision C+A)", "",
         f"![Gen 0 stall]({img_prefix}p4_gen0_stall.png)", "",
         f"*The first Gen 0 run (a P-term toward the goal plus the policy, the twin margins as scalars, random "
         f"minimal-cell pairs) stopped at iteration {last['it'] + 1} ({last['gpu_hours']:.2f} GPU-h): success flat at "
         f"{fmt(last['success'], 3, True)} from iteration 20 at the curriculum distance {last['goal_dist_deg']:.0f} "
         f"deg, twin violations {fmt(last['violation'], 3, True)}, mostly the walls and the enclosure; the summed "
         f"cost flat at {last['mean_cost']:.1f} and lambda rising {last['lambda']:.2f}. The straight joint line "
         f"alone does better (lower right). Source: `runs/p4/gen0_stall/`, `benchmarks/p4_straight_baseline.json`, "
         f"`scripts/p4_stall.py`.*", ""]
    if base:
        L += ["| goal within | straight line clean (GPU, kinematic) | first violated class (share of pairs) |",
              "|---:|---:|---|"]
        for d, v in base["by_distance"].items():
            fv = ", ".join(f"{k} {100 * x:.0f} %" for k, x in list(v["first_violation"].items())[:3])
            L.append(f"| {d} deg | {100 * v['success']:.0f} % | {fv} |")
        L += ["", "At the stall (measured then with the same sampler and the then controller: a P-term toward the "
              "goal, the Phase 3 TCP limiter): 84 % at 30 deg, 64 % at 92 deg, 47 % at 180 deg. The table is the "
              "committed script's re-measurement with the tracking controller and its exact TCP limit.", ""]
    L += ["The policy saw how close each rule class was, not in which direction, and a violation ended the episode, "
          "so it could not learn the detours the walls demand. Decision (coordinator, 2026-12-20): **C** for Gen 0 "
          "(reach on pairs whose straight line the native twin proves clean) and **A** for Gen 1-4 (track a "
          "reference from the SW-ORC planner with a bounded residual; the executed path is graded).", ""]
    return L


def gen1_gate_section(img_prefix: str) -> list[str]:
    f, n = _j(RUNS / "gen1_v1_failed" / "eval_summary.json"), _j(RUNS / "gen1_nominal" / "eval_summary.json")
    if not f:
        return []
    s, ns = f["summary"], (n or {}).get("summary", {})
    return ["## Gen 1: the failed gate and the margin-gated residual (decision C)", "",
            f"![Gen 1 gate]({img_prefix}p4_gen1_gate_compare.png)", "",
            f"*The first Gen 1 policy (no gate) on the 278 held-out legs: success {fmt(s['success'], 3, True)}, "
            f"native collision {fmt(s['collision'], 3, True)}, cycle {s['cycle_s_mean']:.2f} s. The same legs with "
            f"zero offsets: success {fmt(ns.get('success'), 3, True)}, collision {fmt(ns.get('collision'), 3, True)}, "
            f"cycle {ns.get('cycle_s_mean', 0):.2f} s. Every failure was already in the commanded path (tracking "
            "<= 0.19 mm, simulation): the policy's offsets, learned on random-start-to-hub pairs in open space, broke "
            "the 0.2-2 mm margins of the stored and recipe legs near the park cradle, the rack and the stations. "
            "Source: `runs/p4/gen1_v1_failed/`, `runs/p4/gen1_nominal/`, `scripts/p4_gate_compare.py`.*", "",
            "Decision (coordinator, 2026-12-20, option C):", "",
            "* **Margin-gated residual with lookahead.** First a 10 mm heuristic (bound = b clamp(margin / 10 mm)): "
            "99.64 %, one amber at the park cradle exit; the GPU and the native twin agree on the cradle zone there, "
            "the heuristic let 0.27 deg through 1.4 mm of margin. Then the margin-bound gate (coordinator option A): "
            "offset <= max(0, min(m - gap - DR, (m_self - gap_self) / 2)) / S over the reference ahead, minus the "
            "decay the offset rate allows (horizon 15.7 deg); S = 3596 mm/rad bounds every point's displacement per "
            "radian of offset in every configuration (`twin-native/bench/gate_bound.py`), the gaps are the measured "
            "GPU-over-native margins (`benchmarks/p4_margin_gap.json`): first 16.4 mm static and 4.8 mm self, measured "
            "against the values the twin reports, which are hull lower bounds where a pair clears its rule; against "
            "the twin's exact model distances (MCORE-274, 278 legs + 4,000 random cell poses) 0.1 mm and 0 mm. "
            "The drive follows the reference polyline inside each step (the 20 Hz chords cut corners). The "
            "gate is a bound "
            "at the sampled profile points only (every 1.5 deg), not between them: on recipe-0018 the exact static "
            "margin drops from 3.4 to 2.2 mm within 0.2 deg (refine 100 mm, worst -0.91 mm on 7 episodes). The Gen 1 "
            "and Gen 2 safety results rest on the native grading with the interval proof, not on the gate "
            "(MCORE-274).",
            "* **Near-station training starts.** Each station-side end of the stored and recipe legs is an anchor; "
            "6 starts per anchor 5-20 deg away in the leg's scene, planned to the hub. Disjoint from the held-out "
            "set: every start is >= 5 deg (largest joint) from every held-out start and goal, checked per pair "
            "(`heldout_min_deg` in the store).", ""]


def tracking_section(G: list[dict], img_prefix: str) -> list[str]:
    L = []
    for g in G:
        t = _j(RUNS / f"gen{g['gen']}" / "tracking.json")
        if not t:
            continue
        s = t["summary"]
        worst = max((v["max"] or 0.0) for v in s.values())
        corner = max((v["corner_max"] or 0.0) for v in s.values())
        L += [f"![Gen {g['gen']} tracking]({img_prefix}p4_gen{g['gen']}_tracking.png)", "",
              f"*Simulation (PhysX). Gen {g['gen']}, {t['episodes']} evaluation episodes: the executed path against "
              f"the commanded "
              f"polyline (cross-track), worst {worst:.3f} mm (link or TCP), worst at a reference corner "
              f"{corner:.3f} mm; SW-ORC plan margin {t['plan_margin_mm']} mm.*", "",
              "| body | median episode [mm] | p99 [mm] | worst [mm] | worst at a corner [mm] |",
              "|---|---:|---:|---:|---:|"]
        for b, v in s.items():
            L.append(f"| {b} | {fmt(v['median'])} | {fmt(v['p99'])} | {fmt(v['max'])} | {fmt(v['corner_max'])} |")
        L.append("")
    if not L:
        return []
    st = _j(RUNS / "studies" / "tracking_study.json")
    if st:
        L += [f"![Tracking study]({img_prefix}p4_tracking_study.png)", "",
              "*Simulation (PhysX). Left: the worst and p99 deviation per drive model (`runs/p4/studies/"
              "tracking_study.json`, `scripts/p4_tracking_study.py`). Right: the share of planned references that "
              "keep a margin M above every twin rule (" + ", ".join(
                  f"{m} mm {100 * v:.0f} %" for m, v in st["references"]["share_keeping_margin_mm"].items()) +
              "). Under the feedforward model errors the deviation is static (5.9 mm at full and at 25 % speed): "
              "slower corners do not remove it, and a margin that covers it would re-plan almost every reference.*",
              ""]
    return ["## Tracking: executed against commanded (simulation)", "",
            "**Every number in this section is a simulation result (PhysX).** The real B601-DM tracking is "
            "unmeasured; how its targets would be streamed is an open interface item (ARM-INT design Q10, SW-ORC "
            "design Q13). The planner's references keep 0.15-2.2 mm to their rules, so the arm must follow the "
            "commanded path "
            "closely (coordinator, Gen 1 gate). The drive model follows a segment as a servo drive does (position "
            "ramp, velocity target, inverse-dynamics feedforward); the native check grades the executed path and the "
            "commanded one (`policy_eval.py`, `commanded` in the gate summary).", ""] + L


def store_section() -> list[str]:
    s = _j(PKG / "benchmarks" / "p4_refs_summary.json")
    if not s:
        return []
    L = ["## Reference store (precompute)", "",
         "Built on RBPC in WSL by `twin-native/bench/p4_refs.py` with the native twin (2-3 processes, nice 10). "
         "Planning: `Cell.plan_transit` with an empty transit store; proof: `check_path` + interval proof.", "",
         "| set | pairs | usable | planner failures | proof failures | CPU-h | planning s (mean / p95) | "
         "intervals / bisected | smallest margin [mm] |", "|---|---:|---:|---:|---:|---:|---|---|---:|"]
    for k, g in s["groups"].items():
        L.append(f"| {k} | {g['pairs']} | {g['ok']} | {fmt(g.get('planner_failure_rate'), 3, True)} | "
                 f"{g.get('proof_failed', g.get('filtered_out', '–'))} | {g['cpu_h']:.2f} | {g['plan_s_mean']} / "
                 f"{g['plan_s_p95']} | {g['intervals']} / {g['bisected']} | {fmt(g['min_margin_mm'], 2)} |")
    L += ["", f"Store size {s['store_bytes'] / 1e6:.1f} MB (JSON lines, `.work`, not committed); total "
          f"{s['cpu_h_total']:.2f} CPU-h. Gen 0 rows: the share of candidate pairs whose straight line is kept, by "
          "distance:", ""]
    for k, g in s["groups"].items():
        if "kept_by_distance" in g:
            L += [f"*{k}*: " + ", ".join(f"{b} deg {100 * v['kept_share']:.0f} % of {v['pairs']}"
                                          for b, v in g["kept_by_distance"].items()), ""]
    return L


def planner_section(rows: list[dict]) -> list[str]:
    L = []
    for r in rows:
        e = next((g for g in gens() if g["gen"] == r["gen"]), None)
        vp = ((e or {}).get("eval") or {}).get("summary", {}).get("vs_planner")
        if vp and vp.get("legs"):
            L.append(f"| {r['gen']} | {vp['legs']} | {vp['executed_s_mean']} | {vp['planner_path_s_mean']} | "
                     f"{vp['speedup_median']} ({vp['speedup_p10']}-{vp['speedup_p90']}) | "
                     f"{100 * vp['faster_share']:.0f} % | {vp['planning_s_mean']} |")
    if not L:
        return []
    return ["## Policy against the planner path", "",
            "Per successful held-out leg: the executed time against the planner reference's time with the cell's "
            "timing law (`ArmDriver.estimate_s`, free: TCP 250 mm/s, joints 60 deg/s, no acceleration limit). "
            "Planning time is not in either and is stated apart.", "",
            "| Gen | legs | executed [s] | planner path [s] | speed-up median (p10-p90) | legs faster | "
            "planning [s] |", "|---|---:|---:|---:|---|---:|---:|"] + L + [""]


def page(G: list[dict], rows: list[dict], img_prefix: str) -> list[str]:
    L = ["# Isaac Sim RL training (Phase 4)", "",
         f"Plane: [MCORE-266]({PLANE.format('MCORE-266')}) (SW-ORC), epic [MCORE-261]({PLANE.format('MCORE-261')}). "
         "Generated by `platform/software/units/orchestrator/04-build/src/isaac-rl/scripts/p4_report.py` from the "
         "committed run summaries (`isaac-rl/runs/p4/`); never edited by hand.", "",
         "`MCoreArmTransit-v0` trains a transit policy for the reBot B601-DM in Isaac Lab (PhysX arm, every SW-ORC "
         "twin rule on the GPU) with RSL-RL PPO and a Lagrangian cost multiplier, through a five-generation "
         "curriculum. **Training aid only (ADR-0025):** a deployed policy's targets always go through "
         "`mcore_orc.twin` / `mcore_twin_native` first, and the hardware chain stays independent.", "",
         "## Generation gates", "",
         "Every evaluated path is checked by `mcore_twin_native` on the strict twin and by the interval proof "
         "(intervals not proven contact-free are bisected to 0.05 mm of arc). Success needs the goal (or, after a "
         "vacuum loss, the paddle under the friction angle and stopped), a clean native check and proof, no drop "
         "and slip under 0.25 mm.", ""] + md_gate_table(rows) + ["", "### Run provenance", ""] + \
         md_provenance_table(rows) + [
         "",
         "Superseded exploratory and failed Isaac runs (`gen0_stall`, `gen1_v1_failed`, `gen1_heuristic_gate`, "
         "`gen1_nominal`, `gen1_gap16`, `gen2_first116`, `gen2_regate`) are catalogued in "
         "[Design decisions](../simulation/framework/decisions.md#superseded-isaac-experiments).", ""]
    done = [g for g in G if g["metrics"]]
    if done:
        last = done[-1]["metrics"][-1]
        L += ["## Training curves", "",
              f"![Training curves]({img_prefix}p4_training_curves.png)", "",
              f"*Reward, cost and lambda, success, collision and violation, drop and slip, the smallest clearance, "
              f"wafer slip and cycle time per PPO iteration, every generation on one axis. Latest: Gen {last['gen']} "
              f"iteration {last['it']}, success {fmt(last.get('success'), 3, True)} (stochastic policy), lambda "
              f"{last['lambda']:.2f}, {last['gpu_hours']:.2f} GPU-h.*", "",
              f"![Training diagnostics]({img_prefix}p4_training_diagnostics.png)", "",
              "*How episodes end (by twin rule class), the joint error to the goal (best and final, p10-p90), the "
              "TCP distance at the end, cost against lambda, episode length and exploration noise, throughput.*", ""]
        L += ["## Rollouts", ""]
        for g, r in zip(G, rows):
            if g["eval"]:
                L += [f"![Gen {g['gen']} rollouts]({img_prefix}p4_gen{g['gen']}_rollouts.gif)", "",
                      f"*Gen {g['gen']} ({g['name']}): deterministic policy on the evaluation batch, native-checked; "
                      f"success {fmt(r['success'], 3, True)}, collision {fmt(r['collision'], 3, True)}, "
                      f"{fmt(r['episodes'])} episodes.*", ""]
    L += stall_section(img_prefix) + gen1_gate_section(img_prefix) + store_section() + \
        tracking_section(G, img_prefix) + planner_section(rows)
    dr = S.dr_ranges()
    L += ["## Domain randomisation (Gen 3 and Gen 4)", "", "| quantity | range | source |", "|---|---|---|"]
    for r in dr.values():
        L.append(f"| {r.name} | {r.lo:g} to {r.hi:g} {r.unit} | {r.source} |")
    L += ["", "Where MCORE-266 and a source differ, the source wins:", "",
          "| quantity | MCORE-266 | source | used | why |", "|---|---|---|---|---|"]
    for c in S.DR_CONFLICTS:
        L.append(f"| {c['quantity']} | {c['plane']} | {c['source']} | {c['used']} | {c['why']} |")
    L += ["", "Not randomised: " + "; ".join(f"{c['quantity']} ({c['why']})" for c in S.NOT_RANDOMISED) + ".", ""]
    env = envelope_rows()
    if env:
        L += ["## Vacuum loss: the physics envelope", "",
              f"![Vacuum-loss envelope]({img_prefix}p4_vacuum_envelope.png)", "",
              "*Slip after the best possible response (level the paddle at the 60 deg/s joint cap after the 50 ms "
              "detection, ARM-WEE-R03): achievable left of the green line, a measured limit right of it. Episodes "
              "whose loss falls in the limit are reported apart, not counted as policy failures (coordinator "
              "decision 2026-12-20).*", ""] + env + [""]
    L += ["## Interval proof of the evaluated paths", "",
          "| Gen | paths | intervals | bisected | sub-samples | misses | breaches | unresolved |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        if r["episodes"]:
            e = next(g["eval"] for g in G if g["gen"] == r["gen"])
            s = e["summary"]
            L.append(f"| {r['gen']} | {s['episodes']} | {s['intervals']} | {s['bisected_intervals']} | "
                     f"{s['subsamples']} | {s['misses']} | {s['breaches']} | {s['unresolved']} |")
    L += ["", "## Design decisions", "", "| | chosen | why |", "|---|---|---|"]
    for k, v, w in DECISIONS:
        L.append(f"| {k} | {v} | {w} |")
    L += ["", "## Reproduce", ""]
    for g in G:
        if g["manifest"]:
            L += [f"Gen {g['gen']} (`runs/p4/gen{g['gen']}/manifest.json`, checkpoint "
                  f"`{g['manifest']['checkpoint']}` sha256 `{(g['manifest']['checkpoint_sha256'] or '')[:16]}`):", "",
                  "```"] + g["manifest"]["commands"] + ["```", ""]
    return L


def to_html(md_lines: list[str]) -> str:
    """Minimal Markdown -> HTML for the Plane bodies (headings, tables, images, italics, code, links)."""
    import re
    out, table = [], []

    def inline(t: str) -> str:
        t = html.escape(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        t = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
        return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)

    def flush():
        if table:
            hdr = [c.strip() for c in table[0].strip("|").split("|")]
            body = [[c.strip() for c in r.strip("|").split("|")] for r in table[2:]]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in hdr) + "</tr>" + "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</table>")
            table.clear()
    code = False
    for ln in md_lines:
        if ln.startswith("```"):
            flush()
            out.append("</pre>" if code else "<pre>")
            code = not code
            continue
        if code:
            out.append(html.escape(ln))
            continue
        if ln.startswith("|"):
            table.append(ln)
            continue
        flush()
        m = re.match(r"!\[(.*?)\]\((.+?)\)", ln)
        if m:
            src = m.group(2)
            out.append(f'<img src="{src}" alt="{html.escape(m.group(1))}" width="100%" height="auto" '
                       f'alignment="center">')
        elif ln.startswith("## "):
            out.append(f"<h2>{inline(ln[3:])}</h2>")
        elif ln.startswith("# "):
            out.append(f"<h1>{inline(ln[2:])}</h1>")
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
    flush()
    return "\n".join(out) + "\n"


def main() -> None:
    G = gens()
    rows = gate_rows(G)
    (PKG / "benchmarks" / "p4_gates.json").write_text(json.dumps({"plane_item": "MCORE-266", "gates": rows},
                                                                 indent=1, default=str))
    (PKG / "benchmarks" / "p4_gates.md").write_text("\n".join(
        ["# Phase 4 · generation gates (MCORE-266)", "", "Generated by `scripts/p4_report.py`.", ""]
        + md_gate_table(rows) + ["", "## Run provenance", ""] + md_provenance_table(rows)) + "\n", encoding="utf-8")
    md = page(G, rows, f"../../{REL}/img/")
    (ROOT / "docs" / "software" / "isaac-sim-rl-training.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    raw = page(G, rows, f"{RAW}{REL}/img/")
    up = ROOT / "docs" / "plane-updates" / "MCORE-266"
    up.mkdir(parents=True, exist_ok=True)
    (up / "wiki_page.html").write_text(to_html(raw), encoding="utf-8")
    passed = [r for r in rows if r["status"] == "PASS"]
    nxt = next((r for r in rows if r["status"] != "PASS"), None)
    comment = [f"Phase 4 status ([MCORE-266]({PLANE.format('MCORE-266')})): "
               + (f"Gen {passed[-1]['gen']} gate passed." if passed else "no generation gate passed yet.")
               + (f" Next: Gen {nxt['gen']} ({nxt['name']})." if nxt else " All five gates passed."), ""] \
        + md_gate_table(rows) + [""]
    if passed:
        g = passed[-1]["gen"]
        comment += [f"![Gen {g} rollouts]({RAW}{REL}/img/p4_gen{g}_rollouts.gif)", "",
                    f"![Training curves]({RAW}{REL}/img/p4_training_curves.png)", ""]
    comment += ["Docs: MkDocs Software guides, Isaac Sim RL training (`docs/software/isaac-sim-rl-training.md`, "
                "generated)."]
    (up / "comment.html").write_text(to_html(comment), encoding="utf-8")
    print(json.dumps([{k: r[k] for k in ("gen", "status", "success", "collision", "drop")} for r in rows]))


if __name__ == "__main__":
    main()
