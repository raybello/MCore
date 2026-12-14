# ADR-0005 · Probe card on a standard DFT pad array

* Status: accepted (owner, 2026-12-14)
* Date: 2026-12-13 (revised 2026-12-13, MCORE-63 review)
* Plane: MCORE-63
* Related: PRS-T2P-R01…R06, ICD-05, ELC-TMB-R01…R04, SYS-008, SYS-009; risks R18, R19

## Context
With a fixed tool and a moving wafer, two independent flying probes are not possible: every needle
moves with the same tool body.

## Decision
Every design routes the nets to be tested to a 2 × 8, 300 µm pitch array of 150 × 150 µm pads
(ICD-05); the probe tool is a matching 16-needle cantilever card switched by a 16 × 4 relay matrix
(ELC-TMB-R03).

## Consequences
* Designs must follow ICD-05; the KiCad template enforces it (SW-CAM-R01).
* XY margin: a ≤ 10 µm tip placed within ±10 µm (PRS-T2P-R02) on a 150 µm pad leaves ≥ 55 µm to the
  pad edge. Rotation is not a concern: the array spans 2.1 mm, and the array is scribed in stage axes
  (ADR-0004), so card-to-array rotation is set once at card alignment.
* At most 16 contacts per touchdown; 4-wire measurements use two needles per node, so a Kelvin
  structure costs 4 of the 16. Designs with more test nodes need several DFT arrays and touchdowns.
* Measurement limits come from the TMB, not the card: with ≤ 1 nA relay leakage, a 1 GΩ / 10 V
  isolation test (10 nA) has a 10 % error, not 1 % (calcs C7, risk R18, Proposed plan change P6).
* Tungsten needles at 50 µm over-travel on a 200 nm Au pad may scrub through to Cr/SiO₂; pad wear
  over 100 touchdowns must be checked (risk R19).
