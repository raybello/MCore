# ADR-0007 · MCore is open source

* Status: accepted (owner, 2026-12-13); licence split is the default and may be changed by the owner
* Date: 2026-12-13
* Plane: MCORE-63
* Related: plan 11, plan 14 #6; risk R28; ADR-0004

## Context
The owner chose an open-source product. Upstream parts: MicroManipulatorStepper is MIT (LICENSE file in https://github.com/0x23/MicroManipulatorStepper, checked 2026-12-13); reBot-DevArm is CERN-OHL-W-2.0 (hardware) and Apache-2.0 (software) (UNVERIFIED in this review — PGM-RSK could not open the reBot repository; verify from its LICENSE files before the first release bundle).

## Decision
* Hardware (CAD, fab files, PCBs): **CERN-OHL-W-2.0**.
* Firmware and software: **MIT** (keeps the motion-firmware fork under the same licence as upstream).
* Documentation and plan: **CC BY 4.0**.
* Upstream licences and attributions are kept in every vendored or forked folder.

## Consequences
* This ADR is the "open documentation strategy decision" that plan.md section 11 lists as a launch asset (Proposed plan change P11).
* The reBot SDK is Apache-2.0 (if confirmed); calling it from MIT code is compatible, but its NOTICE file must ship in the release bundle.
* Anyone may build and sell the cell; the pricing rule (plan 11: ≥ 2.5 × BOM assembled) competes with self-builders at ~1 × BOM. Tracked as risk R28.
* GTM sells assembled cells, kits, process consumables and support (plan.md section 11), not the designs.
* Release bundles include licence files; contributors are told the licence in README.md.
