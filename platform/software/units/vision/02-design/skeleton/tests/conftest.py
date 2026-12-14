import numpy as np
import pytest

from mcore_vision import synth
from mcore_vision.fiducial import CrossSpec

UM_PER_PX = 0.345
ROI = (1224 - 256, 1024 - 256, 512, 512)  # 512 x 512 around the optical axis


@pytest.fixture
def optics():
    return synth.Optics(theta_rad=3e-3)  # 3 mrad camera rotation, rows flipped vs stage +Y


@pytest.fixture
def rng():
    return np.random.default_rng(1234)


def f1_spec(optics):
    """ICD-05 section 5.2 local fiducial: 100 um cross, 20 um line."""
    return CrossSpec.from_um(100, 20, optics.um_per_px, dark=True, sigma_um=optics.sigma_um())


def true_px(optics, stage_xy, roi=ROI):
    """Pixel (ROI coordinates) where a feature at chuck (0, 0) appears with the stage at stage_xy."""
    c0 = np.array(optics.axis_px())
    p = c0 + np.linalg.solve(optics.matrix(), np.asarray(stage_xy, float))
    return p - np.array(roi[:2])
