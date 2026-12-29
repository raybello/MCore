"""Python and native plan with the same margins: twin.yaml plan_margin_mm (MCORE-273) and JOINT_PLAN_MARGIN_DEG (MCORE-268)."""
from mcore_orc import kinematics as K
from mcore_orc.twin.validator import Twin, load_config


def test_native_and_python_use_the_twin_yaml_plan_margin(pair):
    twin, native = pair
    want = load_config()["rules"]["plan_margin_mm"]
    assert twin.PLAN_MARGIN == want
    assert native.model.plan_margin == want


def test_native_and_python_enforce_joint_plan_margin_buffer(pair):
    twin, native = pair
    assert native.model.joint_plan_margin == Twin.JOINT_PLAN_MARGIN_DEG
    base = float(twin.rules["joint_margin_deg"])
    q_tight = list(K.HUB_DEG)
    q_tight[2] = float(K.Q_HI[2] / K.D2R) - (base + 0.05)  # 10.05 deg: inside [10.0, 11.0)
    assert twin.pose_ok(q_tight, "none", False, ("RCK",)) is False
    assert native.pose_ok(q_tight, "none", False, ("RCK",)) is False

    # Runtime check_path allows 10.05 deg on both; plan mode refuses on both
    path = [list(K.HUB_DEG), q_tight]
    r_py = twin._check_path(path, "none", False, ("RCK",))
    r_na = native.check_path(path, "none", False, ("RCK",))
    assert not any(v.a == "joints" for v in r_py.violations)
    assert not any(v.a == "joints" for v in r_na.violations)

    twin._tilt_plan = 1
    try:
        r_py_p = twin._check_path(path, "none", False, ("RCK",))
        r_na_p = native.check_path(path, "none", False, ("RCK",))
    finally:
        twin._tilt_plan = 0
    assert any(v.a == "joints" and v.b == "limits" for v in r_py_p.violations)
    assert any(v.a == "joints" and v.b == "limits" for v in r_na_p.violations)
