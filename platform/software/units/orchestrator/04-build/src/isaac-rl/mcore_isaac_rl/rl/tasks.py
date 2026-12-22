"""Start / goal and DR sampling for ``MCoreArmTransit-v0`` (MCORE-266), on the GPU evaluator's tables.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Episodes come from the reference store of ``twin-native/bench/p4_refs.py`` (coordinator decision C+A,
2026-12-20, after the Gen 0 stall: a scalar-margin actor could not learn detours around the enclosure):

* **Gen 0 (C)**: pairs in the minimal cell whose *straight* joint path is clean on the native twin with the interval
  proof, within the curriculum distance; both directions (a straight path is its own reverse);
* **Gen 1-4 (A)**: training pairs (random collision-free start -> hub) with a reference from the SW-ORC planner
  (``Cell.plan_transit``, empty transit store), proven by the native twin; both directions, and with probability
  ``SUBPATH_P`` the episode starts part-way along the reference (a sub-path of a proven path is proven);
  Gen 1 / 2 use only the pairs with every lid closed, Gen 3 / 4 also those with lids open;
* **gravity-only** (vacuum off) episodes only on wafer references whose largest paddle tilt stays under the sampled
  friction angle (coordinator decision 2026-12-20); the share is recorded per iteration.

The held-out set (other seed, every stored transit leg and every recipe transit leg) is never sampled here;
``p4_eval`` plans it fresh.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import torch

from .. import p4_spec as S

TOOLS = ("fork", "none", "docking")
PARKED = {"fork": "RCK:5", "scribe": "DOCK", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LIDS = ("CTS-SPN.lid", "WET-BNC.lid", "CUR-HOT.lid", "WET-EXH.shutter")
STRUCTURE_GROUPS = ("ARM", "DECK", "ENC", "ELC")


def tool_index(tool: str | None) -> int:
    return 0 if tool == "fork" else (2 if tool not in (None, "none") else 1)


def random_loc(tool: int) -> dict:
    """Tool locations for a random episode: the fork, nothing, or the probe (a docking tool) on the flange."""
    if tool == 0:
        return dict(PARKED, fork="FLANGE")
    if tool == 2:
        return dict(PARKED, probe="FLANGE")
    return dict(PARKED)


@dataclass
class Episode:
    q0: np.ndarray          # deg
    q1: np.ndarray          # deg
    tool: str               # SW-ORC tool name or "none"
    wafer: bool
    loc: dict
    own: list
    arts: dict
    source: str             # "<pair id>:fwd|rev[:sub]"
    vac: bool = True
    ref: Any = None         # reference waypoints [deg], q0 ... q1
    absent: Any = None      # units absent in the native scene (Gen 0: the stations)
    ref_s: float = 0.0      # duration of the reference with the cell's timing law [s]
    max_tilt: float = 0.0   # largest paddle tilt along the reference [deg]
    gate: Any = None        # (store row id, full forward reference [deg], +1 / -1, start offset along travel [deg arc])
    zones: Any = None       # slow-zone arc intervals [[s0, s1], ...] [rad], in this episode's reference (SW-ORC Q18)


def episode_zones(row: dict, fwd: bool, s0: float, arc_len: float) -> list[list[float]]:
    """The row's slow zones (bench/ref_zones.py, forward arc) in the episode's reference: mirrored for a reversed
    leg, shifted for a part-way start (zones behind the start dropped, a zone around it kept from 0)."""
    out = []
    for a, b in row.get("zones") or []:
        if not fwd:
            a, b = arc_len - b, arc_len - a
        a, b = a - s0, b - s0
        if b <= 0.0:
            continue
        out.append([max(0.0, a), b])
    return sorted(out)


SUBPATH_P = 0.3       # share of episodes that start part-way along the reference (design choice, decision table)
K_REF = 192           # waypoints per reference on the GPU (padded; the Cartesian candidates sample every 4 mm)


def load_store(paths) -> list[dict]:
    rows = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            rows += [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if r.get("status") == "ok" and r.get("ref") and len(r["ref"]) <= K_REF]


def cheb_arc(path: np.ndarray) -> np.ndarray:
    """Cumulative joint arc in the Chebyshev metric (largest joint step), the cell's joint timing law."""
    return np.concatenate([[0.0], np.cumsum(np.abs(np.diff(path, axis=0)).max(1))])


class TaskSampler:
    def __init__(self, ev, gen: S.Generation, store: list[dict], seed: int = 266, split: str = "train"):
        self.ev, self.gen = ev, gen
        self.rng = np.random.default_rng(seed)
        t = ev.tables_np
        self.t = t
        stations = ev.rules.config.get("stations", {})
        self.station_units = [u for u in t.unit_names if stations.get(u, "ARM") not in STRUCTURE_GROUPS]
        tools = {tool_index(x) for x in gen.tools}
        self.split = split
        self._next = 0
        if gen.gen == 0:
            rows = [r for r in store if r["kind"] == "gen0" and r["split"] == split]
        else:
            kinds = ("random", "near") if split == "train" else ("random", "stored", "recipe")
            rows = [r for r in store if r["kind"] in kinds and r["split"] == split]
            if not gen.articulated and not (gen.gen == 2 and split != "train"):
                # Gen 2 held out: every wafer leg, an open lid static for the leg (coordinator, Gen 2 re-gate)
                rows = [r for r in rows if not any(v > 0 for v in (r.get("arts") or {}).values())]
            if gen.wafer == "none":
                rows = [r for r in rows if not r["wafer"]]
            elif gen.gen == 2:
                rows = [r for r in rows if r["wafer"]]
        rows = [r for r in rows if tool_index(r["tool"]) in tools]
        if not rows:
            raise RuntimeError(f"Gen {gen.gen}: no usable pairs in the reference store")
        self.rows = rows
        self.dist = np.array([np.abs(np.subtract(r["q1"], r["q0"])).max() for r in rows])
        self.tilt = np.array([float(r.get("max_tilt_deg") or 0.0) for r in rows])
        # Gen 0 distance curriculum (decision table): pairs within this largest-joint distance; the runner widens it
        # while the training success rate is above 60 % (to 180 deg)
        self.max_goal_dist_deg = 30.0
        self.gravity_only_episodes = 0

    # ------------------------------------------------------------------ helpers
    def absent_for(self, loc: dict) -> np.ndarray:
        a = np.zeros(len(self.t.unit_names), bool)
        for name, tu in self.ev.rules.config.get("tool_units", {}).items():
            if loc.get(name) != tu["at"] and tu["unit"] in self.t.unit_names:
                a[self.t.unit_names.index(tu["unit"])] = True
        if self.gen.cell == "minimal":
            for u in self.station_units:
                a[self.t.unit_names.index(u)] = True
        return a

    def gravity_only_ok(self, i: int, mu_s: float) -> bool:
        return bool(self.rows[i]["wafer"]) and S.gravity_only_feasible(self.tilt[i], mu_s)

    # ------------------------------------------------------------------ sampling
    def sample(self, n: int, mu: np.ndarray) -> list[Episode]:
        g, out = self.gen, []
        idx_all = np.arange(len(self.rows))
        if self.split != "train":       # evaluation: every held-out pair in order, forward, from its start
            for i in range(n):
                k = self._next % len(self.rows)
                self._next += 1
                r = self.rows[k]
                ref = np.asarray(r["ref"], float)
                out.append(Episode(ref[0].copy(), ref[-1].copy(), r["tool"], bool(r["wafer"]), dict(r["loc"]),
                                   list(r["own"]), dict(r.get("arts") or {}), f"{r['id']}:fwd", True, ref,
                                   list(r.get("absent") or []), float(r.get("ref_s") or 0.0),
                                   float(r.get("max_tilt_deg") or 0.0), (r["id"], r["ref"], 1, 0.0),
                                   episode_zones(r, True, 0.0, 0.0)))
            return out
        if g.gen == 0:
            near = idx_all[self.dist <= self.max_goal_dist_deg]
            idx_all = near if len(near) else idx_all[np.argsort(self.dist)[:32]]
        for i in range(n):
            k = int(self.rng.choice(idx_all))
            r = self.rows[k]
            ref = np.asarray(r["ref"], float)
            fwd = bool(self.rng.random() < 0.5)
            full_len = float(cheb_arc(ref)[-1]) if len(ref) > 1 else 0.0
            if not fwd:
                ref = ref[::-1].copy()
            tag = f"{r['id']}:{'fwd' if fwd else 'rev'}"
            s0 = 0.0
            if g.gen > 0 and len(ref) > 1 and self.rng.random() < SUBPATH_P:
                arc = cheb_arc(ref)
                s0 = float(self.rng.uniform(0.0, 0.7)) * arc[-1]
                j = int(np.searchsorted(arc, s0, side="right"))
                j = min(max(j, 1), len(ref) - 1)
                u = (s0 - arc[j - 1]) / max(1e-9, arc[j] - arc[j - 1])
                qs = ref[j - 1] + u * (ref[j] - ref[j - 1])
                ref = np.vstack([qs, ref[j:]])
                tag += ":sub"
            vac = True
            if g.wafer == "mixed" and r["wafer"] and self.rng.random() < 0.3 and self.gravity_only_ok(k, float(mu[i])):
                vac = False
                self.gravity_only_episodes += 1
            ep = Episode(ref[0].copy(), ref[-1].copy(), r["tool"], bool(r["wafer"]), dict(r["loc"]), list(r["own"]),
                         dict(r.get("arts") or {}), tag, vac, ref, list(r.get("absent") or []),
                         float(r.get("ref_s") or 0.0), float(r.get("max_tilt_deg") or 0.0),
                         (r["id"], r["ref"], 1 if fwd else -1, float(s0)),
                         episode_zones(r, fwd, float(s0), full_len))
            out.append(ep)
        return out

    def static_offsets(self, n: int, dr: dict[str, np.ndarray], rng=None) -> torch.Tensor:
        """[n, S, 4, 4] station pose offsets (ICD-01 tolerances): one rigid yaw + xy shift per station unit about the
        unit's box centre; structure stays put."""
        t, ev = self.t, self.ev
        Sn = len(t.static_keys)
        dev = ev.device
        T = torch.eye(4, dtype=torch.float64, device=dev).repeat(n, Sn, 1, 1)
        lo, hi = ev.static_lo.cpu().numpy(), ev.static_hi.cpu().numpy()
        for u in self.station_units:
            ui = t.unit_names.index(u)
            idx = np.nonzero(t.static_unit_id == ui)[0]
            if not len(idx):
                continue
            c = (lo[idx].min(0) + hi[idx].max(0)) / 2
            g = self.rng if rng is None else rng   # evaluation: per-episode generators (PerEpisodeRNG)
            yaw = np.radians(g.uniform(dr["station_yaw"][0], dr["station_yaw"][1], n))
            sh = g.uniform(dr["station_xy"][0], dr["station_xy"][1], (n, 2))
            M = np.tile(np.eye(4), (n, 1, 1))
            cy, sy = np.cos(yaw), np.sin(yaw)
            M[:, 0, 0], M[:, 0, 1], M[:, 1, 0], M[:, 1, 1] = cy, -sy, sy, cy
            M[:, :2, 3] = c[:2] - np.einsum("nij,j->ni", M[:, :2, :2], c[:2]) + sh
            Mt = torch.as_tensor(M, dtype=torch.float64, device=dev)
            T[:, idx] = Mt[:, None]
        return T


def episode_record(ep: Episode, mu: float, vac: bool, t_loss: float) -> dict[str, Any]:
    """What the native evaluation needs to rebuild the scene of an episode."""
    return {"q0": [float(v) for v in ep.q0], "q1": [float(v) for v in ep.q1], "tool": ep.tool, "wafer": ep.wafer,
            "loc": ep.loc, "own": list(ep.own), "arts": ep.arts, "source": ep.source, "mu_s": float(mu),
            "vacuum": bool(vac), "t_loss": None if not math.isfinite(t_loss) else float(t_loss),
            "ref": None if ep.ref is None else np.round(np.asarray(ep.ref), 4).tolist(), "absent": ep.absent or [],
            "pair": ep.source.split(":")[0], "ref_s": ep.ref_s}
