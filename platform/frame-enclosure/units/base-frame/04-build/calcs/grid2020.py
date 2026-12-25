"""Bench coordinates in mm. Bolt, leg and rail seat share one centre."""

from pathlib import Path

UNITS = Path(__file__).resolve().parents[3]
CANDIDATES = [
    (20, 20),
    (980, 20),
    (980, 830),
    (220, 830),
    (20, 380),
    (20, 560),
    (135, 560),
    (250, 560),
    (500, 560),
    (750, 380),
    (980, 380),
    (552, 20),
    (750, 830),
    (135, 20),
    (750, 20),
    (500, 830),
    (552, 830),
]
SELECTED = (0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12)


def pad(x, y):
    return (x, y)


SUPPORTS = [(CANDIDATES[i], pad(*CANDIDATES[i])) for i in SELECTED]
BASE = [[1000]] * 2 + [[790, 130]] * 6 + [[230, 130, 130, 130]] * 2
CAGE = [[980]] * 4 + [[790]] * 6 + [[750.82]] * 8 + [[600, 305], [305, 256, 256]]


def remainder(row):
    return 1000 - sum(row) - (0 if row == [1000] else len(row) * 3)
