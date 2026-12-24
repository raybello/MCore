# Recipes (SW-ORC-R02) and the one-hotplate scheduler (SW-ORC-R10, R13, R15).
import pytest

from mcore_orc.actions import seat_shift
from mcore_orc.engine import SequenceError
from mcore_orc.model import CellModel
from mcore_orc.recipes_lib import check_one_hotplate, list_recipes, load_recipe, parse_recipe, schedule


class _Cell:  # the scheduler only needs a model
    def __init__(self):
        self.model = CellModel.default()
        self.model.tools["fork"].location = "FLANGE"


def test_recipes_load_and_hash():
    names = {r["name"]: r for r in list_recipes()}
    assert {"tv1", "e2e-smoke"} <= set(names)
    r = load_recipe("tv1")
    assert r.version == "0.2.0" and len(r.sha256) == 64


def test_recipe_errors_have_paths():
    with pytest.raises(SequenceError) as e:
        parse_recipe("name: X\nversion: 1\nflow: []\n")
    paths = {x["path"] for x in e.value.errors}
    assert "$.name" in paths and "$.version" in paths and "$.flow" in paths
    with pytest.raises(SequenceError) as e:
        parse_recipe("name: x1\nversion: 1.0.0\nflow:\n  - {action: lid, args: {station: Q, position: open}}\n")
    assert e.value.errors[0]["path"] == "flow[0].args.station"
    with pytest.raises(SequenceError):
        parse_recipe("name: [unclosed\n")


def test_seat_shift_lot_feed_forward():
    assert seat_shift(99.5) == pytest.approx(0.306, abs=0.002)   # WIO-CAS cas_calcs F
    assert seat_shift(100.5) == pytest.approx(-0.305, abs=0.002)
    assert seat_shift(100.0) == 0


def test_tv1_two_wafers_soft_bake_before_cure():
    steps = schedule(load_recipe("tv1"), [1, 2], _Cell())
    ids = [s["id"] for s in steps]
    assert ids.index("W02.soft_bake") < ids.index("W01.cure")      # SW-ORC-R10
    assert ids.index("W02.park_in_slot") < ids.index("W01.to_pal3")  # W02 waits in its slot
    first = [s for s in steps if s["action"] == "transfer" and s["args"]["from"] == "WIO-CAS"]
    assert all(s["args"]["to"] == "WIO-PAL" for s in first)        # SW-ORC-R13 first pick to WIO-PAL
    bad = [dict(s) for s in steps]
    i, j = ids.index("W02.soft_bake"), ids.index("W01.cure")
    bad[i], bad[j] = bad[j], bad[i]
    with pytest.raises(SequenceError):
        check_one_hotplate(bad)


def test_single_wafer_order():
    steps = schedule(load_recipe("e2e-smoke"), [2], _Cell())
    assert steps[0]["action"] == "di_check"
    assert steps[1]["args"] == {"from": "WIO-CAS", "slot": 2, "to": "WIO-PAL"}
    assert steps[-1]["args"]["to_slot"] == 2
