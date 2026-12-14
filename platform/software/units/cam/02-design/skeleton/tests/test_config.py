import pytest

from mcore_cam.config import CamConfig


@pytest.mark.parametrize("w,n", [(3.0, 10), (5.0, 6), (8.0, 4)])
def test_pass_count_matches_calc_c5(w, n):
    cfg = CamConfig.from_dict({"scribe": {"line_width_um": w}})
    got, p = cfg.pass_count(20.0)
    assert got == n
    assert p <= w * 0.7 + 1e-9
    assert (got - 1) * p + w == pytest.approx(20.0)


def test_pass_count_edges():
    cfg = CamConfig()
    assert cfg.pass_count(5.0) == (1, 0.0)
    with pytest.raises(ValueError):
        cfg.pass_count(4.0)


def test_from_dict_rejects_unknown_and_converts_lists():
    with pytest.raises(ValueError):
        CamConfig.from_dict({"nope": 1})
    c = CamConfig.from_dict({"power_nets": ["A", "B"], "design_origin_um": [1.0, 2.0]})
    assert c.power_nets == ("A", "B") and c.design_origin_um == (1.0, 2.0)
    assert c.to_dict()["scribe"]["force_mN"] == 2.0
