#!/usr/bin/env python3
"""Sample cell states for the Phase 3 clearance parity check and record the C++ twin's answers (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Runs where ``mcore_orc`` and ``mcore_twin_native`` are installed (RBPC: WSL ``~/venvs/mcore-twin``; the native module
has no Windows wheel of its Coal dependency). Every state is checked by ``NativeTwin.check_path([q])`` on the strict
(real-cell) twin, with the tools, lids and shutter of the state set on the live twin first.

States (``--n`` total, default 500), weighted toward the rule boundaries:

* **random** (about 30 %): uniform in the joint limits, near the park pose, and seeds from the taught hand-off and
  tool paths and the stored transits, each with its tool, wafer, station served and lid / shutter positions;
* **boundary** (about 70 %): for each rule class, pairs found within 25 mm of their rule are moved along a random
  joint-space direction until the native distance is ``rule + delta`` with ``delta`` uniform in [-3, +3] mm (both
  sides of the limit); joint-margin states put one joint at ``limit -/+ (10 + delta)`` deg; shutter-band states are the
  samples where a WET path enters or leaves the band; singularity states are moved until ``sigma_min = 0.10 +
  delta`` m/rad with ``delta`` in [-0.01, +0.01].

    ~/venvs/mcore-twin/bin/python scripts/p3_parity_states.py --out outputs/p3/parity_states.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REPO = PKG.parents[6]
sys.path.insert(0, str(REPO / "platform/software/units/orchestrator/02-design/orc"))
sys.path.insert(0, str(PKG))

import mcore_orc.kinematics as K  # noqa: E402
from mcore_orc import poses as P  # noqa: E402
from mcore_orc.twin.validator import Twin, sample_path  # noqa: E402
from mcore_twin_native import NativeTwin  # noqa: E402

from mcore_isaac_rl.twin_rules import load_twin_rules  # noqa: E402

PARKED = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
DOCKING = ("scribe", "probe", "dispense", "nozzle")
LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")
QUOTA = {"ARM_OTHER_STATION": 30, "ARM_OWN_STATION": 25, "TOOL_OTHER_STATION": 25, "TOOL_OWN_STATION": 25,
         "TOOL_RAISED_LID": 20, "PAIR_RULE": 20, "STRUCT_ARM": 25, "STRUCT_ENC": 20, "STRUCT_DECK": 15,
         "STRUCT_ELC": 10, "CRADLE_FIT": 15, "CRADLE_ZONE": 15, "WALLS": 20, "DECK": 15, "SELF": 20, "SELF_NEAR": 10,
         "JOINT_MARGIN": 15, "SHUTTER_BAND": 15, "SIGMA_MIN": 15}


class Sampler:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.nrng = np.random.default_rng(seed)
        self.tw = Twin()
        self.native = NativeTwin(self.tw)
        self.rules = load_twin_rules(REPO)
        self.srules = {k: float(v.value) for k, v in self.rules.structure.items()}
        self.static = {sb.key: sb for sb in self.tw.static}
        self.lo, self.hi = np.degrees(K.Q_LO), np.degrees(K.Q_HI)
        self.calls = 0

    # ------------------------------------------------------------------ scene and the native check
    def apply(self, st: dict) -> None:
        self.tw.sync_tools(st["locations"])
        for k in LIDS:
            self.tw.set_articulation(k, float(st["articulations"].get(k, 0.0)))
        st["absent"] = sorted(self.tw.absent)

    def check(self, st: dict) -> dict:
        self.apply(st)
        self.calls += 1
        tool = None if st["tool"] == "none" else st["tool"]
        r = self.native.check_path([st["q_deg"]], tool, bool(st["wafer"]), st["own_station"], False)
        pairs = [{"a": p.a, "b": p.b if p.b != "SELF" else f"SELF:{p.b_part}", "part": p.b_part,
                  "d": p.distance_mm, "rule": p.rule_mm, "status": p.status, "bound": p.bound} for p in r.min_by_pair]
        return {"status": r.status, "ok": r.ok, "joint_margin_deg": r.joint_margin_deg, "pairs": pairs,
                "in_band": bool(self.tw.in_band(st["q_deg"], tool, bool(st["wafer"]))),
                "cradle_zone": self.tw.cradle_zone(st["q_deg"]), "sigma_min": self.sigma(st),
                "paddle_tilt_deg": Twin.paddle_tilt_deg(st["q_deg"]) if tool == "fork" else 0.0}

    def sigma(self, st: dict) -> float:
        """Smallest singular value of the TCP position Jacobian [m/rad] (ARM-INT study.py; mcore_orc.kinematics)."""
        q = K.rad(st["q_deg"])
        fr = K.fk_frames(q)
        f = K.flange_from_frames(fr)
        p = K.tcp_from_flange(f, K.tool_model(None if st["tool"] == "none" else st["tool"]))[0]
        J = np.zeros((3, 6))
        for i in range(6):
            z = fr[i + 1][:3, 2] * K.URDF_JOINTS[i][2][2]
            J[:, i] = np.cross(z, p - fr[i + 1][:3, 3])
        return float(np.linalg.svd(J, compute_uv=False)[-1])

    def klass(self, st: dict, p: dict) -> str | None:
        b = p["b"]
        if b == "walls":
            return "WALLS"
        if b == "deck":
            return "DECK"
        if b.startswith("SELF:"):
            return "SELF_NEAR" if p["rule"] == 0.0 else "SELF"
        sb = self.static.get(b)
        if sb is None:
            return None
        own = sb.station in ((st["own_station"],) if isinstance(st["own_station"], str) else (st["own_station"] or ()))
        if sb.station in self.srules:
            if self.tw._is_cradle(sb):
                z = self.tw.cradle_zone(st["q_deg"])
                return {"fit": "CRADLE_FIT", "approach": "CRADLE_ZONE"}.get(z, "STRUCT_" + sb.station)
            return "STRUCT_" + sb.station
        if (p["a"], sb.key) in self.tw.pair_rules or (p["a"], sb.unit) in self.tw.pair_rules:
            return "PAIR_RULE"
        if p["a"].startswith("link"):
            return "ARM_OWN_STATION" if own else "ARM_OTHER_STATION"
        if own:
            lid = self.tw._overhead_art[self.tw.static.index(sb)] and \
                self.tw.articulation_values.get(sb.articulation, 0) > 0.5
            return "TOOL_RAISED_LID" if lid else "TOOL_OWN_STATION"
        return "TOOL_OTHER_STATION"

    # ------------------------------------------------------------------ seeds
    def state(self, q, tool="none", wafer=False, own=None, arts=None, locations=None, kind="random") -> dict:
        loc = dict(PARKED)
        if tool == "fork":
            loc["fork"] = "FLANGE"
        elif tool == "docking":
            loc[self.rng.choice(DOCKING)] = "FLANGE"
        if locations:
            loc.update(locations)
        if loc.get("scribe") == "DOCK" and self.rng.random() < 0.4:
            loc["scribe"] = "RCK:1"
        return {"q_deg": [float(v) for v in q], "tool": tool, "wafer": bool(wafer and tool == "fork"),
                "own_station": own, "articulations": dict(arts or {}), "locations": loc, "kind": kind}

    def random_scene(self, q, kind):
        tool = self.rng.choice(["fork", "fork", "none", "docking"])
        arts = {k: self.rng.choice([0.0, 0.0, 1.0, self.rng.random()]) for k in LIDS}
        own = self.rng.choice([None, None, "CTS-SPN", "WET-BNC", "CUR-HOT", "WIO", "PRS", "RCK", "FDR"])
        return self.state(q, tool, self.rng.random() < 0.5, own, arts, kind=kind)

    def path_seeds(self) -> list[dict]:
        out = []
        for station in sorted(P.handoffs()):
            for kind in ("pick", "place"):
                try:
                    plan = P.wafer_path(station, kind, 1 if station == "WIO-CAS" else None)
                except Exception as e:  # noqa: BLE001 - a station without a taught path is skipped, and said so
                    print(f"  no {kind} path for {station}: {e}")
                    continue
                if not plan.ok:
                    continue
                own = P.twin_station(station)
                arts = {"CTS-SPN.lid": 1.0 if station == "CTS-SPN" else 0.0,
                        "WET-BNC.lid": 1.0 if station == "WET-BNC" else 0.0,
                        "CUR-HOT.lid": 1.0 if station == "CUR-HOT" else 0.0,
                        "WET-EXH.shutter": 1.0 if station == "WET-BNC" else 0.0}
                for seg in plan.segments:
                    for q in sample_path(seg.q, "fork", 8.0):
                        out.append(self.state(q, "fork", seg.wafer, own, arts, kind=f"path:{station}:{kind}"))
        for where in ("RCK:1", "RCK:2", "RCK:3", "RCK:4", "PRS-DCK"):
            for kind in ("couple", "release"):
                try:
                    plan = P.tool_path(where, kind)
                except Exception as e:  # noqa: BLE001
                    print(f"  no {kind} path for {where}: {e}")
                    continue
                if not plan.ok:
                    continue
                for seg in plan.segments:
                    for q in sample_path(seg.q, None, 8.0):
                        out.append(self.state(q, self.rng.choice(["none", "docking"]), False, P.twin_station(where),
                                              kind=f"tool:{where}:{kind}"))
        return out

    def transit_seeds(self, n: int) -> list[dict]:
        legs = json.loads((REPO / "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/data/"
                           "transits.json").read_text())["legs"]
        out = []
        for key, val in self.rng.sample(sorted(legs.items()), min(n, len(legs))):
            k = json.loads(key)   # [tool, wafer, tool locations, ?, own stations, articulations]
            tool, wafer = k[0], bool(k[1])
            for entry in val:     # [q_from, q_to, path]
                path = [entry[0], entry[1]] + list(entry[2])
                q = self.rng.choice(path)
                arts = {(a if "." in a else f"{a}.lid"): float(v) for a, v in k[5]}
                out.append(self.state(q, tool if tool in ("fork", "docking") else "none", wafer,
                                      list(k[4]) or None, arts, {a: b for a, b in k[2]}, kind="transit"))
        return out

    # ------------------------------------------------------------------ boundary search
    def pair_value(self, st, key) -> float | None:
        res = self.check(st)
        for p in res["pairs"]:
            if (p["a"], p["b"]) == key:
                return None if p["bound"] else p["d"]
        return None

    def band_value(self, st) -> float:
        """Signed distance [mm] of the arm, fork and wafer vertices (the twin's in_band vertex set) to the shutter
        band box: negative inside (in_band), positive outside."""
        self.apply(st)
        lo, hi = self.tw.band_box()
        tool = None if st["tool"] == "none" else st["tool"]
        best = 1e9
        for body, m in self.tw.placed_moving(st["q_deg"], tool, bool(st["wafer"])):
            w = body.local_verts @ m[:3, :3].T + m[:3, 3]
            out = np.maximum(np.maximum(lo - w, w - hi), 0.0)
            ext = np.linalg.norm(out, axis=1)
            inside = -np.min(np.minimum(w - lo, hi - w), axis=1)
            best = min(best, float(np.min(np.where(ext > 0, ext, inside))))
        return best

    def line_search(self, st, key, rule, delta, f_of=None, scale=1.0, tol=None, joint=None) -> dict | None:
        f_of = f_of or (lambda s: self.pair_value(s, key))
        tol = 0.25 * scale if tol is None else tol
        q0 = np.array(st["q_deg"])
        if joint is None:
            u = self.nrng.normal(size=6)
        else:
            u = np.zeros(6)
            u[joint] = 1.0
        u /= np.linalg.norm(u)

        def f(t):
            s = dict(st, q_deg=[float(v) for v in np.clip(q0 + t * u, self.lo, self.hi)])
            d = f_of(s)
            return (None if d is None else d - rule - delta), s

        f0, s0 = f(0.0)
        if f0 is None:
            return None
        for sign in (1.0, -1.0):
            step = 0.5 * scale
            a, fa = 0.0, f0
            while step <= 24.0 * scale:
                fb, _ = f(sign * step)
                if fb is not None and fb * fa <= 0:
                    lo_t, hi_t, flo = a, sign * step, fa
                    for _ in range(12):
                        mid = 0.5 * (lo_t + hi_t)
                        fm, _ = f(mid)
                        if fm is None:
                            break
                        if fm * flo <= 0:
                            hi_t = mid
                        else:
                            lo_t, flo = mid, fm
                    fe, se = f(hi_t)
                    if fe is not None and abs(fe) < tol:
                        return se
                    return None
                if fb is None:
                    break
                a, fa = sign * step, fb
                step *= 2.0
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=265)
    ap.add_argument("--out", type=Path, default=PKG / "outputs" / "p3" / "parity_states.json")
    ap.add_argument("--reanswer", type=Path, default=None,
                    help="keep the states of this file and record the current native twin's answers (MCORE-271)")
    args = ap.parse_args()
    t0 = time.time()
    S = Sampler(args.seed)
    if args.reanswer:
        old = json.loads(args.reanswer.read_text())
        out = []
        t1 = time.time()
        for st in old["states"]:
            st = {k: v for k, v in st.items() if k != "native"}
            out.append(dict(st, native=S.check(st)))
        t_native = time.time() - t1
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(dict(old, n=len(out), native_s=round(t_native, 2),
                                            native_states_per_s=round(len(out) / t_native, 1), states=out)))
        print(f"re-answered {len(out)} states from {args.reanswer}: native {len(out) / t_native:.1f} states/s")
        return
    rng = S.rng
    if args.n < 500:   # smaller runs (smoke tests) keep the class mix
        for k in QUOTA:
            QUOTA[k] = max(1, round(QUOTA[k] * args.n / 500))
    n_boundary = sum(QUOTA.values())
    n_random = args.n - n_boundary
    # ---------------------------------------------------------------- random states
    seeds = S.path_seeds() + S.transit_seeds(60)
    rnd: list[dict] = []
    for i in range(n_random):
        if i % 3 == 0:
            q = S.nrng.uniform(S.lo, S.hi)
            st = S.random_scene(q, "random:uniform")
        elif i % 3 == 1:
            q = np.clip(np.array(K.PARK_DEG) + S.nrng.normal(0, rng.choice([1.0, 5.0, 15.0]), 6), S.lo, S.hi)
            st = S.random_scene(q, "random:park")
            st.update(tool="none", wafer=False, locations=dict(PARKED))
        else:
            st = json.loads(json.dumps(rng.choice(seeds)))
            st["kind"] = "random:" + st["kind"]
        rnd.append(st)
    # ---------------------------------------------------------------- candidates per class
    pool = [json.loads(json.dumps(s)) for s in rng.sample(seeds, min(len(seeds), 400))]
    pool += [S.random_scene(np.clip(np.array(K.PARK_DEG) + S.nrng.normal(0, 4.0, 6), S.lo, S.hi), "park")
             for _ in range(60)]
    pool += [S.random_scene(S.nrng.uniform(S.lo, S.hi), "uniform") for _ in range(150)]
    for st in pool[-210:-150]:
        st.update(tool="none", wafer=False, locations=dict(PARKED))
    for _ in range(120):   # arm lowered toward the deck (deck-plane and deck-plate rules)
        q = S.nrng.uniform(S.lo, S.hi)
        q[1] = S.nrng.uniform(-45.0, -5.0)
        q[2] = S.nrng.uniform(-150.0, -60.0)
        pool.append(S.random_scene(q, "low"))
    cand: dict[str, list] = {k: [] for k in QUOTA}
    for st in pool:
        res = S.check(st)
        for p in res["pairs"]:
            if p["bound"] or p["rule"] <= -1e8 or not math.isfinite(p["rule"]):
                continue
            if abs(p["d"] - p["rule"]) <= 25.0:
                k = S.klass(st, p)
                if k in cand:
                    cand[k].append((st, (p["a"], p["b"]), p["rule"]))
    print("candidates:", {k: len(v) for k, v in cand.items()}, f"{time.time() - t0:.0f} s", flush=True)
    # ---------------------------------------------------------------- boundary states
    bnd: list[dict] = []
    for k, quota in QUOTA.items():
        got, tries = 0, 0
        if k == "JOINT_MARGIN":
            for i in range(quota):
                st = json.loads(json.dumps(rng.choice(seeds)))
                j = rng.randrange(6)
                delta = rng.uniform(-3.0, 3.0)
                q = list(st["q_deg"])
                q[j] = (S.lo[j] + 10.0 + delta) if rng.random() < 0.5 else (S.hi[j] - 10.0 - delta)
                st.update(q_deg=q, kind=f"boundary:{k}", target={"joint": j, "delta_deg": delta})
                bnd.append(st)
            continue
        if k == "SHUTTER_BAND":
            wet = [x for x in seeds if x["kind"].startswith("path:WET-BNC")]
            while got < quota and tries < 12 * quota:
                tries += 1
                st = json.loads(json.dumps(rng.choice(wet)))
                st["articulations"]["WET-EXH.shutter"] = 0.0
                delta = rng.uniform(0.0, 3.0) if got % 2 == 0 else -rng.uniform(0.0, 3.0)
                se = S.line_search(st, None, 0.0, delta, f_of=S.band_value, tol=0.25)
                if se is not None:
                    se.update(kind=f"boundary:{k}", target={"band_mm": delta})
                    bnd.append(se)
                    got += 1
            print(f"  {k}: {got}/{quota} ({tries} tries)", flush=True)
            continue
        if k == "SIGMA_MIN":
            smin = float(S.rules.sigma_min.value)
            while got < quota and tries < 20 * quota:
                tries += 1
                st = S.random_scene(S.nrng.uniform(S.lo, S.hi), f"boundary:{k}")
                delta = rng.uniform(-0.01, 0.01)
                se = S.line_search(st, None, smin, delta, f_of=S.sigma, scale=1.0, tol=0.002,
                                   joint=rng.choice([1, 2, 4]))
                if se is not None:
                    se.update(kind=f"boundary:{k}", target={"delta": delta})
                    bnd.append(se)
                    got += 1
            print(f"  {k}: {got}/{quota} ({tries} tries)", flush=True)
            continue
        if k == "CRADLE_FIT":
            # the fit zone is only park (0.5 deg) and the fixed park exit leg: states on the leg and in that box
            park, ext = np.array(K.PARK_DEG), np.array(K.PARK_EXIT_DEG)
            for i in range(quota):
                if i % 2:
                    q = park + rng.uniform(0.0, 1.0) * (ext - park) + S.nrng.uniform(-0.04, 0.04, 6)
                else:
                    q = park + S.nrng.uniform(-0.5, 0.5, 6)
                tool = rng.choice(["none", "docking", "fork"])
                st = S.state(q, tool, False, None, kind=f"boundary:{k}")
                st["target"] = {"zone": "fit"}
                bnd.append(st)
            continue
        cl = cand[k]
        rng.shuffle(cl)
        for st, key, rule in cl:
            if got >= quota or tries >= 6 * quota:
                break
            tries += 1
            delta = rng.uniform(0.0, 3.0) if got % 2 == 0 else -rng.uniform(0.0, 3.0)   # both sides of the rule
            delta = max(delta, 0.05 - rule)   # a contact reads <= 0 in the twin: targets below 0 mm are not reachable
            joint = rng.randrange(1, 6) if k in ("SELF", "SELF_NEAR", "DECK", "STRUCT_DECK") else None
            se = S.line_search(json.loads(json.dumps(st)), key, rule, delta, joint=joint)
            if se is not None:
                se.update(kind=f"boundary:{k}", target={"pair": list(key), "rule": rule, "delta": delta})
                bnd.append(se)
                got += 1
        print(f"  {k}: {got}/{quota} ({tries} tries, {S.calls} native calls, {time.time() - t0:.0f} s)", flush=True)
    states = rnd + bnd
    while len(states) < args.n:   # classes short of their quota are filled with more random seeds
        st = json.loads(json.dumps(rng.choice(seeds)))
        st["kind"] = "random:fill:" + st["kind"]
        states.append(st)
    states = states[: args.n]
    # ---------------------------------------------------------------- the native answers
    out = []
    t1 = time.time()
    for i, st in enumerate(states):
        res = S.check(st)
        out.append(dict(st, native=res))
    t_native = time.time() - t1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"seed": args.seed, "n": len(out), "native_s": round(t_native, 2),
                                    "native_states_per_s": round(len(out) / t_native, 1),
                                    "native_threads": S.native.threads, "states": out}))
    print(f"wrote {args.out}: {len(out)} states ({len(rnd)} random, {len(bnd)} boundary), native {t_native:.1f} s "
          f"({len(out) / t_native:.1f} states/s), total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
