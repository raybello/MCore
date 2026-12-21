# PRC-RCP · Design review

| Field | Value |
|---|---|
| Unit | PRC-RCP, Plane: [MCORE-58](https://plane.raybello.com/voltpak/browse/MCORE-58/) (PRC-RCP) |
| Design commit | f80bd3c (`02-design/` as passed by the agent design gate, [PR #113](https://github.com/raybello/MCore/pull/113)); review fix F1 in the next commit of the same PR |
| Reviewers | Project Manager under owner delegation (gate signed `raybello`); owner item [MCORE-275](https://plane.raybello.com/voltpak/browse/MCORE-275/) keeps the owner's purchase choices Q1, Q2, Q6 |
| Agent pre-review | agent:claude-opus-5-5, 2026-12-21. **This is not an approval.** |
| Date | 2026-12-21 |

## What was checked
The PM re-ran `02-design/calcs/prc_calcs.py`: the output reproduced exactly. Spin curve, cure margin, etch clear time,
undercut (200 nm × 1.3 = 0.26 µm) and the scribe gap budget check out.

## Findings

| # | Finding | Severity (H/M/L) | Resolution | Commit |
|---|---|---|---|---|
| F1 | The Au ploughing onset used one Au hardness (1.0 GPa, the PRS-T1S reference) and no source; bulk annealed Au is ~0.3 GPa and evaporated or sputtered thin-film Au is ~1–1.5 GPa by nanoindentation. The Q7 finding ("20 mN would cut the Au") was stated more firmly than the model allows. | M | **Fixed**: calcs C sweep Au 0.3 / 0.5 / 1.0 / 1.5 GPa with sources (Miller et al., J. Mater. Res. 2006; MRS evaporated-Au study; PRS-T1S calcs): onset 4.0 / 5.3 / 8.4 / 11.6 mN (R = 2 µm). 3.6 mN nominal and the 1–6 mN D3 ladder kept. `scribe_window.png` shows the onsets; design §3 R02 and Q7 reworded: 20 mN is outside the modelled resist window and may plough the Au depending on film hardness; D3 confirms | this PR |
| P1 | 0402 shear ≥ 5 N needs the full terminal bonded (two Ø250 µm dots: 2.3 N) | M | Q4 accepted: keep 5 N, D7 tests coverage up to the full terminal; a failure goes to a PGM-REQ change with an ADR | f80bd3c |
| P2 | SW-ORC values that disagree with the windows: tv1 scribe 20 mN (Q7), Au etch 60 s (Q8), 19 of 27 values not recipe args (Q12), offsets 2.1/2.6 K (Q15) | M | Accepted; SW-ORC changes in a separate SW-ORC PR after PR #112 merges; listed in intake [MCORE-276](https://plane.raybello.com/voltpak/browse/MCORE-276/). No SW-ORC edit in this PR | — |
| P3 | Safety gaps: 1 L solvent count omits the CTS waste (Q11); three FMEA rows (Q16) | M | Accepted as recommended; routed to SAF-HAZ via MCORE-276 | — |
| P4 | The DOE needs owner purchases or services: thickness reference (Q1), bare wafers for coat/bake (Q2), shear tool (Q6) | M | Owner choices on MCORE-275; they do not block this gate, they block the DOE in 05-verification | — |

## Decisions (Project Manager under owner delegation, 2026-12-21)

| Q | Decision |
|---|---|
| Q1, Q2, Q6 | Owner choices (they spend money); stay on MCORE-275; do not block the design gate; block the DOE (05) |
| Q3 | Accepted: total magnification; PRS-OPT 10×/0.28 meets "50×" |
| Q4 | Accepted: keep 5 N; D7 tests coverage up to the full terminal; failure → PGM-REQ change with an ADR |
| Q5 | Accepted as recommended; PRC-TVY via MCORE-276 |
| Q7, Q8, Q12, Q15 | Accepted; separate SW-ORC PR after PR #112 merges; listed in MCORE-276 |
| Q9 | Accepted: Production runs only `status: frozen` with `signed_by` a human in people.yaml; gate_check/CODEOWNERS on recipes via PGM-REQ intake (MCORE-276) |
| Q10, Q11, Q16 | Accepted as recommended; SW-VIS and SAF-HAZ via MCORE-276 |
| Q13 | Accepted: keep 4 h pot life until D6 |
| Q14 | Closed: owner decision 2026-12-14, buyers supply PPE and the safety kit; the owner's cell kit is program equipment |

Design review **approved** after F1. The gate is signed `raybello` (owner delegation), as for the earlier M4 units.
