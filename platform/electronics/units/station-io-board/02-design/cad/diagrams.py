#!/usr/bin/env python3
"""ELC-IOB diagrams (MCORE-50): block diagram, hardware safety logic, I/O census chart.

    /Users/raybello/.venvs/mcore-cad/bin/python diagrams.py     -> ../img/block_diagram.png, safety_logic.png, io_census.png
"""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
CALCS = HERE.parent / "calcs"
INK, MUTED, GRID = "#1F2328", "#57606A", "#D0D7DE"
C_M, C_X, C_PWR, C_EXT, C_HW = "#DDF4FF", "#FFF8C5", "#FFEBE9", "#F6F8FA", "#DAFBE1"


def rbox(ax, x, y, w, h, text, fc, ec=INK, fs=8.5, bold=False, ha="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fc, ec=ec, lw=1.0))
    tx = x + w / 2 if ha == "center" else x + 0.15
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fs, color=INK, weight="bold" if bold else "normal",
            linespacing=1.25)


def arrow(ax, x0, y0, x1, y1, text="", col=MUTED, fs=7, both=False):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="<->" if both else "->", color=col, lw=1.1))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, text, ha="center", va="bottom", fontsize=fs, color=col)


# ---------------------------------------------------------------- block diagram
fig, ax = plt.subplots(figsize=(16, 9.5), dpi=130)
ax.set_xlim(0, 32)
ax.set_ylim(0, 19)
ax.axis("off")
ax.text(0.2, 18.5, "ELC-IOB · station I/O board — block diagram (Rev A)", fontsize=15, weight="bold", color=INK)
ax.text(0.2, 18.0, "Main board IOB-M (RP2350B) + expansion IOB-X on the I²C/SPI header; 140 of 194 channels used "
        "(io_census.yaml). Green = hardware safety blocks (R11): firmware commands them but is never the only barrier.",
        fontsize=9, color=MUTED)
# PC and ELC-PWR
rbox(ax, 0.3, 14.3, 4.6, 2.6, "Cell PC (SW-ORC)\nUSB-CDC JSON-lines\nICD-06 §6.3", C_EXT, fs=9)
rbox(ax, 0.3, 6.2, 4.6, 7.4, "ELC-PWR\n(PNOZmulti 2, K1–K7)\n\ncontrol 24 V PS3:\nF42 → M-J1, X-J1\nWET rail K3/K4:\nF47 → X-J1\n\n"
     "status contacts,\nARM STOP tap, FAULTs\n(M-J2/J3, MC 1.5/10 ×2)\n← ARM OFF req (I19)\n← lock relays\n   (via K5A/B NC)", C_PWR, fs=8.3)
rbox(ax, 0.3, 0.4, 4.6, 5.3, "Safety field devices\n(aux contacts straight)\nM-J4: e-stops, doors,\nguard locks, B13/B18,\n"
     "key, enabling,\nairflow, leaks,\ndoor request", C_PWR, fs=8.3)
# main board
ax.add_patch(FancyBboxPatch((6.0, 0.4), 12.4, 16.5, boxstyle="round,pad=0.02,rounding_size=0.2", fc="#F3FAFF",
                            ec="#0969DA", lw=1.6))
ax.text(6.3, 16.45, "IOB-M main board 260 × 170 mm, 4 layers (R01–R08)", fontsize=10.5, weight="bold", color="#0969DA")
rbox(ax, 6.4, 13.6, 3.7, 2.4, "RP2350B\n+ 16 MB flash\nwatchdog TPS3431\n(outputs off ≤ 2 s)", C_M)
rbox(ax, 10.4, 13.6, 3.6, 2.4, "USB isolator\nADuM3160 class\nRS-485 × 2\n(feeders, Modbus)", C_M)
rbox(ax, 14.3, 13.6, 3.8, 2.4, "24 V in: fuse 3.15 A T,\nrev-pol FET, TVS 33 V\nbuck 5 V, LDO 3.3 V", C_M)
rbox(ax, 6.4, 10.3, 5.6, 2.9, "34 × DI24 isolated (opto,\n8V2 Z + 8.2 k: 1.35–2.37 mA)\n25 safety + 2 chain + 7 spare\n→ 74HC165 chain; arm_stop → IRQ", C_M)
rbox(ax, 12.3, 10.3, 5.8, 2.9, "18 × DOLS low-side (TPL7407L)\nV1–V8, V11, V19–V22, V27\n+ 2 spare; locks on FETs\n6 × DOSIG 24 V ≤ 20 mA, 3 relays", C_M)
rbox(ax, 6.4, 6.9, 5.6, 3.0, "HB1 drive-enable AND × 2\nHB2 lid-lock zero-speed AND × 2\n(tach + FG + EN-off 0.5 s)\nHB6 solvent overspeed 120 rpm",
     C_HW, fs=8.3)
rbox(ax, 12.3, 6.9, 5.8, 3.0, "Spin 0 CTS / spin 1 WET (M-J7/J8)\nPWM, EN, BRK (isolated OC)\ntach + FG in (8 TACH)\nFFU PWM × 2 + tach × 2", C_M)
rbox(ax, 6.4, 3.5, 5.6, 3.0, "Heaters × 3 (R02):\nMAX31865 PT100 → PI (FW)\nHB3 SF-08 comparator 210 °C\nown PT100, latched → SSR AND", C_HW, fs=8.3)
rbox(ax, 12.3, 3.5, 5.8, 3.0, "8 × AIP 0–10 V (S1–S8)\nADS7828, 0.062 kPa/LSB\nAO: MCP4728 + diff amp\nLED DIM 0–6 V DC (R07)", C_M)
rbox(ax, 6.4, 0.8, 11.7, 2.3, "HB8: watchdog + reset-safe outputs\n(all coils, relays and signal outputs off on reset or host silent > 2 s)",
     C_HW, fs=8.5)
# expansion
ax.add_patch(FancyBboxPatch((19.4, 0.4), 12.3, 16.5, boxstyle="round,pad=0.02,rounding_size=0.2", fc="#FFFDF0",
                            ec="#9A6700", lw=1.6))
ax.text(19.7, 16.45, "IOB-X expansion 260 × 170 mm, on M-J18 ↔ X-J2 (R09–R16)", fontsize=10.5, weight="bold", color="#9A6700")
rbox(ax, 19.8, 13.6, 5.6, 2.4, "SPI shift registers\n(74HC595 × 5, 74HC165 × 6)\nI²C: ADS7828, MAX31865,\nTCA9548A (8 segments)", C_X)
rbox(ax, 25.7, 13.6, 5.7, 2.4, "own 24 V feed (F42) 3.15 A\nWET rail in (F47) 2 A,\nnever back-fed\nbuck 5 V, LDO 3.3 V", C_X)
rbox(ax, 19.8, 10.3, 5.6, 2.9, "20 × DOLS on the WET rail\n16 used: V9/V10, P-OX/IOD/SOL/AQ,\nV12–V18, V23–V25\ncoil commons via lid / S-BX", C_X)
rbox(ax, 25.7, 10.3, 5.7, 2.9, "32 × DI24 (23 used): CTS, CUR,\nWET-EXH levels + shutter,\nWET-BNC reeds, S-BX, WIO\n8 × DOLS general (blowers, LEDs)", C_X)
rbox(ax, 19.8, 6.9, 5.6, 3.0, "HB4 2-to-4 drain decoder\n+ waste-full / S-BX enables\nHB5 AQX / SLV latches\n(power-up SET) + DI 24 s timer", C_HW, fs=8.3)
rbox(ax, 25.7, 6.9, 5.7, 3.0, "HB7 solvent dispense limiter\n4.0 s (≤ 4.5) + bowl-level block\nSOLV_ARMED → HB6 on IOB-M\n(missing board = armed)", C_HW, fs=8.3)
rbox(ax, 19.8, 3.5, 5.6, 3.0, "Tools: dock ID + Hall, rails\n24 V 1 A / 5 V 0.2 A on SEATED\nATC: ID, LOCKED/OPEN, IN1/IN2,\n5 V 0.75 A; rack PRESENT × 5", C_X)
rbox(ax, 25.7, 3.5, 5.7, 3.0, "I²C: SDP810 × 2 (own segments),\nTMP117 × 3, SHT45, EZO-EC,\nTMAG5273; S9 + 3 AIP;\nPT1000 (MAX31865 #4)", C_X)
rbox(ax, 19.8, 0.8, 11.6, 2.3, "Station harnesses: CTS, CUR, WET-BNC, WET-EXH, WIO,\nPRS-DCK, ARM-ATC, ARM-RCK, FRM-ENC (harness table, design.md 8)",
     C_EXT, fs=8.5)
arrow(ax, 4.9, 15.6, 6.4, 15.6, "USB", both=True)
arrow(ax, 4.9, 11.5, 6.4, 11.5, "status")
arrow(ax, 6.4, 9.2, 4.9, 9.2, "I19, locks")
arrow(ax, 4.9, 3.0, 6.4, 11.0, "")
arrow(ax, 18.1, 12.0, 19.8, 12.0, "", both=True)
ax.text(18.95, 12.25, "ribbon\nI²C, SPI,\nINT,\nSOLV_ARMED,\nWD_OK", ha="center", va="bottom", fontsize=7, color=MUTED)
fig.savefig(IMG / "block_diagram.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- safety logic (gate-level templates)
fig, axs = plt.subplots(2, 2, figsize=(16, 10), dpi=130)
for a in axs.flat:
    a.set_xlim(0, 10)
    a.set_ylim(0, 6)
    a.axis("off")


def gate(ax, x, y, label, w=1.4, h=0.9, fc="#FFFFFF"):
    rbox(ax, x, y, w, h, label, fc, fs=8)


a = axs[0, 0]
a.set_title("HB1 drive enable (per spin) — SF-04, SF-09, WET-BNC Q10", fontsize=10, loc="left", color=INK)
gate(a, 0.2, 4.4, "24 V motion rail", 1.8)
gate(a, 2.4, 4.4, "vacuum\nswitch", 1.2)
gate(a, 3.9, 4.4, "lid closed\n+ locked", 1.2)
gate(a, 5.4, 4.4, "WET PERMIT\ncontact (WET)", 1.4)
for x0, x1 in ((2.0, 2.4), (3.6, 3.9), (5.1, 5.4)):
    arrow(a, x0, 4.85, x1, 4.85)
arrow(a, 6.8, 4.85, 7.4, 4.85, "chain")
gate(a, 7.4, 4.1, "opto LED\n(EN)", 1.3, 1.5, C_HW)
gate(a, 7.4, 2.4, "overspeed\nlatch OK\n(series FET)", 1.3, 1.3, C_HW)
gate(a, 7.4, 0.8, "MCU EN\n(series FET)", 1.3, 1.1)
arrow(a, 8.05, 4.1, 8.05, 3.7)
arrow(a, 8.05, 2.4, 8.05, 1.9)
a.text(8.9, 4.6, "→ BLD-305S EN\n(opto transistor)", fontsize=8, color=INK)
a.text(0.2, 2.6, "The EN opto LED current flows only through the external chain\nAND the overspeed-OK FET AND the MCU FET.\n"
       "Any one opens → driver disabled. Firmware cannot\nenable a drive whose chain is open.\n"
       "chain also read back (cts_chain / wet_chain).", fontsize=8.5, color=MUTED, va="top")

a = axs[0, 1]
a.set_title("HB2 lid-lock zero-speed AND (per spin) — SF-04", fontsize=10, loc="left", color=INK)
gate(a, 0.2, 4.6, "spindle tach\n74HC123 0.5 s", 1.9)
gate(a, 0.2, 3.3, "motor FG\n74HC123 0.5 s", 1.9)
gate(a, 0.2, 2.0, "EN off\n≥ 0.5 s timer", 1.9)
gate(a, 3.0, 3.0, "AND\n(74HC08)\nZERO", 1.3, 1.6, C_HW)
for yy in (5.05, 3.75, 2.45):
    arrow(a, 2.1, yy, 3.0, 3.8)
gate(a, 5.0, 3.0, "lock FET A\n(gate = ZERO)", 1.6, 1.6, C_HW)
gate(a, 5.0, 1.5, "lock FET B\n(gate = MCU req.)", 1.6, 1.0)
arrow(a, 4.3, 3.8, 5.0, 3.8)
arrow(a, 5.8, 3.0, 5.8, 2.5)
gate(a, 7.4, 3.0, "24 V lock coil\nCTS solenoid /\nWET V26 pilot", 2.3, 1.6)
arrow(a, 7.4, 3.8, 6.6, 3.8)
a.text(0.2, 1.0, "Unlock needs both FETs: no spindle edge AND no motor edge for 0.5 s\nAND EN off 0.5 s, AND the MCU request. "
       "Single faults (open tach,\nbroken belt, open FG) keep the lid locked (calc C).", fontsize=8.5, color=MUTED, va="top")

a = axs[1, 0]
a.set_title("HB3 SF-08 over-temperature (per heater) — SF-08, DR-10", fontsize=10, loc="left", color=INK)
gate(a, 0.2, 4.3, "own PT100\n(2-wire, 1 mA)", 1.7)
gate(a, 0.2, 2.9, "179.5 Ω 0.1 %\nreference", 1.7)
gate(a, 2.4, 3.5, "bridge +\nzero-drift amp\n× 100", 1.6, 1.4, C_HW)
arrow(a, 1.9, 4.75, 2.4, 4.3)
arrow(a, 1.9, 3.35, 2.4, 3.9)
gate(a, 4.5, 3.5, "window\ncomparator\n> 210 °C or\nshort / open", 1.6, 1.4, C_HW)
arrow(a, 4.0, 4.2, 4.5, 4.2)
gate(a, 6.6, 3.5, "latch\n74HC74\n(set-dominant)", 1.4, 1.4, C_HW)
arrow(a, 6.1, 4.2, 6.6, 4.2)
gate(a, 8.4, 3.5, "SSR drive\nhigh-side\n(series FET)", 1.5, 1.4, C_HW)
arrow(a, 8.0, 4.2, 8.4, 4.2, "OK")
gate(a, 7.9, 1.6, "MCU PWM\n(PI, MAX31865)", 1.9, 1.1)
arrow(a, 8.9, 2.7, 9.0, 3.5)
a.text(0.2, 2.4, "Trip 208.1–211.0 °C (calc D), ≤ 1 s, latched; reset only below the\ntrip by button or MCU line. "
       "The bimetal on CUR-HOT is the\ndiverse second layer (ELC-PWR R15).", fontsize=8.5, color=MUTED, va="top")

a = axs[1, 1]
a.set_title("HB4/5/7 WET-BNC segregation and solvent limits (IOB-X) — R12–R14", fontsize=10, loc="left", color=INK)
gate(a, 0.2, 4.7, "drain request\nA0 A1 G (595)", 1.9)
gate(a, 2.5, 4.7, "74HC139\n2-to-4", 1.4, 0.9, C_HW)
arrow(a, 2.1, 5.15, 2.5, 5.15)
gate(a, 4.3, 4.3, "per-drain enable AND\nOX/IOD: ¬SLV ∧ ¬full\nSOL: ¬AQX ∧ S-BX ∧ ¬full\nAQ: ¬full", 2.6, 1.5, C_HW, )
arrow(a, 3.9, 5.15, 4.3, 5.15)
a.text(7.1, 5.0, "→ V17, V18, V24, V25\n(one coil at a time)", fontsize=8, color=INK)
gate(a, 0.2, 2.6, "drain reeds\nOX, IOD → AQX\nSOL → SLV", 1.9, 1.3)
gate(a, 2.5, 2.6, "AQX / SLV\nlatches,\npreset at\npower-up", 1.5, 1.3, C_HW)
arrow(a, 2.1, 3.25, 2.5, 3.25)
gate(a, 4.4, 2.6, "reset: DI 24 s timer\n(V23 on, AQ open)\nAQX also ∧ EC OK (FW)", 2.5, 1.3, C_HW)
arrow(a, 4.4, 3.25, 4.0, 3.25)
gate(a, 0.2, 0.6, "solvent coil cmd\n(P-SOL, V14, V15)", 1.9, 1.2)
gate(a, 2.5, 0.6, "continuous-on\ntimer 4.0 s\n(≤ 4.5 s)", 1.6, 1.2, C_HW)
arrow(a, 2.1, 1.2, 2.5, 1.2)
gate(a, 4.5, 0.6, "block solvent group;\nbowl-high blocks\nevery dispense", 2.3, 1.2, C_HW)
arrow(a, 4.1, 1.2, 4.5, 1.2)
a.text(7.1, 1.3, "coil feeds (wiring):\nrail→lid→V12/V13/V23\nrail→S-BX→P-SOL\nrail→S-BX→lid→V14/V15", fontsize=8, color=MUTED)
fig.suptitle("ELC-IOB hardware safety blocks (channel templates; transistor-level sheets in 04-build)", fontsize=13,
             weight="bold", x=0.02, ha="left", color=INK)
fig.savefig(IMG / "safety_logic.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- census chart (capacity vs used per type)
txt = (CALCS / "iob_census_output.txt").read_text()
rows = re.findall(r"^\s+([A-Z0-9]+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)%", txt, re.M)
names = [r[0] for r in rows]
used = [int(r[4]) for r in rows]
spare = [int(r[5]) for r in rows]
fig, ax = plt.subplots(figsize=(12, 5), dpi=130)
xs = range(len(names))
ax.bar(xs, used, color="#0969DA", label="used (census)")
ax.bar(xs, spare, bottom=used, color="#9ECBFF", label="spare")
for i, (u_, s_) in enumerate(zip(used, spare)):
    ax.text(i, u_ + s_ + 0.8, f"{u_}/{u_ + s_}", ha="center", fontsize=8, color=INK)
ax.set_xticks(list(xs))
ax.set_xticklabels(names, fontsize=9)
ax.set_ylabel("channels", color=INK)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color=GRID, lw=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9)
ax.set_title(f"ELC-IOB I/O census: {sum(used)} channels used of {sum(used) + sum(spare)} built; every type ≥ 20 % spare "
             "(USB: one host link)", fontsize=11, loc="left", color=INK)
fig.savefig(IMG / "io_census.png", bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote block_diagram.png, safety_logic.png, io_census.png")
