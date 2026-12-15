# Interlocks on the FW-IO simulator (SW-ORC-R03, R11, R12, R14, R17, R22, R23, R25, R26).
from mcore_orc.interlocks import run_checks
from mcore_orc.packml import Mode

from .conftest import run, sim_cell


def codes(refusals):
    return {r.check: r.code for r in refusals}


def test_all_clear_at_power_up(twin):
    async def go():
        c = await sim_cell(twin)
        try:
            r = await run_checks(c, ["safety_ok", "readback_ok", "arm_parked", "coater_slow", "cur_lid_closed",
                                     "air_ok", "carrier_ok", "dock_empty", "not_maintenance",
                                     "wet_closed_for_dispense"], {})
            assert r == [], [x.as_dict() for x in r]
            # refusals that need a state change
            r = codes(await run_checks(c, ["cts_ready", "wet_ready", "cur_lid_open", "paddle_vacuum",
                                           "di_checked", "flat_aligned"], {}))
            assert r == {"cts_ready": "E_INTERLOCK", "wet_ready": "E_INTERLOCK", "cur_lid_open": "E_INTERLOCK",
                         "paddle_vacuum": "ARM_E06", "di_checked": "E_DI_QUALITY", "flat_aligned": "ORC_ROUTE"}
        finally:
            await c.close()
    run(go())


def test_readback_unavailable_is_a_fault(twin):
    # SW-ORC-R26: "unavailable" read-back (ELC-IOB bits not fitted, FW-IO Q2) refuses, never passes
    async def go():
        c = await sim_cell(twin, readback_valid=False)
        try:
            r = await run_checks(c, ["readback_ok"], {})
            assert r and r[0].code == "ORC_READBACK"
        finally:
            await c.close()
    run(go())


def test_safety_and_station_inputs(twin):
    async def go():
        c = await sim_cell(twin)
        s = c.sims["iob"]
        try:
            await s.force("estop_front", False)
            await c.clock.sleep(0.1)
            assert codes(await run_checks(c, ["safety_ok"], {})) == {"safety_ok": "E_SAFETY"}
            await s.release("estop_front")
            await s.force("wio_bar_parked", False)                 # WIO-CAS-R11 carrier interlock
            await c.clock.sleep(0.1)
            assert codes(await run_checks(c, ["carrier_ok"], {})) == {"carrier_ok": "E_INTERLOCK"}
            await s.release("wio_bar_parked")
            await c.iob.run_deferred("heater/1/lid", action="open")  # MCORE-208: CUR lid closed for WIO moves
            assert codes(await run_checks(c, ["cur_lid_closed"], {})) == {"cur_lid_closed": "E_INTERLOCK"}
            assert await run_checks(c, ["cur_lid_open"], {}) == []
            await c.iob.set("spin/0/rpm_set", 1500)  # lid closed by default: CTS spins
            await c.clock.sleep(3.0)
            assert codes(await run_checks(c, ["coater_slow"], {})) == {"coater_slow": "E_INTERLOCK"}  # R12
            await c.iob.set("spin/0/rpm_set", 0)
            await s.param("dock_state", 1)
            await c.clock.sleep(0.1)
            assert codes(await run_checks(c, ["dock_empty"], {})) == {"dock_empty": "E_INTERLOCK"}  # R08
            await s.param("dock_state", 0)
            c.packml.set_mode(Mode.MAINTENANCE)
            assert codes(await run_checks(c, ["not_maintenance", "wet_ready"], {})) == {
                "not_maintenance": "E_SAFETY", "wet_ready": "E_SAFETY"}
            c.arm.b.q[0] += 0.02
            assert codes(await run_checks(c, ["arm_parked"], {})) == {"arm_parked": "ARM_E08"}
        finally:
            await c.close()
    run(go())


def test_wet_ready_and_fan_proof(twin):
    async def go():
        from mcore_orc.actions import ACTIONS
        c = await sim_cell(twin)
        try:
            await c.iob.run_deferred("wet/0/lid", action="open")
            await c.iob.run_deferred("wet/shutter", action="open")
            assert await run_checks(c, ["wet_ready"], {}) == []
            r = codes(await run_checks(c, ["wet_closed_for_dispense"], {}))
            assert r == {"wet_closed_for_dispense": "E_INTERLOCK"}             # SW-ORC-R11
            await c.clock.sleep(21.0)                                             # FW-IO closes it after 20 s
            assert await c.iob.get("wet/shutter") == "closed"
            out = await ACTIONS["fan_proof_test"].run(c, {})                     # daily proof test (R11)
            assert out["airflow_dropped"] and out["wet_permit_dropped"]
            assert await run_checks(c, ["safety_ok"], {}) == []
        finally:
            await c.close()
    run(go())
