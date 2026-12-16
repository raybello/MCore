"""Condition (b) of the accepted front-door deviation (owner item 25, 2026-12-16): solvent capture at the coater
with CTS-SPN in the front strip, next to the front door R (FRM-ENC design: R door x 512-968, z 211-958 bench).

The capture numbers are properties of the coater, not of its deck position: the bowl inflow is set by the
branch flow Q (CTS-SPN calc G6/G7 scale linearly with Q), the vapour concentration by 1/Q (G2). Position enters
through (1) the longer exhaust hose (+0.7 m, effects.py) and (2) air speeds around the coater with a door open.
Sources:
  CTS-SPN 02-design/calcs/cts_calcs_output.txt: G2 3.8 / 11.3 % LEL at 15 m3/h (1x / 3x the 5 m/s PGMEA rate);
      G6 4.5 m/s inflow through the skirt/bowl gap, lid closed; G7 0.25 m/s over the open bowl, lid raised.
  WET-EXH-R01: 0.4 m/s containment criterion; WET-EXH-R06: <= 25 % LEL.
  WET-EXH 02-design/calcs/exh_calcs_output.txt C2: grille + filter 13.6 Pa and plenum slot + spigot + wye 41.8 Pa
      upstream of the orifice at 148 m3/h; D2: WET PERMIT trips at 100 m3/h.
  ICD-07 7.4: branch 15 m3/h; FFU 32-97 m3/h; cell held at +3.5 Pa.
  effects.py: Ø32 hose 15.5 Pa/m at 15 m3/h; layout E adds 0.7 m = 10.9 Pa.
The branch tie-in suction is NOT in the WET-EXH calcs (gap, filed as an intake). It is bracketed here: from a
low 20 Pa up to the duct static at the spigot (13.6 + 41.8 Pa below the room, + 3.5 Pa cell = 58.9 Pa vs the cell).
"""
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
Q0, V_GAP0, V_OPEN0, CRIT = 15.0, 4.5, 0.25, 0.4
LEL1, LEL3, LEL_LIM = 3.8, 11.3, 25.0
DP_HOSE = 15.5 * 0.7
Q_MAIN, Q_TRIP = 148.0, 100.0
DOOR_R = (0.968 - 0.512) * (0.958 - 0.211)   # m2, FRM-ENC design: front door R frame opening
FFU = (32.0, 97.0)                            # m3/h, ICD-07 7.4


def case(dp_avail: float, trimmed: bool, at_trip: bool) -> dict:
    """Coater flow with the extra hose loss. All resistances quadratic. `trimmed`: WET-EXH re-trims the branch
    orifice so the branch gives 15 m3/h at nominal again; else the orifice set for today's 0.6 m hose stays."""
    dp = dp_avail * ((Q_TRIP / Q_MAIN) ** 2 if at_trip else 1.0)
    k_total = (dp_avail if trimmed else dp_avail + DP_HOSE) / Q0 ** 2
    q = math.sqrt(dp / k_total)
    v_gap = V_GAP0 * q / Q0
    return dict(dp_avail_pa=round(dp_avail, 1), orifice="re-trimmed" if trimmed else "as today", wet_exh="at trip 100 m3/h" if at_trip else "nominal 148 m3/h",
                q_m3h=round(q, 1), gap_inflow_m_s=round(v_gap, 2), capture_margin=round(v_gap / CRIT, 1),
                lel_3x_pct=round(LEL3 * Q0 / q, 1), lel_margin=round(LEL_LIM / (LEL3 * Q0 / q), 2))


def door_open() -> dict:
    """With a front door open the cell cannot hold +3.5 Pa: the whole FFU supply leaves through the door opening."""
    v = [f / 3600.0 / DOOR_R for f in FFU]
    return dict(door_r_area_m2=round(DOOR_R, 3), door_outflow_m_s=[round(x, 3) for x in v],
                vs_gap_inflow_lid_closed=round(V_GAP0 / max(v), 0), vs_open_bowl_inflow=round(V_OPEN0 / max(v), 1))


if __name__ == "__main__":
    rows = [case(dp, tr, trip) for dp in (20.0, 30.0, 58.9) for tr in (False, True) for trip in (False, True)]
    res = dict(cases=rows, worst=min(rows, key=lambda r: r["capture_margin"]), door_open=door_open())
    for r in rows:
        print(r)
    print("worst:", res["worst"])
    print("door open:", res["door_open"])
    json.dump(res, open(OUT / "door_conditions.json", "w"), indent=1)
