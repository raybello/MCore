"""Unit tests for simulator-only TransitCore path-mode door-open Cat 1 stop and closing-shutter interrupts (MCORE-268).

Plane: [MCORE-268](https://plane.raybello.com/voltpak/browse/MCORE-268/) (SW-ORC)

Note: These tests exercise simulator-only safety interrupt mechanics inside ``TransitCore``.
The physical cell's hardware interlocks (ELC-PWR / SAF-HAZ / ICD-09) remain independent.
"""
from __future__ import annotations

import math
import types

import pytest

torch = pytest.importorskip("torch")

from mcore_isaac_rl import cmdp_spec as C  # noqa: E402
from mcore_isaac_rl.gpu.clearance import ClearanceResult  # noqa: E402
from mcore_isaac_rl.gpu.cmdp_core import LIDS, CoreConfig  # noqa: E402
from mcore_isaac_rl.gpu.transit_core import TransitConfig, TransitCore  # noqa: E402


class _FakeEvaluator:
    """Lightweight CPU mock of GpuClearanceEvaluator for deterministic TransitCore interrupt tests.

    Maps joint 0 [rad] linearly to TCP X [m] (0.5 m per rad) so TCP speed and shutter-band entry
    (``x_band = [0.696, 0.715] m`` -> ``q0 in [0.392, 0.430] rad`` when offset by +0.5 m) are exact
    and analytically verifiable without needing CUDA or a twin pack.
    """

    def __init__(self, *, band_q0_lo: float = 0.25, band_q0_hi: float = 0.45):
        self.device = torch.device("cpu")
        self.dz = 0.0
        self.q_lo = torch.full((6,), -170.0, dtype=torch.float64)
        self.q_hi = torch.full((6,), 170.0, dtype=torch.float64)
        self.tables_np = types.SimpleNamespace(
            station_names=["RCK"],
            art_names=list(LIDS),
            unit_names=["RCK"],
            static_keys=["s0"],
        )
        self.band_q0_lo = band_q0_lo
        self.band_q0_hi = band_q0_hi

    def frames(self, scene):
        E = scene.q_deg.shape[0]
        q_rad = torch.deg2rad(scene.q_deg.double())
        tcp = torch.zeros(E, 3, dtype=torch.float64)
        tcp[:, 0] = 0.50 + 0.40 * q_rad[:, 0]  # 0.40 m/rad along X
        tcp[:, 2] = 0.50
        fr = torch.eye(4, dtype=torch.float64).repeat(E, 7, 1, 1)
        fr[:, 1:, :3, 3] = tcp[:, None, :]
        flange = torch.eye(4, dtype=torch.float64).repeat(E, 1, 1)
        flange[:, :3, 3] = tcp
        paddle = torch.eye(4, dtype=torch.float64).repeat(E, 1, 1)
        paddle[:, :3, 3] = tcp * 1000.0
        return {"_fr": fr, "_tcp": tcp, "_flange": flange, "paddle": paddle}

    def check_in_band(self, scene) -> torch.Tensor:
        q0_rad = torch.deg2rad(scene.q_deg[:, 0].double())
        return (q0_rad >= self.band_q0_lo) & (q0_rad <= self.band_q0_hi)

    def evaluate(self, scene) -> ClearanceResult:
        E = scene.q_deg.shape[0]
        in_band = self.check_in_band(scene)
        cm = torch.full((E, len(C.BARRIER_CLASSES)), 25.0, dtype=torch.float64)
        z = torch.zeros(E, dtype=torch.float64)
        zb = torch.zeros(E, dtype=torch.bool)
        zi = torch.zeros(E, dtype=torch.long)
        return ClearanceResult(
            static_d=z[:, None, None],
            static_rule=z[:, None, None],
            static_cls=zi[:, None, None],
            static_bound=zb[:, None, None],
            self_d=z[:, None],
            self_rule=z,
            self_present=zb[:, None],
            self_bound=zb[:, None],
            walls_d=z[:, None],
            deck_d=torch.zeros(E, 6, dtype=torch.float64),
            joint_margin=torch.full((E,), 40.0, dtype=torch.float64),
            in_band=in_band,
            sigma_min=torch.full((E,), 0.25, dtype=torch.float64),
            paddle_tilt=z,
            zone=zi,
            status=zi,
            class_margin=cm,
            refined=0,
            n_queries=0,
        )


def _make_core(E: int = 2, *, shutter_guard: bool = True, door_event_prob: float = 0.0) -> TransitCore:
    ev = _FakeEvaluator()
    ccfg = CoreConfig(num_envs=E, episode_steps=200, door_event_prob=door_event_prob)
    tcfg = TransitConfig(
        episode_steps=200,
        residual=False,
        gate_mode="off",
        strict_corners=True,
        speed_floor=0.05,
        shutter_guard=shutter_guard,
    )
    core = TransitCore(ev, ccfg, tcfg)
    core.dt = 0.05  # 20 Hz policy rate
    core.act = type(core.act)(core.act.joint_speed_cap_rad_s, core.dt, core.act.filter_alpha)
    return core


def _reset_straight_leg(
    core: TransitCore,
    *,
    wafer_flags: list[bool],
    shutter_open: float = 1.0,
    q1_j0: list[float] | None = None,
) -> None:
    E = len(wafer_flags)
    ids = torch.arange(E, dtype=torch.long)
    q0 = torch.zeros(E, 6, dtype=torch.float64)
    q1 = torch.zeros(E, 6, dtype=torch.float64)
    q1[:, 0] = torch.tensor(q1_j0 if q1_j0 is not None else [1.0] * E, dtype=torch.float64)
    K = core.ref.shape[1]
    ref = torch.cat([q0[:, None], q1[:, None].expand(-1, K - 1, -1)], 1)
    tool = torch.zeros(E, dtype=torch.long)
    wafer = torch.tensor(wafer_flags, dtype=torch.bool)
    lids = torch.zeros(E, len(LIDS), dtype=torch.float64)
    lids[:, LIDS.index("WET-EXH.shutter")] = shutter_open
    own = torch.zeros(E, 1, dtype=torch.bool)
    absent = torch.zeros(E, 1, dtype=torch.bool)
    core.reset_transit(
        ids,
        q0,
        q1,
        tool,
        wafer,
        lids,
        own,
        absent,
        mu=torch.full((E,), 0.25, dtype=torch.float64),
        vac=torch.ones(E, dtype=torch.bool),
        mass=torch.full((E,), 9.6e-3, dtype=torch.float64),
        lat=torch.zeros(E, dtype=torch.long),
        t_loss=torch.full((E,), math.inf, dtype=torch.float64),
        offset_m=torch.zeros(E, 2, dtype=torch.float64),
        q_noise_rad=torch.zeros(E, dtype=torch.float64),
        dr_vec=torch.zeros(E, 6, dtype=torch.float64),
        ref=ref,
        ref_s=torch.full((E,), 3.0, dtype=torch.float64),
    )


def test_path_mode_door_open_cat1_stop_obeys_envelope_for_wafer_and_empty():
    """Door-open interrupt triggers Cat 1 deceleration (1.0 m/s^2 wafer / 2.0 m/s^2 no-wafer) and halts by K5 open."""
    core = _make_core(2)
    _reset_straight_leg(core, wafer_flags=[False, True], shutter_open=1.0)
    core.set_interrupts(torch.arange(2), t_door=torch.tensor([0.35, 0.35]))

    full_speed = torch.ones(2, 1, dtype=torch.float64)
    v_hist = [[], []]
    stopped = [False, False]
    for _ in range(40):
        out = core.step(full_speed)
        for i in range(2):
            v_hist[i].append(float(out["metrics"]["v_tcp"][i]))
            if bool(out["terminated"]["door_stopped"][i]):
                stopped[i] = True
        assert not bool(out["terminated"]["interlock"].any()), "Cat 1 stop envelope breached on door-open interrupt"
        if all(stopped):
            break

    assert all(stopped), "Both empty and wafer envs must cleanly complete Cat 1 stop"
    assert float(core.ep["door_event"].min()) == 1.0
    assert float(core.ep["door_stopped"].min()) == 1.0
    assert float(core.ep["interlock_breach"].max()) == 0.0
    # After K5 opens (0.5 s from trigger), TCP speed must be ~0 m/s
    assert v_hist[0][-1] < 0.005 and v_hist[1][-1] < 0.005
    # Verify both envs actually moved before the trigger
    assert max(v_hist[0]) > 0.15 and max(v_hist[1]) > 0.15


def test_path_mode_door_event_prob_triggers_cat1_stop():
    """Stochastic door_event_prob in CoreConfig also fires Cat 1 stop cleanly in path mode."""
    torch.manual_seed(0)
    core = _make_core(2, door_event_prob=1.0)
    _reset_straight_leg(core, wafer_flags=[False, True], shutter_open=1.0)
    full_speed = torch.ones(2, 1, dtype=torch.float64)
    for _ in range(20):
        out = core.step(full_speed)
        assert not bool(out["terminated"]["interlock"].any())
        if bool(out["terminated"]["door_stopped"].all()):
            break
    assert bool(core.door.all())
    assert float(core.ep["door_stopped"].min()) == 1.0


def test_mid_transit_shutter_closing_halts_synthetic_band_crossing_leg_without_breach():
    """Mid-transit shutter closing ramps shutter to 0 and halts a band-crossing leg outside the keep-out band."""
    core = _make_core(2, shutter_guard=True)
    # Env 0 crosses the band [0.25, 0.45] rad; Env 1 stays below the band [0.0, 0.18] rad
    _reset_straight_leg(core, wafer_flags=[True, False], shutter_open=1.0, q1_j0=[1.0, 0.18])

    # Shutter starts open (1.0) and begins closing at t = 0.15 s (before env 0 reaches q0 = 0.25 rad)
    core.set_interrupts(torch.arange(2), t_shutter=torch.tensor([0.15, 0.15]), shutter_close_s=0.4)

    full_speed = torch.ones(2, 1, dtype=torch.float64)
    env0_stopped = False
    env1_goal = False
    for _ in range(60):
        out = core.step(full_speed)
        assert not bool(out["terminated"]["interlock"].any()), "Shutter band breached despite closing-shutter guard"
        if bool(out["terminated"]["shutter_stopped"][0]):
            env0_stopped = True
        if bool(out["terminated"]["success"][1]):
            env1_goal = True
        if env0_stopped and env1_goal:
            break

    shutter_idx = LIDS.index("WET-EXH.shutter")
    assert float(core.lids[0, shutter_idx]) == pytest.approx(0.0, abs=1e-6)
    assert env0_stopped, "Band-crossing env must halt safely outside the band when shutter closes"
    assert float(core.q[0, 0]) < 0.25, f"Env 0 entered shutter band: q0={float(core.q[0, 0]):.4f} rad"
    assert env1_goal, "Non-band-crossing env must complete normal transit cleanly while shutter closes"
    assert float(core.ep["interlock_breach"].max()) == 0.0


def test_shutter_band_breach_fires_when_guard_disabled():
    """Sanity check: disabling the simulator shutter guard causes the band breach detector to trigger."""
    core = _make_core(1, shutter_guard=False)
    _reset_straight_leg(core, wafer_flags=[False], shutter_open=1.0)
    core.set_interrupts(torch.arange(1), t_shutter=torch.tensor([0.10]), shutter_close_s=0.4)

    breached = False
    for _ in range(40):
        out = core.step(torch.ones(1, 1, dtype=torch.float64))
        if bool(out["terminated"]["interlock"][0]):
            breached = True
            break
    assert breached, "Interlock breach must trigger when entering shutter band with shutter < 1.0"
