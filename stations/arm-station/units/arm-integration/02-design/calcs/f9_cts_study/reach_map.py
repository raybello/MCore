"""Where can a low fork hand-off (CTS class: z_s 125 deck, A 20, 140 mm entry, 60 mm retreat) clear the 5 mm arm
self rule? Seat on a polar grid around the arm axis, heading radial-outward offset by dh; self + joint margin only."""
import json, math, sys, itertools
import numpy as np
from mcore_orc import kinematics as K, poses as P
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin, sample_path
tw = Twin(); sc = SelfCheck(tw)
H0 = P.handoffs()
SEEDS = [[25.4, -133.7, -20.8, -47.1, 56.8, 61.7], [-90, -125, -35, 5, -60, -95], [113.3, -129.8, -35.0, -63.6, -14.8, -8.8], [116.2, -123.6, -43.5, 21.6, 59.3, 103.5], [-88.1, -85.6, -47.5, 9.4, -47.3, -38.7]]
out = []
for bearing in [float(v) for v in sys.argv[1].split(",")]:
    for r in (250, 290, 330, 370, 410):
        x, y = 480 + r * math.cos(math.radians(bearing)), 400 + r * math.sin(math.radians(bearing))
        for dh in (0, 45, -45, 90, -90):
            hd = bearing + dh
            h = dict(H0); h["CTS-SPN"] = dict(H0["CTS-SPN"], xy=[x, y], heading=hd); P.handoffs = lambda h=h: h
            best = None
            for s in SEEDS:
                P.SEEDS["CTS-SPN"] = s; P.wafer_path.cache_clear()
                pl = P.wafer_path("CTS-SPN", "place")
                if not pl.ok: continue
                smin, jm, prev = 1e9, 180, None
                for seg in pl.segments:
                    for q in sample_path(([prev] if prev else []) + seg.q, "fork", 4.0)[::2]:
                        jm = min(jm, K.joint_margin_deg(K.rad(q)))
                        smin = min(smin, min(p.distance_mm for p in sc.check(q, "fork", seg.wafer) if p.rule_mm > 0))
                    prev = seg.q[-1]
                if best is None or min(smin - 5, jm - 10) > min(best[0] - 5, best[1] - 10): best = (round(smin, 1), round(jm, 1))
            out.append(dict(bearing=bearing, r=r, x=round(x), y=round(y), dh=dh, best=best))
            print(json.dumps(out[-1]), flush=True)
