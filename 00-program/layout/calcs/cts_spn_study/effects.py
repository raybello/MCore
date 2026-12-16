"""Layout E side effects: TV-1 cycle time (moves that change) and the CTS-SPN solvent exhaust branch.

TV-1 (SW-ORC recipes/tv1.yaml) moves that change with E: PRS-CHK -> CTS-SPN (to_cts), CTS-SPN -> CUR-HOT (to_cur_sb),
the CTS place and pick paths themselves, and the dispense tool RCK:3 <-> PRS dock (dock_disp, undock_disp).
Transit estimate: straight TCP distance between the path end points at the ARM-INT-R03 free-space speed 250 mm/s
(SW-ORC actions.SPEED 'free'); hand-off paths: SW-ORC actions.path_time (same speed classes as the cell).
Exhaust: Darcy-Weisbach on the Ø32 PP hose (CTS-C13) at the CTS branch flow 15 m3/h (ICD-07 7.4), smooth-pipe
Blasius friction, air 1.2 kg/m3, 1.8e-5 Pa s; hose length today 0.6 m (CTS-SPN bom.csv CTS-C13).
"""
import json
import math

import numpy as np

import candidates as C
import lib
from mcore_orc import kinematics as K
from mcore_orc.actions import path_time

V_FREE = 250.0  # mm/s, ARM-INT-R03


def tcp(q, tool="fork"):
    return np.asarray(K.to_bench(K.tcp(K.rad(q), K.tool_model(tool))[0]))


def ends(tw, st, kind):
    pl = lib.eval_station(tw, st, kind, None)["plan"]
    return pl, tcp(pl.segments[0].q[0]), tcp(pl.segments[-1].q[-1])


def tool_top(slot_xy, zt):
    return np.array([slot_xy[0], slot_xy[1], zt + lib.P.DECK + 60.0])


def run(name):
    tw = C.build(C.LAYOUTS[name])
    out = {}
    prs_pk, _, prs_end = ends(tw, "PRS-CHK", "pick")
    cts_pl, cts_pl0, cts_pl1 = ends(tw, "CTS-SPN", "place")
    cts_pk, cts_pk0, cts_pk1 = ends(tw, "CTS-SPN", "pick")
    cur_pl, cur0, _ = ends(tw, "CUR-HOT", "place")
    park = tcp(list(K.PARK_EXIT_DEG))
    out["to_cts transit PRS-CHK -> CTS start (mm)"] = float(np.linalg.norm(cts_pl0 - prs_end))
    out["CTS place path (s)"] = path_time(cts_pl)
    out["CTS place end -> park exit (mm)"] = float(np.linalg.norm(park - cts_pl1))
    out["park exit -> CTS pick start (mm)"] = float(np.linalg.norm(cts_pk0 - park))
    out["CTS pick path (s)"] = path_time(cts_pk)
    out["to_cur_sb transit CTS end -> CUR start (mm)"] = float(np.linalg.norm(cur0 - cts_pk1))
    (sx, sy), zt, _ = lib.P.RACK[3]
    (dx, dy), dz, _ = lib.P.DOCK
    out["dispense tool RCK:3 <-> dock, one way (mm)"] = float(np.linalg.norm(tool_top((sx, sy), zt) - tool_top((dx, dy), dz)))
    mm = (out["to_cts transit PRS-CHK -> CTS start (mm)"] + out["CTS place end -> park exit (mm)"]
          + out["park exit -> CTS pick start (mm)"] + out["to_cur_sb transit CTS end -> CUR start (mm)"]
          + 2 * out["dispense tool RCK:3 <-> dock, one way (mm)"])
    out["changed moves, total (s)"] = mm / V_FREE + out["CTS place path (s)"] + out["CTS pick path (s)"]
    return {k: round(v, 1) for k, v in out.items()}


def exhaust(extra_m):
    q, d, rho, mu = 15.0 / 3600.0, 0.032, 1.2, 1.8e-5
    v = q / (math.pi * d * d / 4)
    re = rho * v * d / mu
    f = 0.316 / re ** 0.25
    dp_per_m = f / d * rho * v * v / 2
    return dict(velocity_m_s=round(v, 2), reynolds=round(re), friction=round(f, 4), dp_per_m_pa=round(dp_per_m, 1),
                extra_length_m=extra_m, extra_dp_pa=round(dp_per_m * extra_m, 1))


if __name__ == "__main__":
    today, e = run("today"), run("E")
    res = {"today": today, "E": e,
           "delta E - today (s)": round(e["changed moves, total (s)"] - today["changed moves, total (s)"], 1),
           # route (578, 160) under the deck: down 0.15, along y to the WET-EXH cabinet front y 560 (0.40), west to the
           # branch at the plenum x ~110 (0.47), up 0.10 = 1.12 m + 0.2 slack = 1.3 m vs 0.6 m today
           "exhaust": exhaust(0.7)}
    print(json.dumps(res, indent=1))
    json.dump(res, open(lib.OUT / "effects.json", "w"), indent=1)
