#!/usr/bin/env python3
"""Cell mass-reduction study against SYS-024 (PGM-REQ, gap G-19).

Starts from the cell roll-up in `mass_rollup.py` (imported, so a design change there shows up here on the next run),
applies reduction options line by line and sums three scenarios:
  (a) meet 130 kg      every option that helps, including requirement, ICD and cell-boundary changes;
  (b) keep all reqs    only options that change no requirement, ICD or ADR (part selection, design-to-mass caps);
  (c) recommended      (b) plus two low-regret changes (enclosure panel construction, compressor off the cell).
For (b) and (c) it gives the cap the owner would have to set and the foot rating that cap needs under FRM-BAS-R04.

Decision record: the owner adopted scenario (c) and raised SYS-024 to 170 kg on 2026-12-14 (decision 34, ADR-0017).
The study stays as made: against the v1.1 baseline (mass_rollup.BASELINE_V11), the 130 kg cap and the ≥ 100 kg feet
that FRM-BAS specified at the time (STUDY_* constants below). The decided roll-up is mass_rollup.md.

Every new mass is either computed below from a stated density/area or is a design-to-mass cap the owning unit must
meet (marked CAP). Costs are planning assumptions (C-n below), UNVERIFIED until quoted.

Run:  python3 00-program/requirements/calcs/mass_reduction_study.py  -> writes mass_reduction_study.md next to it
Stdlib only. Do not edit mass_reduction_study.md by hand.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import mass_rollup as MR  # noqa: E402  baseline lines, enclosure geometry, sources

ROOT = MR.ROOT
BASE = [dict(l) for l in MR.BASELINE_V11]
SYS_024_KG = 130.0     # SYS-024 when the study was made (plan.md v1.1); raised to 170 kg by ADR-0017


def idx(unit: str, item: str) -> int:
    hits = [i for i, l in enumerate(BASE) if l["unit"] == unit and l["item"].startswith(item)]
    if len(hits) != 1:
        sys.exit(f"mass_reduction_study: line {unit!r} / {item!r} matched {len(hits)} roll-up lines; update the key")
    return hits[0]


L_MFR = idx("PRS-MFR", "granite")
L_PANEL = idx("FRM-ENC", "polycarbonate")
L_CAGE = idx("FRM-ENC", "2020 cage")
L_FFU = idx("FRM-ENC", "HEPA")
L_RISER = idx("ARM-INT", "arm riser")
L_RCK = idx("ARM-RCK", "tool rack")
L_WEX = idx("WET-EXH", "wet sub-enclosure")
L_PSU = idx("ELC-PWR", "PSUs")
L_PC = idx("ELC-PWR (PC)", "orchestrator")
L_UTL = idx("Utilities (ICD-07, under deck)", "vacuum pump")
L_BAS = idx("FRM-BAS", "frame")
STATIONS = {u: idx(u, "") for u in ("WIO-CAS/WIO-PAL", "CTS-SPN/CTS-HOT", "WET-BNC", "CUR-HOT", "FDR-TAP/TRY/UPC")}

# ---------------------------------------------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------------------------------------------
H0 = MR.H_ENC                                   # mm, wall height deck top → 1100 mm (mass_rollup A-3)
W_X, W_Y = 1000.0, 850.0                        # mm, FRM-BAS-R01 footprint
FFU_OPEN = 300.0 * 300.0                        # mm², FRM-ENC-R03
RHO_PC = MR.RHO_PC                              # kg/m³ solid polycarbonate (mass_rollup A-3)
TW6_KG_M2 = MR.TW6_KG_M2                       # 6 mm two-wall PC sheet, kg/m² (M-1)
ACM3_KG_M2 = 3.8                                # 3 mm aluminium composite panel, kg/m² (M-2)
WET_WINDOW_M2 = MR.WET_WINDOW_M2               # clear window in the wet-side door (assumption M-3)
EDGE_KG = MR.EDGE_KG                           # U-profile / tape sealing the two-wall flutes (assumption M-4)
KG_M_2020 = MR.KG_M_2020
CAGE_M = MR.CAGE_M
DOOR_FRAME_M = 3.5                              # m of 2020 in door frames, PGM-BOM allowances.md A9
DH = 150.0                                      # mm, enclosure-height cut studied in ENC-6

BAS_RES = MR.BAS.read_text()
DECK_KG = float(re.search(r"\| deck plates \(net of holes\) \| ([\d.]+) \|", BAS_RES).group(1))
# Corner brackets: frozen at the study's input (FRM-BAS results.md before its 03-review: "corner brackets (76,
# UNVERIFIED 0.05 kg ea)"). The 03-review chose FRM-BAS-P07 at 23.0 g ("corner brackets P07 (76 × 23.0 g, ...)"),
# which is option BAS-2 below done; this study is a closed record (ADR-0017), so its input stays frozen
# (MCORE-144, https://plane.raybello.com/voltpak/browse/MCORE-144/).
BRK_N, BRK_KG = 76, 0.05
FOOT_KG_AT_CAP = float(re.search(r"most loaded foot ≈ \*\*([\d.]+) kg\*\*", BAS_RES).group(1))
FOOT_SPEC_KG = 100.0                            # FRM-BAS bom FRM-BAS-C13 when the study was made (now ≥ 150 kg)
FOOT_SHARE = FOOT_KG_AT_CAP / MR.SYS_024_KG     # worst foot / cell mass, FRM-BAS C9 at the current SYS-024 cap
R04_FACTOR = 2.0                                # FRM-BAS-R04
T_DECK0, T_DECK1 = 6.35, 4.826                  # mm, FRM-BAS-R02; 0.190 in 6061 (M-5)


def panel_area(h: float) -> tuple[float, float, float]:
    """Return (front wall, other three walls, top) in m² for wall height h (mm)."""
    front = W_X * h / 1e6
    rest = (W_X + 2 * W_Y) * h / 1e6
    top = (W_X * W_Y - FFU_OPEN) / 1e6
    return front, rest, top


def solid(area: float, t_mm: float) -> float:
    return area * t_mm / 1000 * RHO_PC


def panels(h: float, build: str) -> float:
    front, rest, top = panel_area(h)
    if build == "pc4":
        return solid(front + rest + top, 4.0)
    if build == "pc6":
        return solid(front + rest + top, 6.0)
    clear = front + WET_WINDOW_M2                # viewing areas stay solid 4 mm PC (R01 amber film, R02 doors)
    other = rest + top - WET_WINDOW_M2
    if build == "hybrid_tw":
        return solid(clear, 4.0) + other * TW6_KG_M2 + EDGE_KG
    if build == "hybrid_acm":
        return solid(clear, 4.0) + other * ACM3_KG_M2
    raise ValueError(build)


def cage(h: float, frameless: bool = False) -> tuple[float, float]:
    m = CAGE_M - 6 * (H0 - h) / 1000 - (DOOR_FRAME_M if frameless else 0.0)   # 6 verticals (A9)
    return m * KG_M_2020, m * KG_M_2020 * 1.2                                   # +20 % as in mass_rollup


# sanity: the model reproduces the roll-up baseline
assert abs(panels(H0, "pc4") - BASE[L_PANEL]["low"]) < 0.01 and abs(panels(H0, "pc6") - BASE[L_PANEL]["high"]) < 0.01
assert abs(cage(H0)[1] - BASE[L_CAGE]["high"]) < 0.01
assert abs(panels(H0, "hybrid_tw") - MR.pc_hybrid) < 0.01   # the decided roll-up uses the ENC-2 panels

# ---------------------------------------------------------------------------------------------------------------
# Options. kind: K = keeps every requirement/ICD (selection or design-to-mass cap inside the owning unit)
#                R = changes a requirement, an ICD allocation or a passed design (ADR / PGM-REQ PR / owner review)
#                S = moves equipment outside the cell boundary of SYS-024 (owner decision + ADR)
# set: {line index: (low, high)} applied in order; later options on the same line override earlier ones.
# ---------------------------------------------------------------------------------------------------------------
OPTIONS: list[dict] = []


def opt(oid: str, title: str, kind: str, sets: dict, cost: str, touches: str, note: str, on: str = "") -> None:
    """sets: {line: (low, high)} replaces the line; {line: ("d", dlow, dhigh)} subtracts from it (stackable).
    on: the option this one is applied on top of (its saving is reported against that option)."""
    OPTIONS.append(dict(id=oid, title=title, kind=kind, sets=sets, cost=cost, touches=touches, note=note, on=on))


mfr_lo = BASE[L_MFR]["low"]
opt("MFR-1", "PRS-MFR: book the ICD-08 stack (stage base plate removed) as the design value", "K",
    {L_MFR: (mfr_lo, mfr_lo)}, "≈ 0 (one 6061 plate fewer)", "none (ICD-08 already decided); PRS-MFR design files "
    "to drop the plate", "Granite is fixed by PRS-MFR-R01 (decision 19) and is 13.9 kg of it; the rest of the bridge "
    "is < 7 kg in DR-01 metrology-loop parts, so no further cut is proposed.")
opt("ENC-1", "Enclosure panels at 4 mm solid PC everywhere (low end of R01)", "K",
    {L_PANEL: (panels(H0, "pc4"),) * 2}, "−$100 to −$170 (C-1)", "FRM-ENC-R01 (inside its 4–6 mm range)",
    "Pressure load at +5 Pa is 5 N/m²: stiffness is set by handling, not by the FFU; a mid rail on the 914 mm walls "
    "if a panel is too flexible (the cage allowance already has +20 %).")
opt("ENC-2", "Hybrid panels: 4 mm solid PC on the front doors and the wet-door window, 6 mm two-wall PC on the "
    "other walls and the top, flutes sealed", "R",
    {L_PANEL: (panels(H0, "hybrid_tw"),) * 2}, "−$60 to −$190 vs ENC-1 (C-2)",
    "FRM-ENC-R01 (construction and route: two-wall sheet bought cut to size, not SendCutSend); DR-11 film on every "
    "panel that passes room light", "Two-wall sheet is translucent, not clear; viewing stays through the solid doors "
    "and window. Flutes sealed (M-4) so they do not hold particles inside the FFU zone.")
opt("ENC-3", "Alternative to ENC-2: 3 mm aluminium composite (opaque) instead of two-wall", "R",
    {L_PANEL: (panels(H0, "hybrid_acm"),) * 2}, "≈ +$0 to +$100 vs ENC-1 (C-3)",
    "FRM-ENC-R01 (material, route); helps DR-11 (opaque walls need no film)",
    "Not in a scenario: only 1.0 kg/m² lighter than 4 mm PC; ACM is not on a fab route (cut to size by the "
    "supplier).")
fl_door = solid(panel_area(H0)[0], 6.0) - solid(panel_area(H0)[0], 4.0)
opt("ENC-4", "Frameless doors (drop the 3.5 m of 2020 door frames)", "R",
    {L_CAGE: cage(H0, frameless=True)}, "≈ 0", "FRM-ENC-R02 (switch mounting), R06",
    f"Rejected: a frameless 500 × 914 mm door needs 6 mm solid PC, which adds {fl_door:.1f} kg on the front "
    f"wall and cancels the {cage(H0)[1] - cage(H0, True)[1]:.1f} kg of frame saved (the saved columns show the frame only; "
    "net ≈ 0).")
opt("ENC-5", "FFU design-to-mass cap 3.5 kg: H13 mini-pleat panel + 24 V EC blower + light plenum", "K",
    {L_FFU: (2.0, 3.5)}, "−$100 to +$50 (C-4)", "FRM-ENC-R03 (met by test, unchanged); DR-10 (24 V fan)",
    "CAP. Low 2.0 kg = filter ≈ 1.0 + blower ≈ 0.5 + plenum ≈ 0.5 (M-6). R03 verification (downflow, +2–5 Pa) "
    "decides whether a bought FFU is needed instead.")
opt("ENC-6", f"Lower the enclosure by {DH:.0f} mm (cell top {1100 - DH:.0f} mm above bench)", "R",
    {L_PANEL: (panels(H0 - DH, "hybrid_tw"),) * 2, L_CAGE: cage(H0 - DH)}, "−$20 to −$40 (less sheet and extrusion)",
    "SYS-001 is a maximum (still met); needs the ARM-INT free-space envelope (TBD-ARM-INT) and the ICD-01 §1.3 "
    "PRS height (≤ 450 mm) to fit under it", "Applied on top of ENC-2. Only valid if the arm's parked and transfer "
    "poses clear a 764 mm wall; ARM-INT has not sized this yet.", on="ENC-2")
deck_save = DECK_KG * (1 - T_DECK1 / T_DECK0)
opt("BAS-1", f"Deck plates 6.35 → {T_DECK1:.2f} mm 6061", "R",
    {L_BAS: ("d", deck_save, deck_save)}, "−$30 to −$60 (C-5)",
    "FRM-BAS-R02 (thickness), R10 (load change ≤ 0.30 mm, C4b 0.283 mm today), M6 thread engagement; FRM-BAS is "
    "past its design gate, so this reopens it", f"M6 stripping scales with engagement: 12.4 × {T_DECK1:.2f}/6.35 = "
    f"{12.4 * T_DECK1 / 6.35:.1f} kN vs 2.5 kN preload (still ≥ 2). R10 must be re-run; the margin today is 0.017 mm.")
brk_new = 0.025
opt("BAS-2", f"Corner brackets: select ≤ {brk_new * 1000:.0f} g parts ({BRK_N} off, now {BRK_KG * 1000:.0f} g "
    "UNVERIFIED)", "K",
    {L_BAS: ("d", BRK_N * (BRK_KG - brk_new), BRK_N * (BRK_KG - brk_new))},
    "≈ 0", "FRM-BAS bom (part choice); R10 joint stiffness re-checked with the chosen part",
    "CAP. The 50 g figure is itself unverified; weigh the chosen bracket.")
opt("ARM-1", "Arm riser: hollow 6061 section, cap 0.8 kg", "K", {L_RISER: (0.5, 0.8)}, "≈ 0",
    "ARM-INT riser (TBD-ARM-INT); ARM-INT-R01 rigid mount kept", "CAP. 92 × 92 mm solid 25 mm is 0.57 kg "
    "(mass_rollup A-2), so a taller riser stays under 0.8 kg only as a tube or a pocketed block.")
STN_NEW = {"WIO-CAS/WIO-PAL": 3.5, "CTS-SPN/CTS-HOT": 6.0, "WET-BNC": 9.0, "CUR-HOT": 3.5, "FDR-TAP/TRY/UPC": 4.5}
RCK_NEW = 2.5
stn_sets = {STATIONS[u]: (v, v) for u, v in STN_NEW.items()}
stn_sets[L_RCK] = (RCK_NEW, RCK_NEW)
opt("STN-1", "Tighter ICD-01 §1.3 station allocations (WIO 3.5, CTS 6, WET 9, CUR 3.5, RCK 2.5, FDR 4.5 kg)", "R",
    stn_sets, "not costed (no station designed yet)", "ICD-01 §1.3 allocations (proposals, each owner confirms in "
    "02-design, ICD-01 open item 01-3); PGM-REQ PR with each owner's review",
    "CAP. About 30 % under today's proposals. No station has a design, so feasibility is UNVERIFIED; the WET cut "
    "relies on PP (DR-05) instead of steel frames.")
opt("WEX-1", "WET-EXH design-to-mass cap 7 kg (3 mm PP sub-enclosure, smaller inline fan)", "K", {L_WEX: (5.0, 7.0)},
    "≈ 0", "WET-EXH-R02/R06 (flow and LEL, met by test, unchanged); DR-05", "CAP. Low end of allowance A-6 kept.")
opt("ELC-1", "PSU selection cap: ELC-PWR line ≤ 5 kg", "K", {L_PSU: (3.5, 5.0)}, "≈ 0",
    "ELC-PWR-R02 (1250 W rail sum unchanged)", "CAP. Four PSUs 2.5–4 kg in A-7; enclosed 24 V units in the 600 W "
    "class are the large part.")
opt("ELC-2", "Orchestrator PC: mini PC ≤ 1 kg", "K", {L_PC: (0.7, 1.0)}, "≈ 0", "none (SW-VIS compute load to be "
    "checked on the chosen PC)", "CAP.")
UTL_NO_COMP = (3.0, 6.0)                      # A-8 without the 3–7 kg compressor
opt("UTL-1", "Compressor off the cell: shop air, or the customer's compressor on the floor, feeding the 5 bar "
    "regulator", "S", {L_UTL: UTL_NO_COMP}, "−$150 to −$300 (C-6)",
    "ICD-07 (supply side), FRM-BAS-R05 (list), ELC-PWR-R06 (power budget gains margin); new site requirement "
    "'5 bar(g) clean dry air' → ADR", "Also removes the largest under-deck vibration source (SYS-014 0.1 µm) and "
    "its noise. Kit customers without house air buy a small compressor that sits off the bench.")
opt("UTL-2", "Whole utility pack off the cell (vacuum pump and compressor in a separate box beside the bench)", "S",
    {L_UTL: (0.5, 1.0)}, "+$50 to +$150 (box, longer hoses) vs UTL-1", "ICD-07, FRM-BAS-R05, SYS-001/SYS-024 cell "
    "boundary → ADR", "In-cell manifolds and valves 0.5–1.0 kg stay. A second box is a second product item.")

SCENARIOS = {
    "a": dict(name="(a) Meet 130 kg", opts=["MFR-1", "ENC-2", "ENC-5", "ENC-6", "BAS-1", "BAS-2", "ARM-1", "STN-1",
                                            "WEX-1", "ELC-1", "ELC-2", "UTL-2"]),
    "b": dict(name="(b) Keep every requirement", opts=["MFR-1", "ENC-1", "ENC-5", "BAS-2", "ARM-1", "WEX-1", "ELC-1",
                                                       "ELC-2"]),
    "c": dict(name="(c) Recommended: (b) + panels + compressor off cell", opts=["MFR-1", "ENC-2", "ENC-5", "BAS-2",
                                                                               "ARM-1", "WEX-1", "ELC-1", "ELC-2",
                                                                               "UTL-1"]),
}
OPT = {o["id"]: o for o in OPTIONS}


def apply(ids: list[str]) -> list[dict]:
    lines = [dict(l) for l in BASE]
    for i in ids:
        for k, v in OPT[i]["sets"].items():
            if v[0] == "d":
                lines[k]["low"] -= v[1]
                lines[k]["high"] -= v[2]
            else:
                lines[k]["low"], lines[k]["high"] = v
    return lines


def tot(lines: list[dict]) -> tuple[float, float]:
    return sum(l["low"] for l in lines), sum(l["high"] for l in lines)


def cap_for(high: float) -> float:
    """Cap the owner would set: high total + 5 % growth margin, rounded up to 5 kg."""
    return 5 * math.ceil(high * 1.05 / 5)


def foot_rating(cap: float) -> tuple[float, float]:
    """Return (uniform cap/4 × R04 factor, C9 worst-foot share × cap × R04 factor), kg static per foot."""
    return cap / 4 * R04_FACTOR, FOOT_SHARE * cap * R04_FACTOR


# ---------------------------------------------------------------------------------------------------------------
def main() -> None:
    o: list[str] = []
    w = o.append
    b_lo, b_hi = tot(BASE)
    w("# Cell mass-reduction study (SYS-024, gap G-19)")
    w("")
    w("Generated by `mass_reduction_study.py` (PGM-REQ) from the roll-up in `mass_rollup.py`. Do not edit by hand.")
    w("Masses are computed from the stated areas and densities (M-n) or are design-to-mass caps (CAP) the owning unit "
      "must meet. Costs are planning assumptions (C-n), UNVERIFIED until quoted.")
    w("")
    w(f"**Decided 2026-12-14 (owner decision 34, ADR-0017):** scenario (c) adopted and SYS-024 raised to "
      f"{MR.SYS_024_KG:.0f} kg; FRM-BAS feet uprated to ≥ 150 kg. This study is kept as the record of that decision: it "
      f"is computed against the v1.1 baseline, the {SYS_024_KG:.0f} kg cap and the ≥ {FOOT_SPEC_KG:.0f} kg feet of the "
      "time. The decided roll-up is `mass_rollup.md`.")
    w("")
    w("Re-run 2026-12-14 (MCORE-144): the corner-bracket input is frozen at the study's value (76 × 0.05 kg); the other "
      "inputs are read from the current FRM-BAS results and roll-up, so the figures below differ from the decision-time "
      "print (baseline 160.6–199.8 kg, scenario (c) 143.0–158.1 kg) by < 1 kg. Every verdict and the decision are "
      "unchanged.")
    w("")
    w(f"Baseline (mass_rollup.py BASELINE_V11, before ADR-0017): **{b_lo:.1f}–{b_hi:.1f} kg** vs SYS-024 {SYS_024_KG:.0f} kg. Verdicts use the "
      "high column, as in the roll-up.")
    w("")
    w("## Scenarios")
    w("")
    w("| Scenario | Options | Low (kg) | High (kg) | vs 130 kg (high) | Cap if raised (kg) | Foot rating needed, "
      "cap/4 × 2 (kg) | Foot rating needed, R04 worst foot × 2 (kg) | Foot spec at the study (kg) |")
    w("|---|---|---|---|---|---|---|---|---|")
    res = {}
    for key, s in SCENARIOS.items():
        lo, hi = tot(apply(s["opts"]))
        res[key] = (lo, hi)
        ok = hi <= SYS_024_KG
        cap = "— (meets 130)" if ok else f"{cap_for(hi):.0f}"
        capv = SYS_024_KG if ok else cap_for(hi)
        fu, fw = foot_rating(capv)
        fs = "PASS" if fw <= FOOT_SPEC_KG else "**FAIL**"
        w(f"| {s['name']} | {', '.join(s['opts'])} | {lo:.1f} | {hi:.1f} | "
          f"{'**PASS**' if ok else '**FAIL**'} ({SYS_024_KG - hi:+.1f}) | {cap} | {fu:.0f} | {fw:.0f} | "
          f"≥ {FOOT_SPEC_KG:.0f} → {fs} |")
    w("")
    w(f"* Cap if raised = high total + 5 % growth margin, rounded up to 5 kg. Foot rating: FRM-BAS-R04 asks for "
      f"factor ≥ {R04_FACTOR:.0f} on the cell mass. FRM-BAS C9 finds the worst foot carries {FOOT_KG_AT_CAP:.1f} kg "
      f"at {MR.SYS_024_KG:.0f} kg ({100 * FOOT_SHARE:.1f} % of the cell), more than the uniform 25 %; the "
      f"column 'R04 worst foot × 2' uses that share. The spec when the study was made was ≥ {FOOT_SPEC_KG:.0f} kg static per foot "
      f"(FRM-BAS bom FRM-BAS-C13, UNVERIFIED part), enough for a cap up to "
      f"{FOOT_SPEC_KG / (FOOT_SHARE * R04_FACTOR):.0f} kg.")
    a_lo, a_hi = res["a"]
    w(f"* (a) reaches {a_lo:.1f}–{a_hi:.1f} kg: "
      + ("it meets 130 kg on the high column. " if a_hi <= SYS_024_KG else
         f"even with every option, including tighter allocations for six stations that have no design and the "
         f"utility pack moved off the cell, the high column is {a_hi - SYS_024_KG:.1f} kg over; it meets 130 kg "
         f"only on the low column. ")
      + "It changes FRM-ENC-R01, FRM-BAS-R02 (a passed design), ICD-01 §1.3, ICD-07 and the SYS-024 cell boundary, "
        "and ENC-6 depends on an arm envelope nobody has sized.")
    w("")
    w("## Options")
    w("")
    w("Saved = roll-up baseline minus the baseline with this option alone (ENC-6: on top of ENC-2). "
      "Kind: **K** keeps every requirement and ICD; **R** changes a requirement, ICD allocation or passed design "
      "(ADR or PGM-REQ PR, owner review); **S** moves equipment out of the SYS-024 cell boundary (owner decision, "
      "ADR).")
    w("")
    w("| ID | Option | Kind | Saved low (kg) | Saved high (kg) | Cost delta (USD) | Requirement / ICD / ADR touched | "
      "Notes |")
    w("|---|---|---|---|---|---|---|---|")
    for op in OPTIONS:
        ref = [op["on"]] if op["on"] else []
        r_lo, r_hi = tot(apply(ref))
        lo, hi = tot(apply(ref + [op["id"]]))
        w(f"| {op['id']} | {op['title']} | {op['kind']} | {r_lo - lo:.1f} | {r_hi - hi:.1f} | {op['cost']} | "
          f"{op['touches']} | {op['note']} |")
    w("")
    w("## Line by line (high column, kg)")
    w("")
    w("| Unit | Item | Baseline | (a) | (b) | (c) |")
    w("|---|---|---|---|---|---|")
    sc = {k: apply(s["opts"]) for k, s in SCENARIOS.items()}
    for i, l in enumerate(BASE):
        vals = [sc[k][i]["high"] for k in ("a", "b", "c")]
        if l["high"] == 0 and not any(vals):
            continue
        cells = [f"**{v:.2f}**" if abs(v - l["high"]) > 1e-9 else f"{v:.2f}" for v in vals]
        w(f"| {l['unit']} | {l['item']} | {l['high']:.2f} | " + " | ".join(cells) + " |")
    w(f"| **Total** | | **{b_hi:.1f}** | **{res['a'][1]:.1f}** | **{res['b'][1]:.1f}** | **{res['c'][1]:.1f}** |")
    w("")
    w("Bold = changed by the scenario.")
    w("")
    w("## Lines with no reduction proposed")
    w("")
    w("* **Granite** (13.9 kg of PRS-MFR): fixed by PRS-MFR-R01, owner decision 19.")
    small = sum(BASE[i]["high"] for i, l in enumerate(BASE)
                if l["unit"].split(" ")[0] in ("PRS-CXY", "PRS-FST", "PRS-OPT", "PRS-CHK", "PRS-DCK",
                                               "PRS-T1S/T2P/T3D/T4N", "ARM-ATC", "ARM-WEE"))
    w(f"* **Arm** 4.7 kg: bought part (decision 18). Stages, microscope, chuck, dock, tools, tool changer and end "
      f"effector are designed or budgeted under their own requirements and total {small:.1f} kg; no lever worth an "
      "ADR.")
    w("* **4040 base extrusion** (13.8 kg): FRM-BAS-R01 sets the section and R10 has 0.017 mm margin; a lighter "
      "section is not proposed.")
    w("* **Cell wiring** 2–5 kg and FRM-ENC door hardware 1–2 kg: allowances with no lever until designs exist.")
    w("")
    w("## Recommendation")
    w("")
    c_lo, c_hi = res["c"]
    fu, fw = foot_rating(cap_for(c_hi))
    w(f"Scenario **(c)**: {c_lo:.1f}–{c_hi:.1f} kg. It keeps every station allocation and passed design, changes "
      "only FRM-ENC-R01 (panel construction) and the compressor location (ICD-07, ADR), and both of those also "
      "help elsewhere (cheaper panels; no compressor vibration under the granite for SYS-014). (a) does not reach "
      "130 kg on the high column even when it cuts allocations for unbuilt stations and moves utilities off the "
      "bench, so holding 130 kg would turn into a standing failure, not a design target.")
    w("")
    w(f"Owner decision (decided 2026-12-14, ADR-0017: scenario (c), 170 kg, feet ≥ 150 kg): raise SYS-024 to **{cap_for(c_hi):.0f} kg** (high + 5 %), or to "
      f"{cap_for(res['b'][1]):.0f} kg if the compressor stays on the cell (b). With {cap_for(c_hi):.0f} kg the feet "
      f"need ≥ {fw:.0f} kg static each under R04 (worst foot × 2); the ≥ {FOOT_SPEC_KG:.0f} kg feet specified by "
      f"FRM-BAS {'still pass' if fw <= FOOT_SPEC_KG else 'must be uprated'}. FRM-BAS C4b/C9 were re-run at the "
      "new cap (FRM-BAS 02-design/calcs/results.md).")
    w("")
    w("## Material and cost assumptions (UNVERIFIED)")
    w("")
    fr, rs, tp = panel_area(H0)
    w(f"* **Areas**: front wall {fr:.3f} m², other walls {rs:.3f} m², top {tp:.3f} m² (wall height {H0:.0f} mm, "
      "mass_rollup A-3).")
    w(f"* **M-1** 6 mm two-wall polycarbonate ≈ {TW6_KG_M2} kg/m² (manufacturer catalogues for 6 mm twin-wall "
      "sheet, e.g. Palram SUNLITE / Covestro Makrolon multi UV; to confirm on the bought sheet).")
    w(f"* **M-2** 3 mm aluminium composite (0.3 mm skins, PE core) ≈ {ACM3_KG_M2} kg/m² (3A Composites Dibond "
      "3 mm datasheet value; to confirm).")
    w(f"* **M-3** wet-side door window {WET_WINDOW_M2} m² (assumption; FRM-ENC sets it).")
    w(f"* **M-4** {EDGE_KG} kg of U-profile or aluminium tape to seal the two-wall flutes (assumption).")
    w(f"* **M-5** 0.190 in (4.83 mm) 6061 is a stock sheet thickness; check it on SendCutSend before BAS-1.")
    w("* **M-6** H13 mini-pleat 305 × 305 × 69 mm panel ≈ 1.0 kg, 24 V EC blower ≈ 0.5 kg, printed/PC plenum ≈ 0.5 kg "
      "(assumptions until parts are chosen).")
    w("* **C-1** 6 mm solid PC sheet costs $25–40/m² more than 4 mm (planning assumption; no quote).")
    w("* **C-2** solid 4 mm PC $50–80/m², two-wall 6 mm $15–30/m² (planning assumption; no quote).")
    w("* **C-3** 3 mm ACM ≈ the price of 4 mm solid PC, plus cutting (planning assumption).")
    w("* **C-4** a DIY FFU (filter + blower + plenum) vs a bought 300 × 300 mm FFU (planning assumption).")
    w("* **C-5** one SendCutSend 500 × 850 mm plate at 4.83 mm vs 6.35 mm (planning assumption; quote both).")
    w("* **C-6** plan.md section 9 utilities line is $300–600 for pump, compressor and regulator; the compressor is "
      "taken as half of it.")
    (HERE / "mass_reduction_study.md").write_text("\n".join(o) + "\n")
    print("\n".join(o))


if __name__ == "__main__":
    main()
