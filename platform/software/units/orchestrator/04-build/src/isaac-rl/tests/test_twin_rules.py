"""Phase 3 (MCORE-265): twin rules read from their sources, and the rule selection copied from the twin."""

import math

import numpy as np
import pytest

from mcore_isaac_rl import twin_rules as T
from mcore_isaac_rl.sources import find_repo_root
from mcore_isaac_rl.twin_rules import CradleZone, RuleClass


@pytest.fixture(scope="module")
def rules():
    return T.load_twin_rules()


def _line(ref: str) -> str:
    path, line = ref.rsplit(":", 1)
    return (find_repo_root() / path).read_text(encoding="utf-8").splitlines()[int(line) - 1]


def test_rules_come_from_twin_yaml_with_lines(rules):
    for name, sv in rules.pair.items():
        assert sv.path == T.TWIN_YAML_REL
        assert name in _line(sv.ref)
    assert rules.value("arm_other_station") > 0
    assert set(rules.structure) >= {"ARM", "ENC", "DECK", "ELC"}
    assert "fit_floor" in _line(rules.cradle["fit_floor"].ref)
    assert "SELF_RULE_MM" in _line(rules.self_rule.ref)
    assert "SMIN_MIN" in _line(rules.sigma_min.ref)
    assert rules.wafer_t_max.value >= rules.wafer_t.value
    assert all(p["ref"].startswith(T.TWIN_YAML_REL) for p in rules.pair_overrides)
    rows = rules.table()
    assert any(r["rule"] == "rules.arm_walls" for r in rows)
    assert all(r["source"] for r in rows)


def test_plane_summary_compared(rules):
    rows = T.compare_with_plane(rules)
    by = {r["rule"]: r for r in rows}
    assert by["arm_other_station"]["status"] == "same"
    assert by["sigma_min_m_rad"]["ref"].startswith(T.ARM_STUDY_REL)
    assert any("not in the Plane list" in r["status"] for r in rows)
    # a different Plane value is reported, and the source wins
    old = T.PLANE_SUMMARY["arm_walls"]
    T.PLANE_SUMMARY["arm_walls"] = old + 1
    try:
        assert {r["rule"]: r for r in T.compare_with_plane(rules)}["arm_walls"]["status"].startswith("DIFFERENT")
    finally:
        T.PLANE_SUMMARY["arm_walls"] = old


def test_provisional_exclusions_refused(tmp_path):
    src = (find_repo_root() / T.TWIN_YAML_REL).read_text(encoding="utf-8")
    bad = tmp_path / "twin.yaml"
    bad.write_text(src.replace("provisional_exclusions: {}", "provisional_exclusions: {x: {reason: r}}"),
                   encoding="utf-8")
    with pytest.raises(ValueError, match="provisional_exclusions"):
        T.load_twin_rules(twin_yaml=bad)


STATIC = [  # key, unit, station, part, structure, mount, cradle, articulation
    dict(key="CTS-SPN", unit="CTS-SPN", station="CTS-SPN", part="", structure=False, mount=False, cradle=False,
         articulation=None, deviation=0.5),
    dict(key="CTS-SPN|CTS-SPN.lid", unit="CTS-SPN", station="CTS-SPN", part="", structure=False, mount=False,
         cradle=False, articulation={"key": "CTS-SPN.lid", "overhead": True}, deviation=0.6),
    dict(key="PRS-DCK", unit="PRS-DCK", station="PRS", part="", structure=False, mount=False, cradle=False,
         articulation=None, deviation=0.1),
    dict(key="ARM-INT|mount:ARM-INT-P01 riser top plate", unit="ARM-INT", station="ARM",
         part="ARM-INT-P01 riser top plate", structure=True, mount=True, cradle=False, articulation=None,
         deviation=0.4),
    dict(key="ARM-INT|part:ARM-INT-P08 park cradle head link3", unit="ARM-INT", station="ARM",
         part="ARM-INT-P08 park cradle head link3", structure=True, mount=False, cradle=True, articulation=None,
         deviation=0.2),
    dict(key="FRM-ENC|part:panel", unit="FRM-ENC", station="ENC", part="panel", structure=True, mount=False,
         cradle=False, articulation=None, deviation=2.0),
    dict(key="ARM-WEE", unit="ARM-WEE", station="RCK", part="", structure=False, mount=False, cradle=False,
         articulation=None, deviation=0.7),
]
MOVING = [
    dict(name="link1", report="link1", kind="link", model="spheres", deviation=0.0),
    dict(name="link3", report="link3", kind="link", model="spheres", deviation=0.0),
    dict(name="link3~v", report="link3", kind="link", model="vendor", deviation=0.8),
    dict(name="link3~f", report="link3", kind="link", model="vendorface", deviation=0.8),
    dict(name="fork-neck", report="fork-neck", kind="tool", model="mesh", deviation=0.1),
    dict(name="tool-docking", report="tool-docking", kind="tool", model="mesh", deviation=0.0),
]


@pytest.fixture(scope="module")
def tables(rules):
    return T.build_rule_tables(rules, STATIC, MOVING)


def _select(tables, own=(), lid=0.0, zone=CradleZone.NONE, absent=(), present=None):
    own_mask = np.array([[s in own for s in tables.station_names]])
    art = np.array([[lid]])
    absent_u = np.array([[u in absent for u in tables.unit_names]])
    pres = np.ones((1, len(MOVING)), bool) if present is None else np.array([present])
    return T.select_rules(np, tables, own_mask, art, np.array([int(zone)]), absent_u, pres)


def test_rule_selection_matches_the_twin(rules, tables):
    v = rules.value
    rule, cls, chk = _select(tables)
    b, s = {m["name"]: i for i, m in enumerate(MOVING)}, {m["key"]: i for i, m in enumerate(STATIC)}
    assert rule[0, b["link1"], s["CTS-SPN"]] == v("arm_other_station")
    assert cls[0, b["fork-neck"], s["CTS-SPN"]] == RuleClass.TOOL_OTHER_STATION
    # own station, lid closed -> tool own; lid raised -> raised-lid rule on the overhead lid only
    rule, cls, _ = _select(tables, own=("CTS-SPN",))
    assert rule[0, b["link1"], s["CTS-SPN"]] == v("arm_own_station")
    assert rule[0, b["fork-neck"], s["CTS-SPN|CTS-SPN.lid"]] == v("tool_own_station")
    rule, cls, _ = _select(tables, own=("CTS-SPN",), lid=1.0)
    assert rule[0, b["fork-neck"], s["CTS-SPN|CTS-SPN.lid"]] == v("tool_raised_lid")
    assert cls[0, b["fork-neck"], s["CTS-SPN|CTS-SPN.lid"]] == RuleClass.TOOL_RAISED_LID
    assert rule[0, b["fork-neck"], s["CTS-SPN"]] == v("tool_own_station")
    # pair override (PRS-DCK) and the disabled docking-tool pair
    rule, cls, _ = _select(tables)
    assert cls[0, b["fork-neck"], s["PRS-DCK"]] == RuleClass.PAIR_RULE and rule[0, b["fork-neck"], s["PRS-DCK"]] == 2.0
    assert rule[0, b["tool-docking"], s["PRS-DCK"]] <= T.DISABLED
    # structure: enclosure rule, mount contact skipped, cradle only for vendor link models
    assert rule[0, b["link3"], s["FRM-ENC|part:panel"]] == float(rules.structure["ENC"].value)
    assert cls[0, b["link3"], s["FRM-ENC|part:panel"]] == RuleClass.STRUCT_ENC
    assert rule[0, b["link1"], s["ARM-INT|mount:ARM-INT-P01 riser top plate"]] == -math.inf
    assert rule[0, b["link3"], s["ARM-INT|part:ARM-INT-P08 park cradle head link3"]] == -math.inf   # spheres
    assert rule[0, b["link3~v"], s["ARM-INT|part:ARM-INT-P08 park cradle head link3"]] == \
        float(rules.structure["ARM"].value)
    assert rule[0, b["link3~v"], s["CTS-SPN"]] == -math.inf                                         # vendor
    assert rule[0, b["link3~f"], s["CTS-SPN"]] == v("arm_other_station")                          # vendor faces
    assert rule[0, b["link3~f"], s["ARM-INT|part:ARM-INT-P08 park cradle head link3"]] == -math.inf


def test_cradle_zones_and_seat(rules, tables):
    s = {m["key"]: i for i, m in enumerate(STATIC)}
    b = {m["name"]: i for i, m in enumerate(MOVING)}
    head = s["ARM-INT|part:ARM-INT-P08 park cradle head link3"]
    rule, cls, _ = _select(tables, zone=CradleZone.FIT)
    assert rule[0, b["link3~v"], head] == -math.inf                       # seating link on its own head
    assert rule[0, b["fork-neck"], head] == float(rules.cradle["fit_floor"].value)
    assert cls[0, b["fork-neck"], head] == RuleClass.CRADLE_FIT
    rule, cls, _ = _select(tables, zone=CradleZone.APPROACH)
    assert rule[0, b["link3~v"], head] == float(rules.cradle["zone_floor"].value)
    assert cls[0, b["link3~v"], head] == RuleClass.CRADLE_ZONE


def test_absent_units_and_bodies(tables):
    s = {m["key"]: i for i, m in enumerate(STATIC)}
    rule, _, chk = _select(tables, absent=("ARM-WEE",))
    assert not chk[0, :, s["ARM-WEE"]].any()
    rule, _, chk = _select(tables, present=[True, True, True, True, False, True])
    assert not chk[0, 4].any()


def test_status_and_kinematic_helpers():
    d = np.array([-1.0, 0.0, 1.0, 25.0, -5.0])
    r = np.array([10.0, 10.0, 10.0, 10.0, -1e9])
    assert T.status_of(np, d, r).tolist() == [2, 2, 1, 0, 0]
    park = np.array([-147.5, -80.0, -30.0, -8.0, -8.0, -90.0])
    ext = park + np.array([0.0, 3.828, -1.241, 3.659, 0.0, 0.0])
    q = np.stack([park, park + 0.5 * (ext - park), park + [0.2, 0, 0, 0, 0, 0], park + [0, 0, 0, 0, 0, 20.0],
                  park + [30.0, 0, 0, 0, 0, 0]])
    on = T.on_leg(np, q, park, ext)
    assert on.tolist() == [True, True, False, False, False]
    flange = np.zeros((5, 3))
    flange[3] = [10.0, 0, 0]
    flange[4] = [10.0, 0, 0]
    z = T.cradle_zone(np, q, flange, park, ext, np.zeros(3), 60.0)
    assert z.tolist() == [CradleZone.FIT, CradleZone.FIT, CradleZone.FIT, CradleZone.APPROACH, CradleZone.NONE]
    jm = T.joint_margin_deg(np, np.array([[0.0, -10.0]]), np.array([-160.0, -180.0]), np.array([160.0, 0.0]))
    assert jm.tolist() == [10.0]
    pairs = T.self_pairs(["base_link", "link1", "link2", "link3"], ["tool-fork", "wafer"], {"tool-fork": "link3"})
    assert ("base_link", "link2", True) in pairs and ("base_link", "link3", False) in pairs
    assert ("link3", "tool-fork", False) not in pairs and ("link3", "wafer", False) in pairs
