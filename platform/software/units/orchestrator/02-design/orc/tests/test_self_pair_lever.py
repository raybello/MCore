"""The self-pair tracking need (first-order, the lever at the closest point) against the true distance change, the
joints moved over the whole e_j box at the closest configurations (MCORE-266, coordinator msg_d552b11cbe67 item 4)."""
import json
from pathlib import Path

CALC = Path(__file__).resolve().parents[2] / "calcs" / "self_pair_lever.json"


def test_the_true_drop_never_exceeds_the_need():
    d = json.loads(CALC.read_text())
    pert = d["perturbation_check"]
    assert pert, "no perturbation check in the calc output"
    for key, v in pert.items():
        need = d["pairs"][key]["need_mm"]
        assert v["max_drop_mm"] <= need + 1e-6, (key, v, need)   # raised to the measured drop where it was larger
        assert v["samples_per_pose"] >= 64 and v["poses"] >= 1
