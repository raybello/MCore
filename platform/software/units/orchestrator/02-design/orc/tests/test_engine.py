# Engine: PackML run walk, hold/unhold, abort to a safe state, resume from the record, dry run (SW-ORC-R03, R04,
# R05, R29, R31).
import pytest

from mcore_orc import kinematics as K
from mcore_orc.engine import Engine, dry_run
from mcore_orc.packml import Mode, State
from mcore_orc.record import Recorder

from .conftest import run, sim_cell

SEQ = [{"action": "lid", "args": {"station": "CTS-SPN", "position": "open"}},
       {"action": "wait", "args": {"s": 2}},
       {"action": "lid", "args": {"station": "CTS-SPN", "position": "close"}},
       {"action": "set_io", "args": {"path": "led/scope/current_a", "value": 0.3}}]


def test_manual_sequence_hold_unhold(twin, tmp_path):
    async def go():
        c = await sim_cell(twin)
        rec = Recorder(tmp_path)
        try:
            c.packml.set_mode(Mode.MANUAL)
            eng = Engine(c, rec)
            await c.sims["iob"].force("estop_front", False)          # step 0 is refused -> Held + alarm
            rs = eng.start(SEQ, operator="test")
            for _ in range(200):
                await c.clock.sleep(0.2)
                if c.packml.state is State.HELD:
                    break
            assert c.packml.state is State.HELD and rs.error["code"] == "E_SAFETY"
            assert any(a.code == "E_SAFETY" for a in c.alarms)
            await c.sims["iob"].release("estop_front")
            eng.unhold()
            await eng.wait()
            assert rs.index == 4 and c.packml.state is State.STOPPED   # Manual: no Complete state
            steps = rec.steps(rs.run_id)
            assert [s["status"] for s in steps].count("refused") == 1
            assert rec.run(rs.run_id)["state"] == "Stopped"
            assert "Recipe sequence" in rec.report_html(rs.run_id)
        finally:
            await c.close()
            rec.close()
    run(go())


def test_abort_safe_state_and_resume(twin, tmp_path):
    async def go():
        c = await sim_cell(twin)
        rec = Recorder(tmp_path)
        try:
            c.packml.set_mode(Mode.MANUAL)
            eng = Engine(c, rec, on_error="abort")
            seq = SEQ[:2] + [{"action": "wait", "args": {"s": 1}}] + SEQ[2:]
            rs = eng.start(seq)
            while rs.index < 2:
                await c.clock.sleep(0.1)
            await c.sims["iob"].force("estop_front", False)
            await eng.wait()
            assert c.packml.state is State.ABORTED and rs.state == "Aborted"
            assert any(k == "safe_state" for _, k, _ in c.events)
            last = rec.run(rs.run_id)["last_done"]
            assert last >= 1
            await c.sims["iob"].release("estop_front")
            await c.clock.sleep(0.1)
            eng.clear()
            assert c.packml.state is State.STOPPED
            rs2 = eng.resume_from_record(rs.run_id)          # SW-ORC-R04: from the last completed step
            assert rs2.index == last + 1
            await eng.wait()
            assert rs2.index == len(seq)
            with pytest.raises(KeyError):
                eng.resume_from_record("nope")
        finally:
            await c.close()
            rec.close()
    run(go())


def test_abort_while_running(twin, tmp_path):
    async def go():
        c = await sim_cell(twin)
        rec = Recorder(tmp_path)
        try:
            c.packml.set_mode(Mode.MANUAL)
            eng = Engine(c, rec)
            eng.start([{"action": "move_joints", "args": {"q_deg": [10, -75, -10, 70, 0, 0], "speed": "final"}}])
            await c.clock.sleep(0.5)
            eng.abort()
            await eng.wait()
            assert c.packml.state is State.ABORTED
        finally:
            await c.close()
            rec.close()
    run(go())


def test_dry_run_reports_pairs_and_mode(twin):
    async def go():
        c = await sim_cell(twin)
        try:
            d = dry_run(c, [{"action": "move_joints", "args": {"q_deg": [0, -75, -10, 70, 0, 0]}}])
            assert d["steps"][0]["status"] == "red" and "not allowed in Production" in d["steps"][0]["errors"][0]
            c.packml.set_mode(Mode.MANUAL)
            bad = dry_run(c, [{"action": "move_joints", "args": {"q_deg": [0, -160, -60, 0, 0, 0]}}])
            ms = bad["steps"][0]["motions"]
            assert bad["status"] == "red" and any(m["violations"] and m["parts"] for m in ms)
            # off the fixed park leg the park cradle is a hard body (SW-ORC-R37 approach zone, 5 mm)
            q = list(K.PARK_DEG)
            q[0] += 5.0
            nudge = dry_run(c, [{"action": "move_joints", "args": {"q_deg": q}}])
            assert nudge["status"] == "red" and any("park cradle" in p for m in nudge["steps"][0]["motions"]
                                                    for p in m["parts"])
            ok = dry_run(c, [{"action": "move_joints", "args": {"q_deg": list(K.PARK_EXIT_DEG)}}])
            assert ok["ok"], ok
            d = dry_run(c, [{"action": "transfer", "args": {"from": "WIO-CAS", "slot": 1, "to": "CTS-SPN"}}])
            assert "no wafer" in d["steps"][0]["errors"][0]
            c.model.load_cassette([1])
            d = dry_run(c, [{"action": "transfer", "args": {"from": "WIO-CAS", "slot": 1, "to": "CTS-SPN"}}])
            assert any("WIO-PAL" in e for e in d["steps"][0]["errors"])   # SW-ORC-R13
        finally:
            await c.close()
    run(go())
