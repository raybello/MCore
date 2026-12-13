# ADR-0008 · Pattern by scribing a resist mask (isolation routing), then wet etch

* Status: accepted (owner, 2026-12-13, MCORE-92) — records a decision plan.md makes implicitly (1.1, 1.4, 6.1.7)
* Date: 2026-12-13
* Plane: MCORE-63
* Related: SYS-004, SYS-005, PRS-T1S-R01…R09, CTS-SPN, WET-BNC, PRC-RCP-R02/R03; ADR-0009; risks R2, R17

## Context
Options to pattern a Cr/Au film without a cleanroom:
1. Photolithography / maskless UV — excluded by plan 1.4 (non-goal) and DR-11 (no light < 500 nm).
2. Laser ablation — needs a class-4 laser, beam enclosure and fume handling; not in the cell scope.
3. Direct mechanical scribing of the metal — burrs and Au debris on the wafer; plan keeps it only as a
   fallback (risk R2).
4. **Scribe a thin resist mask down to the metal, then wet-etch the exposed metal** (chosen).

## Decision
A force-controlled diamond tip cuts the outlines of each net through a 1.2–1.5 µm positive resist
(ADR-0009); the spin processor (ADR-0003) etches Au then Cr in the cut lines and strips the resist.
Copper-pour style **isolation routing**: unused metal is not removed; it stays as floating islands.

## Numbers (calcs C5; resist hardness assumed 0.3 GPa, UNVERIFIED)
* Tip radius 2–5 µm cutting 1.3 µm of resist gives a line **3.7–6.7 µm wide** at the metal,
  consistent with PRS-T1S-R06 (3–8 µm).
* Force to clear the resist ≈ **1.7 mN (R = 2 µm) to 5.3 mN (R = 5 µm)**; it scales with tip radius,
  so tip wear raises the required force.
* ±10 % regulation (PRS-T1S-R02) at 1.7 mN is ±0.17 mN, finer than the 0.5 mN resolution of
  PRS-T1S-R01 (Proposed plan change P5).
* One pass is 3–8 µm wide, so a **20 µm gap needs 4–10 overlapping passes** (30 % overlap). For an
  assumed 600 mm TV-1 outline that is 2.4–6.0 m of scribing, 8–100 min at 1–5 mm/s, and 8–21 wafers
  per 50 m tip life (PRS-T1S-R07).
* Wet-etch undercut of a 200 nm film is ~0.2–0.3 µm per side at 20–50 % over-etch (isotropic), well
  inside PRC-RCP-R03 (≤ 1 µm); the gap is set by the scribe, not the etch.

## Consequences
* "Gap" in SYS-004/005 means the isolation width between nets; it is built from several scribe passes.
  SW-CAM-R02 must generate multi-pass offsets, and cycle time (SYS-010) and tip life depend on it.
* Floating islands add capacitance between nets; acceptable for TV-1 (DC/low-frequency) but must be
  stated in the design kit. A "clear unused metal" option costs much more scribing.
* Scribe force window, tip radius and resist thickness form one DOE (PRC-RCP-R02), started in S04.
