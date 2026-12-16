"""Coarse screen: CTS-SPN seat (x, y), paddle heading h and local heading hl (heading in the coater's own frame;
68 today, the coater turns by h - hl) on the strict twin (CTS place path, 8 mm samples). `park` moves units off the
deck, `moves` applies rigid deck moves {unit: [dx, dy, rot, [px, py]]}. One JSON line per case."""
import json, math, sys, time
import lib
args = json.loads(sys.argv[1])
tw = lib.make_twin({"remove": args.get("remove") or {}})
for u in args.get("park", []):
    lib.place_unit(tw, u, lib.rigid(5000, 5000, 0, (0, 0)))
for u, mv in (args.get("moves") or {}).items():
    lib.place_unit(tw, u, lib.rigid(*mv))
over0 = {}
for u, (x, y, h) in (args.get("units") or {}).items():
    lib.place_unit(tw, u, lib.unit_move(u, x, y, h)); over0[u] = {"xy": [x, y], "heading": h}
out = open(lib.OUT / f"screen_{args['tag']}.jsonl", "a")
cases = args.get("cases") or []
hls = args.get("hl", [68])
for (x, y) in args.get("seats", []):
    b = math.degrees(math.atan2(y - 400, x - 480))
    cases += [[x, y, round(b + dh, 1), hl] for dh in args["dh"] for hl in hls]
for c in cases:
    x, y, h = c[:3]
    hl = c[3] if len(c) > 3 else 68
    t = time.time()
    lib.place_unit(tw, "CTS-SPN", lib.cts_move(x, y, h - hl + 68))
    lib.set_handoffs(dict(over0, **{"CTS-SPN": {"xy": [x, y], "heading": h}}))
    f = lib.fit(tw, "CTS-SPN")
    r = lib.eval_station(tw, "CTS-SPN", "place", None, coarse=True, seeds=lib.seeds_for("CTS-SPN", 4))
    r.pop("plan", None)
    rec = dict(x=x, y=y, h=h, hl=hl, ok=r.get("ok"), s=lib.summary(r), worst=r.get("worst"), jm=r.get("jm"), n=r.get("n"),
               fit_wall=f["wall"], fit_unit=f["min_unit"],
               classes={k: (v["d"], v["rule"], v["pair"]) for k, v in r.get("classes", {}).items()}, dt=round(time.time() - t, 1))
    print(json.dumps(rec), flush=True); out.write(json.dumps(rec) + "\n"); out.flush()
