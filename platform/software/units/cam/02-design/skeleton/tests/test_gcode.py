import math
import re

import numpy as np
import pytest

from mcore_cam.config import CamConfig
from mcore_cam.gcode import Machine, Similarity, StageMap, render, validate


def test_program_uses_only_icd06_codes(tv1_result):
    assert validate(tv1_result.program) == []
    codes = {ln.split()[1] for ln in tv1_result.program.splitlines() if ln and not ln.startswith(";")}
    assert codes <= {"G0", "G1", "G4", "M53", "M100", "M101", "M110", "M111"}
    assert validate("A G1 X0\nC G1 X0\nB M999\n") == ["line 2: C G1 X0", "line 3: B M999"]


def test_force_and_speed_words(tv1_result):
    p = tv1_result.program
    assert "A M100 S2.00 L5.00 K105.5" in p
    assert p.count("A M100") == p.count("A M101") == tv1_result.scribe.stats["paths"]
    assert re.search(r"A G1 X-?\d+\.\d{5} Y-?\d+\.\d{5} F2\.00", p)


def test_registration_and_fine_offsets(tv1_result):
    cfg = tv1_result.cfg
    job = tv1_result.scribe
    th = math.radians(0.3)
    mach = Machine(reg=Similarity(150.0, -80.0, th, 1.00003), tool_offset_um=(12.0, -7.0),
                   coarse=StageMap(origin_mm=(25.0, 25.0)), surface_z_mm=lambda x, y: 0.001 * x / 1000)
    prog = render(job, cfg, mach)
    b = [ln for ln in prog.splitlines() if ln.startswith("B G1")]
    t0 = np.array(job.tiles[0].target)
    c, s = math.cos(th), math.sin(th)
    exp = 1.00003 * np.array([c * t0[0] - s * t0[1], s * t0[0] + c * t0[1]]) + [150 + 12, -80 - 7]
    x, y = (float(v[1:]) for v in b[0].split()[2:4])
    assert x == pytest.approx(exp[0] / 1000 + 25.0, abs=1e-5) and y == pytest.approx(exp[1] / 1000 + 25.0, abs=1e-5)
    fine = [ln for ln in prog.splitlines() if ln.startswith("A G1 X") or ln.startswith("A G0 X")]
    xs = np.array([[float(w[1:]) for w in ln.split()[2:4]] for ln in fine])
    assert np.abs(xs).max() <= cfg.fine_limit_um / 1000 + 0.01


def test_quantisation_and_negative_zero():
    from mcore_cam.gcode import _f
    assert _f(-0.000001) == "0.00000" and _f(1.234567) == "1.23457"


def test_render_header_and_default_machine(tv1_result):
    prog = render(tv1_result.scribe, CamConfig(), header=["hello"])
    assert prog.startswith("; hello\nA M110")
    assert prog.rstrip().endswith("A M111")
