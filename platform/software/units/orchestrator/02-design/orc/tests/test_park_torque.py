"""Holding torque at park: dropped only once seated on the cradle, restored and verified before any move.

Plane: [MCORE-250](https://plane.raybello.com/voltpak/browse/MCORE-250/) (SW-ORC / FW-MOT), SW-ORC design §7, holding torque at park.
The rule is off by default (`config/arm.yaml`, drive behaviour at servo disable UNVERIFIED, bench check B-250); these
tests switch it on with an explicit driver config.
"""
import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc.clock import SimClock
from mcore_orc.devices.arm import ArmDriver, ArmSim, load_arm_config
from mcore_orc.devices.base import DeviceError

from .conftest import run, sim_cell

ON = {"park_torque": {"off_when_seated": True, "restore_hold_s": 1.0, "restore_still_deg": 0.1}}
AWAY = [-120.0, -80.0, -30.0, -8.0, -8.0, -90.0]


def _arm(seated=True, cfg=ON):
    async def seat():
        return seated
    return ArmDriver(ArmSim(tool="fork"), SimClock(), config=cfg, seated_input=seat)


def test_default_keeps_the_holding_torque():
    """Safe default: the B601-DM servo-disable behaviour is UNVERIFIED, so the shipped config holds torque."""
    assert load_arm_config()["park_torque"]["off_when_seated"] is False

    async def go():
        arm = ArmDriver(ArmSim(tool="fork"), SimClock())
        await arm.move_path([AWAY], "corridor")
        await arm.park()
        assert arm.state().parked and arm.state().torque
    run(go())


def test_torque_drops_only_when_seated_and_confirmed():
    async def go():
        arm = _arm()
        await arm.move_path([AWAY], "corridor")
        assert arm.state().torque                       # away from the cradle: never
        await arm.park()
        st = arm.state()
        assert st.parked and not st.torque              # seated, still, input true: dropped
        assert [e for _t, e in arm.b.torque_log] == ["off"]
    run(go())


@pytest.mark.parametrize("seated", [False, None])
def test_no_seat_confirmation_keeps_the_torque(seated):
    async def go():
        arm = _arm(seated=seated)
        await arm.move_path([AWAY], "corridor")
        await arm.park()
        assert arm.state().parked and arm.state().torque
    run(go())


def test_held_for_prs_and_faults_keep_the_torque():
    async def go():
        arm = _arm()
        await arm.move_path([AWAY], "corridor")
        await arm.move_path([list(K.PARK_DEG)], "corridor", hold_at_end=True)   # PRS fine step (ARM-INT-R06)
        assert arm.state().held and arm.state().torque
        assert not await arm.release_on_cradle()
        arm.held = False
        arm.b.fault = "ARM_E01"
        assert not await arm.release_on_cradle()
        arm.b.fault = None
        assert await arm.release_on_cradle()
        await arm.hold()                                 # a PRS hold restores the torque first
        assert arm.state().held and arm.state().torque
    run(go())


def test_unpark_restores_and_holds_before_the_move():
    async def go():
        arm = _arm()
        await arm.park()
        assert await arm.release_on_cradle() or not arm.state().torque
        t_off = arm.clock.now()
        await arm.move_path([AWAY], "corridor")
        log = arm.b.torque_log
        assert [e for _t, e in log][-1] == "on"
        t_on = log[-1][0]
        assert t_on >= t_off
        assert arm.state().q_deg[0] == pytest.approx(AWAY[0])
        assert not arm.state().parked and arm.state().torque
    run(go())


@pytest.mark.parametrize("hook", ["off_drift_deg", "enable_jump_deg"])
def test_restore_not_verified_refuses_the_move(hook):
    """Drift while off beyond the park tolerance, or a jump at re-enable: ARM_E08, the arm does not move."""
    async def go():
        arm = _arm()
        await arm.park()
        setattr(arm.b, hook, np.array([0.0, 0.0, 0.6 if hook == "off_drift_deg" else 0.2, 0.0, 0.0, 0.0]))
        if hook == "off_drift_deg":
            arm.b.torque = True
            arm.b.torque_log.clear()
            assert await arm.release_on_cradle()
        q_before = arm.state().q_deg
        with pytest.raises(DeviceError) as e:
            await arm.move_path([AWAY], "corridor")
        assert e.value.code == "ARM_E08"
        assert arm.state().q_deg[0] == pytest.approx(q_before[0])
    run(go())


def test_stop_and_keepout_behave_as_before_with_the_torque_off():
    """E-stop is hardware; the driver's controlled stop and the keep-out gate work the same while the torque is off,
    and a refused move does not re-enable the servos."""
    async def go():
        arm = _arm()
        await arm.park()
        assert not arm.state().torque
        arm.stop()
        assert not arm.state().torque and arm.state().parked
        with pytest.raises(DeviceError) as e:
            await arm.move_path([[62.1, -46.7, -160.8, 32.6, 50.8, -18.6]], "free")
        assert e.value.code == "ARM_E05" and not arm.state().torque
    run(go())


def test_simulated_cell_reads_the_seat_input(twin):
    """In the simulated cell the seat confirmation is the ELC-IOB input din/arm_park_seated (FW-IO simulator)."""
    async def go():
        c = await sim_cell(twin)
        try:
            assert await c.arm_park_seated() is True
            c.arm.park_torque_off = True
            assert await c.arm.release_on_cradle() and not c.arm.state().torque
            await c.arm.restore_torque()
            assert c.arm.state().torque
        finally:
            await c.close()
    run(go())
