# ADR-0007 · MCore is open source

* Status: accepted (owner, 2026-12-13); licence split is the default and may be changed by the owner
* Date: 2026-12-13
* Plane: MCORE-63

## Context
The owner chose an open-source product. Upstream parts: MicroManipulatorStepper is MIT; reBot-DevArm is CERN-OHL-W-2.0 (hardware) and Apache-2.0 (software).

## Decision
* Hardware (CAD, fab files, PCBs): **CERN-OHL-W-2.0**.
* Firmware and software: **MIT** (keeps the motion-firmware fork under the same licence as upstream).
* Documentation and plan: **CC BY 4.0**.
* Upstream licences and attributions are kept in every vendored or forked folder.

## Consequences
* GTM sells assembled cells, kits, process consumables and support (plan.md section 11), not the designs.
* Release bundles include licence files; contributors are told the licence in README.md.
