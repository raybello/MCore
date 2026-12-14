# ARM-ATC · Design review

| Field | Value |
|---|---|
| Unit | ARM-ATC, Plane: [MCORE-33](https://plane.raybello.com/voltpak/browse/MCORE-33/) (ARM-ATC) |
| Design reviewed | `02-design/` as passed by the agent design gate in this PR (branch `MCORE-33-tool-changer-design`) |
| Reviewers | Project Manager under owner delegation (design questions Q1–Q7); owner signs `GATE.md` |
| Agent pre-review | agent:claude-arm-atc, 2026-12-14. **This is not an approval.** |
| Status | **open: waiting for the design review** |

## Agent pre-review findings

| # | Finding | Severity (H/M/L) | Proposed resolution | Commit |
|---|---|---|---|---|
| P1 | The PRS dock's J4 margin drops below 10° after 26 mm of vertical travel (9.1° at the 30 mm vertical segment of ICD-02 §2.3). This is the arm pose at the dock, not the changer: ARM-INT's own check stopped at a 20 mm approach. | H | Q7: accept ≥ 8° for the ≤ 2 mm/s dock segment; ARM-INT re-checks at teaching (intake) | this PR |
| P2 | With the plate 60 mm from C (ICD-02 §2.10), a straight 24.4 N lift needs 107.7 N of clamp for no gap at the pads; the minimum clamp is 110 N (× 1.02). The 3° rock needs 18.2 N (× 6.1). | M | Q6: the rock becomes mandatory; a straight lift only after a rock fault | this PR |
| P3 | R02 has no reference point; the worst-case rotation (0.50 mrad) gives 111 µm at the fork wafer centre. | M | Q2: R02 at the plate centre + ≤ 0.6 mrad; the lever effect goes into the ARM-INT capture budget (0.84 ≤ 1.5 mm); measured in 05 | this PR |
| P4 | The changer needs 18 conductors; ARM-INT C05 is 12-core. | M | Q3: C05 becomes 20-core | this PR |
| P5 | A hobby servo (R01 wording) does not fit Ø60 × 35 and is not self-locking. | L | Q1: worm gearmotor + Hall end sensors + dead-centre crank | this PR |
| P6 | Bought-part data are UNVERIFIED: gearmotor stall torque and worm lead angle (OI-1), wave spring load at height and thrust bearing (OI-2), spring-pin part (OI-3), flange (OI-4), μ values. | M | Margins: drive × 4.2 (× 2.7 at μ 0.20); 3 independent fail-safe holds; checked at 04-build before machining | this PR |
| P7 | A 4 H7 slot on the Carvera is marginal (runout < 0.01, H7 = 12 µm). | M | Mill 3.95 and finish to a Ø4.000 go / Ø4.012 no-go gauge pin; 50-cycle repeatability test in 05; fallback is a JLCPCB CNC plate | this PR |
| P8 | The 3° rock sweeps the master to r 32.4, 0.4 mm outside the Ø64 corridor reservation (no PRS part nearer than 24.7 mm). | L | Q6: ICD-02 §2.10 notes the sweep | this PR |
| P9 | WET spin-etch: ARM-INT's own 130 mm retreat fails with the allocation (−0.05) and more with the designed master (−0.27; 14.7 mm to the CTS lid). | M | Not a changer body clash: it joins the ARM-INT re-teach intake (WET-EXH calc M) | this PR |

## Decisions

Pending: Q1–Q7 in `02-design/design.md` §11, each with a recommendation. Nothing is ordered, printed or milled before
this gate passes.
