"""PRC-RCP questions for SW-ORC (Q7, Q8, Q12, Q15), accepted by the PM review 2026-12-21 (PRC-RCP 03-review/review.md).

Plane: [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/), for SW-ORC
[MCORE-54](https://plane.raybello.com/voltpak/browse/MCORE-54/).
"""
import pytest
import yaml

from mcore_orc import actions as A
from mcore_orc import paths
from mcore_orc.engine import SequenceError, validate_steps
from mcore_orc.recipes_lib import parse_recipe

PRC = paths.repo_root() / "platform/process/units/recipes/02-design/recipes"
TV1 = paths.repo_root() / "platform/software/units/orchestrator/02-design/orc/mcore_orc/recipes/tv1.yaml"


def _args(recipe: dict, step_id: str) -> dict:
    return next(s for s in recipe["flow"] if s["id"] == step_id)["args"]


def test_tv1_takes_the_prc_rcp_values():
    """Q7 scribe 3.6 mN, Q8 Au etch 133 s: the tv1 values are the PRC-RCP nominal values and prc-tv1's."""
    win = yaml.safe_load((PRC / "process-windows.yaml").read_text())["steps"]
    prc = yaml.safe_load((PRC / "prc-tv1.yaml").read_text())
    tv1 = yaml.safe_load(TV1.read_text())
    assert tv1["version"] == "0.2.0" and tv1["status"] == "draft" and tv1["signed_by"] is None
    assert _args(tv1, "scribe")["force_mn"] == win["scribe"]["force_mn"]["nominal"] == 3.6
    assert _args(tv1, "wet")["au_etch_s"] == win["wet"]["au_etch_s"]["nominal"] == _args(prc, "wet")["etch_s"] == 133
    assert _args(tv1, "wet")["cr_etch_s"] == win["wet"]["cr_etch_s"]["nominal"] == 30
    assert _args(tv1, "plate_sb")["temp_c"] == win["soft_bake"]["wafer_c"]["nominal"] == _args(prc, "plate_sb")["temp_c"]
    assert _args(tv1, "plate_cure")["temp_c"] == win["cure"]["wafer_mean_c"]["nominal"] == \
        _args(prc, "plate_cure")["temp_c"]
    assert [(s["id"], s["action"]) for s in tv1["flow"]] == [(s["id"], s["action"]) for s in prc["flow"]]
    parse_recipe(TV1.read_text())                            # schema + action arguments


def test_new_defaults_reproduce_the_old_commands():
    """Q12: a recipe without the new arguments commands what SW-ORC commanded before (defaults = today's values)."""
    assert (A.pulse_ms("V9", 2.0), A.pulse_ms("V10", 0.5)) == (300, 200)          # CTS resist, EBR
    assert (A.pulse_ms("IOD", 4.0), A.pulse_ms("OX", 4.0)) == (1000, 1000)       # WET Au, Cr puddles
    assert (A.pulse_ms("ACE", 3.0), A.pulse_ms("IPA", 4.0)) == (3000, 3500)      # acetone, IPA chase
    v = A.WetProcess.values({"etch_s": 60})
    assert v["au_etch_s"] == 60 and v["cr_etch_s"] == 30 and A.WetProcess.est_s(v) == pytest.approx(456.0)
    assert (A.SOFTBAKE_OFFSET_C, A.CURE_OFFSET_C) == (2.1, 2.6)                   # Q15: kept until D8


def test_q8_default_au_etch_is_133_s():
    """No recipe silently gets the 60 s Au etch: the default is the PRC-RCP 133 s (calcs D); Cr stays 30 s."""
    v = A.WetProcess.values({})
    assert v["au_etch_s"] == 133.0 and v["cr_etch_s"] == 30.0
    assert A.WetProcess.est_s(v) == pytest.approx(456.0 + 73.0)


def test_q7_default_scribe_force_is_3_6_mn():
    assert A.SCRIBE_FORCE_MN == 3.6


def test_etch_alias_conflict_is_refused():
    sp = A.ACTIONS["wet_process"].plan(_Ctx(), {"etch_s": 60, "au_etch_s": 133})
    assert any("alias" in e for e in sp.errors)


def test_plate_setpoint_limit_and_offset_override():
    """PRC-RCP-R11: no plate setpoint above 195 °C; offset_c overrides the calibration file (Q15)."""
    assert A.Hotplate.setpoint({"process": "cure", "temp_c": 151}) == pytest.approx(153.6)
    assert A.Hotplate.setpoint({"process": "cure", "temp_c": 151, "offset_c": 2.7}) == pytest.approx(153.7)
    assert A.ACTIONS["hotplate"].plan(_Ctx(), {"process": "cure", "temp_c": 195}).errors
    assert not A.ACTIONS["hotplate"].plan(_Ctx(), {"process": "cure", "temp_c": 192}).errors


def test_solvent_volumes_stay_within_one_fw_io_pulse():
    """The IPA argument cannot ask for more than one 3500 ms FW-IO solvent pulse at the calibrated rate."""
    assert A.ACTIONS["wet_process"].schema["properties"]["ipa_ml"]["maximum"] <= A.solvent_ml_max("IPA") + 0.01
    with pytest.raises(SequenceError):
        validate_steps([{"action": "wet_process", "args": {"ipa_ml": 5}}])


def test_new_arguments_and_top_level_fields_validate():
    validate_steps([{"action": "coat", "args": {"spin_rpm": 4640, "spin_s": 30, "dispense_ml": 2.5, "spread_rpm": 600,
                                                "spread_s": 6, "ebr_ml": 0.6}},
                    {"action": "hotplate", "args": {"process": "soft_bake", "temp_c": 115, "offset_c": 2.17}},
                    {"action": "scribe", "args": {"tiles": 4, "force_mn": 3.6, "speed_mm_s": 5.0}},
                    {"action": "wet_process", "args": {"au_etch_s": 133, "cr_etch_s": 30, "au_ml": 4, "cr_ml": 4,
                                                       "strip_s": 60, "strip_puddles": 2, "ipa_ml": 4}},
                    {"action": "dispense", "args": {"dots": 4, "pulse_ms": 122, "pressure_bar": 2.5}}])
    import json

    import jsonschema
    schema = json.loads((paths.repo_root() / "platform/software/units/orchestrator/02-design/orc/mcore_orc/schemas/"
                                             "recipe.schema.json").read_text())
    doc = yaml.safe_load(TV1.read_text())
    doc.update({"signed_date": None, "data": ["platform/process/units/recipes/05-verification/doe/d3.csv"],
                "spc": None, "materials": [{"name": "S1813", "lot": "A1", "opened": "2026-12-23", "life_h": 4380}]})
    jsonschema.validate(doc, schema)


class _Ctx:
    cell = None
    model = None
