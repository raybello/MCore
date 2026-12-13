# ADR-0013 · Linear magnet-array encoders on the coarse stage

* Status: accepted (owner, 2026-12-13, MCORE-92) — records plan 6.1.2
* Date: 2026-12-13
* Plane: MCORE-63
* Related: PRS-CXY-R04…R08, FW-MOT-R03, ELC-MCB-R03; ADR-0004; risk R4

## Context
Low-cost 50 mm ballscrew stages have screw lead errors and backlash of several µm to tens of µm
(PRS-CXY-R02 checks on receipt). Commercial optical linear encoders would close the loop but cost
much more per axis (UNVERIFIED; PGM-BOM to quote for comparison) and need a different interface from
the MT6835 SPI used by the controller (ADR-0004).

## Decision
Each coarse axis gets a strip of Ø3 × 5 mm N52 magnets at 3 mm pitch (6 mm magnetic period) read
tangentially by an MT6835. The plan assumes ~100 000 usable counts per period → ~60 nm resolution
(6 mm / 100 000). Accuracy comes from a lookup table calibrated against a 50 mm glass stage micrometer
(FW-MOT-R03), targeting ±3 µm over 50 mm (PRS-CXY-R05).

## Consequences
* Same sensor, bus and firmware as the fine stage; low cost.
* The 100 000 counts/period figure is UNVERIFIED: the MT6835 is a 21-bit rotary sensor (2 097 152
  raw counts/rev), but a flat alternating magnet strip does not produce a uniform rotating field, so
  harmonic error must be calibrated out and noise limits usable counts. Verify by a bench test on one
  strip in S02 (PRS-CXY design) before committing both axes.
* Sensor gap 1.0 ± 0.1 mm (PRS-CXY-R07) and magnet placement errors become calibration terms; the
  table must be re-taken if a strip is disturbed.
* Vision on wafer fiducials remains the final reference (ADR-0001); the encoders need repeatability
  more than accuracy.
