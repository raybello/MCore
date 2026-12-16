"""Layout E: the CTS-SPN place and pick with the scribe tool docked in PRS-DCK (TV-1 with wafers pipelined: the scribe
can be in the dock while another wafer is coated). Strict twin, 4 mm / 1 deg. Writes out/scribe_docked_E.json."""
import json
import candidates as C, lib
lib.TOOLS["scribe"] = "DOCK"
tw = C.build(C.LAYOUTS["E"])
res = {}
for kind in ("place", "pick"):
    r = lib.eval_station(tw, "CTS-SPN", kind, None)
    r.pop("plan", None)
    res[f"{kind} CTS-SPN"] = r
    print(kind, lib.summary(r), flush=True)
json.dump(res, open(lib.OUT / "scribe_docked_E.json", "w"), indent=1)
