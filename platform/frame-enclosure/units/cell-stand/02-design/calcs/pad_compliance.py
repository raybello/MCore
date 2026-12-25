"""FRM-STD S6 retrofit. Compliance in mm/N for pad centres in the bench frame.

Navier double sine series on the clear 1211 by 669.5 panel, 50 modes per
direction. Add the two beam Green functions with tributary weights on
both the force and displacement sides. S3 and S6 define beam, plywood
and datum inputs. Both rails use the weaker doubled beam section.
"""

import numpy as np


def bench(pads):
    x, y = pads.T.astype(float)
    x += 294
    y -= 6
    u = np.clip((y - 76) / 669.5, 0, 1)
    m = np.arange(1, 51)[:, None]
    modes = (
        np.sin(np.pi * m * (x - 94.5) / 1211)[:, None, :]
        * np.sin(np.pi * m * u)[None, :, :]
    )
    a = (m / 1211) ** 2 + (m.T / 669.5) ** 2
    b = (modes / a[:, :, None]).reshape(-1, len(x))
    plate = (
        b.T
        @ b
        * 4
        / (1211 * 669.5 * np.pi**4 * ((6000 * 35**3 + 69000 * 2**3) / 10.92))
    )
    X = x - 116.5
    L = 1167
    r = np.minimum(X[:, None], X)
    s = L - np.maximum(X[:, None], X)
    beam = r * s * (L**2 - r * r - s * s) / (6 * L * 9500 * 76 * 140**3 / 12)
    return plate + beam * (np.outer(u, u) + np.outer(1 - u, 1 - u))
