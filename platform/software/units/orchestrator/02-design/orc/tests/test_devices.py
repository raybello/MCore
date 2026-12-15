# Drivers and simulators (SW-ORC-R01): G-code client on the MCB simulator, TMB, arm, cameras, JSON-lines transport.
import asyncio

import pytest

from mcore_orc import kinematics as K
from mcore_orc.clock import RealClock, SimClock
from mcore_orc.devices.arm import ArmDriver, ArmSim
from mcore_orc.devices.base import DeviceError
from mcore_orc.devices.camera import CameraSim, VisionSim, png_bytes
from mcore_orc.devices.gcode import GcodeClient, LoopbackLines, mcb_a_sim, mcb_b_sim, mcb_c_sim
from mcore_orc.devices.jsonlines import LoopbackJsonTransport, StreamJsonTransport
from mcore_orc.devices.tmb import TmbDriver, TmbSim

from .conftest import run


def test_gcode_moves_readback_and_faults():
    async def go():
        clock = SimClock()
        sim = mcb_b_sim()
        clock.add_stepper(sim.step)
        b = GcodeClient(LoopbackLines(sim), clock, "mcb-b")
        await b.move(X=4.8, Y=-4.8, feed=10.0)
        pose = await b.pose()
        assert pose["X"] == pytest.approx(4.8) and clock.now() == pytest.approx(0.7, abs=0.1)
        enc = float((await b.command("M122 J0 N8"))[0])
        assert abs(enc - 4.8) < 0.01                        # coarse read-back (SW-ORC-R09)
        assert (await b.command("M121"))[0].startswith("enable=1")
        with pytest.raises(DeviceError):
            await b.command("G1 X30")                        # soft limit -> fault 30
        assert any("code=30" in f for f in b.faults)
        with pytest.raises(DeviceError):
            await b.command("G1 X1")                         # refused until M17
        await b.command("M17")
        sim.drop_enable()                                    # safety enable lost: !F code=1, out of band
        await b.command("M53")
        assert any("code=1" in f for f in b.faults)
        await b.command("M17")
        with pytest.raises(DeviceError):
            await b.command("Q99")
        await b.command("M124 S1")
        assert sim.theta_attached
        a = GcodeClient(LoopbackLines(mcb_a_sim()), clock, "mcb-a")
        await a.command("M100 S20 L60 K1500")
        await a.command("M101")
        await a.command("G28")
        c = GcodeClient(LoopbackLines(mcb_c_sim()), clock, "mcb-c")
        assert (await c.command("M130"))[0].startswith("R=50")
        await b.command("M18")
        assert not sim.enabled
    run(go())


def test_tmb():
    async def go():
        sim = TmbSim()
        sim.load_dut({(1, 2): 10.0})
        t = TmbDriver(LoopbackJsonTransport(sim, "tmb"))
        assert (await t.connect())["device"] == "tmb"
        r = await t.test("r4w", 1, 2, (9.0, 11.0))
        assert r["pass"] and r["r_ohm"] == pytest.approx(10, rel=0.01)
        assert not (await t.test("iso", 3, 4, (0, 1e6)))["pass"]
        assert (await t.t.request("run", "test/vf", args={}))["pass"]
        assert (await t.t.request("run", "selftest/run", args={}))["pass"]
        await t.t.request("set", "smu/mode", value="fv")
        await t.t.request("set", "smu/level", value=1.0)
        await t.t.request("run", "matrix/connect", args={"needle": 1, "bus": "FH"})
        await t.t.request("run", "matrix/clear", args={})
        assert await t.t.request("ping") == "pong"
        with pytest.raises(DeviceError):
            await t.t.request("get", "nope")
    run(go())


def test_arm_driver():
    async def go():
        clock = SimClock()
        arm = ArmDriver(ArmSim(tool="fork"), clock)
        assert arm.state().parked
        q = list(K.PARK_DEG)
        q[0] = 20.0
        await arm.move_path([q], "corridor")
        st = arm.state()
        assert not st.parked and st.q_deg[0] == pytest.approx(20)
        assert clock.now() > 0.3
        await arm.park()
        assert arm.state().parked
        with pytest.raises(DeviceError):
            arm.set_mode("maintenance", key_in_maint=False)  # ARM_E09
        arm.set_mode("maintenance", key_in_maint=True)
        arm.b.fault = "ARM_E03"
        with pytest.raises(DeviceError):
            await arm.move_path([q])
        assert arm.faults() == ["ARM_E03"]
        arm.clear_faults()
        await arm.hold()
        assert arm.state().held
        arm.stop()
    run(go())


def test_camera_and_vision():
    png = CameraSim("cam-scope").png()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 200
    v = VisionSim()
    assert abs(v.register(1.0, 0.0)["dx_um"] - 1.0) < 2.0
    assert v.autofocus()["ok"] and v.metrology(20)["width_um"] > 15
    import numpy as np
    assert png_bytes(np.zeros((2, 3), np.uint8)).startswith(b"\x89PNG")


def test_stream_transport_against_the_fw_io_simulator():
    # the real-cell JSON-lines transport, run on the FW-IO simulator's stdin/stdout (ICD-06 §6.3 framing)
    async def go():
        from mcore_orc.paths import import_iob_sim
        exe = import_iob_sim().build_host("iob_sim")
        p = await asyncio.create_subprocess_exec(str(exe), stdin=asyncio.subprocess.PIPE,
                                                 stdout=asyncio.subprocess.PIPE)
        t = StreamJsonTransport(p.stdout, p.stdin)
        assert (await t.request("hello"))["device"] == "iob"
        with pytest.raises(DeviceError) as e:
            await t.request("set", "heater/1/setpoint_c", value=250)
        assert e.value.code == "E_RANGE"
        p.stdin.close()
        await p.wait()
        await asyncio.sleep(0.05)
        with pytest.raises(DeviceError):
            await t.request("ping", timeout=0.5)
    run(go())


def test_real_clock():
    async def go():
        c = RealClock()
        await c.sleep(0.01)
        assert c.now() >= 0.01
        async with c.actor():
            pass
    run(go())
