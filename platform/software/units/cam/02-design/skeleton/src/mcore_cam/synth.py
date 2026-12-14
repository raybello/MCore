"""Synthetic boards for tests and calcs (R14): Gerber X2 copper + paste, KiCad .pos and cam.yaml content, written the
way the KiCad template would export them. They stand in for the PRC-TVY layouts until those exist.

* ``tv0``: TV-0-like process coupon (PRC-TVY-R01): per feature size s in 40/30/20/15/10 um, an interdigitated comb
  pair and a serpentine, each wired to its own ICD-05 DFT array (combs on columns 1 and 3, serpentine ends on 4 and 5).
* ``tv1``: TV-1-like 555 LED blinker (PRC-TVY-R02): SOIC-8, 0402 R1 R2 R3 C1, 0603 LED, DFT array; single layer,
  power nets 500 um, signals 30 um; GND on DFT column 1, VDD on column 2, OUT on column 3 (ICD-05 5.3).
Coordinates in um, relative to the coupon / site centre; ``at`` shifts the whole board in Fw.
"""
from __future__ import annotations

from dataclasses import dataclass

from .gerber import GerberWriter

PAD_DFT = (150.0, 150.0)            # ICD-05 5.1
PITCH_DFT = 300.0
SOIC_PAD = (1550.0, 600.0)          # SOIC-8 land, IPC-7351 nominal (x by y)
R0402_PAD = (550.0, 500.0)          # rotated 90 deg: the 0402 land 0.5 x 0.55 mm stands vertically
R0402_PITCH = 960.0                 # pad centre spacing
L0603_PAD = (800.0, 950.0)
L0603_PITCH = 1550.0


@dataclass
class SynthBoard:
    name: str
    copper: str
    paste: str
    pos: str
    extra: dict


def dft_pad_positions(fa: tuple[float, float]) -> list[tuple[int, float, float]]:
    """ICD-05 5.1: pads 1-8 on row A (y = Fa - 150), 9-16 on row B (+150), pin 1 at the -X end."""
    out = []
    for n in range(1, 9):
        x = fa[0] - 1050.0 + (n - 1) * PITCH_DFT
        out.append((n, x, fa[1] - 150.0))
        out.append((n + 8, x, fa[1] + 150.0))
    return sorted(out)


def _dft(g: GerberWriter, fa, nets: dict[int, str], ref: str = "DFT1"):
    for pin, x, y in dft_pad_positions(fa):
        g.flash(x, y, "R", PAD_DFT, net=nets.get(pin), pad=(ref, str(pin)))
    # force/sense bars inside each used column (same net, between the rows)
    for col in range(1, 9):
        net = nets.get(col)
        if net and nets.get(col + 8) == net:
            x = fa[0] - 1050.0 + (col - 1) * PITCH_DFT
            g.track([(x, fa[1] - 150.0), (x, fa[1] + 150.0)], 100.0, net)


def _t(pts, at):
    return [(x + at[0], y + at[1]) for x, y in pts]


def tv0(at: tuple[float, float] = (0.0, 0.0), sizes=(40.0, 30.0, 20.0, 15.0, 10.0)) -> SynthBoard:
    g = GerberWriter()
    rows = [7200.0 - i * 3600.0 for i in range(len(sizes))]
    route_w = 40.0
    for i, (s, y0) in enumerate(zip(sizes, rows, strict=False)):
        tag = f"{int(s)}"
        ca, cb, sp = f"CA{tag}", f"CB{tag}", f"SP{tag}"
        fa = (at[0] - 7000.0, at[1] + y0)
        _dft(g, fa, {1: ca, 9: ca, 3: cb, 11: cb, 4: sp, 12: sp, 5: sp, 13: sp}, ref=f"DFT{i + 1}")
        def x(c, fa=fa):
            return fa[0] - 1050.0 + (c - 1) * PITCH_DFT

        y = fa[1]
        xb = fa[0] + 3500.0                    # comb B bus (left), x of its centre line
        lf = 1000.0                            # finger length
        bus = 100.0
        xa = xb + bus / 2 + lf + s + bus / 2    # comb A bus (right)
        # routing: comb A over the top into bus A, comb B into the top of bus B, serpentine below
        g.track([(x(1), y + 150.0), (x(1), y + 1050.0), (xa, y + 1050.0), (xa, y + 900.0)], route_w, ca)
        g.track([(x(3), y + 150.0), (x(3), y + 850.0), (xb, y + 850.0)], route_w, cb)
        g.track([(xb, y), (xb, y + 850.0)], bus, cb)
        g.track([(xa, y), (xa, y + 900.0)], bus, ca)
        yy = y + 100.0
        while yy + 2 * s <= y + 800.0:
            g.track([(xb, yy), (xb + bus / 2 + lf - s / 2, yy)], s, cb)
            g.track([(xa, yy + 2 * s), (xa - bus / 2 - lf + s / 2, yy + 2 * s)], s, ca)
            yy += 4 * s
        # serpentine: legs between y-900 and y-150, pitch 2 s, from xb to xb + 1500
        x0 = xb
        g.track([(x(5), y - 150.0), (x(5), y - 850.0), (x0, y - 850.0)], route_w, sp)
        pts = [(x0, y - 850.0)]
        xx, up = x0, True
        while xx + 2 * s <= x0 + 1500.0:
            pts.append((xx, y - 150.0 if up else y - 850.0))
            xx += 2 * s
            pts.append((xx, y - 150.0 if up else y - 850.0))
            up = not up
        pts.append((xx, y - 1050.0))
        g.track(pts, s, sp)
        g.track([(x(4), y - 150.0), (x(4), y - 1050.0), (xx, y - 1050.0)], route_w, sp)
    extra = {"cam": {"min_trace_um": 10.0, "min_gap_um": 10.0, "power_nets": []},
             "notes": "process coupon: 15 and 10 um structures are below the SYS-004 rule on purpose"}
    return SynthBoard("TV-0", g.text(), "", "", extra)


def tv1(at: tuple[float, float] = (0.0, 0.0), power_um: float = 500.0) -> SynthBoard:
    g = GerberWriter()
    pz = GerberWriter("Paste,Top")
    P, S = power_um, 30.0   # power and signal widths
    parts: list[tuple[str, str, str, float, float, float]] = []

    def pads2(ref, pin_xy, size, nets, paste=True):
        for pin, (x, y) in pin_xy.items():
            g.flash(x + at[0], y + at[1], "R", size, net=nets[pin], pad=(ref, pin))
            if paste:
                pz.flash(x + at[0], y + at[1], "R", (size[0] * 0.9, size[1] * 0.9))

    # U1 SOIC-8 at (0, 3000): pins 1-4 left top->bottom, 8-5 right top->bottom
    ys = [3000.0 + 1905.0 - k * 1270.0 for k in range(4)]
    u1 = {"1": (-2700.0, ys[0]), "2": (-2700.0, ys[1]), "3": (-2700.0, ys[2]), "4": (-2700.0, ys[3]),
          "8": (2700.0, ys[0]), "7": (2700.0, ys[1]), "6": (2700.0, ys[2]), "5": (2700.0, ys[3])}
    u1n = {"1": "GND", "2": "TRIG", "3": "OUT", "4": "VDD", "5": "CTRL", "6": "TRIG", "7": "DIS", "8": "VDD"}
    pads2("U1", u1, SOIC_PAD, u1n)
    parts.append(("U1", "NE555", "SOIC-8", 0.0, 3000.0, 0.0))

    def vert(ref, cx, cy, top, bot, size=R0402_PAD, pitch=R0402_PITCH, pkg="R_0402", val="", rot=90.0):
        pads2(ref, {"1": (cx, cy + pitch / 2), "2": (cx, cy - pitch / 2)}, size, {"1": top, "2": bot})
        parts.append((ref, val, pkg, cx, cy, rot))

    def horiz(ref, cx, cy, right, left, size=(500.0, 550.0), pitch=R0402_PITCH, pkg="R_0402", val="", rot=0.0):
        pads2(ref, {"1": (cx + pitch / 2, cy), "2": (cx - pitch / 2, cy)}, size, {"1": right, "2": left})
        parts.append((ref, val, pkg, cx, cy, rot))

    vert("C1", -4800.0, 4270.0, "GND", "TRIG", pkg="C_0402", val="10u")
    vert("R1", 5000.0, 4270.0, "VDD", "DIS", val="10k")
    vert("R2", 5800.0, 3000.0, "DIS", "TRIG", val="68k")
    horiz("R3", -5200.0, -500.0, "OUT", "LEDA", val="330")
    # LED: pin 2 = anode (right), pin 1 = cathode (left)
    g.flash(-6525.0 + at[0], -500.0 + at[1], "R", (800.0, 950.0), net="LEDA", pad=("D1", "2"))
    g.flash(-8075.0 + at[0], -500.0 + at[1], "R", (800.0, 950.0), net="GND", pad=("D1", "1"))
    pz.flash(-6525.0 + at[0], -500.0 + at[1], "R", (720.0, 855.0))
    pz.flash(-8075.0 + at[0], -500.0 + at[1], "R", (720.0, 855.0))
    parts.append(("D1", "LED_red", "LED_0603", -7300.0, -500.0, 180.0))
    fa = (-3750.0, -4000.0)
    _dft(g, (fa[0] + at[0], fa[1] + at[1]), {1: "GND", 9: "GND", 2: "VDD", 10: "VDD", 3: "OUT", 11: "OUT"})
    parts.append(("DFT1", "DFT", "MCore_DFT_2x8", fa[0], fa[1], 0.0))

    def tr(pts, w, net):
        g.track(_t(pts, at), w, net)

    # GND: pin 1 -> bus at x = -8500 -> DFT pad 9 (neck <= 1 mm), LED cathode stub
    tr([(-2700.0, ys[0]), (-8500.0, ys[0]), (-8500.0, fa[1] + 150.0), (-5800.0, fa[1] + 150.0)], P, "GND")
    tr([(-5800.0, fa[1] + 150.0), (fa[0] - 1050.0, fa[1] + 150.0)], 150.0, "GND")
    tr([(-8075.0, -500.0), (-8500.0, -500.0)], 300.0, "GND")
    # TRIG: pin 2 -> C1, and under the body to pin 6 -> R2
    tr([(-2700.0, ys[1]), (-4800.0, ys[1]), (-4800.0, 3790.0)], S, "TRIG")
    tr([(-1925.0, ys[1]), (1925.0, ys[2])], S, "TRIG")
    tr([(2700.0, ys[2]), (5800.0, ys[2]), (5800.0, 2520.0)], S, "TRIG")
    # DIS: pin 7 -> R1 bottom, R2 top
    tr([(2700.0, ys[1]), (5800.0, ys[1]), (5800.0, 3480.0)], S, "DIS")
    tr([(5000.0, ys[1]), (5000.0, 3790.0)], S, "DIS")
    # OUT: pin 3 -> x -4200 -> down to DFT pad 11; stub to R3
    tr([(-2700.0, ys[2]), (-4200.0, ys[2]), (-4200.0, fa[1] + 150.0)], S, "OUT")
    tr([(-4200.0, -500.0), (-4720.0, -500.0)], S, "OUT")
    tr([(-5680.0, -500.0), (-6525.0, -500.0)], S, "LEDA")
    # VDD: pin 4 -> x -3500 -> under the IC -> right side x 7000 -> pin 8 (via R1) ; down and under the DFT to pad 2
    tr([(-2700.0, ys[3]), (-3500.0, ys[3]), (-3500.0, -1500.0), (7000.0, -1500.0), (7000.0, ys[0]),
        (2700.0, ys[0])], P, "VDD")
    tr([(7000.0, -1500.0), (7000.0, fa[1] - 850.0), (fa[0] - 750.0, fa[1] - 850.0)], P, "VDD")
    tr([(fa[0] - 750.0, fa[1] - 850.0), (fa[0] - 750.0, fa[1] - 150.0)], 150.0, "VDD")
    pos = ["# Ref Val Package PosX PosY Rot Side"]
    for ref, val, pkg, x, y, rot in parts:
        pos.append(f"{ref} {val} {pkg} {(x + at[0]) / 1000:.4f} {(y + at[1]) / 1000:.4f} {rot:.1f} top")
    extra = {
        "loads": {"supply": "DFT1.2", "return": "DFT1.1",
                  "sinks": {"U1.8": 0.012, "U1.4": 0.0}, "sources": {"U1.1": 0.002, "D1.1": 0.010}},
        "functional": [{"name": "blink", "supply_v": 5.0, "measure": "OUT", "expect": "square 0.5-2 Hz"}],
    }
    return SynthBoard("TV-1", g.text(), pz.text(), "\n".join(pos) + "\n", extra)
