# Station scenarios through the simulator, as SW-ORC will run them (FW-IO-R02..R05, R08, R10-R17).
# Each test is also an example of the call sequence for the SW-ORC driver. Plane: MCORE-53 (FW-IO).
import pytest

from mcore_iob_sim import IobError


def code_of(fn, *a, **k):
    with pytest.raises(IobError) as e:
        fn(*a, **k)
    return e.value.code


# ---------------------------------------------------------------- CTS-SPN (R03, R10)
def test_cts_default_recipe_cycle(iob):
    # CTS-SPN 4.2: dispense at 500 rpm, 4640 rpm 30 s, EBR at 1000 rpm, 2000 rpm dry, controlled stop, index, lid up
    iob.set("spin/0/recipe", [[500, 1000, 5, "V9", 300], [4640, 3000, 30, None, 0], [1000, 3000, 2, "V10", 200],
                              [2000, 3000, 10, None, 0], [0, 3000, 0, None, 0]])
    iob.run("spin/0/recipe")
    iob.advance(10.0)
    assert iob.get("spin/0/rpm") == pytest.approx(4640, rel=0.01)  # +-1 % (CTS-SPN-R01)
    assert code_of(iob.run, "spin/0/lid", action="open") == "E_INTERLOCK"
    assert code_of(iob.set, "valve/8/on", True) == "E_INTERLOCK"  # no chuck release while spinning
    iob.advance(50.0)
    st = iob.get("spin/0/state")
    assert st["state"] in ("idle", "stopping")
    iob.advance(2.0)
    rid = iob.start_run("spin/0/index")
    for _ in range(20):
        iob.advance(0.5)
        if rid in iob._pending:
            break
    assert iob.wait(rid)["value"] == "indexed"
    iob.advance(1.5)
    rid = iob.start_run("spin/0/lid", action="open")
    iob.advance(2.0)
    assert iob.wait(rid)["value"] == "open"


def test_cts_refusals(iob):
    iob.force("cts_vac_ok", False)
    iob.advance(0.01)
    assert code_of(iob.set, "spin/0/rpm_set", 1000) == "E_NOVAC"
    iob.release("cts_vac_ok")
    iob.advance(0.01)
    assert code_of(iob.set, "spin/0/rpm_set", 200) == "E_RANGE"   # below 300 rpm
    rid = iob.start_run("spin/0/lid", action="open")
    iob.advance(2.0)
    iob.wait(rid)
    assert code_of(iob.set, "spin/0/rpm_set", 1000) == "E_INTERLOCK"  # lid open
    assert code_of(iob.run, "spin/0/recipe") == "E_BADREQ"            # no recipe loaded


def test_resist_dispense_needs_permit_and_lid(iob):
    iob.run("valve/9/pulse_ms", ms=200)
    iob.force("wet_permit", False)
    iob.advance(0.01)
    assert code_of(iob.run, "valve/9/pulse_ms", ms=200) == "E_SAFETY"


# ---------------------------------------------------------------- WET-BNC (R11, R13)
def wet_rinse_to_clean(iob):
    iob.set("wet/0/drain", "AQ")
    iob.advance(0.2)
    iob.run("wet/0/rinse", ms=30000)
    iob.advance(10.0)
    iob.run("wet/0/di_check")
    iob.advance(16.0)


def test_wet_au_etch_sequence(iob):
    # power-up: AQX and SLV set -> OX/IOD and SOL drains refused until a rinse
    assert code_of(iob.set, "wet/0/drain", "IOD") == "E_NOTCLEAN"
    assert code_of(iob.set, "wet/0/drain", "SOL") == "E_NOTCLEAN"
    # DI inlet check (WET-BNC 4.2) during a rinse to AQ
    iob.set("wet/0/drain", "AQ")
    iob.advance(0.2)
    iob.run("wet/0/rinse", ms=30000)
    iob.advance(10.0)
    assert iob.run("wet/0/di_check") >= 5.0
    iob.advance(16.0)
    latch = iob.get("wet/0/latch")
    assert latch["slv"] is False and latch["aqx"] is False and latch["ec_ok"] is True
    iob.advance(4.5)  # rinse ends
    # etch: IOD drain, puddle at <= 60 rpm, dispense 1 s
    iob.set("wet/0/drain", "IOD")
    iob.advance(0.2)
    iob.set("spin/1/rpm_set", 60)
    iob.advance(1.0)
    assert code_of(iob.run, "wet/0/dispense", line="OX", ms=1000) == "E_NODRAIN"  # OX needs its own drain
    iob.run("wet/0/dispense", line="IOD", ms=1000)
    assert iob.get("wet/0/dispense") == "IOD"
    assert code_of(iob.run, "wet/shutter", action="open") == "E_INTERLOCK"  # no shutter during a dispense
    iob.advance(1.2)
    assert iob.get("wet/0/dispense") == "idle"
    # after an iodide drain the SOL drain stays refused until the next rinse (AQX)
    assert iob.get("wet/0/latch")["aqx"] is True
    assert code_of(iob.set, "wet/0/drain", "SOL") == "E_NOTCLEAN"


def test_wet_solvent_strip_cap_and_limits(iob):
    wet_rinse_to_clean(iob)
    iob.advance(5.0)
    iob.set("wet/0/drain", "SOL")
    iob.advance(0.2)
    assert code_of(iob.set, "spin/1/rpm_set", 300) == "E_RANGE"   # solvent cap 100 rpm (HB6 trips >= 117)
    iob.set("spin/1/rpm_set", 100)
    iob.advance(2.0)
    assert iob.get("spin/1/rpm") == pytest.approx(100, abs=2)
    assert code_of(iob.run, "wet/0/dispense", line="ACE", ms=4000) == "E_RANGE"  # <= 3.5 s (HB7 3.6-4.4 s)
    iob.run("wet/0/dispense", line="ACE", ms=3500)
    iob.advance(4.0)
    assert not iob.fault_events("E_HWMISMATCH")    # the hardware limiter never had to act
    assert iob.state()["overspeed"] is False
    # bowl flow lost: the solvent dispense is refused
    iob.force("sbx_flow", False)
    iob.advance(0.01)
    assert code_of(iob.run, "wet/0/dispense", line="IPA", ms=1000) == "E_NODRAIN"


def test_wet_airflow_loss_30s_purge(iob):
    iob.force("airflow", False)
    iob.advance(0.5)
    iob.release("airflow")
    iob.advance(1.0)
    assert code_of(iob.set, "spin/1/rpm_set", 50) == "E_INTERLOCK"
    iob.advance(30.0)
    iob.set("spin/1/rpm_set", 50)


def test_wet_permit_loss_drops_drain(iob):
    iob.set("wet/0/drain", "AQ")
    iob.advance(0.2)
    iob.force("wet_permit", False)
    iob.advance(0.01)
    assert iob.get("wet/0/drain") == "none"
    assert code_of(iob.set, "wet/0/drain", "AQ") == "E_SAFETY"


def test_waste_full_refuses_drain(iob):
    iob.force("level_AQ", True)
    iob.advance(0.01)
    assert code_of(iob.set, "wet/0/drain", "AQ") == "E_NODRAIN"


def test_di_quality_fails_with_poor_water(iob):
    iob.param("di_ec_us_cm", 0.5)  # 2 MOhm cm DI: below the 5 MOhm cm site requirement
    iob.set("wet/0/drain", "AQ")
    iob.advance(0.2)
    iob.run("wet/0/rinse", ms=20000)
    iob.advance(12.0)
    assert code_of(iob.run, "wet/0/di_check") == "E_DI_QUALITY"


def test_shutter_handoff_sequence(iob):
    # SW-ORC-R11: FFU high -> shutter open -> hand-off -> shutter closed -> FFU back, all <= 20 s
    iob.set("ffu/speed", {"on": True, "setpoint_pa": 3.5})
    iob.advance(20.0)
    assert iob.get("ffu/speed")["cell_dp_pa"] == pytest.approx(3.5, abs=0.3)
    iob.set("ffu/speed", {"high": True})
    rid = iob.start_run("wet/shutter", action="open")
    iob.advance(1.0)
    assert iob.wait(rid)["value"] == "open"
    iob.advance(5.0)
    rid = iob.start_run("wet/shutter", action="close")
    iob.advance(1.0)
    assert iob.wait(rid)["value"] == "closed"
    iob.set("ffu/speed", {"high": False})
    # a forgotten shutter closes itself at 20 s; a forgotten FFU high returns to the loop at 20 s
    iob.set("ffu/speed", {"high": True})
    rid = iob.start_run("wet/shutter", action="open")
    iob.advance(22.0)
    iob.wait(rid)
    assert iob.get("wet/shutter") == "closed"
    assert iob.get("ffu/speed")["high"] is False


def test_ffu_saturation_alarm(iob):
    iob.param("leak", 6.0)  # leakage 6x the estimate: the loop cannot reach 3.5 Pa
    iob.set("ffu/speed", {"on": True})
    iob.advance(25.0)
    assert any(f["code"] == "E_RANGE" and f["path"] == "ffu/speed" for f in iob.faults())


# ---------------------------------------------------------------- CUR-HOT (R02, R12)
def test_cur_soft_bake_profile_and_lid(iob):
    rid = iob.start_run("heater/1/lid", action="close")
    iob.advance(1.5)
    assert iob.wait(rid)["value"] == "closed"
    iob.run("heater/1/profile", steps=[[115, 0, 120]])
    iob.set("heater/1/purge", True)
    iob.advance(400.0, step=1.0)
    assert iob.get("heater/1/temp_c") == pytest.approx(115, abs=0.5)
    assert iob.get("heater/1/state")["state"] in ("profile", "hold")
    assert code_of(iob.set, "heater/1/setpoint_c", 250) == "E_RANGE"
    assert code_of(iob.run, "heater/1/profile", steps=[[210, 10, 10]]) == "E_RANGE"
    iob.set("heater/1/setpoint_c", 0)
    assert iob.get("heater/1/state")["state"] == "off"


def test_autotune_runs_on_the_plant(iob):
    iob.run("heater/1/autotune", setpoint_c=120, hyst_c=0.5, cycles=3)
    for _ in range(80):
        iob.advance(60.0, step=1.0)
        if iob.get("heater/1/autotune")["state"] != "running":
            break
    at = iob.get("heater/1/autotune")
    assert at["state"] == "done" and at["kp"] > 0 and at["ti_s"] > 0
    assert iob.get("heater/1/state")["state"] == "hold"


def test_rtd_fault_turns_heater_off(iob):
    iob.set("heater/1/setpoint_c", 100)
    iob.force("heater1_rtd", False)
    iob.advance(0.2)
    assert iob.get("heater/1/state")["state"] == "off"
    assert code_of(iob.get, "heater/1/temp_c") == "E_SENSOR"


# ---------------------------------------------------------------- R04 watchdog
def test_watchdog(iob):
    iob.set("valve/4/on", True)
    iob.set("heater/1/setpoint_c", 120)
    iob.set("led/scope/current_a", 0.3)
    iob.set("wet/fan_run", True)
    iob.sim("advance", s=1.9)
    assert iob.get("valve/4/on") is True
    iob.sim("advance", s=2.1)
    assert iob.fault_events("E_WATCHDOG")
    assert iob.get("valve/4/on") is False
    assert iob.get("heater/1/state")["state"] == "off"
    assert iob.get("led/scope/current_a") == pytest.approx(0.3)
    assert iob.get("wet/fan_run") is True
    assert code_of(iob.set, "valve/4/on", True) == "E_WATCHDOG"
    iob.clear_faults()
    iob.set("valve/4/on", True)


# ---------------------------------------------------------------- R05 feeders
def test_feeders(iob):
    rid = iob.start_run("feeder/2/advance", pockets=3)
    iob.advance(0.05)
    assert iob.wait(rid)["value"] == 3
    rid = iob.send({"op": "get", "path": "feeder/2/count"})
    iob.advance(0.05)
    assert iob.wait(rid)["value"] == 3
    rid = iob.send({"op": "get", "path": "feeder/2/status"})
    iob.advance(0.05)
    assert iob.wait(rid)["value"] == 1
    rid = iob.send({"op": "set", "path": "feeder/1/peel", "value": 40})
    iob.advance(0.05)
    assert iob.wait(rid)["value"] == 40
    iob.param("feeder_online_3", False)
    rid = iob.start_run("feeder/3/advance", pockets=1)
    iob.advance(0.2)
    r = iob.wait(rid)
    assert r["ok"] is False and r["err"]["code"] == "E_FEEDER"
    assert code_of(iob.run, "feeder/9/advance", pockets=1) == "E_RANGE"


# ---------------------------------------------------------------- R15, R16, SF-11
def test_led_analog_out(iob):
    iob.set("led/scope/current_a", 0.30)
    iob.advance(0.01)
    assert iob.state()["led_dim_v"] == pytest.approx(1.8, abs=1e-3)


def test_dock_and_changer_rules(iob):
    assert code_of(iob.set, "dock/rails", True) == "E_NOTSEATED"
    assert code_of(iob.run, "atc/run", action="open", permit=True, slot=0) == "E_NOTPRESENT"
    iob.param("dock_state", 1)
    iob.advance(0.01)
    iob.set("dock/rails", True)
    rid = iob.start_run("atc/run", action="open", permit=True, slot=0)
    iob.advance(1.0)
    assert iob.wait(rid)["value"] == "open"
    rid = iob.start_run("atc/run", action="close")
    iob.advance(1.0)
    assert iob.wait(rid)["value"] == "locked"
    assert code_of(iob.run, "atc/run", action="open", permit=False, slot=0) == "E_NOTPRESENT"
    iob.force("rck_present_2", True)
    iob.advance(0.01)
    rid = iob.start_run("atc/run", action="open", permit=True, slot=2)
    iob.advance(1.0)
    assert iob.wait(rid)["ok"]


def test_guard_unlock_needs_arm_off(iob):
    assert code_of(iob.run, "safety/guard_unlock", side="L") == "E_INTERLOCK"  # arm powered
    iob.set("safety/arm_off_request", True)
    iob.force("arm_power", False)
    iob.advance(0.01)
    iob.run("safety/guard_unlock", side="R", s=2)
    assert iob.get("safety/guard_unlock")["R"] is True
    iob.advance(2.5)
    assert iob.get("safety/guard_unlock")["R"] is False


def test_hb_mismatch_reported(iob):
    iob.param("wd_fault", True)
    iob.advance(0.01)
    assert iob.fault_events("E_HWMISMATCH")
    iob.param("dohs_fault_dock24", True)
    iob.advance(0.01)
    assert any(f["path"] == "dock/rails 24V" for f in iob.faults())


def test_readback_unavailable(iob):
    # PM Q2 on PR #74: until ELC-IOB fits the read-back bits (MCORE-222) every read-back is "unavailable"
    iob.param("readback_valid", False)
    iob.advance(0.6)
    assert iob.get("hw/readback") == "unavailable"
    assert iob.get("spin/1/state")["zero_hw"] == "unavailable"
    latch = iob.get("wet/0/latch")
    assert latch["aqx_hw"] == "unavailable" and latch["slv"] is True
    assert any(f["code"] == "E_SENSOR" and f["path"] == "hw/readback" for f in iob.faults())
    assert code_of(iob.set, "wet/0/drain", "OX") == "E_NOTCLEAN"  # the model still refuses
    iob.param("readback_valid", True)
    iob.advance(0.5)
    assert iob.get("hw/readback")["wd_ok"] is True
