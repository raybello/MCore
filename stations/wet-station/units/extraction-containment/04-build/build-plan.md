# WET-EXH · Build plan

Design: `../02-design/design.md` (wall x 285, hand-off (195, 690), §15 site extraction, ADR-0022). Nothing is ordered
by agents; order drafts go in `orders/` with status `draft`, and the owner places them.

| Step | Route / tool | Who (agent/human) | Est. hours | Depends on |
|---|---|---|---|---|
| B1 Flat-pattern DXFs of the HDPE panels (walls, roof, collar, plenum, cabinet, door, shutter, guides, orifice disc) from `cad/export/WET-EXH.step`; SendCutSend order draft | SendCutSend HDPE 3.18 / 6.35 | agent | 4 | — |
| B2 Corner blocks 16 × (20 × 20 × 60) HDPE, M4 through holes | Carvera Air | agent CAM, human mills | 3 | B1 |
| B3 COTS order draft (bom.csv): Dwyer 1910-00, SDP810, cylinder + valve + regulator, PP trays, bottles, float switches, optical leak sensors (PVDF/PTFE body, part search first), PP-HT pipe, blast gate, gasket, labels, outlet relay, **prototype fan Cloudline PRO S4** | COTS | agent drafts, owner places | 3 | — |
| B4 **Prototype fan receipt check (ADR-0022 a):** identify the housing and impeller plastic from the manufacturer's data or the moulding marks (`>PP<`, `>ABS<`, `>PC<` …); record it in `build-log.md` with a photo; if it is ABS, PC or PVC, run B5 before any solvent step | inspection | human, agent records | 0.5 | B3 |
| B5 **Acetone coupon test (ADR-0022 b):** a housing sample or same-plastic coupon in a closed jar above 10 ml acetone (saturated vapour, a severe case), 72 h, unstressed and bent to 1 % strain; pass = no crazing, whitening or softening at 10× magnification. If no sample is available: inspect the fan after the first 50 solvent cycles | bench test | human, agent records | 1 + 72 h wait | B4 |
| B6 Assemble the sub-enclosure, plenum, collar, shutter and cylinder; cabinet and drawers; gaskets | hand | human | 6 | B1, B2, B3 |
| B7 Install the duct: orifice holder, taps, airflow switch, wye and branch; fan at the discharge end, outlet through a window/wall terminal; bond metal parts to PE | hand | human | 3 | B6 |
| B8 Commissioning: set the fan speed (≈ 0.91 of full) for 145–151 m³/h by hot-wire traverse; set the 1910-00 to trip at 31.7 Pa (100 m³/h); check cell − sub ≥ 5 Pa and the face velocity ≥ 0.4 m/s | test | human measures, agent records | 3 | B7, ELC-PWR WET PERMIT |
| B9 **Quarterly fan inspection (ADR-0022 c):** look for crazing, whitening, softening or cracks on the housing and impeller; replace the fan on any sign; log every inspection and the solvent cycle count | inspection | human, logged by SW-ORC reminder | 0.25 / quarter | B8 |

The 22.4 % LEL worst case at the trip flow and the airflow-proven WET PERMIT are unchanged by the prototype fan
(ADR-0022 d). A failed B4/B5 result means swapping to a site fan that meets design.md §15 before any solvent use.
