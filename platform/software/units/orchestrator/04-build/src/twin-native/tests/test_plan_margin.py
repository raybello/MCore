"""Python and native plan with the same margin, read from twin.yaml rules.plan_margin_mm (MCORE-273)."""
from mcore_orc.twin.validator import load_config


def test_native_and_python_use_the_twin_yaml_plan_margin(pair):
    twin, native = pair
    want = load_config()["rules"]["plan_margin_mm"]
    assert twin.PLAN_MARGIN == want
    assert native.model.plan_margin == want
