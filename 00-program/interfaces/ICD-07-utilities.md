# ICD-07 · Utilities

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Supply: site (compressed air at the cell inlet, ADR-0017; wet extraction fan or house exhaust downstream of the cell outlet flange, ADR-0022), FRM-BAS (under-deck vacuum pump, air inlet, manifolds), ELC-PWR (station power), ELC-IOB (valves, sensors), WET-EXH (extraction), FRM-ENC (FFU). Consumers: all stations |
| Satisfies | SYS-016, SYS-017, SYS-018, SYS-021; FRM-BAS-R05; FRM-ENC-R03; WET-EXH-R01, R02; PRS-CHK-R04; ARM-WEE-R03; PRS-T3D-R01, R05; PRS-T4N-R04; WET-BNC-R02, R04; CUR-HOT-R03; ELC-IOB-R04 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` sections C7, C8 |

## 7. Definition

### 7.1 Utility specification
| Utility | Supply at station block | Tolerance | Source / derivation |
|---|---|---|---|
| Vacuum | **−70 kPa(g)** (31 kPa absolute at sea level) | ≤ −65 kPa(g) at the worst consumer while all vacuum valves are open (proposal) | plan.md 8. Gives a 10 kPa margin to the chuck's 60 kPa hold-down (PRS-CHK-R04) and 20 kPa to the paddle's 50 kPa (ARM-WEE-R03); C7 |
| Compressed air | **5.0 bar(g)** at the cell inlet, oil-free, dried, filtered 5 µm; supplied from **outside the cell** (shop air or the customer's compressor off the bench); no compressor in the cell | ±0.2 bar | Owner decision 15 (Q-04, 5.0 bar: a precision regulator needs ≥ 0.5 bar headroom for PRS-T3D-R01 0–4 bar dispense, C7) and owner decision 34 (compressor off the cell, ADR-0017). Site requirement of the kit: clean, dry, oil-free 5.0 bar(g) air at the inlet |
| N₂ (optional) | ≤ 1.0 bar(g) for cure purge; ≤ 0.5 bar(g) pressure pot | regulated at the point of use | CUR-HOT-R03, WET-BNC-R02. Air may substitute in the MVP; the same ports are used |
| Exhaust (wet), **site-supplied** | **≥ 148 m³/h with ≥ 95 Pa suction at the cell outlet flange** (the 5-in site run delivers 120.8 Pa static pressure vs 95 Pa required, 25.8 Pa margin; FRM-STD PR #76, [MCORE-242](https://plane.raybello.com/voltpak/browse/MCORE-242/)) (Ø110 PP-HT socket downstream of the cell's airflow-switch orifice; 91 Pa needed with an end-of-life filter), plus the site's own duct losses; set at commissioning to 145–151 m³/h (WET PERMIT trips below 100 m³/h). Fan: brushless (EC) or induction, no brushes or commutator, sealed ≥ IP54, at the discharge end; wetted parts resistant to acetone, IPA, PGMEA, iodine/NOx traces; metal duct parts bonded to PE; Ø100 duct to outdoors | reference install (4 m DN100, 3 elbows, terminal) 147 Pa at 148 m³/h | **ADR-0022** (owner decision 2026-12-14; was "inline fan ≥ 120 m³/h, motor outside the vapour stream", WET-EXH-R02); WET-EXH design §15, calc N. Full buyer text: `gtm/docs/site-requirements.md` |
| Coater exhaust (in-cell) | **15 m³/h** branch from the CTS-SPN bowl into the WET-EXH plenum through the Ø40 deck pass-through at (515, 778) (ICD-01 §1.6); 3.7 % LEL normal, 11 % at 3× evaporation | part of the WET-EXH flow | CTS-SPN design review Q4 (PR #51), [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/) |
| Aqueous stream | DI water supply and rinse waste (1 L each) **outside the cell** in a bench-side PP tray (≥ 110 %), through 2 × Ø22 bulkheads in the wet-side panel at (y 600 / 630, deck + 40); rinse waste level-sensed | — | WET-EXH-R17 (Project Manager Q2, PR #50), FRM-ENC-R16 |
| Station power | 24 V DC (motion/heater rail per station; **valves 24 V**, the WET valve rail is 24 V through K3/K4, ICD-09 §9.1), 12 V DC (PC, fans), 5 V DC logic only where unavoidable | DR-10 | ELC-PWR-R02; ELC-PWR design §2 |
| Mains (site) | one 100–240 V AC outlet for the C20 inlet (≤ 1.5 kW, SYS-018; 15 A / 120 V branch); a second room outlet for the site extraction fan, switched by the cell's 24 V `wet/fan_run` relay or always on (no fan AC through the cell) | — | ELC-PWR-R01; WET-EXH design §15 |

### 7.2 Physical connections
| Item | Type | Notes |
|---|---|---|
| Pneumatic tubing (vacuum, air, N₂) | PU tube, **6 mm OD** for headers, **4 mm OD** for branches to tools/chucks | colour: vacuum = blue, air = black, N₂ = green (proposal) |
| Quick connects | metric one-touch push-in fittings (COTS; vendor TBD-FRM-BAS, UNVERIFIED part numbers). Station blocks use **self-sealing** couplings on the supply side so that a station can be unplugged under pressure (SYS-021) |  |
| Chemistry lines | **not** part of this ICD. PTFE/PFA tubing inside the WET sub-enclosure only (DR-05, WET-BNC-R06) | |
| Exhaust | in the cell (MCore): sub-enclosure, plenum, Ø110 spigot through the wet-side panel at (y 730, bench z 271), Ø52 cabinet branch at (y 780, bench z 100), wye, Ø80 orifice + Dwyer 1910-00 airflow switch (trip 31.7 Pa = 100 m³/h). On site (buyer): Ø100 duct (PP, PE or metal bonded to PE; not PVC/ABS/PC housings), fan at the discharge end, outlet away from air intakes | WET-EXH-R02, R12; ADR-0022; FRM-ENC-R16 |

### 7.3 Station utility block and power connector (SYS-021)
Every station has exactly **one utility block** and **one power/data connector**, both at its deck
pass-through (ICD-01 §1.6).

```
 Station utility block (on the station side, panel-mounted, front view)
 ┌──────────────────────────────────────────┐
 │  (V) vacuum 6 mm    (A) air 6 mm    (N) N₂ 4 mm (only where used) │
 │  [=== power/data connector, 12-pin, keyed ===]                    │
 └──────────────────────────────────────────┘
```
| Pin | Power/data connector (proposal; connector series TBD-ELC-PWR, ≥ 5 A per power pin) |
|---|---|
| 1, 2 | +24 V (motion / heater per the station's need), fused upstream per station |
| 3, 4 | 0 V |
| 5 | +12 V |
| 6 | 0 V (12 V return) |
| 7, 8 | RS-485 A/B (feeders) or spare pair |
| 9 | safety enable (24 V when the safety chain is healthy; ELC-PWR-R03) |
| 10 | station-present loop (shorted to pin 11 in the station → IOB detects it) |
| 11 | station-present return |
| 12 | PE / shield (bonded to the deck, ELC-PWR-R01) |

Stations with many I/O lines (PRS, WET, **CTS**: lid, lock, level, bolt; CTS-SPN design review Q6) may add a second, **signal-only** connector (sensors, valves on station).
SYS-021 counts this as part of the "1 power/data connector" only if it mates in the same housing: TBD-ELC-PWR.
Station valves sit on the **under-deck manifold** (§7.5), so the block carries already-switched lines.

### 7.4 Air balance and the wet sub-enclosure
* FFU supply at 0.1–0.3 m/s over a 300 × 300 mm filter is **32–97 m³/h** (C7).
* Wet extraction removes **≥ 120 m³/h** (WET-EXH-R02). If that air came from the cell, the cell would run negative relative to the room. That would contradict FRM-ENC-R03 (+2–5 Pa) and pull unfiltered air in (SYS-015).
* **Recommended (owner decision Q-05):** the WET sub-enclosure draws its make-up air **from the room** through a louvred grille with a coarse filter in the wet-side panel. The arm access opening between the cell and the wet sub-enclosure is kept small and has a face velocity **≥ 0.4 m/s** (WET-EXH-R01) into the wet zone. Its area is ≤ 0.083 m² at 120 m³/h if all extraction air came through it (C7); with room make-up air the opening only carries the cell-side share. The opening size is TBD-WET-EXH, the grille TBD-FRM-ENC.
* Alternative: an FFU at ≥ 0.37 m/s over 300 × 300 mm (C7) to cover the extraction alone, plus leakage. This needs a larger FFU and is louder (SYS-023).
* **As designed (2026-12-14, WET-EXH PR #50, FRM-ENC PR #56):** make-up through the 200 × 180 mm grille in the wet-side door (y 580–780, deck + 200…380, ≥ 50 % free, ISO coarse pad); extraction 145–151 m³/h in all 12 states; sub-enclosure ≥ 12.7 Pa below the cell with the arm **shutter** closed, face velocity ≥ 1.37 m/s with it open (opening 150 × 100 mm). The cell gives the sub-enclosure 8.9 m³/h of leakage with the shutter closed. The FFU runs a closed loop on the cell Δp at +3.5 Pa and goes to **high (0.3 m/s) during each WET hand-off** (≤ **30 s** backstop, [MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/)). Entry and exit through the opening: arm moves at **100 mm/s**. With the shutter open the cell holds +0.2 Pa at FFU high (WET-EXH calc B2; +0.5 Pa in FRM-ENC calc A8) and −2.2 Pa at FFU low.
* **Coater branch:** the CTS-SPN 15 m³/h solvent exhaust is drawn from the cell volume through the bowl, so the FFU supply must cover it: **15–47 % of the 32–97 m³/h FFU supply** (CTS-SPN Q4). FRM-ENC includes it in the balance (FRM-ENC-R18).

### 7.5 Under-deck distribution and valve map
* **Vacuum:** pump → 1 L buffer reservoir (proposal) → vacuum sensor → header → per-consumer solenoid valve on the IOB → station block.
* **PRS chuck line (V1, S3)** (owner decision 2026-12-13, PR #15 PRS-CHK Q8): header → **Ø 0.3 mm restrictor orifice** →
  V1 → S3 → chuck. V1 is a **3/2 valve that exhausts to air** when off (effective exhaust Ø ≥ 0.8 mm), so the chuck
  line vents for release. The restrictor sits on the pump side of V1, never between V1 and the chuck. With this
  arrangement S3 reads −70 kPa(g) with a wafer and about −0.3 kPa(g) with the chuck open (70 kPa discrimination),
  hold-down reaches −60 kPa in 0.61 s, release takes 0.09 s, and an open chuck draws 0.50 l/min from the header
  (PRS-CHK `02-design/calcs/chk_calcs.py` §D). Without the restrictor the pump holds the line and S3 cannot tell
  wafer from no wafer.
* **Air** (ADR-0017): site supply → cell inlet push-in fitting → inlet shut-off valve (lockable, exhausting downstream when closed: the energy-isolation point for lockout/tagout, SAF-HAZ SOP S6) → 5 µm point-of-use filter → supply sensor S2 → header → per-consumer valve. These stay on board; the compressor, the main regulator and the dryer are on the supply side, outside the cell. The dispense precision regulator sits at the PRS block.
* **Wet pressure pot (S9)** (SAF-HAZ 03-review, 2026-12-14): air (or N₂) header → regulator set ≤ 0.5 bar(g)
  (WET-BNC-R02) → pot supply valve on the WET valve rail → pot. The pot carries a **mechanical relief valve set
  ≤ 0.7 bar(g)** that discharges into the wet bowl/exhaust, and a **normally-open vent valve** that vents the pot
  whenever the WET PERMIT rail is off (SAF-HAZ SF-12, ELC-PWR-R03). Relief and vent are tested at M3 and M5 (SAF-HAZ IT-12).
* Under-deck space for the air inlet group (inlet fitting, shut-off valve, filter, S2, regulator) is reserved by
  FRM-BAS-R16 (bench x 800–975, y 620–820, ≤ 125 mm high).
* **Routing:** headers run along the frame cross members under the deck; tubing and harnesses are separated from heater power; the WET zone's drains and waste bottles sit in the containment tray (WET-EXH-R03) and nothing else is routed through the tray.

**Preliminary valve and sensor map** (C7). The final map is owned by ELC-IOB with each station.
| # | Valve (consumer) | Station | # | Valve | Station |
|---|---|---|---|---|---|
| V1 | chuck vacuum, 3/2 exhausting, Ø 0.3 restrictor upstream | PRS | V11 | chuck vacuum | WET |
| V2 | dispense pressure pulse | PRS | V12–V15 | chemistry lines ×4 | WET |
| V3 | dispense suck-back | PRS | V16 | N₂/air knife | WET |
| V4 | nozzle vacuum | PRS/ARM | V17–V18 | drain diverter (3 waste) | WET |
| V5 | nozzle blow-off | PRS/ARM | V19 | N₂ purge | CUR |
| V6 | paddle vacuum | ARM | | | |
| V7 | prealigner vacuum | WIO | | **sensors** | |
| V8 | coater chuck vacuum, **holds on de-energise** + check valve (SAF-HAZ M-10) | CTS | S1–S2 | vacuum supply, air supply | under deck |
| V9 | resist dispense, 3/2 air valve on the **WET valve rail** behind the coater lid switch | CTS | S3–S8 | PRS chuck, nozzle, paddle, prealigner, coater (+ mechanical vacuum switch), wet chuck vacuum | stations |
| V10 | EBR solvent: PGMEA-based edge-bead remover (CTS-SPN-R04; SAF-HAZ 03-review); 3/2 air valve on the WET valve rail behind the lid switch | CTS | S9 | wet pressure pot | WET |
| **V20** | CTS-SPN lid, 5/2, lid **down** when de-energised, 1.5 bar(g) | CTS | | | |
| **V21** | CUR-HOT lid actuator, 5/2, de-energised = **open**, 1.5 bar(g) | CUR | | | |
| **V22** | WET-EXH arm shutter, 5/2, on the unswitched 24 V (WET-EXH calls it "V20" in its design; renumbered here because CTS-SPN took V20) | WET | | | |
| **V23** | DI water supply | WET | | | |
| **V24** | SOL drain | WET | | | |
| **V25** | AQ drain | WET | | | |
| **V26** | Lock pin actuator | WET | | | |
| **V27** | WET lid actuator | WET | | | |
| **V28–V31** | Per-stream flow pots (4×) | WET | | | |

**WET spin motor enable** is interlocked with the WET PERMIT signal (WET-BNC design Q5, [MCORE-213](https://plane.raybello.com/voltpak/browse/MCORE-213/)); motor does not start unless PERMIT is asserted.

Valve sources: CTS-SPN design §6 and review Q6 (PR #51, [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/)); CUR-HOT design §8, Q6 (PR #53,
[MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/)); WET-EXH design §13, Q6 (PR #50, [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/)).

**Added digital I/O (2026-12-14 designs):** CTS lid lock output and lid/level/bolt inputs; CUR 2 blower outputs
(24 V, ≈ 6 W each) and 2 lid reed inputs; WET `shutter_open`, `shutter_closed`, levels OX/IOD/SOL/AQ, `fan_run`
relay output, SDP810 Δp on I²C; ELC-PWR safety-chain I/O (ICD-09 §9.6).

**Count (G-17):** now **31 valves** (V1–V31) and 9 analog sensors (+ 2 I²C Δp sensors) against **16** valve outputs and **6**
sensor inputs on ELC-IOB-R04. **Allocated 2026-12-14:** the extra valves, the CTS/CUR/WET digital I/O and the safety
inputs go on an **ELC-IOB expansion board** on the I²C/SPI header (ELC-IOB-R06), as WET-EXH Q6, CTS-SPN Q6 and CUR-HOT
Q6 accepted; ELC-IOB-R08 / R09 carry the list (plan.md 7.2.3).

### 7.6 Power budget (SYS-018)
SYS-018 is ≤ 1.5 kW peak AC (owner decision 11). The ELC-PWR-R02 rails sum to **1250 W DC**, about 1389 W AC at
90 % efficiency. With the compressor off the cell (ADR-0017), the AC loads are the PC 30 W, the vacuum pump 150 W,
the extraction fan 60 W and the FFU 60 W (300 W; PR #1 C8 assumptions). The plausible simultaneous peak is
**1156 W, margin 344 W** to 1.5 kW (was 1456 W, margin 44 W, with a 300 W compressor); all rails at nameplate plus
all AC loads would be 1689 W, so load management stays: interleaved heater PWM and arm/motion peaks not coincident
with heater ramps (ELC-PWR-R06). With one hotplate (ADR-0021: CUR-HOT ≤ 250 W) the plausible peak is **878 W**
(margin 622 W; ADR-0021 H6) and the two-hotplate rule falls away; the 500 W heater rail keeps 250 W reserve.
The rule is enforced by SW-ORC and checked by an ELC-PWR measurement at M3. Calc:
`00-program/requirements/calcs/plan_v1_1_calcs.py` D3.

**As designed (ELC-PWR, PR #54 and #57; [MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/)):** bottom-up plausible peak **983 W (margin 517 W)**, worst
simultaneous 1205 W, 1482 W with the 250 W heater reserve in use (margin 18 W: SW-ORC load management if the reserve is
ever assigned); mean ≈ 523 W. The D3 / ADR-0021 878 W top-down figure left out the control rail, the spin drivers and
the tool port. AC loads now: the **vacuum pump** (150 W) on the fused C13 outlet XS1 with its listed cord (DR-10
deviation accepted, ELC-PWR Q5); XS2 is a spare outlet. The **FFU is 24 V DC** from a PS1 tap before K1/K2 (F16 3 A;
14 W nominal, 56 W high; FRM-ENC Q11). The **cell PC** is on the 12 V rail (ELC-PWR Q8). The **extraction fan is off
the cell** (ADR-0022): −60 W from this budget; it runs from its own room outlet. Source:
`platform/electronics/units/power-safety/02-design/design.md` §2, R06.

## 8. Verification
| Item | Method |
|---|---|
| Vacuum ≤ −65 kPa(g) at the worst consumer, all open | T: gauge at the PRS chuck with all vacuum valves open |
| Air 5.0 ± 0.2 bar(g) at the cell inlet; header pressure at the PRS block ≥ 4.5 bar(g) under a dispense pulse (0.5 bar regulator headroom, C7) | T: gauges at the inlet and the PRS block |
| Extraction 145–151 m³/h at commissioning (≥ 148 m³/h at ≥ 95 Pa from the site, ADR-0022), face velocity ≥ 0.4 m/s | T: orifice Δp and anemometer at the duct and the access opening (WET-EXH); airflow-switch trip at 100 m³/h |
| Cell +2–5 Pa with extraction on | T: differential manometer (FRM-ENC) |
| Peak AC ≤ 1.5 kW (SYS-018), mean ≤ 1.44 kW (ELC-PWR-R06) | T: power meter on the inlet during a TV-1 run |

## 9. Open items
| # | Item | Owner |
|---|---|---|
| 07-1 | Air supply 4 vs 5 bar | closed: 5.0 bar(g) (owner decision 15), supplied from outside the cell (decision 34, ADR-0017) |
| 07-2 | Wet make-up air path: **closed** (grille in the wet-side door, WET-EXH and FRM-ENC designs, §7.4) | WET-EXH, FRM-ENC |
| 07-3 | IOB valve and sensor count: allocated to an ELC-IOB expansion board (ELC-IOB-R08, R09); ELC-IOB closes it in its design | ELC-IOB |
| 07-5 | Site extraction: commissioning procedure and the buyer's fan check against §7.1 (install guide) | WET-EXH, GTM-DOC |
| 07-4 | Quick-connect and connector part numbers | FRM-BAS, ELC-PWR |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-15 | PGM-REQ catch-up #3 (MCORE-61 PR #79): §7.1 5-in exhaust site run note, 25.8 Pa margin (FRM-STD PR #76, [MCORE-242](https://plane.raybello.com/voltpak/browse/MCORE-242/)). §7.4 FFU ≤ 20→30 s backstop ([MCORE-227](https://plane.raybello.com/voltpak/browse/MCORE-227/)), 100 mm/s arm entry/exit speed added. §7.5 V23–V31 added, count 22→31, WET PERMIT note added. | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | PGM-REQ catch-up #2: §7.1 wet extraction **site-supplied** (≥ 148 m³/h at ≥ 95 Pa at the cell outlet flange, motor/material/bonding rules; ADR-0022), coater exhaust branch 15 m³/h, aqueous stream outside the cell, valves 24 V, site mains; §7.2 exhaust split cell / site; §7.3 CTS second signal connector; §7.4 as-designed air balance, FFU high on WET hand-off, coater branch in the FFU balance; §7.5 V8 hold, V9/V10 on the WET rail, new V20 (CTS lid), V21 (CUR lid), V22 (WET shutter), added I/O, G-17 allocated to an IOB expansion board; §7.6 ELC-PWR bottom-up 983 W, pump on C13, FFU 24 V DC, PC on 12 V, extraction fan off the cell ([MCORE-147](https://plane.raybello.com/voltpak/browse/MCORE-147/), [MCORE-148](https://plane.raybello.com/voltpak/browse/MCORE-148/), [MCORE-151](https://plane.raybello.com/voltpak/browse/MCORE-151/), [MCORE-159](https://plane.raybello.com/voltpak/browse/MCORE-159/), [MCORE-162](https://plane.raybello.com/voltpak/browse/MCORE-162/)) | agent:claude-pgm-req ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §7.6 one 250 W hotplate: plausible peak 1156 → 878 W, the two-hotplate heat-up rule removed | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §7.5 wet pressure pot: regulator ≤ 0.5 bar(g), relief valve ≤ 0.7 bar(g), normally-open vent on WET PERMIT (SF-12); lockable inlet shut-off as the air isolation point; V10 EBR solvent PGMEA-based; FRM-BAS under-deck air zone (SAF-HAZ and FRM-BAS 03-review, Project Manager decisions) | agent:claude-saf-haz ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) |
| 2026-12-14 | §7.6 power budget at 1.5 kW without the compressor (D3: peak 1156 W, margin 344 W); §8 peak AC limit 1.2 → 1.5 kW (SYS-018 v1.1) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | §7.1 compressed air 5.0 bar(g) at the cell inlet (decision 15 applied), compressor off the cell, site supply; §7.5 air path, on-board inlet shut-off, 5 µm filter and S2; §8 verification; 07-1 closed (owner decision 34, ADR-0017) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | §7.5 PRS chuck line: Ø 0.3 mm restrictor on the pump side of V1, V1 3/2 exhausting, S3 between V1 and the chuck (owner decision on PR #15, PRS-CHK Q8) | agent:claude-prs-chk (MCORE-25) |
| 2026-12-13 | First full draft: utility spec, connections, station block, air balance, valve map, power | agent:claude-pgm-req (MCORE-61) |
