"""CTS-SPN layout candidates: every ICD-03 wafer hand-off (place and pick) on the strict twin, 4 mm / 1 deg samples,
for each layout in LAYOUTS. Writes out/cand_<name>.json.   python candidates.py <name> [<name> ...]"""
import json, sys, time
import lib

S5 = ["* s5*", "*(s5)*"]          # ARM-RCK slot-5 fork cradle parts (ICD-01 1.5 named exception)
FDR = ["FDR-TAP", "FDR-TRY", "FDR-UPC"]
LAYOUTS = json.load(open(lib.HERE / "layouts.json"))


RACK0 = dict(lib.P.RACK)


def build(lay: dict):
    lib.P.RACK.clear()
    lib.P.RACK.update(RACK0)    # a layout's rack moves never leak into the next layout in the same process
    for slot, (xy, zt, yaw) in (lay.get("rack") or {}).items():
        lib.P.RACK[int(slot)] = (tuple(xy), zt, yaw)
    lib.P.tool_path.cache_clear()
    tw = lib.make_twin({"remove": lay.get("remove") or {}, "add": lay.get("add") or [],
                        "part_moves": lay.get("part_moves") or {}})
    for u in lay.get("park", []):
        lib.place_unit(tw, u, lib.rigid(5000, 5000, 0, (0, 0)))
    for u, mv in (lay.get("moves") or {}).items():
        lib.place_unit(tw, u, lib.rigid(*mv))
    over = {}
    for u, (x, y, h, hl) in (lay.get("stations") or {}).items():
        x0, y0 = lib.H0[u]["xy"]
        rot = h - hl  # unit rotation = heading change at the unit's own local heading hl (hl = today's heading)
        lib.place_unit(tw, u, lib.rigid(x - x0, y - y0, rot, (x0, y0)))
        over[u] = {"xy": [x, y], "heading": h}
    lib.set_handoffs(over)
    return tw


if __name__ == "__main__":
    for name in sys.argv[1:]:
        lay = LAYOUTS[name]
        t = time.time()
        tw = build(lay)
        print(f"== {name}: {lay.get('title', '')}", flush=True)
        st = [tuple(s) for s in lay.get("check", lib.HANDOFFS)]
        res = lib.run_all(tw, [(s[0], s[1] if len(s) > 1 else None) for s in st], coarse=lay.get("coarse", False))
        tools = {}
        for where in lay.get("tools", []):
            for kind in ("couple", "release"):
                r = lib.eval_tool(tw, where, kind)
                tools[f"{kind} {where}"] = r
                print(f"  {kind + ' ' + where:22s} {lib.summary(r)}", flush=True)
        res.update(tools)
        fit = {u: lib.fit(tw, u) for u in (lay.get("stations") or {})}
        json.dump(dict(layout=lay, handoffs=res, fit=fit), open(lib.OUT / f"cand_{name}.json", "w"), indent=1, default=str)
        print(f"   {time.time() - t:.0f} s", flush=True)
