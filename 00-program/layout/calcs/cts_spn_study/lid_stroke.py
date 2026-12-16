"""F3 (fork neck under the raised CTS lid): the pair does not depend on the deck layout. Minimum neck-to-lid distance
on the CTS hand-off for lid strokes 55 (design) ... 75 mm, layout E, strict twin."""
import json
import candidates as C, lib
lay = C.LAYOUTS["E"]
tw = C.build(lay)
out = []
for stroke in (55, 58, 60, 62, 65, 70):
    lib.LIDS["CTS-SPN"] = {"CTS-SPN.lid": stroke / 55.0}
    r = lib.eval_station(tw, "CTS-SPN", "place", None)
    lid = [v for v in r["viol"] if "lid" in v[5]]
    own = r["classes"]["own"]
    rec = dict(stroke=stroke, own_min=own["d"], own_pair=own["pair"], ok=r["ok"], s=lib.summary(r))
    out.append(rec); print(json.dumps(rec), flush=True)
json.dump(out, open(lib.OUT / "lid_stroke.json", "w"), indent=1)
