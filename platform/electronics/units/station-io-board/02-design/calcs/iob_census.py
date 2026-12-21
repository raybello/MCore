#!/usr/bin/env python3
"""ELC-IOB I/O census (MCORE-50): validate io_census.yaml, assign board resources and connector pins,
count channels per type against the board capacity (>= 20 % spare per type, ELC-IOB-R10).

    python3 iob_census.py        # writes io_census.csv, io_census_table.md, iob_census_output.txt next to this file

Exit status 1 if a check fails (duplicate id, unknown type/connector, connector over-full, spare < 20 %).
"""
import csv
import math
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SRC = HERE / "io_census.yaml"
SPARE_MIN = 0.20

# Pins per channel at its connector (the connector's shared supply/return pins are in OVERHEAD).
PINS = {"DI24": 1, "DIOD": 1, "DOLS": 1, "DOSIG": 1, "RLY": 1, "DOOC": 2, "TACH": 2, "DOHS": 1,
        "DOLOG": 1, "AIP": 3, "AIID": 1, "RTD": 3, "OTC": 2, "AO": 2, "I2C": 4, "RS485": 4, "USB": 0}

# Shared pins per connector: name -> list of pin functions placed first.
OVERHEAD = {
    "M-J1": ["+24V_CTRL", "0V"],
    "M-J2": ["+24V_CONTACT", "0V"],
    "M-J3": ["+24V_CONTACT", "0V", "LOCK_SUPPLY_IN (F43 via K5A NC + K5B NC)"],
    "M-J4": ["+24V_CONTACT", "0V"],
    "M-J5": ["+24V_VALVE", "+24V_VALVE"],
    "M-J6": ["+24V_VALVE", "+24V_VALVE"],
    "M-J7": ["+5V_TACH", "+24V_LOCK"],
    "M-J8": ["+5V_TACH", "+24V_LOCK"],
    "M-J9": ["0V"], "M-J10": ["0V"], "M-J11": ["0V"],
    "M-J15": ["+24V_LDD (F45)", "0V_LDD"],
    "M-J16": ["0V"],
    "M-J18": ["3V3", "5V", "0V", "0V", "SDA", "SCL", "SCK", "MOSI", "MISO", "CS_X0", "CS_X1", "CS_X2",
              "INT_X", "RESET_X", "SOLV_ARMED", "WD_OK", "0V", "0V", "5V", "3V3"],
    "X-J1": ["+24V_CTRL", "0V", "+24V_WET_RAIL", "0V_WET"],
    "X-J2": ["(mates M-J18)"] * 20,
    "X-J3": ["COM_W (rail out)", "COM_W (rail out)", "COM_C (to CTS lid switch)"],
    "X-J4": ["LID1_OUT (rail)", "LID1_RET = COM_WL", "SBX_OUT (rail)", "SBX_RET = node A", "LID2_OUT (node A)",
             "LID2_RET = COM_WLS"],
    "X-J5": ["+24V_GEN", "+24V_GEN"],
    "X-J6": ["+24V_CONTACT", "0V"],
    "X-J7": ["+24V_CONTACT", "0V"],
    "X-J8": ["+5V_ATC (0.75 A)", "0V"],
    "X-J9": ["0V"],
}
# Spare channels left on a connector (count as capacity, pins reserved): connector -> (type, n)
SPARES = {
    "M-J3": [("DI24", 2)], "M-J4": [("DI24", 1)], "M-J6": [("DOLS", 2)],
    "M-J14": [("RS485", 1)], "M-J15": [("AO", 1)], "M-J16": [("DOSIG", 1)],
    "X-J3": [("DOLS", 3)], "X-J4": [("DOLS", 1)], "X-J5": [("DOLS", 5)],
    "X-J6": [("DI24", 5)], "X-J7": [("DI24", 3)], "X-J10": [("DIOD", 1)], "X-J11": [("I2C", 2)],
    "X-J12": [("AIP", 3)], "X-J9": [], "X-J8": [],
}
# Channels that exist on the board but sit on no field connector (logic-side spares).
INTERNAL_SPARES = {("M", "DOOC"): 2, ("M", "TACH"): 2, ("X", "DIOD"): 2, ("X", "DOLOG"): 2,
                   ("X", "DOHS"): 2, ("X", "AIID"): 1, ("M", "RLY"): 1, ("M", "DI24"): 4}


def positions(part: str) -> int:
    m = re.search(r"/(\d+)-", part)
    if m:
        n = int(m.group(1))
        x = re.search(r" x (\d+)", part)
        return n * (int(x.group(1)) if x else 1)
    m = re.search(r"SM0(\d)B.* x (\d+)", part)
    if m:
        return int(m.group(1)) * int(m.group(2))
    m = re.search(r"(\d+) x (\d+) IDC", part)
    if m:
        return int(m.group(1)) * int(m.group(2))
    return 0


def main() -> int:
    data = yaml.safe_load(SRC.read_text())
    types, conns, sigs = data["types"], data["connectors"], data["signals"]
    out, fails = [], []

    ids = Counter(s["id"] for s in sigs)
    for k, n in ids.items():
        if n > 1:
            fails.append(f"duplicate id {k}")
    for s in sigs:
        if s["type"] not in types:
            fails.append(f"{s['id']}: unknown type {s['type']}")
        if s["conn"] not in conns:
            fails.append(f"{s['id']}: unknown connector {s['conn']}")
        elif conns[s["conn"]]["board"] != s["board"]:
            fails.append(f"{s['id']}: connector {s['conn']} is not on board {s['board']}")

    # ---- resource assignment (board, type) -> running index; pin assignment per connector ----
    idx = defaultdict(int)
    pin_next = {c: len(OVERHEAD.get(c, [])) + 1 for c in conns}
    rows = []
    for s in sigs:
        key = (s["board"], s["type"])
        idx[key] += 1
        res = f"{s['board']}.{s['type']}.{idx[key]:02d}"
        n = s.get("pins", PINS[s["type"]])
        c = s["conn"]
        pins = list(range(pin_next[c], pin_next[c] + n))
        pin_next[c] += n
        pin_txt = ",".join(f"{c}.{p}" for p in pins) if pins else c
        rows.append({**s, "resource": res, "pins": pin_txt})
    spare_rows = []
    for c, lst in SPARES.items():
        for t, k in lst:
            for _ in range(k):
                b = conns[c]["board"]
                idx[(b, t)] += 1
                n = 3 if c == "X-J10" else PINS[t]
                pins = list(range(pin_next[c], pin_next[c] + n))
                pin_next[c] += n
                spare_rows.append({"id": f"spare_{b}_{t}_{idx[(b, t)]:02d}", "unit": "spare", "type": t, "board": b,
                                   "conn": c, "dir": "", "v": "", "ma": "", "icd": "", "src": "R10 spare",
                                   "hw": "", "note": "spare channel, pins reserved",
                                   "resource": f"{b}.{t}.{idx[(b, t)]:02d}",
                                   "pins": ",".join(f"{c}.{p}" for p in pins)})
    for (b, t), k in INTERNAL_SPARES.items():
        idx[(b, t)] += k

    # ---- connector fill ----
    out.append("== Connector fill (positions used / available) ==")
    for c, cd in conns.items():
        cap = positions(cd["part"])
        used = pin_next[c] - 1
        flag = ""
        if cap and used > cap:
            flag = "  ** OVER-FULL **"
            fails.append(f"{c}: {used} pins > {cap}")
        out.append(f"  {c:6s} {used:3d} / {cap:3d}  {cd['part']}{flag}")

    # ---- per-type counts ----
    used = Counter((s["board"], s["type"]) for s in sigs if s["unit"] != "spare")
    built_in = Counter((s["board"], s["type"]) for s in sigs if s["unit"] == "spare")
    out.append("")
    out.append("== Channel count per type (used = census signals with a live far end) ==")
    out.append(f"  {'type':6s} {'M cap':>5s} {'X cap':>5s} {'total':>5s} {'used':>5s} {'spare':>5s} {'spare %':>7s}  check")
    totals = OrderedDict()
    for t, td in types.items():
        capm = td["cap"].get("M", 0)
        capx = td["cap"].get("X", 0)
        assigned_m = idx[("M", t)]
        assigned_x = idx[("X", t)]
        if assigned_m != capm or assigned_x != capx:
            fails.append(f"{t}: assigned M {assigned_m} / X {assigned_x} != capacity M {capm} / X {capx}")
        cap = capm + capx
        u = used[("M", t)] + used[("X", t)]
        sp = cap - u
        pct = sp / u if u else math.inf
        ok = pct >= SPARE_MIN or t == "USB"
        note = "ok" if ok else "FAIL < 20 %"
        if t == "USB":
            note = "ok (single host link by architecture)"
        if not ok:
            fails.append(f"{t}: spare {pct:.0%} < 20 %")
        totals[t] = (capm, capx, cap, u, sp, pct)
        out.append(f"  {t:6s} {capm:5d} {capx:5d} {cap:5d} {u:5d} {sp:5d} {pct*100 if u else 0:6.0f}%  {note}")
    tot_cap = sum(v[2] for v in totals.values())
    tot_used = sum(v[3] for v in totals.values())
    out.append(f"  {'all':6s} {'':5s} {'':5s} {tot_cap:5d} {tot_used:5d} {tot_cap - tot_used:5d} "
               f"{(tot_cap - tot_used) / tot_used * 100:6.0f}%")
    nb = sum(1 for s in sigs if s["unit"] == "spare")
    out.append(f"  ({nb} census rows are built-in spares required by R02 (heater channels 0 and 2); "
               f"{sum(built_in.values())} channels)")

    # ---- per unit ----
    out.append("")
    out.append("== Channels per far-end unit ==")
    per_unit = Counter(s["unit"] for s in sigs)
    for u, n in sorted(per_unit.items(), key=lambda x: -x[1]):
        out.append(f"  {u:9s} {n:3d}")
    out.append(f"  signals in the census: {len(sigs)}")

    # ---- isolated 24 V inputs vs R05/R08 ----
    di_m = used[("M", "DI24")]
    di_all = used[("M", "DI24")] + used[("X", "DI24")]
    safety_di = sum(1 for s in sigs if s["type"] == "DI24" and s["conn"] in ("M-J2", "M-J3", "M-J4"))
    out.append("")
    out.append("== Requirement checks ==")
    out.append(f"  R08 isolated safety-chain inputs (M-J2..J4): {safety_di} (>= 25 required) -> "
               f"{'met' if safety_di >= 25 else 'NOT MET'}")
    out.append(f"  R05 isolated inputs on the main board: {types['DI24']['cap']['M']} built, {di_m} used (>= 16)")
    out.append(f"  R04 valve outputs main board: {types['DOLS']['cap']['M'] - 2} (+2 lock drivers) (>= 16); "
               f"analog sensor inputs main board: {types['AIP']['cap']['M']} (>= 6)")
    missing = ", ".join(x for x in ["V20_cts_lid", "V21_cur_lid", "V22_wet_shutter", "cts_lock", "cts_lid_closed",
                                       "cts_waste_level", "cts_lock_bolt", "cur_blower_1", "cur_blower_2", "cur_lid_open",
                                       "cur_lid_closed", "shutter_open", "shutter_closed", "level_OX", "level_IOD",
                                       "level_SOL", "level_AQ", "fan_run", "i2c_wet_dp", "i2c_cell_dp", "ffu_pwm_1"]
                         if x not in ids)
    out.append(f"  R09 expansion channels: {'missing ' + missing if missing else 'all present'}")
    if any(x not in ids for x in ["V20_cts_lid", "cts_lock", "fan_run"]):
        fails.append("R09 channel missing")
    out.append(f"  all 24 V isolated inputs: {di_all} used")
    hwn = sum(1 for s in sigs if s.get("hw"))
    out.append(f"  channels used by a hardware safety block (R11): {hwn}")
    conflicts = sorted({m for s in sigs for m in re.findall(r"CONFLICT-Q\d+", s.get("note", ""))})
    out.append(f"  source conflicts flagged: {', '.join(conflicts)}")

    # ---- write outputs ----
    cols = ["id", "unit", "type", "board", "resource", "conn", "pins", "dir", "v", "ma", "icd", "hw", "src", "note"]
    with open(HERE / "io_census.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows + spare_rows:
            w.writerow(r)
    md = ["| # | Name | Unit | Type | Board resource | Pins | Dir | Level | mA | ICD path | HW block |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | `{r['id']}` | {r['unit']} | {r['type']} | {r['resource']} | {r['pins']} | {r['dir']} | "
                  f"{r['v']} | {r['ma']} | `{r['icd']}` | {r['hw']} |")
    (HERE / "io_census_table.md").write_text(
        "<!-- generated by iob_census.py from io_census.yaml; do not edit -->\n" + "\n".join(md) + "\n")
    out.append("")
    out.append(f"wrote io_census.csv ({len(rows)} signals + {len(spare_rows)} connector spares), io_census_table.md")
    out.append("")
    out.append("RESULT: " + ("PASS" if not fails else "FAIL"))
    for x in fails:
        out.append("  FAIL " + x)
    txt = "\n".join(out) + "\n"
    (HERE / "iob_census_output.txt").write_text(txt)
    print(txt)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
