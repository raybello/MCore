# Risk register

Owner: PGM-RSK (MCORE-63). Review every sprint. L/I = likelihood/impact (H/M/L).

| # | Risk | L | I | Owner unit | Mitigation | Trigger | Status |
|---|---|---|---|---|---|---|---|
| R1 | reBot arm lead time or SDK gaps delay M3 | M | H | ARM-INT | order at M0; simulator-first driver; M1/M2 independent of arm | not shipped by 2027-01-31 | open |
| R2 | Scribe process window misses 20/20 µm yield | M | H | PRC-RCP | DOE from S04 on TV-0; harder resist, sharper tip, direct Au scribing | TV-0 yield < 80 % at M2 | open |
| R3 | Printed MVP fine stage thermal drift | H | M | PRS-FST | PETG, enclosure, warm-up; milled v1.0 parts S06–S10 | drift > 1 µm/10 min | open |
| R4 | 50 mm stages poor straightness/backlash | M | M | PRS-CXY | encoders, vision correction, spares | R02 fails on receipt | open |
| R5 | Thin-film trace resistance too high | M | M | SW-CAM | 200 nm Au, ≥ 200 µm power traces, CAM check; plating v1.2 | TV-1 supply drop > 5 % | open |
| R6 | Chemical safety/compliance blocks sale | M | H | SAF-HAZ | spin processing, extraction interlock, research-use kit | — | open |
| R7 | Placement field limited by nozzle offset | H | L | PRS-T4N | designs within 20 × 20 mm; 100 mm stages v1.1 | customer needs larger | accepted |
| R8 | Six-month schedule too aggressive | H | H | PGM | strict gates; precision station sellable alone; manual fallbacks for WIO/FDR at M3 | any gate slips > 1 week | open |
| R9 | Agent output quality | M | H | all | gate checks, human review, calcs, measured verification | review finds H issue | open |
| R10 | Carvera envelope too small for a part | L | M | all mech | split + dowels; JLCPCB CNC | bom check fails | open |
