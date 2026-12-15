#!/usr/bin/env python3
"""ELC-IOB Rev A schematic skeleton for KiCad 9 (MCORE-50), generated from the I/O census.

    python3 gen_kicad.py

Writes kicad/iob_main.kicad_sch, kicad/iob_exp.kicad_sch (+ .kicad_pro) and kicad/expected_nets.csv.

What the skeleton holds (design stage, plan.md 12.2 "schematic skeleton committed"):
  * every field connector of both boards with its pin-out, each pin on a named net (from ../calcs/io_census.csv);
  * one functional block symbol per channel bank and per hardware safety block (HB1-HB8), whose ports carry the
    same nets, so the netlist already ties every field pin to the block that serves it;
  * the expansion header (M-J18 = X-J2) and the power entry.
The circuit inside each block is the channel template of design.md section 4 (drawn in img/safety_logic.png);
04-build replaces each block by its transistor-level sheet, keeps the net names, and runs ERC/DRC with kicad-cli
(not installed on the design workstation: ERC not run here, see design.md section 13).
"""
from __future__ import annotations

import csv
import re
import uuid
from collections import OrderedDict, defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
OUT = HERE / "kicad"
CEN = yaml.safe_load((CALCS / "io_census.yaml").read_text())
ROWS = list(csv.DictReader((CALCS / "io_census.csv").open()))
G = 2.54
NS = uuid.UUID("6f1c3d2e-50aa-4b1e-9c0d-000000000050")    # deterministic uuids (stable diffs)

# the shared pins of each connector, as in iob_census.py OVERHEAD
import importlib.util
spec = importlib.util.spec_from_file_location("iob_census", CALCS / "iob_census.py")
cen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cen)
OVERHEAD = cen.OVERHEAD
PINS = cen.PINS

SUFFIX = {"DOOC": ["_C", "_E"], "TACH": ["", "_0V"], "AIP": ["_24V", "", "_0V"], "RTD": ["_F+", "_S+", "_F-"],
          "OTC": ["", "_RET"], "AO": ["", "_REF"], "I2C": ["_0V", "_3V3", "_SDA", "_SCL"],
          "RS485": ["_A", "_B", "_0V", "_SHLD"], "DIOD": ["_5V", "_0V", ""]}


def u(*k) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


def net(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_+\-]", "_", name.split(" (")[0].split(" =")[0]).strip("_")


def eff(size=1.27, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size {size} {size})){j}{h})"


def prop(k, v, x, y, hide=False, size=1.27):
    v = v.replace('"', "'")
    return f'(property "{k}" "{v}" (at {x:.2f} {y:.2f} 0) {eff(size, hide)})'


def lib_symbol(name: str, pins: list[str], side: str, width: float) -> str:
    """Rectangle symbol; side 'R': pins on the right (connectors), 'L': pins on the left (blocks)."""
    h = (len(pins) + 1) * G
    s = [f'(symbol "iob:{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         prop("Reference", "J" if side == "R" else "B", 0, G * 1.5), prop("Value", name, 0, -h - G),
         prop("Footprint", "", 0, 0, True), prop("Datasheet", "", 0, 0, True), prop("Description", "", 0, 0, True),
         f'(symbol "{name}_0_1" (rectangle (start {-width/2:.2f} {G/2:.2f}) (end {width/2:.2f} {-h + G/2:.2f}) '
         f'(stroke (width 0.254) (type default)) (fill (type background))))',
         f'(symbol "{name}_1_1"']
    for i, pn in enumerate(pins):
        y = -i * G
        if side == "R":
            s.append(f'(pin passive line (at {width/2 + G:.2f} {y:.2f} 180) (length {G}) '
                     f'(name "{pn}" {eff()}) (number "{i+1}" {eff()}))')
        else:
            s.append(f'(pin passive line (at {-width/2 - G:.2f} {y:.2f} 0) (length {G}) '
                     f'(name "{pn}" {eff()}) (number "{i+1}" {eff()}))')
    s.append(")")
    s.append("(embedded_fonts no))")
    return "\n".join(s)


def build(board: str, proj: str, title: str):
    conns = OrderedDict((c, d) for c, d in CEN["connectors"].items() if d["board"] == board)
    # pin -> net per connector
    pinmap: dict[str, dict[int, str]] = defaultdict(dict)
    for c in conns:
        for i, o in enumerate(OVERHEAD.get(c, []), 1):
            pinmap[c][i] = net(o) if o != "(mates M-J18)" else net(OVERHEAD["M-J18"][i - 1])
    rows = [r for r in ROWS if r["board"] == board]
    for r in rows:
        pins = [p for p in r["pins"].split(",") if "." in p]
        sfx = SUFFIX.get(r["type"], [""] * len(pins))
        if r["type"] == "DIOD" and len(pins) == 1:
            sfx = [""]
        for k, p in enumerate(pins):
            c, n = p.rsplit(".", 1)
            pinmap[c][int(n)] = net(r["id"] + (sfx[k] if k < len(sfx) else f"_{k}"))
    # blocks: one per (type) bank + power + header, nets taken from the rows
    blocks: OrderedDict[str, list[str]] = OrderedDict()
    for r in rows:
        bname = f"BANK_{r['type']}"
        pins = [p for p in r["pins"].split(",") if "." in p]
        for p in pins:
            c, n = p.rsplit(".", 1)
            nn = pinmap[c][int(n)]
            if nn not in blocks.setdefault(bname, []):
                blocks[bname].append(nn)
    sup = sorted({n for c in conns for i, n in pinmap[c].items() if i <= len(OVERHEAD.get(c, []))})
    blocks["POWER_AND_HEADER"] = sup
    # hardware safety blocks: ports = census ids they use (first net of that id on this board)
    first_net = {}
    for r in rows:
        pins = [p for p in r["pins"].split(",") if "." in p]
        if pins:
            c, n = pins[0].rsplit(".", 1)
            first_net[r["id"]] = pinmap[c][int(n)]
    for hb in CEN["hw_blocks"]:
        if hb["board"] != board:
            continue
        ports = []
        for x in hb["inputs"] + hb["outputs"]:
            nn = first_net.get(x, net(x.upper()))
            if nn not in ports:
                ports.append(nn)
        blocks[f"{hb['id']}_{net(hb['name'])[:28]}"] = ports

    libs, body, exp = [], [], []
    root = u(proj, "root")
    x_c, y = 50.8, 30.48
    for c, d in conns.items():
        npos = max(pinmap[c]) if pinmap[c] else 1
        m = re.search(r"/(\d+)-", d["part"])
        npos = max(npos, int(m.group(1)) if m else npos)
        names = [pinmap[c].get(i, f"NC{i}") for i in range(1, npos + 1)]
        sym = f"CONN_{c.replace('-', '_')}"
        libs.append(lib_symbol(sym, [str(i) for i in range(1, npos + 1)], "R", 5.08))
        ref = c.split("-")[1]
        fp = ""
        if d["part"].startswith("Phoenix MC"):
            fp = f"TerminalBlock_Phoenix:PhoenixContact_MC_1,5_{npos}-G-3.81_1x{npos:02d}_P3.81mm_Horizontal"
        body.append(
            f'(symbol (lib_id "iob:{sym}") (at {x_c:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes) (dnp no) (uuid "{u(proj, c)}")\n'
            + prop("Reference", ref, x_c, y - G * 1.5) + "\n"
            + prop("Value", d["part"], x_c - 25, y - G * 2.5) + "\n"
            + prop("Footprint", fp, x_c, y, True) + "\n" + prop("Datasheet", "", x_c, y, True) + "\n"
            + prop("Description", d["desc"], x_c, y, True) + "\n"
            + "".join(f'(pin "{i}" (uuid "{u(proj, c, "pin", i)}"))' for i in range(1, npos + 1)) + "\n"
            + f'(instances (project "{proj}" (path "/{root}" (reference "{ref}") (unit 1)))))')
        for i, nn in enumerate(names):
            px, py = x_c + 5.08, y + i * G
            body.append(f'(wire (pts (xy {px:.2f} {py:.2f}) (xy {px + 7.62:.2f} {py:.2f})) '
                        f'(stroke (width 0) (type default)) (uuid "{u(proj, c, "w", i)}"))')
            if not nn.startswith("NC"):
                body.append(f'(label "{nn}" (at {px + 7.62:.2f} {py:.2f} 0) {eff(justify="left bottom")} '
                            f'(uuid "{u(proj, c, "l", i)}"))')
                exp.append((board, c, i + 1, nn))
            else:
                body.append(f'(no_connect (at {px + 7.62:.2f} {py:.2f}) (uuid "{u(proj, c, "nc", i)}"))')
        body.append(f'(text "{c}: {d["desc"].replace(chr(34), chr(39))}" (exclude_from_sim no) (at {x_c - 2.54:.2f} '
                    f'{y - G * 3.5:.2f} 0) {eff(1.27, justify="left bottom")} (uuid "{u(proj, c, "t")}"))')
        y += (npos + 5) * G
    y_end_c = y
    # blocks in columns to the right
    col_x = [254.0, 431.8, 609.6]
    ci, yb = 0, 30.48
    for bname, ports in blocks.items():
        hgt = (len(ports) + 5) * G
        if yb + hgt > 800 and ci < len(col_x) - 1:
            ci, yb = ci + 1, 30.48
        bx = col_x[ci]
        sym = f"BLK_{board}_{bname}"
        libs.append(lib_symbol(sym, ports, "L", 40.64))
        body.append(
            f'(symbol (lib_id "iob:{sym}") (at {bx:.2f} {yb:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom no) '
            f'(on_board no) (dnp no) (uuid "{u(proj, bname)}")\n'
            + prop("Reference", f"B{list(blocks).index(bname) + 1}", bx, yb - G * 1.5) + "\n"
            + prop("Value", bname, bx, yb - G * 2.5) + "\n"
            + prop("Footprint", "", bx, yb, True) + "\n" + prop("Datasheet", "", bx, yb, True) + "\n"
            + prop("Description", "functional block; transistor-level sheet in 04-build (design.md 4)", bx, yb, True)
            + "\n" + "".join(f'(pin "{i}" (uuid "{u(proj, bname, "pin", i)}"))' for i in range(1, len(ports) + 1))
            + f'\n(instances (project "{proj}" (path "/{root}" (reference "B{list(blocks).index(bname) + 1}") (unit 1)))))')
        for i, nn in enumerate(ports):
            px, py = bx - 20.32 - G, yb + i * G
            body.append(f'(wire (pts (xy {px:.2f} {py:.2f}) (xy {px - 7.62:.2f} {py:.2f})) '
                        f'(stroke (width 0) (type default)) (uuid "{u(proj, bname, "w", i)}"))')
            body.append(f'(label "{nn}" (at {px - 7.62:.2f} {py:.2f} 0) {eff(justify="right bottom")} '
                        f'(uuid "{u(proj, bname, "l", i)}"))')
        yb += hgt
    doc = [f'(kicad_sch (version 20250114) (generator "mcore_gen_kicad") (generator_version "9.0") (uuid "{root}") '
           f'(paper "A0")',
           f'(title_block (title "{title}") (date "2026-12-15") (rev "A") (company "MCore - MCORE-50 (ELC-IOB)") '
           f'(comment 1 "Generated by 02-design/cad/gen_kicad.py from calcs/io_census.yaml - do not edit by hand") '
           f'(comment 2 "Block-level skeleton: connectors + functional blocks; transistor-level sheets in 04-build"))',
           "(lib_symbols", *libs, ")", *body,
           '(sheet_instances (path "/" (page "1")))', "(embedded_fonts no))"]
    OUT.mkdir(exist_ok=True)
    (OUT / f"{proj}.kicad_sch").write_text("\n".join(doc) + "\n")
    (OUT / f"{proj}.kicad_pro").write_text('{\n  "meta": {"filename": "%s.kicad_pro", "version": 1},\n'
                                           '  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},\n'
                                           '  "sheets": [["%s", "Root"]]\n}\n' % (proj, root))
    return exp, len(blocks), sum(len(p) for p in blocks.values())


def check_parens(path: Path) -> int:
    depth = 0
    instr = False
    for ch in path.read_text():
        if ch == '"':
            instr = not instr
        elif not instr:
            depth += ch == "("
            depth -= ch == ")"
            if depth < 0:
                return -1
    return depth


if __name__ == "__main__":
    allexp = []
    for b, p, t in (("M", "iob_main", "MCore ELC-IOB main board IOB-M rev A"),
                    ("X", "iob_exp", "MCore ELC-IOB expansion board IOB-X rev A")):
        exp, nb, nports = build(b, p, t)
        allexp += exp
        bal = check_parens(OUT / f"{p}.kicad_sch")
        print(f"{p}.kicad_sch: {len(exp)} connector pins on nets, {nb} blocks, {nports} block ports, "
              f"paren balance {bal} ({'ok' if bal == 0 else 'BROKEN'})")
    with open(OUT / "expected_nets.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["board", "connector", "pin", "net"])
        w.writerows(allexp)
    print(f"expected_nets.csv: {len(allexp)} rows")
