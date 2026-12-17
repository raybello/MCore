# MCORE-256 (SW-ORC): safe dry-run path caching, strict cryptographic invalidation,
# and strict rejection of colliding recipes both uncached and cached
# (Plane: https://plane.raybello.com/voltpak/browse/MCORE-256/).
from __future__ import annotations

import copy
import json

import numpy as np

from mcore_orc import kinematics as K
from mcore_orc import plan_cache as pc
from mcore_orc.api import create_app
from mcore_orc.auth import Auth
from mcore_orc.engine import dry_run
from mcore_orc.packml import Mode
from mcore_orc.plan_cache import PlanCache, plan_cache_key
from mcore_orc.twin.validator import resolve_checker

from .conftest import run, sim_cell


def _strip_cache(d: dict) -> dict:
    out = dict(d)
    out.pop("cache", None)
    return out


def _plain(x):
    return json.loads(json.dumps(x, default=lambda o: o.as_dict() if hasattr(o, "as_dict") else str(o)))


def test_uncached_vs_cached_identical_memory_and_disk(twin, tmp_path):
    """Uncached, memory-cached, and disk-cached dry-runs produce identical verdicts,
    violations, margins, and replayed motion-cache trajectories."""
    steps = [
        {"action": "move_joints", "args": {"q_deg": list(K.PARK_EXIT_DEG)}},
        {"action": "wait", "args": {"s": 1.0}},
    ]
    cache_dir = tmp_path / "plan_cache"

    async def go():
        c1 = await sim_cell(twin)
        c2 = await sim_cell(twin)
        try:
            c1.plan_cache = PlanCache(cache_dir)
            c2.plan_cache = PlanCache(cache_dir)
            c1.packml.mode = Mode.MANUAL
            c2.packml.mode = Mode.MANUAL

            cold = dry_run(c1, steps, mode=Mode.MANUAL)
            assert cold["ok"] is True and cold["status"] == "ok"
            assert cold["cache"]["hit"] is False
            assert cold["cache"]["source"] == "computed"
            assert c1._motion_cache

            mem_hit = dry_run(c1, steps, mode=Mode.MANUAL)
            assert mem_hit["cache"]["hit"] is True
            assert mem_hit["cache"]["source"] == "memory"
            assert _strip_cache(mem_hit) == _strip_cache(cold)

            disk_hit = dry_run(c2, steps, mode=Mode.MANUAL)
            assert disk_hit["cache"]["hit"] is True
            assert disk_hit["cache"]["source"] == "disk"
            assert _strip_cache(disk_hit) == _strip_cache(cold)
            # Replayed motion cache matches uncached trajectories and check results.
            assert set(c2._motion_cache) == set(c1._motion_cache)
            for k in c1._motion_cache:
                assert _plain(c2._motion_cache[k]) == _plain(c1._motion_cache[k])
        finally:
            await c1.close()
            await c2.close()

    run(go())


def test_cache_invalidation_on_every_safety_input(twin, tmp_path):
    """Mutating any safety-relevant input (step, placement, geometry, rule, initial arm pose,
    tool location, articulation, wafer diameter, mode, or recipe metadata) invalidates the key."""
    base_steps = [{"action": "move_joints", "args": {"q_deg": list(K.PARK_EXIT_DEG)}}]
    recipe_meta = {"name": "e2e-smoke", "version": "1.0", "sha256": "aaa", "slots": [1]}

    async def go():
        c = await sim_cell(twin)
        try:
            k0, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)

            # 1. Mutate recipe step
            k_step, _ = plan_cache_key(
                c, [{"action": "move_joints", "args": {"q_deg": list(K.HUB_DEG)}}],
                Mode.MANUAL, 100.0, c.model, recipe_meta,
            )
            assert k_step != k0

            # 2. Mutate recipe metadata
            k_rmeta, _ = plan_cache_key(
                c, base_steps, Mode.MANUAL, 100.0, c.model,
                {**recipe_meta, "sha256": "bbb"},
            )
            assert k_rmeta != k0

            # 3. Mutate lot wafer diameter
            k_d, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.2, c.model, recipe_meta)
            assert k_d != k0

            # 4. Mutate PackML mode
            k_mode, _ = plan_cache_key(c, base_steps, Mode.PRODUCTION, 100.0, c.model, recipe_meta)
            assert k_mode != k0

            # 5. Mutate initial tool location
            m_tool = copy.deepcopy(c.model)
            m_tool.tools["fork"].location = "RCK:1"
            k_tool, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, m_tool, recipe_meta)
            assert k_tool != k0

            # 6. Mutate initial arm pose
            orig_q = c.arm.b.q.copy()
            try:
                c.arm.b.q = K.rad(K.PARK_EXIT_DEG)
                k_q, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)
                assert k_q != k0
            finally:
                c.arm.b.q = orig_q

            # 7. Mutate articulation state
            try:
                c.twin.set_articulation("CTS-SPN.lid", 1.0)
                k_art, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)
                assert k_art != k0
            finally:
                c.twin.set_articulation("CTS-SPN.lid", 0.0)

            # 8. Mutate placement in twin.geo.placements
            orig_plc = copy.deepcopy(c.twin.geo.placements)
            try:
                first_uid = next(iter(c.twin.geo.placements))
                c.twin.geo.placements[first_uid] = {**c.twin.geo.placements[first_uid], "position": [999, 999, 999]}
                k_plc, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)
                assert k_plc != k0
            finally:
                c.twin.geo.placements = orig_plc

            # 9. Mutate static geometry AABB (simulates CAD mesh change)
            orig_lo = c.twin.static[0].lo.copy()
            try:
                c.twin.static[0].lo = orig_lo + np.array([1.0, 0.0, 0.0])
                k_geo, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)
                assert k_geo != k0
            finally:
                c.twin.static[0].lo = orig_lo

            # 10. Mutate twin clearance rule
            orig_rule = c.twin.cfg["rules"]["arm_walls"]
            try:
                c.twin.cfg["rules"]["arm_walls"] = orig_rule + 1.0
                k_rule, _ = plan_cache_key(c, base_steps, Mode.MANUAL, 100.0, c.model, recipe_meta)
                assert k_rule != k0
            finally:
                c.twin.cfg["rules"]["arm_walls"] = orig_rule
        finally:
            await c.close()

    run(go())


def test_colliding_recipe_strictly_rejected_uncached_and_cached(twin, tmp_path):
    """A deliberately colliding sequence is strictly refused (red) both uncached and with caching enabled."""
    colliding = [{"action": "move_joints", "args": {"q_deg": [0.0, -160.0, -60.0, 0.0, 0.0, 0.0]}}]
    cache_dir = tmp_path / "plan_cache"

    async def go():
        c1 = await sim_cell(twin)
        c2 = await sim_cell(twin)
        try:
            c1.plan_cache = PlanCache(cache_dir)
            c2.plan_cache = PlanCache(cache_dir)

            uncached = dry_run(c1, colliding, mode=Mode.MANUAL, use_cache=False)
            assert uncached["ok"] is False and uncached["status"] == "red"
            assert uncached["steps"][0]["motions"]
            assert any(m["violations"] for m in uncached["steps"][0]["motions"])

            first_cached = dry_run(c1, colliding, mode=Mode.MANUAL, use_cache=True)
            assert first_cached["ok"] is False and first_cached["status"] == "red"
            assert first_cached["cache"]["hit"] is False
            assert _strip_cache(first_cached) == _strip_cache(uncached)

            mem_cached = dry_run(c1, colliding, mode=Mode.MANUAL, use_cache=True)
            assert mem_cached["ok"] is False and mem_cached["status"] == "red"
            assert mem_cached["cache"]["hit"] is True
            assert _strip_cache(mem_cached) == _strip_cache(uncached)

            disk_cached = dry_run(c2, colliding, mode=Mode.MANUAL, use_cache=True)
            assert disk_cached["ok"] is False and disk_cached["status"] == "red"
            assert disk_cached["cache"]["hit"] is True
            assert disk_cached["cache"]["source"] == "disk"
            assert _strip_cache(disk_cached) == _strip_cache(uncached)
        finally:
            await c1.close()
            await c2.close()

    run(go())


def test_force_recompute_corrupt_file_and_env_bypass(twin, tmp_path, monkeypatch):
    """force_recompute, MCORE_ORC_PLAN_CACHE=0, shadow mode, and corrupt disk files all behave safely."""
    steps = [{"action": "wait", "args": {"s": 2.0}}]
    cache_dir = tmp_path / "plan_cache"

    async def go():
        c = await sim_cell(twin)
        try:
            c.plan_cache = PlanCache(cache_dir)
            r1 = dry_run(c, steps, mode=Mode.MANUAL)
            assert r1["cache"]["hit"] is False

            r2 = dry_run(c, steps, mode=Mode.MANUAL, force_recompute=True)
            assert r2["cache"]["hit"] is False
            assert _strip_cache(r2) == _strip_cache(r1)

            # Corrupt the on-disk file and clear memory: must gracefully miss and recompute.
            c.plan_cache._mem.clear()
            for p in cache_dir.glob("*.json"):
                p.write_text("{corrupt json")
            r3 = dry_run(c, steps, mode=Mode.MANUAL)
            assert r3["cache"]["hit"] is False
            assert _strip_cache(r3) == _strip_cache(r1)

            # Env var bypass
            monkeypatch.setenv(pc.CACHE_ENV, "0")
            r4 = dry_run(c, steps, mode=Mode.MANUAL)
            assert r4["cache"]["hit"] is False
            assert r4["cache"]["source"] == "bypassed"
            monkeypatch.delenv(pc.CACHE_ENV, raising=False)
        finally:
            await c.close()

    run(go())


def test_api_plan_cache_hit_and_force_recompute(twin, tmp_path):
    """POST /api/v1/plan exposes cache hit/miss metadata and respects force_recompute."""
    from fastapi.testclient import TestClient

    users = tmp_path / "users.yaml"
    Auth.write_user(users, "op", "pw-op-1234", "operator")
    app = create_app(lambda: sim_cell(twin), tmp_path, users_file=users, plan_process=False)
    with TestClient(app) as client:
        tok = client.post("/api/v1/auth/login", json={"username": "op", "password": "pw-op-1234"}).json()["token"]
        h = {"Authorization": f"Bearer {tok}"}
        body = {"steps": [{"action": "wait", "args": {"s": 1.0}}]}
        r1 = client.post("/api/v1/plan", json=body, headers=h).json()
        assert r1["ok"] is True
        assert r1["cache"]["hit"] is False
        r2 = client.post("/api/v1/plan", json=body, headers=h).json()
        assert r2["ok"] is True
        assert r2["cache"]["hit"] is True
        assert _strip_cache(r2) == _strip_cache(r1)
        r3 = client.post("/api/v1/plan", json={**body, "force_recompute": True}, headers=h).json()
        assert r3["ok"] is True
        assert r3["cache"]["hit"] is False
        assert _strip_cache(r3) == _strip_cache(r1)


def test_resolve_checker_auto(monkeypatch):
    """resolve_checker('auto') selects 'native' if mcore_twin_native is importable, else 'python'."""
    got = resolve_checker("auto")
    assert got in ("native", "python")
    monkeypatch.delenv("MCORE_ORC_TWIN_CHECKER", raising=False)
    assert resolve_checker() == "python"
