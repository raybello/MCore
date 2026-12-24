"""Roof SF-13 detector keep-out, enforced by SW-ORC for every move, free jog included (SW-ORC design §7, detector keep-out).

Plane: [MCORE-168](https://plane.raybello.com/voltpak/browse/MCORE-168/) (ARM-INT / SW-ORC)

Two layers: the arm driver refuses a path that would enter a box (ARM_E05, the arm does not start), and the twin
carries the boxes as static bodies of group KEEPOUT (rule 0 mm, red), so plans and dry runs refuse them too.
The jog targets are joint vectors inside the URDF limits less the 10 deg guard where the elbow (link4) enters the box;
the straight joint path from park reaches that box first.
"""
import importlib.util

import numpy as np
import pytest

from mcore_orc import kinematics as K
from mcore_orc import paths
from mcore_orc.clock import SimClock
from mcore_orc.devices.arm import ArmDriver, ArmSim
from mcore_orc.devices.base import DeviceError
from mcore_orc.twin.keepout import KeepOut, boxes_from_config
from mcore_orc.twin.validator import load_config

from .conftest import run

TOWARD = {"SF-13 B13 smoke": [62.1, -46.7, -160.8, 32.6, 50.8, -18.6],
          "SF-13 B18 heat": [97.4, -41.4, -117.6, 30.7, 58.7, 133.5]}


@pytest.fixture(scope="module")
def ko():
    return KeepOut.from_config()


def _pwr_params():
    p = paths.repo_root() / "platform/electronics/units/power-safety/02-design/calcs/pwr_params.py"
    spec = importlib.util.spec_from_file_location("pwr_params_for_keepout", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_boxes_are_the_elc_pwr_detectors_plus_30_mm():
    """One source: the box is the ELC-PWR detector cylinder (pwr_params DET, DET2, under the roof) grown by 30 mm."""
    P = _pwr_params()
    cfg = load_config()
    assert cfg["keepout"]["margin_mm"] == 30.0
    deck = cfg["walls"]["deck_z"]
    boxes = {b.name: b for b in boxes_from_config(cfg)}
    for name, key in (("SF-13 B13 smoke", "B13 smoke"), ("SF-13 B18 heat", "B18 heat")):
        d = P.DETS[key]
        b = boxes[name]
        r = d["d"] / 2
        assert b.lo == pytest.approx((d["cx"] - r - 30, d["cy"] - r - 30, deck + P.CEIL_ABOVE_DECK - d["h"] - 30))
        assert b.hi == pytest.approx((d["cx"] + r + 30, d["cy"] + r + 30, deck + P.CEIL_ABOVE_DECK + 30))


def test_boxes_contain_the_detector_cad_with_the_margin(twin):
    """The ELC-PWR export's detector parts lie inside each box with >= 29 mm on every side (30 mm less the CAD's
    tessellation of the cylinder)."""
    boxes = {b.name: b for b in boxes_from_config(twin.cfg)}
    found = 0
    for p in twin.geo.parts:
        if p.unit != "ELC-PWR" or "det_SF13" not in p.name:
            continue
        b = boxes["SF-13 B13 smoke" if "B13" in p.name else "SF-13 B18 heat"]
        lo, hi = p.verts.min(0), p.verts.max(0)
        assert np.all(lo - np.array(b.lo) >= 29.0) and np.all(np.array(b.hi) - hi >= 29.0), (p.name, lo, hi)
        found += 1
    assert found == 2


@pytest.mark.parametrize("box", list(TOWARD))
def test_free_jog_toward_a_detector_is_refused_before_the_arm_moves(box):
    async def go():
        arm = ArmDriver(ArmSim(tool="fork"), SimClock())
        arm.set_mode("maintenance", key_in_maint=True)    # development mode: free jog at 250 mm/s
        q0 = arm.state().q_deg
        with pytest.raises(DeviceError) as e:
            await arm.move_path([TOWARD[box]], "free")
        assert e.value.code == "ARM_E05" and box in str(e.value)
        assert arm.state().q_deg == q0 and not arm.state().moving   # refused before it started
    run(go())


@pytest.mark.parametrize("box", list(TOWARD))
def test_stepwise_jog_stops_outside_the_box(box, ko):
    """Jog in 1 deg steps toward the detector: every accepted step leaves every body outside the box, and the first
    refused step is refused while the arm is still outside it."""
    async def go():
        arm = ArmDriver(ArmSim(tool="fork"), SimClock(), keepout=ko)
        a, b = np.array(K.PARK_DEG), np.array(TOWARD[box])
        n = int(np.ceil(np.abs(b - a).max()))
        refused = None
        for k in range(1, n + 1):
            q = list(a + (b - a) * k / n)
            try:
                await arm.move_path([q], "free")
            except DeviceError as e:
                refused = e
                break
            assert min(ko.min_gap_mm(arm.state().q_deg, "fork").values()) > 0.0
        assert refused is not None and refused.code == "ARM_E05"
        gap = ko.min_gap_mm(arm.state().q_deg, "fork")[box]
        assert gap > 0.0
        return gap
    gap = run(go())
    assert gap < 40.0   # the gate is tight: it stops the jog within a few steps of the box, not far away


def test_twin_refuses_a_pose_in_a_box(twin):
    """The twin carries the boxes as KEEPOUT static bodies at rule 0: a pose in a box is red in every check."""
    r = twin.check_pose(TOWARD["SF-13 B13 smoke"], tool="fork")
    bad = [p for p in r.violations if p.b.startswith("SW-ORC-KEEPOUT")]
    assert not r.ok and bad and all(p.status == "red" and p.rule_mm == 0.0 for p in bad)
    assert any("B13" in p.b for p in bad)


def test_park_hub_and_the_hand_offs_keep_clear(ko):
    """Every taught hand-off and tool path, park and both hubs pass the gate (taught paths stay >= 88.6 mm from the
    heat detector, ELC-PWR calc N)."""
    from mcore_orc import poses as P
    for q, tool in ((K.PARK_DEG, "fork"), (K.HUB_DEG, "fork"), (K.HUB_WAFER_DEG, "fork"), (K.PARK_DEG, None)):
        assert not ko.pose_hits(list(q), tool)
    plans = [P.wafer_path(s, k, slot) for s, slots in (("WIO-CAS", (1, 5)), ("WIO-PAL", (None,)),
                                                       ("CTS-SPN", (None,)), ("WET-BNC", (None,)),
                                                       ("CUR-HOT", (None,)), ("PRS-CHK", (None,)))
             for k in ("pick", "place") for slot in slots]
    plans += [P.tool_path(w, k) for w in ("RCK:1", "RCK:2", "RCK:3", "RCK:4", "RCK:5", "PRS-DCK")
              for k in ("couple", "release")]
    for pl in plans:
        assert pl.ok, pl.error
        tool = "fork" if pl.tool == "fork" else None
        assert ko.check_path(pl.all_q(), tool) is None, pl.name
