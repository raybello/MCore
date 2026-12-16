"""Re-teach sweeps for the real ARM-WEE fork (placement PR MCORE-38), strict twin, taught seeds:
  1. WIO-CAS pick, straight exit 90-125 mm at Z_s + 2 (slots 1, 2): no length clears both the carrier top plate (3)
     and the closed CUR-HOT lid (20) from slot 1;
  2. WIO-CAS slot 1 pick, 125 mm exit rising 10 mm from 60-80 mm out (taught: 70);
  3. WET-BNC place / pick heading 156-176 deg (taught: 169).
Numbers in the WIO-CAS and WET-BNC review.md.   ./run.sh retaught_sweep.py"""
import lib
from mcore_orc import poses as P

if __name__ == "__main__":
    tw = lib.make_twin()
    for L in (90, 100, 105, 110, 115, 120, 125):
        P.WIO_PICK_EXIT, P.WIO_PICK_RISE_AT = float(L), float(L)   # rise at the end = straight exit, then lift
        for slot in (1, 2):
            P.wafer_path.cache_clear()
            r = lib.eval_station(tw, "WIO-CAS", "pick", slot, seeds=[lib.SEEDS0["WIO-CAS"]])
            r.pop("plan", None)
            print("WIO pick straight exit", L, "slot", slot, lib.summary(r), r["viol"][:3], flush=True)
    P.WIO_PICK_EXIT = 125.0
    for at in (60, 70, 75, 80, 85, 95, 105):
        P.WIO_PICK_RISE_AT = float(at)
        P.wafer_path.cache_clear()
        r = lib.eval_station(tw, "WIO-CAS", "pick", 1, seeds=[lib.SEEDS0["WIO-CAS"]])
        r.pop("plan", None)
        print("WIO pick slot 1, rise from", at, lib.summary(r), r["viol"][:3], flush=True)
    P.WIO_PICK_RISE_AT = 70.0
    for h in range(156, 177, 2):
        lib.set_handoffs({"WET-BNC": {"heading": h}})
        r = lib.eval_station(tw, "WET-BNC", "place", None, seeds=[lib.SEEDS0["WET-BNC"]])
        r.pop("plan", None)
        print("WET heading", h, lib.summary(r) if "classes" in r else r, r.get("viol", [])[:3], flush=True)
