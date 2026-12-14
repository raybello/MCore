"""Template-free shift measurement by phase correlation with upsampled-DFT refinement (SW-VIS-R02, R08).

Used to track any texture (e.g. scribed lines, the drift log on an arbitrary feature) when no cross fiducial is
in view. Algorithm: Guizar-Sicairos, Thurman & Fienup, "Efficient subpixel image registration algorithms",
Opt. Lett. 33, 156 (2008): integer peak of the normalised cross-power spectrum, then a local DFT upsampled by
`upsample` around it. A Hann window suppresses edge leakage.
"""
from __future__ import annotations

import numpy as np


def _upsampled_dft(data: np.ndarray, region: int, upsample: int, off_r: float, off_c: float) -> np.ndarray:
    nr, nc = data.shape
    kc = np.fft.ifftshift(np.arange(nc)) - nc // 2
    kr = np.fft.ifftshift(np.arange(nr)) - nr // 2
    xs = np.arange(region) - off_c
    ys = np.arange(region) - off_r
    col = np.exp((-2j * np.pi / (nc * upsample)) * np.outer(kc, xs))
    row = np.exp((-2j * np.pi / (nr * upsample)) * np.outer(ys, kr))
    return row @ data @ col


def phase_correlate(ref: np.ndarray, img: np.ndarray, upsample: int = 100, window: bool = True,
                    ) -> tuple[float, float, float]:
    """Shift (du, dv) in px such that img(x) ~= ref(x - d). Returns (du, dv, peak) with peak in 0..1."""
    a = np.asarray(ref, dtype=np.float64)
    b = np.asarray(img, dtype=np.float64)
    a = a - a.mean()
    b = b - b.mean()
    if window:
        w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
        a, b = a * w, b * w
    fa, fb = np.fft.fft2(a), np.fft.fft2(b)
    r = fb * np.conj(fa)
    r /= np.abs(r) + 1e-12
    cc = np.fft.ifft2(r)
    nr, nc = cc.shape
    k = int(np.argmax(np.abs(cc)))
    pr, pc = divmod(k, nc)
    sr = pr - nr if pr > nr // 2 else pr
    sc = pc - nc if pc > nc // 2 else pc
    region = int(np.ceil(upsample * 1.5))
    dftshift = np.trunc(region / 2.0)
    up = _upsampled_dft(np.conj(r), region, upsample, dftshift - sr * upsample, dftshift - sc * upsample).conj()
    k2 = int(np.argmax(np.abs(up)))
    ur, uc = divmod(k2, region)
    dr = sr + (ur - dftshift) / upsample
    dc = sc + (uc - dftshift) / upsample
    peak = float(np.abs(up[ur, uc]) / (nr * nc))
    return float(dc), float(dr), peak
