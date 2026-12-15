# ICD-02 / ICD-04 / ICD-08 change request: side slide-in docking rule (all docking tools)

From PRS-DCK [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/), 2026-12-14, agent:claude-prs-dck. To PGM-REQ
[MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (AGENTS.md 3: ICDs change only through PGM-REQ). The Plane
intake that carries it is [MCORE-202](https://plane.raybello.com/voltpak/browse/MCORE-202/), and it links back to this file.

**Basis:** owner decision 2026-12-14 on PR #65, option 2: a side slide-in dock with the objective **fixed**. Verified
in `side_slide_scene.py` (full docking and undocking, 610 steps ≤ 1 mm, 0 interferences, ≥ 2.50 mm to the objective,
≥ 2.07 mm to the dock outside the coupling faces) and `side_slide_arm_check.py` (ARM-INT study, J4 ≥ 11.5°, own
station ≥ 30.6 mm). Geometry: `../jlcpcb/dck_bar_rev_b.py` (DCK-BAR rev B, ORD-018) and PRS-T1S
`04-build/mill/t1s_cad_rev_b.py`.

**Unchanged:** the coupling (balls, vees, C, the ball plane at H_w + 40), the preload, the connectors and ports, the
56 × 56 ball plate, the ICD-04 tool plate at Fz (0, −120), i.e. 60 mm from C (§2.10 / ICD-04 4.7), and the tool
plan envelope.

## Proposed text

| Where | Now | Proposed |
|---|---|---|
| ICD-02 §2.1 Seat direction | tool lowered vertically onto the dock | The tool comes down at **Fz x −34** (the seat position shifted 34 mm toward −X) to a **slide lift of 4.5 mm** (ball plate underside at H_w + 44.0). It **slides +X 34 mm** at that lift and is then lowered **vertically 4.5 mm** onto the dock, so gravity still adds to the preload. Undocking is the reverse. |
| ICD-02 §2.1 Capture (lead-in) | 6 posts, straight to H_w + 41.5, 45° × 3 to H_w + 44.5 | **3 lead-in posts**: a front pair at rel x ±8…16 and one +X side post (the end stop of the slide). Inner faces sit 0.5 mm off the ball-plate edges, straight to H_w + 40.5, then a 45° × 1 chamfer to **H_w + 41.5**. The posts guide the last 2 mm of the drop, ±1.5 mm at the chamfer top, on the −Y and +X sides. The vees capture ±3.5 mm across each vee. The back pair and the −X side post are removed (DCK-BAR rev B). |
| ICD-02 §2.1 Tool lower body | ≤ 16 mm wide through the opening \|x\| ≤ 9 | **No tool part below the ball plate may pass through the dock.** Below H_w + 39.5, a tool part must be either **behind the pad back edge**, at Fz y ≥ −38.0 (pad edge −41.5; 3.5 mm seated, ≥ 2.5 mm in the 3° rock), or **under the pad**, at ≤ H_w + 16.2 (2 mm under the pad underside H_w + 22.7 at the 4.5 mm slide lift). The opening is filled. |
| ICD-02 §2.1 sketch | opening \|x\| ≤ 9 | Pad back edge at Fz y −41.5; slide arrow from x −34 to 0 along +X at lift 4.5. |
| ICD-02 §2.3 Dock clearance | render.py vertical gif, last 30 mm of the descent | The **whole docking and undocking path** of §2.9 is checked on the committed STEPs with `PRS-DCK 04-build/verification/side_slide_scene.py` (every body pair, ≤ 1 mm steps, the rock included). Pass: 0 interferences except the intended contacts (balls on vees, 12-pin compression), and ≥ 2 mm between every tool or master part and every PRS part. The coupling faces in the seat zone (plate, balls and pads against the dock top, pins, cup, magnet, connectors and posts) are exempt from the 2 mm. |
| ICD-02 §2.3 Under-objective clearance | between wafer + 1.0 and objective front − 2.0 | Unchanged, plus: **tool parts under the objective stay ≤ H_w + 27.5 when seated**, so that they keep 2 mm under the objective front at the 4.5 mm slide lift (H_w + 34.0 − 2.0 − 4.5). |
| ICD-02 §2.3 Retract | ≥ 3 mm with the fine stage at Z retract | Unchanged for work. **During a tool change (docking, undocking) the fine stage is at a Z retract of ≥ 6 mm.** The 3° rock lowers the +Y side of the tool by up to 2.6 mm, and the stylus keeps 3.44 mm to the wafer. |
| ICD-02 §2.9 rule 1 | latched vertical descent, ≤ 2 mm/s in the last 2 mm | **Docking path (Fz offsets of the ball plate from its seat):** approach +Y at (x −34, lift 40) → descend to lift 4.5 → slide +X 34 → latched descent 4.5 → 0, ≤ 2 mm/s over the last 2 mm. |
| ICD-02 §2.9 rule 6 | latch, rock 3°, lift | **Undocking path:** latch → rock 3° about the ball 2–3 line → lift 2 mm tilted → level while lifting to 4.5 → slide −X 34 → lift to 40 → retreat −Y. The release forces are unchanged. |
| ICD-02 §2.9 new rule 8 | – | **Fine stage at Z retract ≥ 6 mm** before any docking motion starts. SW-ORC interlocks it. |
| ICD-02 §2.10 / ICD-08 8.7 corridor | Ø64 column above Fz (0, −120) up to H_w + 250 | The changer corridor becomes a **stadium**: Ø64 ends at Fz (−34, −120) and (0, −120), up to H_w + 250. No PRS part is in it (checked in `side_slide_scene.py`). The Ø64 corridor above C is still kept, and is extended the same way to x −34. |
| ICD-02 open item 02-6 | open (MCORE-128) | **Closed** by PRS-T1S rev B: column behind the pad, pad PCB at rel (−18, −3), T1S-ADB bracket. The seated check gives 0 interferences. |
| ICD-04 4.7 | tool plate 60 mm toward −Y | Unchanged. Add: "the changer docks along the ICD-02 §2.9 side slide-in path; the master's bottom 40 mm stays ≤ Ø60 (§4.3)". |
| plan.md SW-ORC-R08 (and its copy in `platform/software/units/orchestrator/01-requirements/requirements.md`) | ICD-02 §2.9 rules: latched descent ≤ 2 mm/s … | Add: "the §2.9 side slide-in path (down at Fz x −34, slide +X 34 at 4.5 mm lift, latched drop), fine stage at Z retract ≥ 6 mm before any docking motion (interlock)". |
| plan.md change table | – | New row: ICD-02 §2.1/2.3/2.9, ICD-04 4.7, ICD-08 8.7, SW-ORC-R08: side slide-in docking rule, source owner decision 2026-12-14 (PR #65 option 2). |
| ICD-02 change log | – | 2026-12-14: side slide-in docking rule (owner decision on PR #65 option 2; PRS-DCK [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)). |

## Consequences for the other tools (T2P, T3D, T4N)

None of them is drawn yet. Their lower bodies must follow the new §2.1 rule: the columns behind Fz y −38 and
everything under the objective ≤ H_w + 27.5 when seated. The scribe rev B shows that this fits: a column 8 mm deep
behind the pad, and an arm under the objective at most to z 27.0.
