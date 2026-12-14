# ADR-0006 · Silver epoxy only for MVP attach

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: plan 1.3, PRS-T3D, CUR-HOT-R02, PRC-RCP-R05; risk R26

## Context
The film stack is Cr 10 nm / Au 200 nm (owner decision, plan 14 #2). Molten Sn-based solders dissolve
gold at micrometres per second at soldering temperatures, so a 200 nm Au layer is consumed in well
under a second and the solder is then left on Cr, which it does not wet (Au-embrittlement and
Au-dissolution behaviour, e.g. IPC J-STD-001 gold-removal requirement; dissolution-rate figure
UNVERIFIED — verify with a literature value or a one-wafer test by PRC-RCP).

## Decision
MVP attach is silver-filled epoxy, EPO-TEK H20E class. Solder requires a plated Ni/Au pad stack
(roadmap v1.2).

## Consequences
* No reflow profile in MVP; the cure hotplate needs 150 °C (H20E schedule 150 °C / 5 min per the
  Epoxy Technology datasheet, https://www.epotek.com/docs/en/Datasheet/H20E.pdf; plan uses 10 min
  for margin, CUR-HOT-R02). A 200 °C rating (CUR-HOT-R01) leaves 50 °C margin.
* Joint resistance: a Ø150 µm × 50 µm dot of ρ ≤ 4e-4 Ω·cm bulk (H20E datasheet) is ~0.01 Ω, an
  order below the 0.1 Ω target (PRC-RCP-R05); contact resistance to Au dominates and must be measured.
* H20E is two-part with finite pot life; syringe handling and freezer storage are an operator task
  (PRS-T3D-R04, GTM-DOC).
* Fine-pitch parts (WLCSP 0.4 mm) risk epoxy bridging after placement squeeze-out (risk R26).
