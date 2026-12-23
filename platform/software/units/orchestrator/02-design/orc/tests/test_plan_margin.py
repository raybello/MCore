"""The planner margin is a twin.yaml setting (MCORE-273): the Python twin reads it, no built-in value."""
import yaml

from mcore_orc.twin.validator import Twin, load_config


def test_plan_margin_comes_from_twin_yaml():
    cfg = load_config()
    assert cfg["rules"]["plan_margin_mm"] == 0.5          # no value change when it moved out of the code
    assert Twin().PLAN_MARGIN == cfg["rules"]["plan_margin_mm"]


def test_plan_margin_follows_the_setting(monkeypatch):
    cfg = yaml.safe_load(yaml.safe_dump(load_config()))
    cfg["rules"]["plan_margin_mm"] = 2.0
    assert Twin(config=cfg).PLAN_MARGIN == 2.0
