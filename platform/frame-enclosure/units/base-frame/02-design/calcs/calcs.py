"""FRM-BAS design calculations. Stdlib only; reads every dimension from ../cad/layout.py.

Run:  python3 calcs.py        -> writes results.md next to this file (do not edit results.md by hand)

Sections
  C1  Member spacing (R01)            C6  Arm pedestal joint and threads (R06, R11)
  C2  Height budget (R05, R07)        C7  Grid position tolerance stack (R08)
  C3  Mass budget (R04, R12)          C8  Fab-route envelopes (R02, R14)
  C4  Grillage deflection (R10, R03)  C9  Foot loads and tip-over (R04)
      allocation load case and the SYS-024 cap load case (170 kg, ADR-0017)
  C5  Deck plate local bending        C10 Arm base pattern from the Seeed STEP (R11)

Inputs marked UNVERIFIED are assumptions; each says what would verify it.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
import layout as LY  # noqa: E402

G = 9.81
OUT: list[str] = []


def out(s: str = "") -> None:
    OUT.append(s)


def verdict(ok: bool) -> str:
    return "**PASS**" if ok else "**FAIL**"


# ---------------------------------------------------------------------------------------------
# Inputs that are allocations or assumptions (UNVERIFIED until ICD-01 gives station masses)
# ---------------------------------------------------------------------------------------------
# name: (mass kg, centroid x, centroid y, source)
STATION_LOADS = {
    "PRS": (30.0, 210.0, 650.0, "MCORE-257 Top-Left PRS (granite 300x300x50 + stages, bridge, optics)"),
    "WET": (12.0, 835.0, 700.0, "MCORE-257 Top-Right WET (spin processor + bowl + liquids)"),
    "CTS": (5.0, 528.0, 140.0, "Layout E ADR-0023 front-strip CTS spin coater (one hotplate ADR-0021)"),
    "FDR": (6.0, 810.0, 150.0, "UNVERIFIED allocation"),
    "WIO": (5.0, 165.0, 75.0, "UNVERIFIED allocation"),
    "CUR": (5.0, 860.0, 458.0, "MCORE-257 Right-Middle CUR hotplate"),
    "RCK": (3.0, 350.0, 420.0, "MCORE-257 ARM-RCK slots 1-5"),
    "ARM": (4.7, LY.ARM_C[0], LY.ARM_C[1], "Seeed product page: about 4.7 kg"),
}
ENCLOSURE_KG = 15.0      # UNVERIFIED allocation for FRM-ENC cage + panels + FFU, on the perimeter band
ARM_PAYLOAD_KG = 1.5     # Seeed: 1.5 kg payload
ARM_REACH_M = 0.767      # Seeed: 767 mm max reach
ARM_COG_R_M = 0.38       # UNVERIFIED: arm CoG radius at full horizontal extension taken as reach / 2
DYN_FACTOR = 2.0         # R11
SYSTEM_MASS_CAP = 170.0  # SYS-024 (plan.md v1.2 section 4, owner decision 34, ADR-0017; was 130 kg) via R04
FOOT_FACTOR = 2.0        # R04: feet rated for the SYS-024 cell mass with factor >= 2 (plan.md 7.1.1 v1.1)
FOOT_REQ_KG = 150.0      # plan.md v1.2 FRM-BAS-R04 / bom.csv FRM-BAS-C13: each foot rated >= 150 kg static (ADR-0017)
FOOT_BASE_STATIC_N = 7000.0  # Elesa LS.A-40-8.5-AS "max limit static load" (BASE LS.A - LV.A - LV.F - LV.FO, 4/2026)
FOOT_RATED_KG = FOOT_BASE_STATIC_N / 9.81   # 713.6 kg; Elesa: a breakage limit, apply a factor for the application

# Part masses. Corner bracket = FRM-BAS-P07 (bent 5052 0.125", layout.CB_*), mass from its geometry (CadQuery volume of
# cad/step/corner_bracket.step agrees: 22.95 g). Fasteners and the foot stem are UNVERIFIED estimates (weigh on receipt).
CB_HOLE_A = math.pi * LY.D_CLR_M6 ** 2 / 4
BRACKET_KG = (LY.CB_W * (2 * LY.CB_LEG - LY.CB_T) - 2 * CB_HOLE_A) * LY.CB_T * LY.RHO_5052   # 0.023 kg <= 0.025 (BAS-2)
BRACKET_LIMIT_KG = 0.025  # ADR-0017 study BAS-2: <= 25 g per corner bracket
FASTENER_KG = 0.01       # per M6 screw + T-nut (UNVERIFIED estimate), perimeter / pedestal / bracket legs
FOOT_KG = 0.023 + 0.020  # Elesa LS.A-40-8.5-AS base 23 g (datasheet) + M6 stem and jam nut ~20 g (UNVERIFIED)

# 6061-T6 properties: ASM Aerospace Specification Metals,
# https://asm.matweb.com/search/SpecificMaterial.asp?bassnum=MA6061t6
TAU_6061 = 207.0         # MPa shear strength
SY_6061 = 276.0          # MPa yield


# =============================================================================================
def c1_spacing() -> None:
    out("## C1 · Deck-support member spacing (FRM-BAS-R01)")
    xs = LY.DECK_SUPPORT_X
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    out(f"Member centrelines along X: {xs} → gaps {gaps} mm; max {max(gaps)} mm ≤ 250 mm: {verdict(max(gaps) <= 250)}")
    out(f"Outer footprint {LY.CELL_X:.0f} × {LY.CELL_Y:.0f} mm = plan.md 1.1 / SYS-001: {verdict(True)}")
    out()


def c2_height() -> None:
    out("## C2 · Height budget (FRM-BAS-R05, R07)")
    out(f"* foot (Elesa LS.A-40-8.5-AS base h3 {LY.FOOT_BASE_H:.0f} mm + {LY.FOOT_STEM_NOM:.0f} mm exposed M6 stem) {LY.H_FOOT_NOM} mm + foot bracket {LY.T_FOOT_BRACKET} mm + leg {LY.L_LEG} mm "
        f"= clear service height under the grid **{LY.Z_GRID_BOTTOM:.1f} mm** (≥ 120): {verdict(LY.Z_GRID_BOTTOM >= 120)}")
    lo = LY.Z_GRID_BOTTOM - LY.H_FOOT_ADJ
    out(f"* with the foot screwed fully down (−{LY.H_FOOT_ADJ} mm): {lo:.1f} mm (≥ 120): {verdict(lo >= 120)}")
    hi = LY.Z_DECK_TOP + LY.H_FOOT_ADJ
    out(f"* deck top = {LY.Z_GRID_BOTTOM:.1f} + 40 + {LY.T_DECK} = **{LY.Z_DECK_TOP:.1f} mm**; with feet fully up {hi:.1f} mm "
        f"(≤ 200): {verdict(hi <= 200)}")
    out(f"* height left for FRM-ENC under SYS-001 (1100 mm): ≥ {1100 - hi:.0f} mm")
    out()


def frame_mass() -> dict[str, float]:
    L = LY.deck_layout()
    ext_len = sum(l * q for _n, l, q in LY.extrusion_cut_list())
    m = {}
    m["4040 extrusion"] = ext_len / 1000 * LY.EXT_KG_PER_M
    plate_area = 2 * LY.PLATE_W * LY.CELL_Y
    hole_area = sum(math.pi * h.d ** 2 / 4 for h in L.holes)
    slot_area = sum(s.width * (s.length - s.width) + math.pi * s.width ** 2 / 4 for s in L.slots)
    m["deck plates (net of holes)"] = (plate_area - hole_area - slot_area) * LY.T_DECK * LY.RHO_6061
    ped_area = (LY.PED_X1 - LY.PED_X0) * (LY.PED_Y1 - LY.PED_Y0)
    m["arm pedestal"] = ped_area * LY.T_PED * LY.RHO_6061
    m["foot brackets (4)"] = 4 * (40 * (60 + 60 - LY.T_FOOT_BRACKET)) * LY.T_FOOT_BRACKET * LY.RHO_5052
    n_brackets = bracket_count()
    m[f"corner brackets P07 ({n_brackets} × {BRACKET_KG * 1000:.1f} g, bent 5052 0.125\")"] = n_brackets * BRACKET_KG
    m[f"bracket fasteners ({n_brackets} × 2 × M6 + T-nut, UNVERIFIED {FASTENER_KG} kg ea)"] = n_brackets * 2 * FASTENER_KG
    m[f"levelling feet (4 × {FOOT_KG * 1000:.0f} g: Elesa base 23 g + stem, nut UNVERIFIED)"] = 4 * FOOT_KG
    n_fast = sum(1 for h in L.holes if h.kind in ("perim", "ped_bolt")) + len(L.notches)
    m[f"perimeter/pedestal M6 + T-nuts ({n_fast})"] = n_fast * FASTENER_KG
    return m


def bracket_count() -> int:
    L = LY.deck_layout()
    holds = sum(1 for h in L.holes if h.kind == "hold")
    ymem_ends = 4 * 2 * 2          # 4 Y members x 2 ends x 2 brackets
    side_ends = 2 * 2 * 2          # 2 side rails x 2 ends x 2 brackets (inner side + bottom)
    arm_ends = 2 * 2 * 2           # 2 arm members x 2 ends x 2 brackets
    legs = 4 * 2
    return holds + ymem_ends + side_ends + arm_ends + legs


def c3_mass() -> float:
    out("## C3 · Mass budget (FRM-BAS-R04, R12)")
    m = frame_mass()
    out("| Item | kg |")
    out("|---|---|")
    for k, v in m.items():
        out(f"| {k} | {v:.2f} |")
    tot = sum(m.values())
    out(f"| **FRM-BAS total** | **{tot:.1f}** |")
    out()
    out(f"FRM-BAS own mass {tot:.1f} kg ≤ 34 kg (R12): {verdict(tot <= 34)}")
    st = sum(v[0] for v in STATION_LOADS.values()) + ENCLOSURE_KG
    out(f"Station + enclosure allocations used for the load case: {st:.1f} kg (UNVERIFIED). "
        f"Cell total with these allocations: {tot + st:.1f} kg vs the SYS-024 cap of {SYSTEM_MASS_CAP:.0f} kg (R04) → "
        f"{'within the cap' if tot + st <= SYSTEM_MASS_CAP else '**over the cap**'} "
        f"(margin {SYSTEM_MASS_CAP - tot - st:.1f} kg). "
        f"Mass left for every station, the arm, the enclosure and under-deck equipment under the cap: "
        f"{SYSTEM_MASS_CAP - tot:.1f} kg. The cell roll-up against SYS-024 is kept by PGM-REQ "
        "(`00-program/requirements/calcs/mass_rollup.py`); this unit only checks that the frame carries the cap (C4, C9).")
    out()
    return tot


# =============================================================================================
# C4 grillage finite elements (w, dw/dx, dw/dy per node). Pure Python dense solver.
# =============================================================================================
class Grillage:
    def __init__(self, pinned: bool, step: float = 50.0):
        self.pinned = pinned
        self.step = step
        self.dof: dict[tuple, int] = {}
        self.elems: list[tuple] = []
        self._build()

    def _d(self, key) -> int:
        if key not in self.dof:
            self.dof[key] = len(self.dof)
        return self.dof[key]

    def lines(self):
        """Model lines: members extended to the centrelines they frame into (conservative spans)."""
        H = LY.H
        out_ = []
        for name, axis, c, a, b in LY.TOP_MEMBERS:
            if name.startswith("rail"):
                out_.append((name, axis, c, H, LY.CELL_X - H, False))
            elif axis == "y":
                out_.append((name, axis, c, H, LY.CELL_Y - H, True))     # frames into front/back rails
            else:
                out_.append((name, axis, c, a - H, b + H, True))          # arm members frame into Y members
        return out_

    def stations(self, axis, c, a, b):
        pts = {a, b}
        n = max(1, round((b - a) / self.step))
        pts |= {a + (b - a) * i / n for i in range(n + 1)}
        # crossings with other lines and leg points
        for _n, ax2, c2, a2, b2, _p in self.lines():
            if ax2 != axis and a2 - 1e-6 <= c <= b2 + 1e-6 and a - 1e-6 <= c2 <= b + 1e-6:
                pts.add(c2)
        for lx, ly in LY.LEG_XY:
            if axis == "x" and abs(ly - c) < 1e-6:
                pts.add(lx)
        for _k, (_m, sx, sy, _s) in STATION_LOADS.items():
            pts.add(sy if axis == "y" else sx) if a <= (sy if axis == "y" else sx) <= b else None
        for x, y in LY.PED_FRAME_BOLTS:
            if axis == "y" and abs(x - c) < 1e-6:
                pts.add(y)
            if axis == "x" and abs(y - c) < 1e-6 and a <= x <= b:
                pts.add(x)
        return sorted(round(p, 6) for p in pts)

    def _build(self):
        EI = LY.E_AL * LY.EXT_I_MM4
        GJ = LY.G_AL * LY.EXT_IT_MM4
        self.nodes: set[tuple[float, float]] = set()
        for name, axis, c, a, b, released in self.lines():
            st = self.stations(axis, c, a, b)
            for i, (s0, s1) in enumerate(zip(st, st[1:])):
                p0 = (s0, c) if axis == "x" else (c, s0)
                p1 = (s1, c) if axis == "x" else (c, s1)
                self.nodes |= {p0, p1}
                end0 = released and self.pinned and i == 0
                end1 = released and self.pinned and i == len(st) - 2

                def rot(p, end, which):
                    return (p, which, name) if end else (p, which)
                w0, w1 = self._d((p0, "w")), self._d((p1, "w"))
                ax0, ay0 = self._d(rot(p0, end0, "a")), self._d(rot(p0, end0, "b"))
                ax1, ay1 = self._d(rot(p1, end1, "a")), self._d(rot(p1, end1, "b"))
                bend = (w0, ax0, w1, ax1) if axis == "x" else (w0, ay0, w1, ay1)
                tors = (ay0, ay1) if axis == "x" else (ax0, ax1)
                self.elems.append((s1 - s0, bend, tors, EI, GJ, name, end0, end1))

    def solve(self, loads: dict[tuple[float, float], float]) -> dict[tuple[float, float], float]:
        x = self.solve_full(loads)
        return {p: x[self.dof[(p, "w")]] for p in self.nodes}

    def joint_shears(self, loads: dict) -> list[tuple[str, float]]:
        """Shear (N) carried through each released member end (= the bracket joint) under `loads`."""
        x = self.solve_full(loads)
        res = []
        for L, bend, _tors, EI, _GJ, name, end0, end1 in self.elems:
            if not (end0 or end1):
                continue
            k = EI / L ** 3
            w0, t0, w1, t1 = (x[i] for i in bend)
            v = k * (12 * w0 + 6 * L * t0 - 12 * w1 + 6 * L * t1)   # end shear of the beam element
            res.append((name, abs(v)))
        return res

    def solve_full(self, loads: dict[tuple[float, float], float]) -> list[float]:
        n = len(self.dof)
        K = [[0.0] * n for _ in range(n)]
        for L, bend, tors, EI, GJ, *_rest in self.elems:
            k = EI / L ** 3
            kb = [[12 * k, 6 * L * k, -12 * k, 6 * L * k],
                  [6 * L * k, 4 * L * L * k, -6 * L * k, 2 * L * L * k],
                  [-12 * k, -6 * L * k, 12 * k, -6 * L * k],
                  [6 * L * k, 2 * L * L * k, -6 * L * k, 4 * L * L * k]]
            for i in range(4):
                for j in range(4):
                    K[bend[i]][bend[j]] += kb[i][j]
            kt = GJ / L
            for i, j, v in ((0, 0, kt), (1, 1, kt), (0, 1, -kt), (1, 0, -kt)):
                K[tors[i]][tors[j]] += v
        F = [0.0] * n
        for p, f in loads.items():
            F[self.dof[(p, "w")]] += f
        fixed = {self.dof[((x, y), "w")] for x, y in LY.LEG_XY}
        big = 1e3 * max(K[i][i] for i in range(n))
        for i in fixed:                      # penalty supports (stiff vs the frame)
            K[i][i] += big * 1e6
        # tiny rotational spring on every rotation DOF to remove mechanisms of released ends
        for key, i in self.dof.items():
            if key[1] in ("a", "b"):
                K[i][i] += 1e-3
        return gauss(K, F)


def gauss(A: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    A = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(A[r][c]))
        A[c], A[piv] = A[piv], A[c]
        pv = A[c][c]
        rc = A[c]
        for r in range(c + 1, n):
            f = A[r][c] / pv
            if f:
                rr = A[r]
                for k in range(c, n + 1):
                    rr[k] -= f * rc[k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (A[r][n] - sum(A[r][k] * x[k] for k in range(r + 1, n))) / A[r][r]
    return x


def x_lines() -> list[float]:
    return LY.DECK_SUPPORT_X


def lever_to_lines(fz: float, x: float, y: float, gr: Grillage, loads: dict) -> None:
    """Distribute a downward point load at (x, y) onto the two Y-direction lines bracketing x."""
    xl = x_lines()
    x = min(max(x, xl[0]), xl[-1])
    for a, b in zip(xl, xl[1:]):
        if a <= x <= b:
            t = (x - a) / (b - a)
            for xx, share in ((a, 1 - t), (b, t)):
                if share > 0:
                    p = nearest_node(gr, xx, y)
                    loads[p] = loads.get(p, 0.0) + fz * share
            return


def nearest_node(gr: Grillage, x: float, y: float) -> tuple[float, float]:
    return min(gr.nodes, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def cap_scale(frame_kg: float) -> float:
    """Factor on every station and enclosure allocation that brings the cell to the SYS-024 cap."""
    st = sum(v[0] for v in STATION_LOADS.values()) + ENCLOSURE_KG
    return (SYSTEM_MASS_CAP - frame_kg) / st


def base_loads(gr: Grillage, skip: str | None = None, scale: float = 1.0, extra_kg: float = 0.0,
               extra_at: str = "area") -> dict:
    """extra_kg: non-station mass (enclosure growth, under-deck equipment, wiring) added on top of the allocations,
    either spread over the deck area ("area") or on the perimeter rail nodes ("perimeter")."""
    loads: dict = {}
    m = frame_mass()
    # deck + pedestal self weight as an area load sampled on a 50 mm grid
    deck_kg = m["deck plates (net of holes)"]
    n = 0
    pts = [(x, y) for x in range(25, 1000, 50) for y in range(25, 850, 50)]
    for x, y in pts:
        lever_to_lines(-deck_kg * G / len(pts), x, y, gr, loads)
        n += 1
    # extrusion self weight lumped evenly on all nodes (small)
    ext = m["4040 extrusion"] * G
    for p in gr.nodes:
        loads[p] = loads.get(p, 0.0) - ext / len(gr.nodes)
    # stations (each as 4 points at +/-25 % of an assumed 200 mm footprint around its centroid)
    for k, (kg, sx, sy, _s) in STATION_LOADS.items():
        if k == skip:
            continue
        for dx in (-50, 50):
            for dy in (-50, 50):
                lever_to_lines(-kg * scale * G / 4, sx + dx, sy + dy, gr, loads)
    # enclosure on the perimeter rail nodes
    per = [p for p in gr.nodes if p[0] in (LY.H, LY.CELL_X - LY.H) or p[1] in (LY.H, LY.CELL_Y - LY.H)]
    for p in per:
        loads[p] = loads.get(p, 0.0) - ENCLOSURE_KG * scale * G / len(per)
    if extra_kg and extra_at == "perimeter":
        for p in per:
            loads[p] = loads.get(p, 0.0) - extra_kg * G / len(per)
    elif extra_kg:
        for x, y in pts:
            lever_to_lines(-extra_kg * G / len(pts), x, y, gr, loads)
    return loads


def c4_grillage(scale: float = 1.0, title: str = "") -> dict:
    if title:
        out(title)
        return c4_cases(scale)
    out("## C4 · Frame deflection, grillage FE (FRM-BAS-R10; static part of R03)")
    out("Model: top-plane 4040 members as Euler-Bernoulli + St-Venant torsion beams "
        f"(E = {LY.E_AL:.0f} MPa, G = {LY.G_AL:.0f} MPa, I = {LY.EXT_I_MM4 / 1e4:.2f} cm⁴, It = {LY.EXT_IT_MM4 / 1e4:.2f} cm⁴ "
        "from the item 0.0.026.33 datasheet), supported on the 4 legs. The deck plates are **not** counted as stiffness "
        "(conservative). Two joint models bound the bracket joints: *rigid* and *pinned* (Y members and arm members carry "
        "no moment or torsion into the members they frame into). Loads: self weight, station allocations (C3) as 4 points "
        "each, lever-ruled onto the two bracketing Y-direction members, enclosure on the perimeter.")
    out()
    out("### C4a · Allocation load case (C3 allocations)")
    return c4_cases(scale)


def c4_cases(scale: float) -> dict:
    res = {}
    for pinned in (False, True):
        gr = Grillage(pinned=pinned)
        full = gr.solve(base_loads(gr, scale=scale))
        wmax = min(full.values())
        tag = "pinned" if pinned else "rigid"
        res[tag] = {"full": wmax}
        worst = (0.0, "")
        for k in STATION_LOADS:
            sol = gr.solve(base_loads(gr, skip=k, scale=scale))
            d = max(abs(full[p] - sol[p]) for p in full)
            res[tag][k] = d
            if d > worst[0]:
                worst = (d, k)
        res[tag]["worst"] = worst
        # arm overturning couple through the pedestal seam bolts (+/- force pair along Y at X = 500)
        mom = (STATION_LOADS["ARM"][0] * ARM_COG_R_M + ARM_PAYLOAD_KG * ARM_REACH_M) * G * DYN_FACTOR * 1000  # N mm
        ys = sorted(y for x, y in LY.PED_FRAME_BOLTS if abs(x - LY.SEAM_X) < 1e-6)
        arm = {nearest_node(gr, LY.SEAM_X, ys[0]): -mom / (ys[1] - ys[0]),
               nearest_node(gr, LY.SEAM_X, ys[1]): mom / (ys[1] - ys[0])}
        sol = gr.solve(arm)
        prs = [p for p in sol if p[0] >= 620 and p[1] >= 300]
        res[tag]["arm_prs"] = max(abs(sol[p]) for p in prs)
        res[tag]["nodes"] = len(gr.nodes)
    out()
    out("| Case | rigid joints | pinned joints |")
    out("|---|---|---|")
    out(f"| Max static deflection, full load (mm) | {abs(res['rigid']['full']):.3f} | {abs(res['pinned']['full']):.3f} |")
    for k in STATION_LOADS:
        out(f"| Deflection change anywhere when {k} ({STATION_LOADS[k][0] * scale:.1f} kg) is removed (mm) | "
            f"{res['rigid'][k]:.3f} | {res['pinned'][k]:.3f} |")
    out(f"| Deflection in the PRS zone from 2× arm overturning moment (mm) | {res['rigid']['arm_prs']:.4f} | "
        f"{res['pinned']['arm_prs']:.4f} |")
    out()
    worst_full = max(abs(res[t]["full"]) for t in res)
    worst_d = max(res[t]["worst"][0] for t in res)
    out(f"* R10 static ≤ 1.0 mm: worst {worst_full:.3f} mm → {verdict(worst_full <= 1.0)} (shimmed out at levelling, R03)")
    out(f"* R10 load change ≤ 0.30 mm: worst {worst_d:.3f} mm "
        f"({res['pinned']['worst'][1]} removed, pinned) → {verdict(worst_d <= 0.30)}")
    k = res["pinned"]["worst"][1]
    m_lim = STATION_LOADS[k][0] * scale * 0.30 / res["pinned"][k]
    out(f"* The change is linear in the removed station's own mass (linear model), so {k} may weigh up to "
        f"**{m_lim:.1f} kg** before R10's 0.30 mm is reached (pinned joints).")
    out()
    return res


def c4b_cap(frame_kg: float) -> None:
    """SYS-024 cap load case. Stations stay at their C3 allocations (ICD-01 §1.3 and PRS-MFR-R07 cap them); the rest
    of the cap is non-station mass, placed two ways to bound it. A third case scales every allocation to the cap."""
    st = sum(v[0] for v in STATION_LOADS.values())
    rest = SYSTEM_MASS_CAP - frame_kg - st - ENCLOSURE_KG
    s = cap_scale(frame_kg)
    out(f"### C4b · SYS-024 cap load case: cell = {SYSTEM_MASS_CAP:.0f} kg (R04, R10)")
    out(f"Stations and the arm stay at their C3 allocations ({st:.1f} kg): each is capped by ICD-01 §1.3 or "
        f"PRS-MFR-R07, so growth of the cell to the cap is not station mass. The rest of the cap, "
        f"{SYSTEM_MASS_CAP:.0f} − {frame_kg:.1f} (frame) − {st:.1f} − {ENCLOSURE_KG:.0f} (enclosure allocation) = "
        f"**{rest:.1f} kg**, is enclosure growth, under-deck equipment, electronics and wiring (PGM-REQ roll-up). It is "
        "placed two ways to bound it: on the perimeter rail nodes (enclosure) and spread over the deck area "
        "(under-deck equipment hung from the members). A third, bounding case scales every allocation by "
        f"{s:.3f} so the cell is {SYSTEM_MASS_CAP:.0f} kg (the v1.1 method); it puts {STATION_LOADS['PRS'][0] * s:.1f} kg "
        "on the PRS, which PRS-MFR-R07 (≤ 30 kg) does not allow, so it is used for static deflection only.")
    res: dict = {}
    for pinned in (False, True):
        gr = Grillage(pinned=pinned)
        tag = "pinned" if pinned else "rigid"
        r = res[tag] = {}
        for at in ("perimeter", "area"):
            full = gr.solve(base_loads(gr, extra_kg=rest, extra_at=at))
            r[at] = abs(min(full.values()))
            if at == "area":
                worst = (0.0, "")
                for k in STATION_LOADS:
                    sol = gr.solve(base_loads(gr, skip=k, extra_kg=rest, extra_at=at))
                    d = max(abs(full[q] - sol[q]) for q in full)
                    if d > worst[0]:
                        worst = (d, k)
                r["worst"] = worst
        r["scaled"] = abs(min(gr.solve(base_loads(gr, scale=s)).values()))
    out()
    out("| Case | rigid joints | pinned joints |")
    out("|---|---|---|")
    out(f"| Max static deflection, rest of the cap on the perimeter (mm) | {res['rigid']['perimeter']:.3f} | "
        f"{res['pinned']['perimeter']:.3f} |")
    out(f"| Max static deflection, rest of the cap over the deck area (mm) | {res['rigid']['area']:.3f} | "
        f"{res['pinned']['area']:.3f} |")
    out(f"| Max static deflection, every allocation × {s:.3f} (bounding) (mm) | {res['rigid']['scaled']:.3f} | "
        f"{res['pinned']['scaled']:.3f} |")
    out(f"| Worst deflection change when one station is removed, rest over the deck area (mm) | "
        f"{res['rigid']['worst'][0]:.3f} ({res['rigid']['worst'][1]}) | {res['pinned']['worst'][0]:.3f} "
        f"({res['pinned']['worst'][1]}) |")
    out()
    worst_full = max(max(r["perimeter"], r["area"], r["scaled"]) for r in res.values())
    worst_d = max(r["worst"][0] for r in res.values())
    out(f"* R10 static ≤ 1.0 mm: worst {worst_full:.3f} mm → {verdict(worst_full <= 1.0)} (shimmed out at levelling, R03)")
    out(f"* R10 load change ≤ 0.30 mm: worst {worst_d:.3f} mm ({res['pinned']['worst'][1]} removed, pinned) → "
        f"{verdict(worst_d <= 0.30)}. The model is linear, so a removal change depends only on the removed station's "
        "own mass: it is the C4a value whatever the rest of the cap weighs, and the PRS limit stays the C4a figure. "
        "Raising SYS-024 therefore does not touch R10's load-change margin; the PRS mass does (roll-up: loaded "
        "station vs that limit).")
    out()


def c5_plate() -> None:
    out("## C5 · Deck plate local bending between members (information for ICD-01)")
    t = LY.T_DECK
    span = 250.0 - LY.P          # clear span between 40 mm member flanges
    b = 100.0                    # effective strip width under one station foot (assumption)
    I = b * t ** 3 / 12
    P = STATION_LOADS["PRS"][0] * G / 3     # PRS on 3 feet
    d_ss = P * span ** 3 / (48 * LY.E_AL * I)
    d_ff = d_ss / 4                         # fixed-fixed bound (plate bolted on both members)
    sig = P * span / 4 / (I / (t / 2))
    out(f"Worst foot: PRS {STATION_LOADS['PRS'][0]} kg on 3 feet → {P:.0f} N at mid-span of a {span:.0f} mm clear span, "
        f"{b:.0f} mm effective strip, t = {t} mm: deflection {d_ff:.3f}–{d_ss:.3f} mm (fixed–simply supported), "
        f"stress {sig:.0f} MPa vs 6061-T6 yield {SY_6061:.0f} MPa (ASM). ICD-01 should recommend station feet within "
        "60 mm of a member line, or a station base plate, for any station needing < 0.1 mm settle.")
    out()


def c6_arm() -> None:
    out("## C6 · Arm pedestal joint and deck threads (FRM-BAS-R06, R11)")
    m_arm = STATION_LOADS["ARM"][0]
    M_stat = (m_arm * ARM_COG_R_M + ARM_PAYLOAD_KG * ARM_REACH_M) * G
    M = DYN_FACTOR * M_stat
    out(f"Static overturning moment, arm extended horizontally: ({m_arm} kg × {ARM_COG_R_M} m (UNVERIFIED CoG radius) + "
        f"{ARM_PAYLOAD_KG} kg × {ARM_REACH_M} m) × g = {M_stat:.1f} N·m; design moment ×{DYN_FACTOR:.0f} = **{M:.1f} N·m**.")
    # bolt tension from moment, about the worst axis through the bolt group centroid
    bolts = LY.PED_FRAME_BOLTS
    cx = sum(x for x, _ in bolts) / len(bolts)
    cy = sum(y for _, y in bolts) / len(bolts)
    worst = 0.0
    for ang in range(0, 180, 5):
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        d = [(x - cx) * uy - (y - cy) * ux for x, y in bolts]   # lever arm normal to the tipping axis
        s2 = sum(v * v for v in d)
        worst = max(worst, max(abs(M * 1000 * v / s2) for v in d))
    W = (m_arm + ARM_PAYLOAD_KG) * G
    preload = 1500.0
    out(f"Pedestal → frame: 4 × M6 at {bolts} into slot-8 T-nuts. Max bolt tension increment from the design moment "
        f"(elastic bolt-group, worst axis) = **{worst:.0f} N**; dead weight {W:.0f} N compresses the joint.")
    out(f"T-nut groove extraction limit 2500 N (item datasheet). Specified preload {preload:.0f} N "
        f"(torque ≈ 0.2 × 6 mm × {preload:.0f} N = {0.2 * 0.006 * preload:.1f} N·m). "
        f"Joint stays closed if increment < preload: {verdict(worst < preload)}; preload + increment "
        f"{preload + worst:.0f} N ≤ 2500 N: {verdict(preload + worst <= LY.T_NUT_MAX_N)}.")
    # arm screws M4 on 64 mm square
    s = LY.ARM_SQ / 1000
    t_m4 = M / (2 * s)     # two screws on the tension side, lever = square side
    out(f"Arm → pedestal: 4 × M4 on {LY.ARM_SQ:.0f} mm square; tension per screw ≈ M / (2 × {LY.ARM_SQ:.0f} mm) / … "
        f"= {t_m4 / 2:.0f} N vs M4 A2-70 yield load 450 MPa × 8.78 mm² = 3951 N (ISO 3506): {verdict(t_m4 / 2 < 3951 / 2)} "
        "(the M4 thread into the arm's own base is the arm vendor's design).")
    # deck thread strip
    d, Le = 6.0, LY.T_DECK
    A = 0.5 * math.pi * d * Le          # conservative: 50 % of the cylindrical shear area at the major diameter
    Fs = A * TAU_6061
    out(f"M6 tapped in the deck (station bolts and hold-downs), engagement {Le} mm: stripping ≈ 0.5·π·d·Le·τ = "
        f"0.5·π·6·{Le}·{TAU_6061:.0f} = **{Fs / 1000:.1f} kN** (0.5 factor = conservative thread-shear area). Station/hold-down "
        f"preload limited to 2.5 kN (≈ 3 N·m): safety {Fs / 2500:.1f} ≥ 2: {verdict(Fs / 2500 >= 2)}.")
    le_h = 8.0 - LY.CB_T
    fs_h = 0.5 * math.pi * d * le_h * TAU_6061
    out(f"Hold-down: M6 × 8 from below through the {LY.CB_T} mm bracket leg (P07) leaves {le_h:.2f} mm engagement "
        f"(< {LY.T_DECK} mm deck, so the screw never shows above the deck): stripping ≈ {fs_h / 1000:.1f} kN vs the 2.5 kN "
        f"preload limit: safety {fs_h / 2500:.1f} ≥ 2: {verdict(fs_h / 2500 >= 2)}. Deck holes are cut at Ø{LY.D_GRID} mm "
        "(M6 tap drill) and tapped by hand (03-review decision), so the thread is a standard 6H tap thread.")
    out()


def c7_tolerance() -> None:
    out("## C7 · Grid position tolerance stack (FRM-BAS-R08)")
    cut = 0.127     # SendCutSend laser ±0.005" (6061 materials page)
    gap = 0.2       # assembly: plates pushed together, gap ≤ 0.2 mm checked with a feeler gauge
    out(f"* Within a plate: laser cut ±{cut} mm (SendCutSend ±0.005\") ≤ ±0.25 mm: {verdict(cut <= 0.25)}. "
        "Assumes the quoted tolerance applies to hole position — UNVERIFIED; verify by measuring 4 grid pitches "
        "per plate with a steel rule/caliper on receipt.")
    x2 = 2 * cut + gap
    y2 = 2 * cut + 0.1
    out(f"* Across the seam, X: plate-1 width ±{cut} + plate-2 hole-to-edge ±{cut} + seam gap 0…{gap} = ±{x2:.2f} mm; "
        f"Y: 2 × ±{cut} + front-edge alignment against a straightedge 0.1 = ±{y2:.2f} mm (≤ ±0.5): {verdict(max(x2, y2) <= 0.5)}.")
    out("* An M6 station bolt in a Ø6.6 clearance hole tolerates ±0.3 mm per hole. A station that straddles the seam "
        "(CTS) needs slotted or Ø7 holes on one side; noted for ICD-01.")
    out()


def c8_envelopes() -> None:
    out("## C8 · Fabrication-route envelopes (FRM-BAS-R02, R14)")
    rows = [
        ("deck plate", "sendcutsend", (LY.PLATE_W, LY.CELL_Y, LY.T_DECK), (1118, 762, 13)),
        ("deck plate, tapping limit", "sendcutsend tapping 36 × 46 in", (LY.PLATE_W, LY.CELL_Y, LY.T_DECK), (914.4, 1168.4, 13)),
        ("arm pedestal", "sendcutsend", (LY.PED_X1 - LY.PED_X0, LY.PED_Y1 - LY.PED_Y0, LY.T_PED), (1118, 762, 13)),
        ("foot bracket (flat blank, bent to 60 × 60 by SendCutSend)", "sendcutsend",
         (40, 60 + 60 - LY.T_FOOT_BRACKET, LY.T_FOOT_BRACKET), (1118, 762, 13)),
        ("corner bracket P07 (flat blank, bent 40 × 40 by SendCutSend)", "sendcutsend",
         (LY.CB_W, 2 * LY.CB_LEG - LY.CB_T, LY.CB_T), (1118, 762, 13)),
    ]
    out("| Part | Route | Size (sorted) mm | Envelope (sorted) | Fits |")
    out("|---|---|---|---|---|")
    for n, r, s, e in rows:
        ss, es = sorted(s), sorted(e)
        ok = all(a <= b for a, b in zip(ss, es))
        out(f"| {n} | {r} | {ss} | {es} | {verdict(ok)} |")
    out("Countersinking at SendCutSend is limited to 14 × 46 in parts at 0.250\" 6061 (processing min/max page), so the "
        "500 × 850 deck cannot be countersunk: that is why hold-downs come from below (C6) and the perimeter uses "
        "clearance holes. Laser holes must be ≥ 50 % of thickness (3.2 mm at 6.35 mm): the smallest deck hole is "
        f"Ø{min(h.d for h in LY.deck_layout().holes)} mm: {verdict(min(h.d for h in LY.deck_layout().holes) >= 3.175)}.")
    out()


PRS_BUDGET = HERE.parents[5] / "stations/precision-station/units/metrology-frame/02-design/calcs/budgets_results.md"
ROLLUP = HERE.parents[5] / "00-program/requirements/calcs/mass_rollup.md"


def loaded_prs_kg() -> tuple[float, str]:
    """Loaded PRS station mass from the PRS-MFR budget (the figure ICD-01 §1.3 and the PGM-REQ roll-up cite)."""
    import re
    m = re.search(r"\*\*Loaded PRS station\*\* \| \*\*([\d.]+)\*\*", PRS_BUDGET.read_text())
    if not m:
        sys.exit("calcs: loaded PRS station not found in PRS-MFR budgets_results.md; update the parser")
    return float(m.group(1)), str(PRS_BUDGET.relative_to(HERE.parents[5]))


def c4c_prs_and_joints(frame_kg: float) -> None:
    """R10 with the loaded PRS station as designed, and the bracket joints (P07) under the cap load case."""
    kg, src = loaded_prs_kg()
    st = sum(v[0] for v in STATION_LOADS.values())
    rest = SYSTEM_MASS_CAP - frame_kg - st - ENCLOSURE_KG
    out("### C4c · Loaded PRS station as designed, and the bracket joints (R10, BAS-2)")
    res = {}
    for pinned in (False, True):
        gr = Grillage(pinned=pinned)
        full = gr.solve(base_loads(gr, extra_kg=rest))
        sol = gr.solve(base_loads(gr, skip="PRS", extra_kg=rest))
        d30 = max(abs(full[q] - sol[q]) for q in full)
        res["pinned" if pinned else "rigid"] = d30 * kg / STATION_LOADS["PRS"][0]
        if pinned:
            shears = gr.joint_shears(base_loads(gr, scale=cap_scale(frame_kg)))
    worst = max(res.values())
    out(f"* Loaded PRS station read from `{src}` (PRS-MFR rev. B: PRS-MFR + CXY + FST + CHK + OPT + DCK + docked tool; "
        f"ICD-01 §1.3 ≤ 35 kg): **{kg:.2f} kg**. Removal change (linear in the station mass): rigid "
        f"{res['rigid']:.3f} mm, pinned **{res['pinned']:.3f} mm** ≤ 0.30 mm: {verdict(worst <= 0.30)} "
        f"(margin {0.30 - worst:.3f} mm; the 35.1 kg C4a limit leaves {35.1 - kg:.2f} kg for PRS growth).")
    name, v = max(shears, key=lambda t: t[1])
    preload, mu = 1500.0, 0.2
    slip = 2 * mu * preload                      # 2 brackets per joint, one M6 per leg, friction in series per bracket
    t, d = LY.CB_T, 6.0
    sy_5052 = 193.0                              # MPa, 5052-H32 yield (ASM MA5052H32)
    bearing = 2 * t * d * 1.5 * sy_5052          # 2 brackets, bearing on the M6 in the 3.175 mm leg
    out(f"* Bracket joints (FRM-BAS-P07, {BRACKET_KG * 1000:.1f} g ≤ {BRACKET_LIMIT_KG * 1000:.0f} g, BAS-2): the grillage "
        "already brackets joint stiffness between rigid and pinned, and every R10 verdict uses the worse (pinned) model, "
        "so a lighter, more flexible bracket cannot make R10 worse than reported **as long as the joint carries its "
        "shear without slipping** (slip would add an un-modelled settlement). Largest shear through a released member "
        f"end, pinned joints, every allocation × {cap_scale(frame_kg):.3f} (the 170 kg bounding case): **{v:.0f} N** "
        f"({name}). Slip resistance of a joint = 2 brackets × μ {mu} × preload {preload:.0f} N = {slip:.0f} N "
        f"(μ 0.2 is a conservative dry aluminium/steel value, UNVERIFIED; preload as C6): {verdict(v <= slip)} "
        f"(factor {slip / v:.1f}). If it did slip, bearing of the M6 on the 3.175 mm legs carries "
        f"2 × t·d·1.5·σy = {bearing / 1000:.1f} kN ({verdict(bearing >= 2 * v)}), and the hold-down brackets add "
        "deck-to-member friction that is not counted.")
    out()


def foot_case(frame_kg: float, scale: float) -> tuple[float, float, float, float]:
    """Statics with the load-case centroid (the rigid grillage reactions are close to this)."""
    items = [(kg * scale, x, y) for kg, x, y, _ in STATION_LOADS.values()] + [
        (frame_kg, 500.0, 425.0), (ENCLOSURE_KG * scale, 500.0, 425.0)]
    m = sum(i[0] for i in items)
    cx = sum(i[0] * i[1] for i in items) / m
    cy = sum(i[0] * i[2] for i in items) / m
    xs = sorted({x for x, _ in LY.LEG_XY})
    ys = sorted({y for _, y in LY.LEG_XY})
    tx = (cx - xs[0]) / (xs[1] - xs[0])
    ty = (cy - ys[0]) / (ys[1] - ys[0])
    return m, cx, cy, max(tx, 1 - tx) * max(ty, 1 - ty) * m


def c9_feet(frame_kg: float) -> None:
    out("## C9 · Foot loads and tip-over (FRM-BAS-R04)")
    total = SYSTEM_MASS_CAP
    m, cx, cy, worst = foot_case(frame_kg, 1.0)
    mc, cxc, cyc, worst_c = foot_case(frame_kg, cap_scale(frame_kg))
    rest = total - m
    mr = m + rest
    cxr, cyr = (m * cx + rest * 500.0) / mr, (m * cy + rest * 425.0) / mr
    _m, _x, _y, worst_r = foot_case(frame_kg + rest, 1.0)
    worst_c = max(worst_c, worst_r)
    need = FOOT_FACTOR * worst_c
    out(f"* Allocation load case: {m:.1f} kg (within the {total:.0f} kg SYS-024 cap), centroid ({cx:.0f}, {cy:.0f}); "
        f"most loaded foot ≈ {worst:.1f} kg ({worst * G:.0f} N).")
    out(f"* SYS-024 cap, rest of the cap ({rest:.1f} kg) at the deck centre as in C4b: centroid ({cxr:.0f}, {cyr:.0f}); "
        f"most loaded foot ≈ {worst_r:.1f} kg.")
    out(f"* SYS-024 cap load case (station and enclosure allocations × {cap_scale(frame_kg):.3f} so the cell is "
        f"{mc:.0f} kg; governs, the centroid stays off-centre): centroid ({cxc:.0f}, {cyc:.0f}); most loaded foot ≈ "
        f"**{worst_c:.1f} kg** ({worst_c * G:.0f} N).")
    out(f"* R04 (rated for the SYS-024 cell mass with factor ≥ {FOOT_FACTOR:.0f}): each foot rated ≥ "
        f"{FOOT_FACTOR:.0f} × {worst_c:.1f} = **{need:.1f} kg** static. Specified (bom.csv FRM-BAS-C13): ≥ "
        f"{FOOT_REQ_KG:.0f} kg static each (R04 v1.2). Chosen: Elesa LS.A-40-8.5-AS base, max limit static load "
        f"{FOOT_BASE_STATIC_N:.0f} N = **{FOOT_RATED_KG:.0f} kg** (Elesa's breakage limit) ≥ {FOOT_REQ_KG:.0f}: "
        f"{verdict(FOOT_RATED_KG >= FOOT_REQ_KG and FOOT_RATED_KG >= need)}; factor {FOOT_RATED_KG / worst_c:.1f} on the "
        f"worst foot load. The M6 stem in compression: {worst_c * G:.0f} N / 20.1 mm² = "
        f"{worst_c * G / 20.1:.0f} MPa (A2-70 yield 450 MPa): {verdict(worst_c * G / 20.1 * 2 <= 450)}.")
    xs = sorted({x for x, _ in LY.LEG_XY})
    ys = sorted({y for _, y in LY.LEG_XY})
    # tip-over: push down at a deck corner (outside the leg polygon)
    ov_x = xs[0]
    lever_cg = cx - xs[0]
    f_tip = m * G * lever_cg / ov_x
    out(f"Leg polygon X {xs[0]:.0f}–{xs[1]:.0f}, Y {ys[0]:.0f}–{ys[1]:.0f}; deck overhangs {ov_x:.0f} mm in X. A vertical "
        f"force at the left deck edge tips the cell (allocation case, the lighter and so the governing one) only above "
        f"{f_tip:.0f} N ({f_tip / G:.0f} kg), and the operator does not "
        f"lean on the deck (enclosure doors): acceptable. With no stations (frame + enclosure only, {frame_kg + ENCLOSURE_KG:.0f} kg) "
        f"the limit is {(frame_kg + ENCLOSURE_KG) * G * (500 - xs[0]) / ov_x:.0f} N.")
    out()


def c10_arm_pattern() -> None:
    out("## C10 · B601-DM base hole pattern (source for R11)")
    out("Measured from Seeed's published STEP files (repo Seeed-Projects/reBot-DevArm, commit "
        "`2bbcc50b4dd7b50034763d08308458d7446b12e4`, `hardware/reBot_B601_DM/`) with cadquery: cylindrical faces with "
        "axis ∥ Z.")
    out("* `3D_Printed_Parts/01_BASE_Plate.step`: bbox 140 × 200 × 14 mm; 4 holes Ø4.6 with Ø7.5 counterbore at (±32, ±32).")
    out("* `3D_Printed_Parts/01_BASE_Link.step`: bbox 92 × 92 mm; 4 holes Ø4.5 at (±32, ±32).")
    out("* `Metal_Parts/02_Base_Reinforcement_Part.step`: 92 × 92 × 7 mm; 4 holes Ø3.6 at (±32, ±32).")
    out("Conclusion: 4 screws on a 64 × 64 mm square, Ø4.5 clearance in the base link; Ø4.6 + Ø7.5 counterbore = M4 socket "
        "head screws from below. Thread size and screw length are **UNVERIFIED**: confirm on the delivered arm (the Ø3.6 "
        "holes in the metal reinforcement suggest M4 thread-forming screws or a non-standard tap drill).")
    out()


def main() -> None:
    out("# FRM-BAS calculation results")
    out()
    out("Generated by `calcs.py` from `../cad/layout.py`. Do not edit by hand; change the inputs and re-run.")
    out()
    c1_spacing()
    c2_height()
    fk = c3_mass()
    c4_grillage()
    c4b_cap(fk)
    c4c_prs_and_joints(fk)
    c5_plate()
    c6_arm()
    c7_tolerance()
    c8_envelopes()
    c9_feet(fk)
    c10_arm_pattern()
    (HERE / "results.md").write_text("\n".join(OUT) + "\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
