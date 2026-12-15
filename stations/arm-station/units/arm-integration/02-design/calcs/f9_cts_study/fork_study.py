"""F9 study (b): fork geometry variants (pitch, crank, horizontal reach LH, drop V of the WEE-M01 neck as the
SW-ORC / ARM-INT fork model) on the vendor-mesh self check (SW-ORC-R37, 5 mm) and the twin cell rules (ICD-03),
paths swept at <= 4 mm TCP and <= 1 deg (poses.wafer_path, sample_path)."""
import itertools, json, math, sys, time
import numpy as np
from mcore_orc import kinematics as K, poses as P
from mcore_orc.twin.selfcol import SelfCheck
from mcore_orc.twin.validator import Twin, sample_path

FORK = {"fork": "FLANGE", "scribe": "RCK:1", "probe": "RCK:2", "dispense": "RCK:3", "nozzle": "RCK:4"}
LID = {"CTS-SPN": ("CTS-SPN.lid",), "WET-BNC": ("WET-BNC.lid", "WET-EXH.shutter"), "CUR-HOT": ("CUR-HOT.lid",)}
KNOWN = lambda v: (v.a == "fork-neck" and "CTS-SPN" in v.b and v.distance_mm >= 7.0) or \
                  (v.a == "fork-neck" and v.b == "WIO-CAS" and "top plate" in v.b_part and v.distance_mm >= 0.0)
# known findings carried by SW-ORC (F3: ARM-INT neck allocation under the raised CTS lid; F2: WIO-CAS slot 5 top plate)
BASE_SEEDS = dict(P.SEEDS)

def set_fork(pitch, crank, lh, v):
    K.FORK_PITCH, K.FORK_CRANK, K.FORK_LH, K.FORK_V = math.radians(pitch), math.radians(crank), lh / 1000, v / 1000
    K.R_flange_fork.__defaults__ = (K.FORK_PITCH, K.FORK_CRANK)
    K.TOOLS["fork"] = K._make_fork()
    P.wafer_path.cache_clear(); P.tool_path.cache_clear()

def plan_with_seeds(st, kind, slot=None):
    tries = [BASE_SEEDS[st]] + [list(np.array(BASE_SEEDS[st]) + d) for d in
             ([0, 0, 0, 0, 30, 0], [0, 0, 0, 0, -30, 0], [0, 0, 0, 30, 0, 0], [0, 0, 0, -30, 0, 0], [10, 10, -10, 0, 0, 60], [-10, -10, 10, 0, 0, -60])]
    last = None
    for s in tries:
        P.SEEDS[st] = s; P.wafer_path.cache_clear()
        pl = P.wafer_path(st, kind, slot)
        if pl.ok: P.SEEDS[st] = BASE_SEEDS[st]; return pl
        last = pl
    P.SEEDS[st] = BASE_SEEDS[st]
    return last

def eval_plan(tw, sc, pl, st):
    tw.sync_tools(FORK)
    for k in tw.articulation_values: tw.set_articulation(k, 1.0 if k in LID.get(st, ()) else 0.0)
    smin, spair, cm, cpair, jm, prev = 1e9, "", 1e9, "", 180.0, None
    for seg in pl.segments:
        qs = sample_path(([prev] if prev else []) + seg.q, "fork", 4.0)
        for q in qs:
            jm = min(jm, K.joint_margin_deg(K.rad(q)))
            for p in sc.check(q, "fork", seg.wafer):
                if p.rule_mm > 0 and p.distance_mm < smin: smin, spair = p.distance_mm, f"{p.a}-{p.b_part}"
        r = tw.check_path(seg.q, "fork", seg.wafer, P.twin_station(st), "seat", q_start=prev); prev = seg.q[-1]
        for p in r.min_by_pair:
            if p.rule_mm < -1e8: continue
            known = KNOWN(p)
            m = p.distance_mm - p.rule_mm
            if not known and m < cm: cm, cpair = m, f"{p.a}-{p.b}:{p.b_part[:24]}"
    return dict(self=round(smin, 2), self_pair=spair, cell=round(cm, 1), cell_pair=cpair, jm=round(jm, 1))

def evaluate(tw, sc, cand, full):
    set_fork(*cand); tw._build_moving()
    res = {}
    stations = [("CTS-SPN", None)] + ([("WIO-CAS", 1), ("WIO-CAS", 3), ("WIO-CAS", 5), ("WIO-PAL", None), ("CUR-HOT", None),
                                      ("WET-BNC", None), ("PRS-CHK", None)] if full else [])
    for st, slot in stations:
        for kind in ("place", "pick"):
            pl = plan_with_seeds(st, kind, slot)
            key = f"{kind} {st}" + (f" {slot}" if slot else "")
            res[key] = eval_plan(tw, sc, pl, st) if pl.ok else dict(error="no IK " + pl.error[:30])
            if st == "CTS-SPN" and (not pl.ok or res[key]["self"] < 5 or res[key]["cell"] < 0) and not full:
                return res
    if full:
        tw.sync_tools(FORK)
        for k in tw.articulation_values: tw.set_articulation(k, 0.0)
        pl = P.tool_path("RCK:5", "release")
        if pl.ok:
            prev, cm, jm = None, 1e9, 180
            for seg in pl.segments:
                r = tw.check_path(seg.q, "fork", False, "RCK", "tool", q_start=prev); prev = seg.q[-1]
                jm = min(jm, r.joint_margin_deg)
                for p in r.min_by_pair:
                    if p.rule_mm > -1e8 and not (p.b == "ARM-RCK" and " s5" in p.b_part and not p.a.startswith("link")):
                        cm = min(cm, p.distance_mm - p.rule_mm)
            res["RCK:5 fork seat"] = dict(cell=round(cm, 1), jm=round(jm, 1))
        else:
            res["RCK:5 fork seat"] = dict(error="no IK")
    return res

if __name__ == "__main__":
    mode = sys.argv[1]
    tw = Twin(); sc = SelfCheck(tw)
    if mode == "screen":
        pitches = [float(v) for v in sys.argv[2].split(",")]
        grid = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
        out = []
        combos = itertools.product(pitches, (-60, -45, -30, -15, 0, 15, 30, 45, 60), (130, 170, 210), (20, 60, 100)) if grid is None else \
            itertools.product(pitches, grid["crank"], grid["lh"], grid["v"])
        for pitch, crank, lh, v in combos:
            t0 = time.time()
            r = evaluate(tw, sc, (pitch, crank, lh, v), False)
            ok = all("self" in x and x["self"] >= 5 and x["cell"] >= 0 and x["jm"] >= 10 for x in r.values()) and len(r) == 2
            out.append(dict(c=[pitch, crank, lh, v], ok=ok, r=r))
            print(json.dumps(out[-1]), round(time.time() - t0, 1), flush=True)
        json.dump(out, open(f"screen_{sys.argv[2].replace(',', '_')}{'_g' if grid else ''}.json", "w"))
    else:
        cands = json.loads(sys.argv[2])
        for c in cands:
            r = evaluate(tw, sc, tuple(c), True)
            print(json.dumps(dict(c=c, r=r)), flush=True)
