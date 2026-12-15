# PackML base state model and modes (SW-ORC-R33).
import pytest

from mcore_orc.packml import Command, Mode, PackMLUnit, State, TransitionError


def test_production_cycle():
    u = PackMLUnit()
    seen = []
    u.listeners.append(lambda a, b, c: seen.append(b))
    u.command(Command.RESET)
    assert u.state is State.RESETTING
    u.state_complete()
    assert u.state is State.IDLE
    u.command("Start")
    u.state_complete()
    assert u.state is State.EXECUTE
    u.command(Command.HOLD)
    u.state_complete()
    assert u.state is State.HELD
    u.command(Command.UNHOLD)
    u.state_complete()
    u.command(Command.SUSPEND)
    u.state_complete()
    assert u.state is State.SUSPENDED
    u.command(Command.UNSUSPEND)
    u.state_complete()
    u.state_complete()
    u.state_complete()
    assert u.state is State.COMPLETE
    u.command(Command.RESET)
    assert State.COMPLETING in seen and u.state is State.RESETTING


def test_stop_abort_clear_and_refusals():
    u = PackMLUnit()
    with pytest.raises(TransitionError):
        u.command(Command.START)  # Stopped: needs Reset first
    u.command(Command.RESET)
    u.state_complete()
    u.command(Command.ABORT)
    u.state_complete()
    assert u.state is State.ABORTED
    with pytest.raises(TransitionError):
        u.command(Command.STOP)
    u.command(Command.CLEAR)
    u.state_complete()
    assert u.state is State.STOPPED
    with pytest.raises(TransitionError):
        u.state_complete()  # Stopped is a wait state
    assert "Reset" in u.allowed() and "Start" not in u.allowed()


def test_modes():
    u = PackMLUnit()
    u.set_mode(Mode.MANUAL)
    u.command(Command.RESET)
    u.state_complete()
    u.command(Command.START)
    u.state_complete()
    with pytest.raises(TransitionError):
        u.command(Command.SUSPEND)  # no Suspended in Manual
    with pytest.raises(TransitionError):
        u.set_mode(Mode.PRODUCTION)  # mode changes only in Stopped / Idle / Aborted
    u.state_complete()  # a finished manual sequence stops (no Complete)
    assert u.state is State.STOPPING
    u.state_complete()
    assert u.state is State.STOPPED
    u.set_mode("Maintenance")
    assert u.mode is Mode.MAINTENANCE
