# ADR-0005 · Probe card on a standard DFT pad array

* Status: proposed (accept at M0)
* Date: 2026-12-13
* Plane: MCORE-63

## Context
With a fixed tool and moving wafer, two independent flying probes are not possible.

## Decision
Every design routes nets to a 2 × 8, 300 µm pitch pad array; the probe tool is a matching 16-needle card switched by a relay matrix.

## Consequences
Designs must follow ICD-05; KiCad template enforces it.
