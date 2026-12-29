"""GPU-vectorised clearance and constraint evaluator encoding every SW-ORC twin rule (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

For a batch of cell states (joint angles, tool, wafer, the station served, lid and shutter positions, tools parked
or on the flange) it returns, per env, every pair the twin checks with its rule, a **lower bound** of the distance
(so the evaluator can be stricter than the twin, never laxer) and the twin status, plus the wall, deck, joint-margin,
shutter-band and singularity checks. Rules come from ``twin.yaml`` at run time (``twin_rules.load_twin_rules``);
geometry comes from the twin itself (``scripts/export_twin_pack.py``).

Training aid only (ADR-0025): the authoritative shield is ``mcore_orc.twin`` / ``mcore_twin_native``. Nothing here
is wired to the arm; the deployed policy's actions always go through the twin first.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any

import numpy as np
import torch
import warp as wp

from ..surface_samples import group_points, sample_edges
from ..twin_pack import EDGE_SPACING_MM, TwinPack
from ..twin_rules import (
    DISABLED,
    CradleZone,
    RuleClass,
    TwinRules,
    build_rule_tables,
    cradle_zone,
    joint_margin_deg,
    select_rules,
    self_pairs,
    status_of,
)
from .warp_query import coarse_kernel, fine_kernel

TOOLS = ("fork", "none", "docking")
N_CLASS = len(RuleClass)


@dataclass
class Scene:
    """A batch of cell states (all tensors on the evaluator's device)."""

    q_deg: torch.Tensor         # [E,6] float64
    tool: torch.Tensor          # [E] long: 0 fork, 1 none, 2 docking
    wafer: torch.Tensor         # [E] bool (only with the fork)
    own_mask: torch.Tensor      # [E, n_station] bool
    art_val: torch.Tensor       # [E, n_art] float64, 0 closed .. 1 open
    absent_unit: torch.Tensor   # [E, n_unit] bool
    static_xf: torch.Tensor | None = None   # [E, S, 4, 4] per-env static placement offsets (Phase 4 station DR)

    @property
    def n(self) -> int:
        return int(self.q_deg.shape[0])


@dataclass
class ClearanceResult:
    static_d: torch.Tensor      # [E,M,S] lower bound of the distance minus deviations (mm)
    static_rule: torch.Tensor   # [E,M,S] (-inf: not checked)
    static_cls: torch.Tensor    # [E,M,S] RuleClass
    static_bound: torch.Tensor  # [E,M,S] bool: box-gap bound only (beyond rule + margin)
    self_d: torch.Tensor        # [E,P]
    self_rule: torch.Tensor     # [P]
    self_present: torch.Tensor  # [E,P]
    self_bound: torch.Tensor    # [E,P]
    walls_d: torch.Tensor       # [E,R] per reported body (inf when absent)
    deck_d: torch.Tensor        # [E,6] links (link1: inf, not checked)
    joint_margin: torch.Tensor  # [E] deg
    in_band: torch.Tensor       # [E] bool
    sigma_min: torch.Tensor     # [E] m/rad
    paddle_tilt: torch.Tensor   # [E] deg: paddle normal from vertical (fork envs; 0 otherwise), MCORE-266
    zone: torch.Tensor          # [E] CradleZone
    status: torch.Tensor        # [E] 0 ok, 1 amber, 2 red (twin rules only; band and sigma reported separately)
    class_margin: torch.Tensor  # [E, N_CLASS] min (distance - rule) per rule class (inf: none)
    refined: int                # groups refined in the fine pass (work measure)
    n_queries: int              # query triples launched


class GpuClearanceEvaluator:
    """Twin rules on GPU for ``E`` envs at once. ``refine_margin_mm``: pairs are queried exactly (to the covering
    radii) below rule + this margin and reported as a lower bound above it (the twin reports exact distances up to
    rule + 25 mm; classification needs only rule + 0, the barrier potentials only rule + its width)."""

    def __init__(self, pack: TwinPack, rules: TwinRules, device: str | None = None,
                 refine_margin_mm: float = 5.0):
        wp.init()
        if device is None:   # MCORE_ISAAC_DEVICE, else CUDA when there is one, else CPU (CI renders of the docs)
            device = os.environ.get("MCORE_ISAAC_DEVICE") or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self.device = torch.device(device)
        self.wdev = str(self.device) if self.device.type == "cuda" else "cpu"
        self.pack, self.rules = pack, rules
        self.refine_margin = float(refine_margin_mm)
        dt = torch.float64
        dev = self.device
        # ---------------------------------------------------------------- moving models and rule tables
        self.models = pack.moving
        names = [m.name for m in self.models]
        self.model_index = {n: i for i, n in enumerate(names)}
        tmeta = [{"name": m.name, "report": m.report, "kind": m.kind, "model": m.model, "deviation": m.deviation}
                 for m in self.models]
        self.tables_np = build_rule_tables(rules, pack.static_meta, tmeta)
        self.tables_np.model_mask[self.model_index["base_link~v"]] = False   # base_link: self check only
        self.tables = _to_torch(self.tables_np, dev)
        self.M, self.S = len(self.models), len(pack.static_meta)
        # presence per tool state: [3 tools, 2 wafer, M]
        pres = np.zeros((3, 2, self.M), bool)
        for ti, tool in enumerate(TOOLS):
            for w in (0, 1):
                for i, m in enumerate(self.models):
                    if m.kind == "link":
                        pres[ti, w, i] = True
                    elif m.name.startswith("tool-"):
                        pres[ti, w, i] = m.name == f"tool-{tool}"
                    elif m.name in ("fork-neck", "fork-tines"):
                        pres[ti, w, i] = tool == "fork"
                    elif m.name == "wafer":
                        pres[ti, w, i] = tool == "fork" and bool(w)
        self.presence = torch.as_tensor(pres, device=dev)
        # ---------------------------------------------------------------- points and groups (one flat set)
        # three levels per model: groups (8 mm) -> subgroups (2 mm) -> points, concatenated over all models
        gps = [m.groups for m in self.models]
        # reverse models: vertex + edge samples of the cradle parts (bench frame), queried against the vendor link
        # meshes, so the link-to-cradle pair is bounded in both directions (surface_samples.sample_edges)
        self.rev_model = {}
        for s_i, meta in enumerate(pack.static_meta):
            if meta["cradle"]:
                rp, rr = sample_edges(pack.static_verts[s_i], pack.static_faces[s_i], EDGE_SPACING_MM)
                self.rev_model[s_i] = len(self.models) + len(self.rev_model)
                gps.append(group_points(rp, rr, 8.0))
        self.K = len(self.rev_model)
        g0, s0, p0 = [0], [0], [0]
        for gp in gps:
            g0.append(g0[-1] + gp.n_groups)
            s0.extend((gp.sub0[1:] + s0[-1]).tolist())
            p0.extend((gp.start[1:] + p0[-1]).tolist())
        cat = np.concatenate
        self.model_centre = [torch.as_tensor(m.groups.centre, dtype=dt, device=dev) for m in self.models]
        self.model_grad = [torch.as_tensor(m.groups.group_radius, dtype=dt, device=dev) for m in self.models]
        wd = self.wdev
        self.w_group_centre = wp.array(cat([g.centre for g in gps]).astype(np.float32), dtype=wp.vec3, device=wd)
        self.w_group_radius = wp.array(cat([g.group_radius for g in gps]).astype(np.float32), dtype=wp.float32,
                                       device=wd)
        self.w_sub_centre = wp.array(cat([g.sub_centre for g in gps]).astype(np.float32), dtype=wp.vec3, device=wd)
        self.w_sub_radius = wp.array(cat([g.sub_radius for g in gps]).astype(np.float32), dtype=wp.float32, device=wd)
        self.w_point_pos = wp.array(cat([g.points for g in gps]).astype(np.float32), dtype=wp.vec3, device=wd)
        self.w_point_radius = wp.array(cat([g.radius for g in gps]).astype(np.float32), dtype=wp.float32, device=wd)
        self.t_model_group0 = torch.as_tensor(np.asarray(g0, np.int64), device=dev)
        self.t_group_sub0 = torch.as_tensor(np.asarray(s0, np.int64), device=dev)
        self.t_sub_point0 = torch.as_tensor(np.asarray(p0, np.int64), device=dev)
        self.t_group_radius = torch.as_tensor(cat([g.group_radius for g in gps]), dtype=torch.float32, device=dev)
        self.t_sub_radius = torch.as_tensor(cat([g.sub_radius for g in gps]), dtype=torch.float32, device=dev)
        # ---------------------------------------------------------------- targets: static bodies + vendor links
        self._meshes = []
        lo, hi = [], []
        for v, f in zip(pack.static_verts, pack.static_faces):
            self._meshes.append(_mesh(v, f, wd))
            lo.append(v.min(0))
            hi.append(v.max(0))
        self.vendor_links = list(pack.self_meta["links"])
        vlo, vhi = [], []
        for ln in self.vendor_links:
            v, f, _dev = pack.vendor[ln]
            self._meshes.append(_mesh(v, f, wd))
            vlo.append(v.min(0))
            vhi.append(v.max(0))
        self.NT = len(self._meshes)
        self.w_target_mesh = wp.array(np.array([m.id for m in self._meshes], np.uint64), dtype=wp.uint64, device=wd)
        self.static_lo = torch.as_tensor(np.array(lo), dtype=dt, device=dev)
        self.static_hi = torch.as_tensor(np.array(hi), dtype=dt, device=dev)
        self.vendor_lo = torch.as_tensor(np.array(vlo), dtype=dt, device=dev)
        self.vendor_hi = torch.as_tensor(np.array(vhi), dtype=dt, device=dev)
        # articulated statics
        self.art_names = self.tables_np.art_names
        self.art_static = []
        for s, meta in enumerate(pack.static_meta):
            a = meta.get("articulation")
            if a:
                self.art_static.append((s, self.art_names.index(a["key"]), np.asarray(a["translate"], float),
                                        float(a["rotate_y_deg"]), np.asarray(a["pivot"], float)))
        # ---------------------------------------------------------------- self pairs
        sm = pack.self_meta
        pairs = self_pairs(sm["links"], sm["tool_bodies"], sm["mounted_on"])
        self.self_keys, s_model, s_target, s_rule, s_dev, s_tool = [], [], [], [], [], []
        for a, b, near in pairs:
            if b in self.vendor_links:          # link-link: vendor points of a, mesh of b
                mi = self.model_index[f"{a}~v"]
                ti = self.S + self.vendor_links.index(b)
            else:                               # tool body b against link a's mesh
                mi = self.model_index[b]
                ti = self.S + self.vendor_links.index(a)
            self.self_keys.append((a, b))
            s_model.append(mi)
            s_target.append(ti)
            s_rule.append(rules.self_near_rule.value if near else rules.self_rule.value)
            s_dev.append(pack.vendor[a][2] + (pack.vendor[b][2] if b in pack.vendor else self.models[mi].deviation))
            s_tool.append(b)
        self.self_model = torch.as_tensor(s_model, device=dev)
        self.self_target = torch.as_tensor(s_target, device=dev)
        # query directions: link-link pairs both ways (mesh to mesh), tool bodies one way (face samples)
        d_pair, d_model, d_target = [], [], []
        for p_i, (a, b) in enumerate(self.self_keys):
            d_pair.append(p_i)
            d_model.append(s_model[p_i])
            d_target.append(s_target[p_i])
            if b in self.vendor_links:
                d_pair.append(p_i)
                d_model.append(self.model_index[f"{b}~v"])
                d_target.append(self.S + self.vendor_links.index(a))
        self.dir_pair = torch.as_tensor(d_pair, device=dev)
        self.dir_model = torch.as_tensor(d_model, device=dev)
        self.dir_target = torch.as_tensor(d_target, device=dev)
        # vendor model -> its link index (target mesh of the reverse cradle query)
        self.vendor_of_model = torch.full((len(self.models),), -1, dtype=torch.long, device=dev)
        for i, m in enumerate(self.models):
            if m.model == "vendor":
                self.vendor_of_model[i] = self.vendor_links.index(m.report)
        self.rev_of_static = torch.full((self.S,), -1, dtype=torch.long, device=dev)
        for s_i, k_i in self.rev_model.items():
            self.rev_of_static[s_i] = k_i
        self.self_rule = torch.as_tensor(s_rule, dtype=dt, device=dev)
        self.self_dev = torch.as_tensor(s_dev, dtype=dt, device=dev)
        self.self_near = torch.as_tensor([p[2] for p in pairs], device=dev)
        # ---------------------------------------------------------------- kinematics (from mcore_orc.kinematics)
        k = pack.kin
        self.mount = torch.as_tensor(k["mount"], dtype=dt, device=dev)
        self.fixed = torch.as_tensor(k["fixed"], dtype=dt, device=dev)
        self.zsign = torch.as_tensor(k["zsign"], dtype=dt, device=dev)
        self.q_lo = torch.as_tensor(np.degrees(k["q_lo"]), dtype=dt, device=dev)
        self.q_hi = torch.as_tensor(np.degrees(k["q_hi"]), dtype=dt, device=dev)
        self.flange_z6 = float(k["flange_z6"])
        self.dz = float(k["deck_top_z"]) * 1000.0
        self.crank = float(k["fork_crank"])
        if "r_flange_paddle" not in k:
            raise ValueError("twin pack without r_flange_paddle (before MCORE-266 Step 0b): re-run export_twin_pack.py")
        # flange -> ARM-WEE paddle frame, rigid (mcore_orc.kinematics.R_FLANGE_PADDLE, MCORE-266 Step 0b)
        self.r_fp = torch.as_tensor(np.asarray(k["r_flange_paddle"], float), dtype=dt, device=dev)
        self.t_tcp = torch.as_tensor([k["t_tcp"][t] for t in TOOLS], dtype=dt, device=dev)    # [3,3] m
        self.park = torch.as_tensor(k["park_deg"], dtype=dt, device=dev)
        self.park_exit = torch.as_tensor(k["park_exit_deg"], dtype=dt, device=dev)
        fr = self.fk(self.park_exit[None] * math.pi / 180)
        self.exit_flange_mm = self.flange(fr)[0, :3, 3] * 1000.0
        # ---------------------------------------------------------------- walls, deck, band (report bodies)
        self.report_models = [i for i, m in enumerate(self.models) if m.aabb_verts is not None]
        self.report_names = [self.models[i].report for i in self.report_models]
        self.aabb = [torch.as_tensor(self.models[i].aabb_verts, dtype=dt, device=dev) for i in self.report_models]
        self.band = [torch.as_tensor(self.models[i].band_verts, dtype=dt, device=dev) for i in self.report_models]
        self.band_lo = torch.as_tensor(pack.band_box[0], dtype=dt, device=dev)
        self.band_hi = torch.as_tensor(pack.band_box[1], dtype=dt, device=dev)
        w = pack.walls
        self.walls = (float(w["x"][0]), float(w["x"][1]), float(w["y"][0]), float(w["y"][1]), float(w["roof_z"]),
                      float(w["deck_z"]))
        self.v = self.tables_np.values

    # ------------------------------------------------------------------ kinematics (copy of mcore_orc.kinematics)
    def fk(self, q_rad: torch.Tensor) -> torch.Tensor:
        """``kinematics.fk_frames``: [E,7,4,4] deck metres (base_link .. link6)."""
        E = q_rad.shape[0]
        m = self.mount.expand(E, 4, 4)
        out = [m]
        for i in range(6):
            mf = m @ self.fixed[i]
            c = torch.cos(q_rad[:, i])[:, None]
            s = (self.zsign[i] * torch.sin(q_rad[:, i]))[:, None]
            c0, c1 = mf[:, :3, 0], mf[:, :3, 1]
            n0, n1 = c0 * c + c1 * s, -c0 * s + c1 * c
            mf = torch.cat([n0[:, :, None], n1[:, :, None], mf[:, :3, 2:]], 2)
            mf = torch.cat([mf, m[:, 3:, :]], 1)
            m = mf
            out.append(m)
        return torch.stack(out, 1)

    def flange(self, fr: torch.Tensor) -> torch.Tensor:
        f = fr[:, 6].clone()
        f[:, :3, 3] = f[:, :3, 3] + f[:, :3, 2] * self.flange_z6
        return f

    def _bench_mm(self, T: torch.Tensor) -> torch.Tensor:
        T = T.clone()
        T[..., :3, 3] = T[..., :3, 3] * 1000.0
        T[..., 2, 3] = T[..., 2, 3] + self.dz
        return T

    def frames(self, scene: Scene) -> dict[str, torch.Tensor]:
        """Bench-mm 4x4 frames of every model frame name (fr0..fr6, flange, paddle) and the TCP (deck m)."""
        q = scene.q_deg * (math.pi / 180.0)
        fr = self.fk(q)
        f = self.flange(fr)
        out = {f"fr{i}": self._bench_mm(fr[:, i]) for i in range(7)}
        out["flange"] = self._bench_mm(f)
        R = f[:, :3, :3]
        tcp = (R @ self.t_tcp[scene.tool][:, :, None])[:, :, 0] + f[:, :3, 3]
        fork_tcp = (R @ self.t_tcp[0][:, None])[:, :, 0] + f[:, :3, 3]
        # the paddle frame is rigid on the flange (MCORE-266 Step 0b: it was drawn level at the TCP, as the twin did)
        mp = torch.eye(4, dtype=q.dtype, device=q.device).repeat(q.shape[0], 1, 1)
        mp[:, :3, :3] = R @ self.r_fp
        mp[:, :3, 3] = fork_tcp * 1000.0
        mp[:, 2, 3] += self.dz
        out["paddle"] = mp
        out["_fr"], out["_flange"], out["_tcp"] = fr, f, tcp
        return out

    @torch.no_grad()
    def check_in_band(self, scene: Scene) -> torch.Tensor:
        """Fast check of whether any present reported body intersects the WET-EXH shutter band."""
        E, dev = scene.q_deg.shape[0], self.device
        F = self.frames(scene)
        present = self.presence[scene.tool, scene.wafer.long()]
        in_band = torch.zeros(E, dtype=torch.bool, device=dev)
        for j, mi in enumerate(self.report_models):
            pr = present[:, mi]
            bw = _apply(F[self.models[mi].frame], self.band[j])
            inside = ((bw >= self.band_lo) & (bw <= self.band_hi)).all(-1).any(-1)
            in_band |= inside & pr
        return in_band

    def sigma_min(self, fr: torch.Tensor, tcp: torch.Tensor) -> torch.Tensor:
        """Smallest singular value of the TCP position Jacobian [m/rad] (ARM-INT study.py ``sigma_min``)."""
        cols = []
        for i in range(6):
            o = fr[:, i + 1, :3, 3]
            z = fr[:, i + 1, :3, 2] * self.zsign[i]
            cols.append(torch.cross(z, tcp - o, dim=-1))
        J = torch.stack(cols, -1)
        return torch.linalg.svdvals(J)[:, -1]

    # ------------------------------------------------------------------ the check
    @torch.no_grad()
    def evaluate(self, scene: Scene) -> ClearanceResult:
        E, M, S, dev = scene.n, self.M, self.S, self.device
        dt = torch.float64
        F = self.frames(scene)
        model_xf = torch.stack([F[m.frame] for m in self.models], 1)                  # [E,M,4,4]
        # target transforms: statics (identity / articulation) + vendor link frames
        tgt = torch.eye(4, dtype=dt, device=dev).repeat(E, self.NT, 1, 1)
        s_lo = self.static_lo.expand(E, S, 3).clone()
        s_hi = self.static_hi.expand(E, S, 3).clone()
        for s, ai, tr, rot, piv in self.art_static:
            val = scene.art_val[:, ai]
            T = torch.eye(4, dtype=dt, device=dev).repeat(E, 1, 1)
            if rot:
                ang = torch.deg2rad(rot * val)
                c, sn = torch.cos(ang), torch.sin(ang)
                T[:, 0, 0], T[:, 0, 2], T[:, 2, 0], T[:, 2, 2] = c, sn, -sn, c
                p = torch.as_tensor(piv, dtype=dt, device=dev)
                T[:, :3, 3] = p - (T[:, :3, :3] @ p)
            else:
                T[:, :3, 3] = torch.as_tensor(tr, dtype=dt, device=dev)[None] * val[:, None]
            tgt[:, s] = T
            s_lo[:, s], s_hi[:, s] = _box_xf(T, self.static_lo[s], self.static_hi[s])
        if scene.static_xf is not None:   # Phase 4 station pose DR (MCORE-266): offset applied after articulation
            tgt[:, :S] = scene.static_xf @ tgt[:, :S]
            for s in range(S):
                s_lo[:, s], s_hi[:, s] = _box_xf(tgt[:, s], self.static_lo[s], self.static_hi[s])
        for j in range(len(self.vendor_links)):
            tgt[:, S + j] = F[f"fr{j}"]
        tgt_inv = _inv_rigid(tgt)
        # model boxes from the group spheres
        m_lo = torch.empty(E, M, 3, dtype=dt, device=dev)
        m_hi = torch.empty(E, M, 3, dtype=dt, device=dev)
        for i in range(M):
            c = _apply(model_xf[:, i], self.model_centre[i])                           # [E,G,3]
            r = self.model_grad[i][None, :, None]
            m_lo[:, i], m_hi[:, i] = (c - r).amin(1), (c + r).amax(1)
        # ---------------------------------------------------------------- rules (twin selection) and the prefilter
        present = self.presence[scene.tool, scene.wafer.long()]                         # [E,M]
        q = scene.q_deg
        zone = cradle_zone(torch, q, F["_flange"][:, :3, 3] * 1000.0, self.park, self.park_exit,
                           self.exit_flange_mm, float(self.v["zone_mm"]))
        rule, cls, checked = select_rules(torch, self.tables, scene.own_mask, scene.art_val, zone,
                                          scene.absent_unit, present)
        gap = _box_gap(m_lo[:, :, None], m_hi[:, :, None], s_lo[:, None], s_hi[:, None])  # [E,M,S]
        devms = self.tables.deviation[None]
        live = checked & (rule > DISABLED)
        need = live & (gap - devms <= rule + self.refine_margin)
        # self pairs
        sp_present = present[:, self.self_model] & present[:, [self.model_index[f"{a}~v"] for a, _ in self.self_keys]]
        v_lo, v_hi = [], []
        for j in range(len(self.vendor_links)):
            lo_, hi_ = _box_xf(F[f"fr{j}"], self.vendor_lo[j], self.vendor_hi[j])
            v_lo.append(lo_)
            v_hi.append(hi_)
        v_lo, v_hi = torch.stack(v_lo, 1), torch.stack(v_hi, 1)
        tj = self.self_target - S
        sgap = _box_gap(m_lo[:, self.self_model], m_hi[:, self.self_model], v_lo[:, tj], v_hi[:, tj])
        sneed = sp_present & (sgap - self.self_dev <= self.self_rule + self.refine_margin)
        # ---------------------------------------------------------------- one kernel launch for every query
        e1, m1, s1 = need.nonzero(as_tuple=True)
        rev = (self.vendor_of_model[m1] >= 0) & (self.rev_of_static[s1] >= 0)  # link-to-cradle: reverse too
        e1r, m1r, s1r = e1[rev], m1[rev], s1[rev]
        e2, p2 = sneed.nonzero(as_tuple=True)
        # expand self pairs to their query directions
        hit = (self.dir_pair[None, :] == p2[:, None])                          # [n2, n_dir]
        q2, dq = hit.nonzero(as_tuple=True)
        e2d, p2d = e2[q2], p2[q2]
        tri_env = torch.cat([e1, e1r, e2d]).int()
        tri_model = torch.cat([m1, self.rev_of_static[s1r], self.dir_model[dq]]).int()
        tri_target = torch.cat([s1, S + self.vendor_of_model[m1r], self.dir_target[dq]]).int()
        thr = torch.cat([rule[e1, m1, s1] + devms[0, m1, s1] + self.refine_margin,
                         rule[e1r, m1r, s1r] + devms[0, m1r, s1r] + self.refine_margin,
                         self.self_rule[p2d] + self.self_dev[p2d] + self.refine_margin]).float()
        n = int(tri_env.shape[0])
        lb = torch.full((n,), 1.0e6, dtype=torch.float32, device=dev)
        ref = torch.zeros(1, dtype=torch.int64, device=dev)
        MK = M + self.K
        if n:
            lb, ref = self._query(E, MK, model_xf, tgt_inv, tri_env, tri_model, tri_target, thr)
        lb = lb.double()
        n1, n1r = int(e1.shape[0]), int(e1r.shape[0])
        flat = torch.full((E * M * S,), math.inf, dtype=dt, device=dev)
        idx = torch.cat([(e1 * M + m1) * S + s1, (e1r * M + m1r) * S + s1r])
        flat.scatter_reduce_(0, idx, lb[: n1 + n1r], reduce="amin")
        flat = flat.view(E, M, S)
        queried = torch.isfinite(flat)
        static_d = torch.where(queried, flat, gap) - devms
        bound = ~(queried & (static_d < rule + self.refine_margin))   # exact only below the refine threshold
        P = len(self.self_keys)
        sflat = torch.full((E * P,), math.inf, dtype=dt, device=dev)
        sflat.scatter_reduce_(0, e2d * P + p2d, lb[n1 + n1r:], reduce="amin")
        sflat = sflat.view(E, P)
        squeried = torch.isfinite(sflat)
        self_d = torch.where(squeried, sflat, sgap) - self.self_dev
        sbound = ~(squeried & (self_d < self.self_rule[None] + self.refine_margin))
        # ---------------------------------------------------------------- walls, deck, joints, band, sigma
        R = len(self.report_models)
        walls_d = torch.full((E, R), math.inf, dtype=dt, device=dev)
        deck_d = torch.full((E, 6), math.inf, dtype=dt, device=dev)
        in_band = torch.zeros(E, dtype=torch.bool, device=dev)
        x0, x1, y0, y1, roof, deck = self.walls
        for j, mi in enumerate(self.report_models):
            pr = present[:, mi]
            w = _apply(model_xf[:, mi], self.aabb[j])
            lo_, hi_ = w.amin(1), w.amax(1)
            vdev = float(self.pack.vendor[self.models[mi].report][2]) if self.models[mi].kind == "link" else 0.0
            dw = torch.stack([lo_[:, 0] - x0, x1 - hi_[:, 0], lo_[:, 1] - y0, y1 - hi_[:, 1], roof - hi_[:, 2]],
                             1).amin(1) - vdev   # MCORE-271: true link surface, as the twin
            walls_d[:, j] = torch.where(pr, dw, math.inf)
            m = self.models[mi]
            if m.kind == "link" and m.report != "link1":
                deck_d[:, int(m.report[-1]) - 1] = lo_[:, 2] - deck - vdev
            bw = _apply(model_xf[:, mi], self.band[j])
            inside = ((bw >= self.band_lo) & (bw <= self.band_hi)).all(-1).any(-1)
            in_band |= inside & pr
        jm = joint_margin_deg(torch, q, self.q_lo, self.q_hi)
        smin = self.sigma_min(F["_fr"], F["_tcp"])
        # ---------------------------------------------------------------- statuses and per-class margins
        st = torch.where(checked, status_of(torch, static_d, rule), 0)
        sst = status_of(torch, self_d, self.self_rule[None].expand_as(self_d))
        sst = torch.where(self.self_near[None] & (self_d > 0), 0, sst)
        sst = torch.where(sp_present, sst, 0)
        wst = status_of(torch, walls_d, torch.full_like(walls_d, self.v["arm_walls"]))
        dst = status_of(torch, deck_d, torch.full_like(deck_d, self.v["arm_deck"]))
        jst = (jm < self.v["joint_margin_deg"]).long()
        # paddle tilt with a wafer (rules.wafer_paddle_tilt_deg, owner 2026-12-19; Twin._with_tilt): amber above it
        pz = F["paddle"][:, 2, 2].clamp(-1.0, 1.0)
        tilt = torch.where(scene.tool == 0, torch.rad2deg(torch.acos(pz)), 0.0)
        tb = self.v.get("wafer_paddle_tilt_deg")
        with_wafer = (scene.tool == 0) & scene.wafer
        tst = ((tilt > tb) & with_wafer).long() if tb is not None else torch.zeros_like(jst)
        status = torch.stack([st.amax((1, 2)), sst.amax(1), wst.amax(1), dst.amax(1), jst, tst], 1).amax(1)
        cm = torch.full((E, N_CLASS), math.inf, dtype=dt, device=dev)
        marg = torch.where(live, static_d - rule, math.inf)
        for c in torch.unique(cls[live]).tolist():
            cm[:, c] = torch.where(cls == c, marg, math.inf).amin((1, 2))
        smarg = torch.where(sp_present, self_d - self.self_rule[None], math.inf)
        cm[:, int(RuleClass.SELF)] = torch.where(~self.self_near[None], smarg, math.inf).amin(1)
        cm[:, int(RuleClass.SELF_NEAR)] = torch.where(self.self_near[None], smarg, math.inf).amin(1)
        cm[:, int(RuleClass.WALLS)] = (walls_d - self.v["arm_walls"]).amin(1)
        cm[:, int(RuleClass.DECK)] = (deck_d - self.v["arm_deck"]).amin(1)
        cm[:, int(RuleClass.JOINT_MARGIN)] = jm - self.v["joint_margin_deg"]
        cm[:, int(RuleClass.SIGMA_MIN)] = smin - self.v["sigma_min"]
        if tb is not None:
            cm[:, int(RuleClass.PADDLE_TILT)] = torch.where(with_wafer, tb - tilt, math.inf)
        cm[:, int(RuleClass.SHUTTER_BAND)] = torch.where(in_band, -1.0, math.inf)
        return ClearanceResult(static_d, rule, cls, bound, self_d, self.self_rule, sp_present, sbound, walls_d,
                               deck_d, jm, in_band, smin, tilt, zone, status, cm, int(ref.sum().item()), n)

    CHUNK = 4_000_000   # items per launch (bounds the index tensors: VRAM stays < 10 GiB at 1024 envs)

    def _expand(self, tri: torch.Tensor, first: torch.Tensor, count: torch.Tensor):
        """Chunks of (triple, child index) items for parents with children ``first[i] .. first[i] + count[i]``."""
        dev = self.device
        csum = torch.cumsum(count, 0)
        if not csum.numel() or int(csum[-1]) == 0:
            return
        total = int(csum[-1])
        steps = torch.arange(1, -(-total // self.CHUNK) + 1, device=dev, dtype=torch.int64) * self.CHUNK
        cuts = torch.searchsorted(csum, steps, right=True).tolist()
        a, n = 0, int(tri.numel())
        for b in cuts:
            b = min(max(b, a + 1), n)
            if a >= n:
                return
            c = count[a:b]
            rep = torch.repeat_interleave(torch.arange(b - a, device=dev), c)
            off = torch.cumsum(c, 0) - c
            yield tri[a:b][rep], first[a:b][rep] + (torch.arange(int(c.sum()), device=dev) - off[rep])
            a = b

    def _centres(self, w, it_tri, it_c, centre, radius, radius_t):
        d0 = torch.empty(it_tri.shape[0], dtype=torch.float32, device=self.device)
        wp.launch(coarse_kernel, dim=int(it_tri.shape[0]), device=self.wdev, inputs=[
            wp.from_torch(it_tri.int().contiguous()), wp.from_torch(it_c.int().contiguous()), w["env"], w["model"],
            w["tgt"], w["xf"], w["inv"], self.w_target_mesh, w["MK"], self.NT, centre, radius, wp.from_torch(d0)])
        R = radius_t[it_c]
        return d0 - R, d0 + R

    def _query(self, E, MK, model_xf, tgt_inv, tri_env, tri_model, tri_target, thr):
        """Groups, then the subgroups of the groups that can still hold the minimum below the threshold, then the
        points of such subgroups (all in chunks of at most ``CHUNK`` items). A level is refined only where its lower
        bound is below both the threshold and the best upper bound found so far. Returns the lower bound per triple
        and the number of refined subgroups."""
        dev = self.device
        n = int(tri_env.shape[0])
        xf = torch.cat([model_xf, torch.eye(4, dtype=model_xf.dtype, device=dev).repeat(E, self.K, 1, 1)], 1)
        w = dict(xf=wp.from_torch(xf.float().reshape(-1, 4, 4).contiguous(), dtype=wp.mat44),
                 inv=wp.from_torch(tgt_inv.float().reshape(-1, 4, 4).contiguous(), dtype=wp.mat44),
                 env=wp.from_torch(tri_env.contiguous()), model=wp.from_torch(tri_model.contiguous()),
                 tgt=wp.from_torch(tri_target.contiguous()), MK=MK)
        lb = torch.full((n,), 1.0e6, dtype=torch.float32, device=dev)
        ub = torch.full((n,), 1.0e6, dtype=torch.float32, device=dev)
        m = tri_model.long()
        g0 = self.t_model_group0[m]
        groups = []
        for it_tri, it_g in self._expand(torch.arange(n, device=dev), g0, self.t_model_group0[m + 1] - g0):
            lo_, hi_ = self._centres(w, it_tri, it_g, self.w_group_centre, self.w_group_radius, self.t_group_radius)
            ub.scatter_reduce_(0, it_tri, hi_, reduce="amin")
            groups.append((it_tri, it_g, lo_))
        subs = []
        for it_tri, it_g, lo_ in groups:
            ref = lo_ < torch.minimum(thr[it_tri], ub[it_tri])
            lb.scatter_reduce_(0, it_tri[~ref], lo_[~ref], reduce="amin")
            rt, rg = it_tri[ref], it_g[ref]
            if not rt.numel():
                continue
            s0 = self.t_group_sub0[rg]
            for st, sk in self._expand(rt, s0, self.t_group_sub0[rg + 1] - s0):
                lo2, hi2 = self._centres(w, st, sk, self.w_sub_centre, self.w_sub_radius, self.t_sub_radius)
                ub.scatter_reduce_(0, st, hi2, reduce="amin")
                subs.append((st, sk, lo2))
        del groups
        refined = 0
        for st, sk, lo2 in subs:
            ref = lo2 < torch.minimum(thr[st], ub[st])
            lb.scatter_reduce_(0, st[~ref], lo2[~ref], reduce="amin")
            rt, rk = st[ref], sk[ref]
            refined += int(rt.numel())
            if not rt.numel():
                continue
            p0 = self.t_sub_point0[rk]
            for ft, fp in self._expand(rt, p0, self.t_sub_point0[rk + 1] - p0):
                wp.launch(fine_kernel, dim=int(ft.shape[0]), device=self.wdev, inputs=[
                    wp.from_torch(ft.int().contiguous()), wp.from_torch(fp.int().contiguous()), w["env"],
                    w["model"], w["tgt"], w["xf"], w["inv"], self.w_target_mesh, MK, self.NT, self.w_point_pos,
                    self.w_point_radius, wp.from_torch(lb)])
        return lb, torch.tensor([refined], device=dev)

    # ------------------------------------------------------------------ scenes
    def scene(self, states: list[dict[str, Any]]) -> Scene:
        """Scene from state dicts: ``q_deg``, ``tool`` (fork | none | docking), ``wafer``, ``own_station`` (name, list
        or None), ``articulations`` {key: value}, ``absent`` [units]."""
        t = self.tables_np
        E = len(states)
        own = np.zeros((E, len(t.station_names)), bool)
        art = np.zeros((E, max(1, len(t.art_names))))
        absent = np.zeros((E, len(t.unit_names)), bool)
        for i, s in enumerate(states):
            o = s.get("own_station")
            for name in ([o] if isinstance(o, str) else (o or [])):
                if name in t.station_names:
                    own[i, t.station_names.index(name)] = True
            for k, v in (s.get("articulations") or {}).items():
                if k in t.art_names:
                    art[i, t.art_names.index(k)] = float(v)
            for u in s.get("absent") or []:
                if u in t.unit_names:
                    absent[i, t.unit_names.index(u)] = True
        d = self.device
        return Scene(torch.as_tensor(np.array([s["q_deg"] for s in states], float), device=d),
                     torch.as_tensor([TOOLS.index(s.get("tool") or "none") for s in states], device=d),
                     torch.as_tensor([bool(s.get("wafer")) for s in states], device=d),
                     torch.as_tensor(own, device=d), torch.as_tensor(art[:, :len(t.art_names)], device=d),
                     torch.as_tensor(absent, device=d))

    def pair_results(self, res: ClearanceResult, e: int) -> dict[tuple[str, str], dict[str, Any]]:
        """Per pair of env ``e`` in the twin's keys: (a, static key) and (a, "SELF:" + b), with walls and deck."""
        out: dict[tuple[str, str], dict[str, Any]] = {}
        chk = res.static_rule[e] > -math.inf
        for m, s in chk.nonzero().tolist():
            key = (self.models[m].report, self.tables_np.static_keys[s])
            d = float(res.static_d[e, m, s])
            if key in out and out[key]["d"] <= d:     # link: spheres and vendor mesh, the smaller (as the twin)
                continue
            out[key] = {"d": d, "rule": float(res.static_rule[e, m, s]),
                        "cls": int(res.static_cls[e, m, s]), "bound": bool(res.static_bound[e, m, s])}
        for p in res.self_present[e].nonzero().flatten().tolist():
            a, b = self.self_keys[p]
            near = bool(self.self_near[p])
            out[(a, f"SELF:{b}")] = {"d": float(res.self_d[e, p]), "rule": float(self.self_rule[p]),
                                     "cls": int(RuleClass.SELF_NEAR if near else RuleClass.SELF),
                                     "bound": bool(res.self_bound[e, p]), "near": near}
        for j, name in enumerate(self.report_names):
            if math.isfinite(float(res.walls_d[e, j])):
                out[(name, "walls")] = {"d": float(res.walls_d[e, j]), "rule": self.v["arm_walls"],
                                        "cls": int(RuleClass.WALLS), "bound": False}
        for i in range(6):
            if math.isfinite(float(res.deck_d[e, i])):
                out[(f"link{i + 1}", "deck")] = {"d": float(res.deck_d[e, i]), "rule": self.v["arm_deck"],
                                                 "cls": int(RuleClass.DECK), "bound": False}
        return out


# ---------------------------------------------------------------------- helpers
def _mesh(v: np.ndarray, f: np.ndarray, device: str) -> wp.Mesh:
    return wp.Mesh(points=wp.array(np.asarray(v, np.float32), dtype=wp.vec3, device=device),
                   indices=wp.array(np.asarray(f, np.int32).reshape(-1), dtype=wp.int32, device=device),
                   support_winding_number=True)


def _apply(T: torch.Tensor, p: torch.Tensor) -> torch.Tensor:
    """T [E,4,4] applied to local points p [N,3] -> [E,N,3]."""
    return torch.einsum("eij,nj->eni", T[:, :3, :3], p) + T[:, None, :3, 3]


def _inv_rigid(T: torch.Tensor) -> torch.Tensor:
    R = T[..., :3, :3].transpose(-1, -2)
    out = torch.zeros_like(T)
    out[..., :3, :3] = R
    out[..., :3, 3] = -(R @ T[..., :3, 3:])[..., 0]
    out[..., 3, 3] = 1.0
    return out


def _box_xf(T: torch.Tensor, lo: torch.Tensor, hi: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Box of the 8 transformed corners of [lo, hi] (a superset of the transformed body's box)."""
    c = torch.stack([torch.stack([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    w = _apply(T, c)
    return w.amin(1), w.amax(1)


def _box_gap(alo, ahi, blo, bhi) -> torch.Tensor:
    d = torch.clamp(torch.maximum(blo - ahi, alo - bhi), min=0.0)
    return torch.sqrt((d * d).sum(-1))


def _to_torch(t: Any, device: torch.device) -> Any:
    """RuleTables with every numpy array as a torch tensor on ``device``."""
    import copy

    out = copy.copy(t)
    for k, v in vars(t).items():
        if isinstance(v, np.ndarray):
            setattr(out, k, torch.as_tensor(v, device=device))
    return out


CRADLE = CradleZone
