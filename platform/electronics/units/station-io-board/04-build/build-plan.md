# ELC-IOB · Build plan

Plane: [MCORE-50](https://plane.raybello.com/voltpak/browse/MCORE-50/) (ELC-IOB). Design: `../02-design/design.md`; review
decisions: `../03-review/review.md` (PM round 1 on PR #70). Nothing is ordered by an agent: orders are drafted in
`orders/` with status `draft` and go to the owner action track.

**Cost (Q11): accepted by the owner** 2026-12-15 (about $300 for rev 1, [MCORE-220](https://plane.raybello.com/voltpak/browse/MCORE-220/)); the
cost levers (5-set build, JLC basic parts) are MV-study candidates and can be applied at step 3 and step 6.

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| 0 | **Install KiCad 9 on the design workstation** (below) | agent (owner approves the install) | 0.5 | disk check |
| 1 | Transistor-level schematic sheets for every block of `02-design/cad/kicad/*.kicad_sch` (channel templates of design §4, HB1–HB8 of §5), keeping the census net names | agent, KiCad 9 | 16 | 0 |
| 2 | ERC 0 errors with `kicad-cli sch erc`; netlist compared against `02-design/cad/kicad/expected_nets.csv` (every connector pin on its census net) | agent | 2 | 1 |
| 3 | Footprints and LCSC matching: fill every "TBC" in `02-design/cad/jlc/*_bom_jlc.csv`, prefer JLC basic parts (cost lever 2, design §12) | agent | 4 | 1 |
| 4 | Routed 4-layer layout IOB-M and IOB-X (260 × 170, edges per `iob_cad_output.txt`), DRC 0 errors with the JLC rules; spacing rules of design §10 (≥ 0.5 mm 24 V to logic, ≥ 2.0 mm across the isolators) | agent | 24 | 2, 3 |
| 5 | Export with kicad-cli: gerbers, real CPL (replaces the placeholder `_cpl_placement.csv`), BOM, STEP; 3D renders with `tools/render.py`; update `02-design/cad/export/ELC-IOB.step` placement if the boards change | agent | 3 | 4 |
| 6 | Order draft `orders/ORD-xxx-jlcpcb-elc-iob.md` (status `draft`): 2 sets of IOB-M + IOB-X PCBA (or 5 sets if the owner takes cost lever 1), headers/plugs, relays, film caps, S5, SF-08 PT100 | agent | 2 | 5 |
| 7 | Place the JLC order and the COTS orders | **owner** (`[YOU]` item) | 0.5 | 6 |
| 8 | Carvera: base plate IOB-M01 (6061 1/4 in, 1 setup, 0.93 h, queue #88 P7, gate M3); SendCutSend cover IOB-S01 with the next order | **owner** | 1.5 | design STEP |
| 9 | Hand-solder THT headers, relays, film caps; fit one genuine Phoenix MC 1.5/10-ST-3.81 plug in M-J2/M-J3 (Q10) | **owner** | 3 | 7 |
| 10 | Bring-up: power entry (fuses, reverse polarity, TVS), 3.3/5 V, USB enumeration (`iob` role), firmware hello (FW-IO) | owner + agent | 4 | 9 |
| 11 | Harness per design §8 (incl. the labelled `fault_arm` strap link in the M-J3 plug, design §5 known gap) | **owner** | 6 | 9 |

## Step 0: KiCad 9 install (PM review B1 on PR #70)

1. **Disk check first** (AGENTS.md 7a): `df -h /System/Volumes/Data`; stop and report if less than 5 GB is free (KiCad 9
   with its libraries needs about 2–3 GB, UNVERIFIED).
2. Install once for the workstation, not per session: `brew install --cask kicad` (KiCad 9.x; one shared copy in
   `/Applications/KiCad/`). Do not install KiCad into a session temp folder, the repo or a venv.
3. Check: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli version` prints 9.x; add that folder to `PATH` for
   the export scripts (the EA rev A `export_fab.py` pattern).
4. Open `02-design/cad/kicad/iob_main.kicad_sch` and `iob_exp.kicad_sch` once in KiCad 9 to confirm the generated
   skeleton loads (it was only checked for balanced S-expressions at design, design §15), then save them as the start
   of step 1.
