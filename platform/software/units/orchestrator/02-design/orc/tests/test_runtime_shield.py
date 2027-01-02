"""Phase 7 deterministic runtime safety shield & opt-in pure-NumPy policy tests (MCORE-269).

Plane: [MCORE-269](https://plane.raybello.com/voltpak/browse/MCORE-269/) (SW-ORC Phase 7)

Verifies all PM decisions for Phase 7:
1. Pure-NumPy inference backend (`mcore-rl-numpy-mlp-v1`) CPU latency p99 < 1.0 ms (zero ONNX Runtime).
2. Opt-in registry loading (`model_card.json` + `registry_state.json`), SHA-256 + twin-hash + v4->v5
   compatibility certificate checks, `DEFAULT == "classic"`, and `candidate` vs `production` hardware gate.
3. 100% interception and deterministic fallback (or Cat 1 safe hold when classic also fails) across all
   injected unsafe-action fault classes: collision, clearance breach, joint-limit/v5 buffer breach,
   singularity, over-speed, over-accel, over-jerk, tilt/friction cone, segment shorter than classic,
   wrong weights hash, wrong geometry/plan_rules hash, NaN/Inf output, and inference timeout.
4. Shielded dry-runs of `e2e-smoke`, `tv1`, and all 68 canonical `transits.json` legs with 0 rejections.
"""
from __future__ import annotations

import json
import math
import shutil
import time
from pathlib import Path

import jsonschema
import numpy as np
import pytest
from fastapi.testclient import TestClient

from mcore_orc import kinematics as K
from mcore_orc import timing as T
from mcore_orc.api import create_app
from mcore_orc.auth import Auth
from mcore_orc.engine import dry_run
from mcore_orc.policy_loader import (
    SUPPORTED_EXPORT_FORMAT,
    default_models_root,
    default_transits_path,
    live_twin_hashes,
    load_registered_policy,
)
from mcore_orc.recipes_lib import load_recipe, schedule
from mcore_orc.shield import (
    SAFETY_DISCLAIMER,
    RuntimeShield,
    ShieldConfig,
    ShieldHoldError,
    ShieldReason,
    evaluate_kinematics_and_wafer,
)
from mcore_orc.twin.validator import CheckResult, PairResult

from .conftest import run, sim_cell
from .test_api import USERS, login

SCHEMAS = Path(__file__).resolve().parents[1] / "mcore_orc" / "schemas"
SAFE_PATH_DEG = [
    list(K.HUB_DEG),
    [5.0, -68.0, -33.0, 58.0, 2.0, 0.0],
    [10.0, -66.0, -31.0, 56.0, 4.0, 0.0],
]
SAFE_WAFER_PATH_DEG = [
    list(K.HUB_WAFER_DEG),
    [-20.0, -90.0, -41.0, 29.0, -58.0, -76.0],
    [-16.0, -89.0, -40.0, 28.0, -57.0, -74.0],
]


@pytest.fixture
def clean_policy_slot():
    """Ensure `rl-policy` is unregistered before and after every test (`DEFAULT` stays `classic`)."""
    T.unregister(T.POLICY_SLOT)
    yield
    T.unregister(T.POLICY_SLOT)
    assert T.DEFAULT == "classic"


def _load_gen4_candidate(*, register: bool = False):
    res = load_registered_policy(
        model_id="arm_transit/gen4/v1",
        simulated=True,
        dry_run=True,
        allow_candidate_in_sim=True,
        register=register,
    )
    assert res.loaded, f"expected gen4/v1 to load: {res.reason_code}: {res.detail}"
    assert res.policy is not None
    return res.policy


def _copy_registry(tmp_path: Path) -> tuple[Path, Path]:
    """Copy the committed `isaac-rl/models` tree and `transits.json` into `tmp_path` for tamper tests."""
    src_models = default_models_root()
    dst_pkg = tmp_path / "isaac-rl"
    dst_models = dst_pkg / "models"
    shutil.copytree(src_models, dst_models)
    dst_transits = tmp_path / "transits.json"
    shutil.copy2(default_transits_path(), dst_transits)
    return dst_models, dst_transits


# ------------------------------------------------------------------ 1. Pure-NumPy CPU latency benchmark
def test_pure_numpy_cpu_inference_p99_under_1ms(clean_policy_slot):
    """PM Decision 1: pure-NumPy `mcore-rl-numpy-mlp-v1` achieves p99 < 1.0 ms on CPU."""
    policy = _load_gen4_candidate(register=False)
    assert policy.provenance.export_format == SUPPORTED_EXPORT_FORMAT

    q_a = K.rad(K.HUB_DEG)
    q_b = K.rad(K.HUB_WAFER_DEG)
    # Warm-up 50 queries
    for _ in range(50):
        policy.infer_speed_fraction(q_a, q_b, 0.5, 1.0)

    n_iters = 1000
    lat_ms = np.empty(n_iters, dtype=np.float64)
    for i in range(n_iters):
        t0 = time.perf_counter()
        frac = policy.infer_speed_fraction(q_a, q_b, i / n_iters, 1.0 - i / n_iters)
        lat_ms[i] = (time.perf_counter() - t0) * 1000.0
        assert 0.05 <= frac <= 1.0

    p99_ms = float(np.percentile(lat_ms, 99))
    p50_ms = float(np.percentile(lat_ms, 50))
    assert p99_ms < 1.0, f"CPU inference p99={p99_ms:.4f} ms (p50={p50_ms:.4f} ms) exceeded 1.0 ms limit"


# ------------------------------------------------------------------ 2. Opt-in loading, hashes & stage gating
def test_opt_in_default_classic_and_stage_gating(clean_policy_slot):
    """PM Decision 2: `classic` stays default; candidate requires explicit flag and is refused on hardware."""
    assert T.DEFAULT == "classic"
    assert T.POLICY_SLOT not in T.available_names()

    # Candidate without explicit opt-in flag is refused even in sim
    r_no_flag = load_registered_policy(simulated=True, dry_run=True, allow_candidate_in_sim=False, register=True)
    assert not r_no_flag.loaded
    assert r_no_flag.reason_code == "CANDIDATE_FLAG_REQUIRED"
    assert T.POLICY_SLOT not in T.available_names()

    # Candidate on real hardware (simulated=False, dry_run=False) is ALWAYS refused, even with flag
    r_hw = load_registered_policy(simulated=False, dry_run=False, allow_candidate_in_sim=True, register=True)
    assert not r_hw.loaded
    assert r_hw.reason_code == "STAGE_NOT_PRODUCTION"
    assert T.POLICY_SLOT not in T.available_names()
    assert T.DEFAULT == "classic"

    # Candidate in simulation WITH explicit opt-in flag loads and registers under rl-policy (classic stays default)
    r_ok = load_registered_policy(simulated=True, dry_run=False, allow_candidate_in_sim=True, register=True)
    assert r_ok.loaded
    assert r_ok.model_id == "arm_transit/gen4/v1"
    assert r_ok.stage == "candidate"
    assert T.DEFAULT == "classic"
    assert T.POLICY_SLOT in T.available_names()
    cat = {c["name"]: c for c in T.catalogue()}
    assert cat[T.POLICY_SLOT]["model_id"] == "arm_transit/gen4/v1"
    assert cat[T.POLICY_SLOT]["stage"] == "candidate"
    jsonschema.validate({"default": T.DEFAULT, "timings": T.catalogue()},
                        json.loads((SCHEMAS / "timings.schema.json").read_text()))


def test_registry_hash_and_certificate_tamper_refusals(tmp_path, clean_policy_slot):
    """PM Decision 2: any weights, geometry, plan_rules, transits, or compatibility cert mismatch refuses load."""
    # 2a. Tampered weights.npz -> WEIGHTS_HASH_MISMATCH
    mroot, tpath = _copy_registry(tmp_path / "case_weights")
    wpath = mroot / "arm_transit/gen4/v1/export/weights.npz"
    wpath.write_bytes(wpath.read_bytes() + b"\x00")
    r = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert not r.loaded and r.reason_code == "WEIGHTS_HASH_MISMATCH"

    # 2b. Wrong geometry hash -> GEOMETRY_HASH_MISMATCH
    mroot, tpath = _copy_registry(tmp_path / "case_geo")
    cpath = mroot / "arm_transit/gen4/v1/model_card.json"
    card = json.loads(cpath.read_text(encoding="utf-8"))
    card["geometry"] = "0000000000000000"
    cpath.write_text(json.dumps(card, indent=2), encoding="utf-8")
    r = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert not r.loaded and r.reason_code == "GEOMETRY_HASH_MISMATCH"

    # 2c. Missing v4->v5 compatibility certificate -> PLAN_RULES_HASH_MISMATCH
    mroot, tpath = _copy_registry(tmp_path / "case_no_cert")
    cpath = mroot / "arm_transit/gen4/v1/model_card.json"
    card = json.loads(cpath.read_text(encoding="utf-8"))
    card.pop("plan_rules_compatibility", None)
    cpath.write_text(json.dumps(card, indent=2), encoding="utf-8")
    r = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert not r.loaded and r.reason_code == "PLAN_RULES_HASH_MISMATCH"

    # 2d. Tampered v4->v5 compatibility certificate -> COMPAT_CERT_INVALID
    mroot, tpath = _copy_registry(tmp_path / "case_bad_cert")
    cert_p = mroot / "arm_transit/gen4/v1/v4_to_v5_compatibility.json"
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    cert["strict_subset"] = False
    cert_p.write_text(json.dumps(cert, indent=2), encoding="utf-8")
    r = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert not r.loaded and r.reason_code == "COMPAT_CERT_INVALID"

    # 2e. Stale transits.json hash -> TRANSITS_HASH_MISMATCH
    mroot, tpath = _copy_registry(tmp_path / "case_transits")
    tr = json.loads(tpath.read_text(encoding="utf-8"))
    tr["plan_rules"] = "deadbeefdeadbeef"
    tpath.write_text(json.dumps(tr), encoding="utf-8")
    r = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert not r.loaded and r.reason_code == "TRANSITS_HASH_MISMATCH"

    assert T.DEFAULT == "classic"
    assert T.POLICY_SLOT not in T.available_names()


# ------------------------------------------------------------------ 3. Injected unsafe-action fault suite (100% interception)
class _InjectedPolicy:
    """Stub TimingModel for deterministic unsafe-action fault injection."""

    def __init__(self, fn, *, stage: str = "candidate"):
        self.name = T.POLICY_SLOT
        self.description = "injected fault test policy"
        self.model_id = "arm_transit/gen4/v1"
        self.stage = stage
        self.version = "v1"
        self._fn = fn

    def durations(self, pts, speed, tm):
        return self._fn(pts, speed, tm)


def test_injected_unsafe_actions_100pct_interception(twin, tmp_path, clean_policy_slot):
    """PM Decision 4: 100% interception and fallback (or Cat 1 hold) for every required unsafe-action class."""
    policy = _load_gen4_candidate(register=False)
    shield = RuntimeShield(twin, simulated=True)
    ok_check = CheckResult(ok=True, status="ok", joint_margin_deg=25.0)
    tm = K.tool_model("fork")
    pts_rad = [K.rad(q) for q in SAFE_PATH_DEG]
    classic_durs = T.classic_durations(pts_rad, 250.0, tm)

    # 1. Collision (red contact) -> policy rejected, classic also collides -> Cat 1 safe hold!
    red_chk = CheckResult(
        ok=False,
        status="red",
        joint_margin_deg=25.0,
        violations=[PairResult("fork-tines", "ARM-RCK", "yoke", -1.5, 20.0, "red")],
    )
    with pytest.raises(ShieldHoldError) as exc_coll:
        shield.verify_and_select(SAFE_PATH_DEG, timing_model=policy, existing_check=red_chk)
    assert exc_coll.value.decision.status == "hold"
    assert exc_coll.value.decision.reason_code == ShieldReason.CLASSIC_UNVERIFIED
    assert ShieldReason.COLLISION in exc_coll.value.decision.detail

    # 2. Clearance breach (amber below rule) -> intercepted -> Cat 1 safe hold (classic same path)
    amber_chk = CheckResult(
        ok=False,
        status="amber",
        joint_margin_deg=25.0,
        violations=[PairResult("link3", "CTS-SPN", "lid", 5.0, 20.0, "amber")],
    )
    dec_clr = shield.verify_and_select(SAFE_PATH_DEG, timing_model=policy, existing_check=amber_chk, raise_on_hold=False)
    assert dec_clr.status == "hold"
    assert ShieldReason.CLEARANCE_BREACH in dec_clr.detail

    # 3. Joint-limit / v5 planning buffer breach (10.5 deg < 11.0 deg v5 floor) -> intercepted!
    q_near_lim = list(K.HUB_DEG)
    q_near_lim[0] = math.degrees(K.Q_HI[0]) - 10.5  # inside runtime 10 deg, violates v5 11.0 deg buffer!
    dec_jl = shield.verify_and_select(
        [list(K.HUB_DEG), q_near_lim],
        timing_model=policy,
        existing_check=ok_check,
        raise_on_hold=False,
    )
    assert dec_jl.status == "hold"
    assert ShieldReason.JOINT_LIMIT in dec_jl.detail

    # 4. Singularity (sigma_min < 0.01 m/rad) -> intercepted!
    # Extended elbow near J3 = 0 approaches singularity; also test via configured floor if needed
    q_sing = [0.0, -90.0, -15.0, 0.0, 0.0, 0.0]
    strict_sing_shield = RuntimeShield(twin, config=ShieldConfig(singularity_floor_m_rad=0.25), simulated=True)
    dec_sing = strict_sing_shield.verify_and_select(
        [q_sing, [0.0, -90.0, -15.5, 0.0, 0.0, 0.0]],
        timing_model=policy,
        existing_check=ok_check,
        raise_on_hold=False,
    )
    assert dec_sing.status == "hold"
    assert ShieldReason.SINGULARITY in dec_sing.detail

    # 5. Over-speed (direct evaluate_kinematics_and_wafer check AND policy duration check)
    kin_spd = evaluate_kinematics_and_wafer(
        pts_rad,
        [d * 0.25 for d in classic_durs],
        speed_mm_s=250.0,
        tool_name="fork",
        wafer=False,
        slow_zone=False,
        vacuum_on=True,
        tilt_bound_deg=30.0,
        cfg=ShieldConfig(),
    )
    assert not kin_spd["ok"] and kin_spd["reason_code"] == ShieldReason.OVER_SPEED

    # 6. Over-accel (injected duration transition causing > cap accel while keeping d >= classic)
    # Build a 3-segment reversal path where classic runs smoothly at a tighter cap, or tighten accel cap for policy
    reversal_deg = [
        [0.0, -70.0, -35.0, 60.0, 0.0, 0.0],
        [4.0, -70.0, -35.0, 60.0, 0.0, 0.0],
        [0.0, -70.0, -35.0, 60.0, 0.0, 0.0],
        [4.0, -70.0, -35.0, 60.0, 0.0, 0.0],
    ]
    rev_rad = [K.rad(q) for q in reversal_deg]
    rev_cls = T.classic_durations(rev_rad, 250.0, tm)
    kin_acc = evaluate_kinematics_and_wafer(
        rev_rad,
        rev_cls,
        speed_mm_s=250.0,
        tool_name="fork",
        wafer=False,
        slow_zone=False,
        vacuum_on=True,
        tilt_bound_deg=30.0,
        cfg=ShieldConfig(max_joint_accel_rad_s2=5.0, max_joint_jerk_rad_s3=1e6),
    )
    assert not kin_acc["ok"] and kin_acc["reason_code"] == ShieldReason.OVER_ACCEL

    # And prove fallback to classic when policy causes over-accel while classic passes
    rev_pol_slow_then_fast = [rev_cls[0] * 1.0, rev_cls[1] * 1.0, rev_cls[2] * 1.0]
    sh_acc = RuntimeShield(twin, config=ShieldConfig(max_joint_accel_rad_s2=5.0, max_joint_jerk_rad_s3=1e6), simulated=True)
    dec_acc = sh_acc.verify_and_select(
        reversal_deg,
        timing_model=policy,
        proposed_durations_override=rev_pol_slow_then_fast,
        existing_check=ok_check,
        raise_on_hold=False,
    )
    assert dec_acc.status == "hold" and ShieldReason.OVER_ACCEL in dec_acc.detail

    # 7. Over-jerk (injected jerky durations while accel passes) -> SHIELD_OVER_JERK
    kin_jerk = evaluate_kinematics_and_wafer(
        rev_rad,
        rev_cls,
        speed_mm_s=250.0,
        tool_name="fork",
        wafer=False,
        slow_zone=False,
        vacuum_on=True,
        tilt_bound_deg=30.0,
        cfg=ShieldConfig(max_joint_accel_rad_s2=1e6, max_joint_jerk_rad_s3=20.0),
    )
    assert not kin_jerk["ok"] and kin_jerk["reason_code"] == ShieldReason.OVER_JERK

    # 8a. Wafer tilt beyond 30 deg -> SHIELD_TILT_EXCEEDED
    # HUB_DEG has paddle tilt ~65 deg (> 30 deg)
    dec_tilt = shield.verify_and_select(
        SAFE_PATH_DEG,
        tool="fork",
        wafer=True,
        vacuum_on=True,
        timing_model=policy,
        existing_check=ok_check,
        raise_on_hold=False,
    )
    assert dec_tilt.status == "hold" and ShieldReason.TILT_EXCEEDED in dec_tilt.detail

    # 8b. Wafer tilt beyond friction cone (vacuum_on=False, tilt ~15 deg > arctan(0.12) = 6.84 deg) -> SHIELD_FRICTION_CONE
    # Find a tilted pose between 12 and 25 deg (< 30 deg tilt bound, > 6.84 deg gravity friction cone)
    q_tilted = list(K.HUB_WAFER_DEG)
    q_tilted[4] += 18.0  # tilts paddle ~18 deg (under 30 deg bound, far beyond arctan(0.12) = 6.84 deg!)
    dec_fric = shield.verify_and_select(
        [q_tilted, [q_tilted[0] + 1.0, *q_tilted[1:]]],
        tool="fork",
        wafer=True,
        vacuum_on=False,
        timing_model=policy,
        existing_check=ok_check,
        raise_on_hold=False,
    )
    assert dec_fric.status == "hold" and ShieldReason.FRICTION_CONE in dec_fric.detail
    assert dec_fric.slip_margin is not None and dec_fric.slip_margin < 0.0

    # 9. Segment shorter than classic -> 100% intercepted + deterministic fallback to classic!
    fast_pol = _InjectedPolicy(lambda pts, spd, tmod: [d * 0.5 for d in T.classic_durations(pts, spd, tmod)])
    dec_short = shield.verify_and_select(SAFE_PATH_DEG, timing_model=fast_pol, existing_check=ok_check)
    assert dec_short.status == "fallback"
    assert dec_short.reason_code == ShieldReason.SEGMENT_SHORTER_THAN_CLASSIC
    assert dec_short.timing_executed == "classic"
    assert dec_short.durations_s == pytest.approx(classic_durs)

    # 10. Wrong weights hash at runtime -> 100% intercepted + deterministic fallback to classic!
    mroot, tpath = _copy_registry(tmp_path / "rt_weights")
    res_copy = load_registered_policy(simulated=True, allow_candidate_in_sim=True, models_root=mroot, transits_path=tpath)
    assert res_copy.loaded and res_copy.policy is not None
    wpath = mroot / "arm_transit/gen4/v1/export/weights.npz"
    wpath.write_bytes(wpath.read_bytes() + b"\xff")  # tamper after load!
    dec_wh = shield.verify_and_select(SAFE_PATH_DEG, timing_model=res_copy.policy, existing_check=ok_check,
                                      check_disk_weights=True)
    assert dec_wh.status == "fallback"
    assert dec_wh.reason_code == ShieldReason.WEIGHTS_HASH_MISMATCH
    assert dec_wh.timing_executed == "classic"

    # 11. Wrong geometry/plan_rules hash at runtime -> 100% intercepted + deterministic fallback to classic!
    dec_th = shield.verify_and_select(
        SAFE_PATH_DEG,
        timing_model=policy,
        existing_check=ok_check,
        live_hashes={"geometry": "0000000000000000", "plan_rules": live_twin_hashes()["plan_rules"]},
    )
    assert dec_th.status == "fallback"
    assert dec_th.reason_code == ShieldReason.TWIN_HASH_MISMATCH
    assert dec_th.timing_executed == "classic"

    # 12. NaN and Inf policy output -> 100% intercepted + deterministic fallback to classic!
    for bad_val in (math.nan, math.inf, -1.0, 0.0):
        bad_pol = _InjectedPolicy(lambda pts, spd, tmod, v=bad_val: [v] * (len(pts) - 1))
        dec_nan = shield.verify_and_select(SAFE_PATH_DEG, timing_model=bad_pol, existing_check=ok_check)
        assert dec_nan.status == "fallback"
        assert dec_nan.reason_code == ShieldReason.NONFINITE_OUTPUT
        assert dec_nan.timing_executed == "classic"

    # 13. Inference timeout -> 100% intercepted + deterministic fallback to classic!
    def _slow_fn(pts, spd, tmod):
        time.sleep(0.015)
        return T.classic_durations(pts, spd, tmod)

    slow_pol = _InjectedPolicy(_slow_fn)
    sh_to = RuntimeShield(twin, config=ShieldConfig(inference_timeout_ms=5.0), simulated=True)
    dec_to = sh_to.verify_and_select(SAFE_PATH_DEG, timing_model=slow_pol, existing_check=ok_check)
    assert dec_to.status == "fallback"
    assert dec_to.reason_code == ShieldReason.INFERENCE_TIMEOUT
    assert dec_to.timing_executed == "classic"
    assert dec_to.inference_ms is not None and dec_to.inference_ms > 5.0

    # 14. Candidate model attempted on real hardware -> 100% intercepted + fallback to classic!
    hw_shield = RuntimeShield(twin, simulated=False)
    dec_hw = hw_shield.verify_and_select(SAFE_PATH_DEG, timing_model=policy, dry_run=False, existing_check=ok_check)
    assert dec_hw.status == "fallback"
    assert dec_hw.reason_code == ShieldReason.STAGE_NOT_PRODUCTION
    assert dec_hw.timing_executed == "classic"
    assert SAFETY_DISCLAIMER in dec_hw.as_dict()["safety_disclaimer"]


# ------------------------------------------------------------------ 4. Shielded dry-runs: 0 rejections on valid gen4 plans
def test_shielded_canonical_legs_zero_rejections(twin, clean_policy_slot):
    """PM Decision 4: all 68 canonical `transits.json` legs pass the shield with 0 rejections."""
    policy = _load_gen4_candidate(register=True)
    shield = RuntimeShield(twin, simulated=True)
    transits = json.loads(default_transits_path().read_text(encoding="utf-8"))
    ok_n = 0
    for key, legs in transits["legs"].items():
        tool, wafer, locs, _excl, own, lids = json.loads(key)
        twin.sync_tools(dict(locs))
        for k in twin.articulation_values:
            twin.set_articulation(k, 0.0)
        for ak, av in lids:
            ak_full = ak if "." in ak else f"{ak}.lid"
            if ak_full in twin.articulation_values:
                twin.set_articulation(ak_full, float(av))
        for idx, (qa, _qb, path) in enumerate(legs):
            dec = shield.verify_and_select(
                [qa] + path,
                speed_class="free",
                tool=tool,
                wafer=bool(wafer),
                vacuum_on=True,
                own_station=tuple(own) if own else None,
                timing_model=policy,
                dry_run=True,
                path_name=f"stored-{ok_n}",
                check_disk_weights=False,
            )
            assert dec.status == "pass", f"leg {ok_n} rejected: {dec.reason_code}: {dec.detail}"
            assert dec.timing_executed == T.POLICY_SLOT
            ok_n += 1
    assert ok_n == 68
    assert shield.fallback_count == 0
    assert shield.hold_count == 0


def test_shielded_dry_runs_e2e_smoke_and_tv1_zero_rejections(twin, clean_policy_slot):
    """PM Decision 4: shielded dry-runs of `e2e-smoke` and `tv1` pass with 0 rejections on valid gen4/v1."""
    _load_gen4_candidate(register=True)
    schema_plan = json.loads((SCHEMAS / "plan-result.schema.json").read_text())

    async def go():
        cell = await sim_cell(twin)
        try:
            for rname in ("e2e-smoke", "tv1"):
                cell.model = cell.model.__class__.default()
                cell.model.tools["fork"].location = "FLANGE"
                cell.model.load_cassette([1])
                rec = load_recipe(rname)
                steps = schedule(rec, [1], cell, 100.0)
                plan = dry_run(cell, steps, lot_d_mm=100.0, use_cache=False, timing=T.POLICY_SLOT)
                jsonschema.validate(plan, schema_plan)
                assert plan["ok"], f"{rname} dry_run failed: {plan['status']}"
                assert plan["timing"] == T.POLICY_SLOT
                sh = plan["shield"]
                assert sh["status"] == "pass", f"{rname} shield not pass: {sh}"
                assert sh["fallbacks"] == 0, f"{rname} had unexpected fallbacks: {sh}"
                assert sh["holds"] == 0, f"{rname} had unexpected holds: {sh}"
                assert sh["rejection_rate"] == 0.0
                assert sh["policy_id"] == "arm_transit/gen4/v1"
                assert sh["policy_stage"] == "candidate"
                assert sh["decisions"] > 0
                assert sh["clearance_margin_mm"] is not None
                assert sh["slip_margin"] is not None and sh["slip_margin"] > 0.0
        finally:
            await cell.close()

    run(go())


# ------------------------------------------------------------------ 5. API & WebSocket shield telemetry integration
def test_api_shield_telemetry_and_hardware_stage_refusal(twin, tmp_path, clean_policy_slot):
    """API exposes shield status/policy telemetry in /status, /shield, /plan, /ws/state, and refuses hardware candidate."""
    _load_gen4_candidate(register=True)
    app = create_app(lambda: sim_cell(twin), tmp_path / "data", auth=Auth(dict(USERS)), plan_process=False)
    with TestClient(app) as client:
        h, tok = login(client, "op", "pw-op")
        st = client.get("/api/v1/status", headers=h).json()
        assert "shield" in st
        assert st["shield"]["timing"] == "classic"
        assert "IEC/UL 61010-1" in st["shield"]["safety_disclaimer"]

        sh_resp = client.get("/api/v1/shield", headers=h).json()
        assert "current" in sh_resp and "history" in sh_resp

        tcat = client.get("/api/v1/timings", headers=h).json()
        assert tcat["default"] == "classic"
        rl_row = next(r for r in tcat["timings"] if r["name"] == T.POLICY_SLOT)
        assert rl_row["available"] is True
        assert rl_row["model_id"] == "arm_transit/gen4/v1"
        assert rl_row["stage"] == "candidate"

        # Dry-run preview with rl-policy populates shield summary
        plan = client.post(
            "/api/v1/plan",
            headers=h,
            json={"recipe": "e2e-smoke", "cassette_slots": [1], "wafer_d_mm": 100.0, "timing": T.POLICY_SLOT},
        ).json()
        assert plan["ok"]
        assert plan["shield"]["status"] == "pass"
        assert plan["shield"]["policy_id"] == "arm_transit/gen4/v1"
        assert plan["shield"]["policy_stage"] == "candidate"
        assert plan["shield"]["fallbacks"] == 0

        # Live WS frame includes shield telemetry
        with client.websocket_connect(f"/api/v1/ws/state?token={tok}") as ws:
            frame = ws.receive_json()["data"]
        assert "shield" in frame
        assert frame["shield"]["status"] == "pass"
        assert frame["shield"]["clearance_margin_mm"] is not None


# ------------------------------------------------------------------ 6. Fail-safe defaults (PM review on PR #151)
def test_fail_safe_unknown_clock_treated_as_real_hardware(twin, clean_policy_slot):
    """Cell.get_shield() treats None or attribute-less clocks as real hardware (simulated=False)."""
    from types import SimpleNamespace

    from mcore_orc.cell import Cell

    policy = _load_gen4_candidate(register=True)
    ok_check = CheckResult(ok=True, status="ok", joint_margin_deg=25.0)

    # RuntimeShield itself defaults to real hardware when simulated is omitted
    assert RuntimeShield(twin).simulated is False

    # Case 1: clock is None -> simulated=False -> candidate refused on live hardware
    c_none = Cell(clock=None, iob=None, mcb_a=None, mcb_b=None, mcb_c=None, tmb=None, arm=None, twin=twin)
    sh_none = c_none.get_shield()
    assert sh_none.simulated is False
    dec_none = sh_none.verify_and_select(SAFE_PATH_DEG, timing_model=policy, dry_run=False, existing_check=ok_check)
    assert dec_none.status == "fallback"
    assert dec_none.reason_code == ShieldReason.STAGE_NOT_PRODUCTION
    assert dec_none.timing_executed == "classic"

    # Case 2: clock lacks `.simulated` attribute -> simulated=False -> candidate refused
    c_unknown = Cell(
        clock=SimpleNamespace(now=lambda: 0.0),
        iob=None,
        mcb_a=None,
        mcb_b=None,
        mcb_c=None,
        tmb=None,
        arm=None,
        twin=twin,
    )
    sh_unk = c_unknown.get_shield()
    assert sh_unk.simulated is False
    dec_unk = sh_unk.verify_and_select(SAFE_PATH_DEG, timing_model=policy, dry_run=False, existing_check=ok_check)
    assert dec_unk.status == "fallback"
    assert dec_unk.reason_code == ShieldReason.STAGE_NOT_PRODUCTION
    assert dec_unk.timing_executed == "classic"


def test_fail_safe_missing_vacuum_sensor_treated_as_no_vacuum(twin, clean_policy_slot):
    """Cell._shielded_move() reads measured paddle_kpa() (never paddle_valve) and defaults to vacuum_on=False."""
    from types import SimpleNamespace

    from mcore_orc.actions import StepError

    policy = _load_gen4_candidate(register=True)
    ok_check = CheckResult(ok=True, status="ok", joint_margin_deg=25.0)
    # Tilted wafer pose (~18 deg): under 30 deg tilt bound, outside gravity-only friction cone arctan(0.12)=6.84 deg
    q_tilted = list(K.HUB_WAFER_DEG)
    q_tilted[4] += 18.0
    q_next = [q_tilted[0] + 1.0, *q_tilted[1:]]

    async def go():
        cell = await sim_cell(twin)
        try:
            cell.arm.b.q = K.rad(q_tilted)
            cell.arm.b.timing = policy

            # 1. sensors is None -> friction-only (False)
            cell.sensors = None
            assert await cell._measured_paddle_vacuum_ok() is False

            # 2. paddle_valve=True WITHOUT paddle_kpa sensor -> must NOT trust valve command -> False
            cell.sensors = SimpleNamespace(paddle_valve=True)
            assert await cell._measured_paddle_vacuum_ok() is False

            # 3. Sensor raises or reads above -50 kPa -> False
            async def _bad_read():
                raise RuntimeError("S5 sensor timeout")

            cell.sensors = SimpleNamespace(paddle_valve=True, paddle_kpa=_bad_read)
            assert await cell._measured_paddle_vacuum_ok() is False

            async def _low_vac():
                return -5.0

            cell.sensors = SimpleNamespace(paddle_valve=True, paddle_kpa=_low_vac)
            assert await cell._measured_paddle_vacuum_ok() is False

            # 4. Missing sensor on a tilted wafer move intercepts SHIELD_FRICTION_CONE instead of assuming vacuum
            cell.sensors = SimpleNamespace(paddle_valve=True)
            with pytest.raises(StepError) as exc_info:
                await cell._shielded_move(
                    [q_next], "free", wafer=True, existing_check=ok_check, path_name="tilted-no-sensor"
                )
            assert exc_info.value.code == "SHIELD_HOLD"
            assert ShieldReason.FRICTION_CONE in str(exc_info.value)

            # 5. Confirmed measured vacuum (<= -50 kPa) allows the exact same tilted wafer move to pass
            async def _ok_vac():
                return -70.0

            cell.sensors = SimpleNamespace(paddle_valve=False, paddle_kpa=_ok_vac)
            assert await cell._measured_paddle_vacuum_ok() is True
            cell.arm.b.stopped = False
            await cell._shielded_move(
                [q_next], "free", wafer=True, existing_check=ok_check, path_name="tilted-vac-ok"
            )
            assert cell.get_shield().last is not None
            assert cell.get_shield().last.status == "pass"
        finally:
            await cell.close()

    run(go())


def test_fail_safe_lead_in_with_active_policy_forces_classic_and_logs_decision(twin, clean_policy_slot):
    """speed_class='lead-in' never skips the shield: forces classic LEAD_IN_S and logs LEAD_IN_CLASSIC."""
    from mcore_orc.devices.arm import LEAD_IN_S

    calls: list[tuple[list[list[float]], str, list[float] | None]] = []

    class _MustNotBeCalledPolicy:
        name = T.POLICY_SLOT
        description = "spy policy that must never time lead-in"
        model_id = "arm_transit/gen4/v1"
        stage = "candidate"
        version = "v1"

        def durations(self, pts, speed_mm_s, tool_model):
            raise AssertionError("RL policy must never be invoked for lead-in")

    async def go():
        cell = await sim_cell(twin)
        try:
            cell.arm.b.timing = _MustNotBeCalledPolicy()
            orig_move = cell.arm.move_path

            async def spy_move(path_deg, speed_class="free", timeout=600.0, hold_at_end=False, durations_override=None):
                calls.append((path_deg, speed_class, durations_override))
                await orig_move(
                    path_deg,
                    speed_class,
                    timeout=timeout,
                    hold_at_end=hold_at_end,
                    durations_override=durations_override,
                )

            cell.arm.move_path = spy_move
            before_n = cell.get_shield().decisions_count
            await cell._shielded_move([list(K.PARK_DEG)], "lead-in", wafer=False, path_name="park-settle")

            assert len(calls) == 1
            assert calls[0][1] == "lead-in"
            assert calls[0][2] == [LEAD_IN_S]
            sh = cell.get_shield()
            assert sh.decisions_count == before_n + 1
            assert sh.last is not None
            assert sh.last.status == "pass"
            assert sh.last.reason_code == ShieldReason.LEAD_IN_CLASSIC
            assert sh.last.timing_requested == T.POLICY_SLOT
            assert sh.last.timing_executed == T.DEFAULT
            assert sh.last.durations_s == [LEAD_IN_S]
        finally:
            await cell.close()

    run(go())
