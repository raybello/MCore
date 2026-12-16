"""Markdown tables for cts-spn-study.md from the JSON outputs in out/ (no twin run). Writes out/tables.md."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
NAMES = ["today", "A", "B", "C", "D", "E"]
CLS = [("self", "arm self (5)"), ("own", "own station"), ("other", "other stations (20)"), ("structure", "structure"),
       ("walls", "walls (30)")]


def cell(c):
    if c is None:
        return "-"
    st = "" if c.get("status", "ok") == "ok" else (" **red**" if c["d"] <= 0 else " **amber**")
    return f"{c['d']:.1f} / {c['rule']:.0f}{st}<br>{c['pair'].replace('|', ' ').replace(' : ', ': ')[:60]}"


def handoff_table(name):
    d = json.load(open(OUT / f"cand_{name}.json"))
    rows = ["| Hand-off | Result | " + " | ".join(h for _, h in CLS) + " | Joint margin (10°) |",
            "|---" * (len(CLS) + 3) + "|"]
    for k, r in d["handoffs"].items():
        if "error" in r:
            rows.append(f"| {k} | {r['error']} |" + " |" * (len(CLS) + 1))
            continue
        res = "PASS" if r["ok"] else "FAIL"
        rows.append(f"| {k} | {res} | " + " | ".join(cell(r["classes"].get(c)) for c, _ in CLS) + f" | {r['jm']} |")
    return "\n".join(rows)


def summary():
    rows = ["| Layout | CTS place / pick | Governing pair (distance / rule, mm) | Arm self (rule 5) | Joint margin |",
            "|---|---|---|---|---|"]
    for n in NAMES:
        d = json.load(open(OUT / f"cand_{n}.json"))
        r = d["handoffs"]["place CTS-SPN"]
        cs = r["classes"]
        worst = min(((c, v) for c, v in cs.items() if not (c == "own" and "lid" in v["pair"] and "fork-neck" in v["pair"])),
                    key=lambda cv: cv[1]["margin"])
        f3 = cs.get("own") if cs.get("own") and "lid" in cs["own"]["pair"] else None
        ok_wo_f3 = all(v["status"] == "ok" for c, v in cs.items() if not (c == "own" and "lid" in v["pair"])) and r["jm"] >= 10
        rows.append(f"| {n} | {'PASS except F3' if ok_wo_f3 else 'FAIL'} | {worst[1]['pair'].replace('|', ' ')[:70]}: "
                    f"{worst[1]['d']:.1f} / {worst[1]['rule']:.0f} | {cs.get('self', {}).get('d', '-')} | {r['jm']} |")
    return "\n".join(rows)


def exact_table():
    rows = ["| Layout | Hand-off | Pair | Twin (fcl, conservative) mm | Exact (BRepExtrema) mm | Overlap mm³ | Method |",
            "|---|---|---|---|---|---|---|"]
    for p in sorted(OUT.glob("exact_*.json"), key=lambda q: (NAMES.index(q.stem.split("_")[1]), q.stem)):
        n = p.stem.split("_", 1)[1]
        for e in json.load(open(p)):
            if "error" in e:
                continue
            rows.append(f"| {n} | {e['kind']} {e['station']} | {e['body']} / {e['unit']} {e['part'][:30]} | {e['d_twin']} | "
                        f"{e.get('d_exact', '-')} | {e.get('overlap_mm3', '')} | {e.get('method', '')[:40]} |")
    return "\n".join(rows)


def transits():
    rows = ["| Layout | Leg | Result | TCP travel mm | Worst pairs |", "|---|---|---|---|---|"]
    for n in NAMES:
        p = OUT / f"transits_{n}.json"
        if not p.exists():
            continue
        d = json.load(open(p))
        for k, v in d.items():
            if k == "park_exit_pose":
                for w, x in v.items():
                    rows.append(f"| {n} | park exit pose ({w}) | {'ok' if x['ok'] else 'FAIL'} | - | "
                                f"{'; '.join(f'{a} / {b} {c}: {dd}' for a, b, c, dd, _ in x['viol'][:3])} |")
                continue
            rows.append(f"| {n} | {k} | {'ok' if v['ok'] else v['status']} | {v.get('tcp_mm', '-')} | "
                        f"{'; '.join(f'{a} / {b} {c}: {dd} vs {rr}' for a, b, c, dd, rr in v.get('worst', [])[:2])} |")
    return "\n".join(rows)


if __name__ == "__main__":
    parts = ["## Summary (CTS-SPN place)", summary(), ""]
    for n in NAMES:
        parts += [f"## Layout {n}: every hand-off", handoff_table(n), ""]
    parts += ["## Exact geometry on the governing pairs", exact_table(), "", "## Transits", transits(), ""]
    (OUT / "tables.md").write_text("\n".join(parts))
    print("\n".join(parts[:3]))
