"""PackML (ISA-TR88.00.02) base state model and unit modes for the MCore cell (SW-ORC-R33).

States are the 17 of the base model; "acting" states end with State Complete (SC) from the engine, "wait" states
end with a command. Mode rules: Production has every state; Maintenance (= SYS-016 development mode) and Manual
(= the advanced mode) have no Suspending/Suspended/Unsuspending and no Completing/Complete, as the standard's
example modes do (design.md §2.1). Modes change only in Stopped, Idle or Aborted.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum


class State(str, Enum):
    STOPPED = "Stopped"
    RESETTING = "Resetting"
    IDLE = "Idle"
    STARTING = "Starting"
    EXECUTE = "Execute"
    COMPLETING = "Completing"
    COMPLETE = "Complete"
    HOLDING = "Holding"
    HELD = "Held"
    UNHOLDING = "Unholding"
    SUSPENDING = "Suspending"
    SUSPENDED = "Suspended"
    UNSUSPENDING = "Unsuspending"
    STOPPING = "Stopping"
    ABORTING = "Aborting"
    ABORTED = "Aborted"
    CLEARING = "Clearing"


class Command(str, Enum):
    RESET = "Reset"
    START = "Start"
    STOP = "Stop"
    HOLD = "Hold"
    UNHOLD = "Unhold"
    SUSPEND = "Suspend"
    UNSUSPEND = "Unsuspend"
    ABORT = "Abort"
    CLEAR = "Clear"


class Mode(str, Enum):
    PRODUCTION = "Production"    # guided: a recipe workflow, states walked in order
    MANUAL = "Manual"            # advanced: any validated action, move or sequence
    MAINTENANCE = "Maintenance"  # SYS-016 development mode (key switch + enabling device, no WET)


S, C = State, Command
ACTING = {S.RESETTING, S.STARTING, S.COMPLETING, S.HOLDING, S.UNHOLDING, S.SUSPENDING, S.UNSUSPENDING,
          S.STOPPING, S.ABORTING, S.CLEARING, S.EXECUTE}
# State Complete transitions (Execute completes only when the procedure ends)
SC_NEXT = {S.RESETTING: S.IDLE, S.STARTING: S.EXECUTE, S.EXECUTE: S.COMPLETING, S.COMPLETING: S.COMPLETE,
           S.HOLDING: S.HELD, S.UNHOLDING: S.EXECUTE, S.SUSPENDING: S.SUSPENDED, S.UNSUSPENDING: S.EXECUTE,
           S.STOPPING: S.STOPPED, S.ABORTING: S.ABORTED, S.CLEARING: S.STOPPED}
CMD_NEXT: dict[tuple[State, Command], State] = {
    (S.STOPPED, C.RESET): S.RESETTING,
    (S.COMPLETE, C.RESET): S.RESETTING,
    (S.IDLE, C.START): S.STARTING,
    (S.EXECUTE, C.HOLD): S.HOLDING,
    (S.SUSPENDED, C.HOLD): S.HOLDING,
    (S.HELD, C.UNHOLD): S.UNHOLDING,
    (S.EXECUTE, C.SUSPEND): S.SUSPENDING,
    (S.SUSPENDED, C.UNSUSPEND): S.UNSUSPENDING,
    (S.ABORTED, C.CLEAR): S.CLEARING,
}
NO_STOP = {S.STOPPED, S.STOPPING, S.ABORTING, S.ABORTED, S.CLEARING}
NO_ABORT = {S.ABORTING, S.ABORTED}
DISABLED = {Mode.PRODUCTION: set(),
            Mode.MANUAL: {S.SUSPENDING, S.SUSPENDED, S.UNSUSPENDING, S.COMPLETING, S.COMPLETE},
            Mode.MAINTENANCE: {S.SUSPENDING, S.SUSPENDED, S.UNSUSPENDING, S.COMPLETING, S.COMPLETE}}
MODE_CHANGE_STATES = {S.STOPPED, S.IDLE, S.ABORTED}


class TransitionError(Exception):
    pass


@dataclass
class PackMLUnit:
    """The cell unit machine. Listeners get (old, new, cause) on every change."""

    state: State = State.STOPPED
    mode: Mode = Mode.PRODUCTION
    listeners: list[Callable[[State, State, str], None]] = field(default_factory=list)
    history: list[tuple[str, str, str]] = field(default_factory=list)

    def allowed(self) -> list[str]:
        out = [c.value for c in Command if self._target(c) is not None]
        return out

    def _target(self, cmd: Command) -> State | None:
        if cmd is C.STOP and self.state not in NO_STOP:
            return S.STOPPING
        if cmd is C.ABORT and self.state not in NO_ABORT:
            return S.ABORTING
        nxt = CMD_NEXT.get((self.state, cmd))
        if nxt is None or nxt in DISABLED[self.mode]:
            return None
        return nxt

    def command(self, cmd: Command | str) -> State:
        cmd = Command(cmd)
        nxt = self._target(cmd)
        if nxt is None:
            raise TransitionError(f"{cmd.value} not allowed in {self.state.value} ({self.mode.value} mode)")
        self._go(nxt, cmd.value)
        return nxt

    def state_complete(self) -> State:
        if self.state not in SC_NEXT:
            raise TransitionError(f"{self.state.value} is a wait state (needs a command)")
        nxt = SC_NEXT[self.state]
        if self.state is S.EXECUTE and self.mode is not Mode.PRODUCTION:
            nxt = S.STOPPING  # Manual/Maintenance: a finished sequence stops (no Complete state)
        self._go(nxt, "SC")
        return nxt

    def set_mode(self, mode: Mode | str) -> None:
        mode = Mode(mode)
        if self.state not in MODE_CHANGE_STATES:
            raise TransitionError(f"mode change only in Stopped, Idle or Aborted (now {self.state.value})")
        old = self.mode
        self.mode = mode
        self.history.append((f"mode:{old.value}", mode.value, "SetMode"))

    def _go(self, nxt: State, cause: str) -> None:
        old = self.state
        self.state = nxt
        self.history.append((old.value, nxt.value, cause))
        for fn in list(self.listeners):
            fn(old, nxt, cause)
