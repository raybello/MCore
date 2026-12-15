# Cell model: tool IDs (ICD-02 §2.7), tool and wafer state machines (SW-ORC-R03, R20).
import pytest

from mcore_orc.model import CellModel, ModelError, classify_id, id_voltage


def test_tool_ids_round_trip():
    for code in range(1, 7):
        assert classify_id(id_voltage(code)) == code
    assert classify_id(3.3) is None
    assert classify_id(id_voltage(6) + 0.1) == 6  # inside the decision window
    with pytest.raises(ValueError):
        classify_id("unavailable")


def test_tool_moves():
    m = CellModel.default()
    assert [t.location for t in m.tools.values()] == [f"RCK:{i}" for i in range(1, 6)]
    m.move_tool("scribe", "FLANGE")
    with pytest.raises(ModelError):
        m.move_tool("probe", "FLANGE")      # one tool on the flange
    m.move_tool("scribe", "DOCK")
    with pytest.raises(ModelError):
        m.move_tool("scribe", "RCK:2")      # dock -> rack is not a legal move
    m.move_tool("scribe", "FLANGE")
    with pytest.raises(ModelError):
        m.move_tool("scribe", "RCK:2")      # not its slot
    m.move_tool("scribe", "RCK:1")


def test_wafer_moves_and_flat():
    m = CellModel.default()
    (w,) = m.load_cassette([3])
    with pytest.raises(ModelError):
        m.move_wafer(w.id, "WIO-PAL")       # must go through the paddle
    m.move_wafer(w.id, "PADDLE")
    m.move_wafer(w.id, "WIO-PAL")
    assert w.flat_aligned
    m.move_wafer(w.id, "PADDLE")
    m.move_wafer(w.id, "PRS-CHK")
    assert w.flat_aligned                   # straight from WIO-PAL
    m.move_wafer(w.id, "PADDLE")
    m.move_wafer(w.id, "CUR-HOT")
    m.move_wafer(w.id, "PADDLE")
    m.move_wafer(w.id, "PRS-CHK")
    assert not w.flat_aligned               # via CUR: not flat-critical ready (MCORE-208)
    snap = m.snapshot()
    assert snap["wafers"][0]["location"] == "PRS-CHK"
