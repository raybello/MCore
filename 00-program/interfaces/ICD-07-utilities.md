# ICD-07 · Utilities

| | |
|---|---|
| Status | **DRAFT for M0** (PGM-REQ, MCORE-61). Owner signs at M0. |
| Sides | Supply: site (compressed air at the cell inlet, ADR-0017), FRM-BAS (under-deck vacuum pump, air inlet, manifolds), ELC-PWR (station power), ELC-IOB (valves, sensors), WET-EXH (extraction), FRM-ENC (FFU). Consumers: all stations |
| Satisfies | SYS-016, SYS-017, SYS-018, SYS-021; FRM-BAS-R05; FRM-ENC-R03; WET-EXH-R01, R02; PRS-CHK-R04; ARM-WEE-R03; PRS-T3D-R01, R05; PRS-T4N-R04; WET-BNC-R02, R04; CUR-HOT-R03; ELC-IOB-R04 |
| Calcs | `00-program/requirements/calcs/icd_calcs.py` sections C7, C8 |

## 7. Definition

### 7.1 Utility specification
| Utility | Supply at station block | Tolerance | Source / derivation |
|---|---|---|---|
| Vacuum | **−70 kPa(g)** (31 kPa absolute at sea level) | ≤ −65 kPa(g) at the worst consumer while all vacuum valves are open (proposal) | plan.md 8. Gives a 10 kPa margin to the chuck's 60 kPa hold-down (PRS-CHK-R04) and 20 kPa to the paddle's 50 kPa (ARM-WEE-R03); C7 |
| Compressed air | **5.0 bar(g)** at the cell inlet, oil-free, dried, filtered 5 µm; supplied from **outside the cell** (shop air or the customer's compressor off the bench); no compressor in the cell | ±0.2 bar | Owner decision 15 (Q-04, 5.0 bar: a precision regulator needs ≥ 0.5 bar headroom for PRS-T3D-R01 0–4 bar dispense, C7) and owner decision 34 (compressor off the cell, ADR-0017). Site requirement of the kit: clean, dry, oil-free 5.0 bar(g) air at the inlet |
| N₂ (optional) | ≤ 1.0 bar(g) for cure purge; ≤ 0.5 bar(g) pressure pot | regulated at the point of use | CUR-HOT-R03, WET-BNC-R02. Air may substitute in the MVP; the same ports are used |
| Exhaust (wet) | **≥ 120 m³/h**, Ø100 mm duct to outdoors | duct velocity 4.2 m/s at 120 m³/h | WET-EXH-R02; C7 |
| Station power | 24 V DC (motion/heater rail per station), 12 V DC (fans, valves), 5 V DC logic only where unavoidable | DR-10 | ELC-PWR-R02 |

### 7.2 Physical connections
| Item | Type | Notes |
|---|---|---|
| Pneumatic tubing (vacuum, air, N₂) | PU tube, **6 mm OD** for headers, **4 mm OD** for branches to tools/chucks | colour: vacuum = blue, air = black, N₂ = green (proposal) |
| Quick connects | metric one-touch push-in fittings (COTS; vendor TBD-FRM-BAS, UNVERIFIED part numbers). Station blocks use **self-sealing** couplings on the supply side so that a station can be unplugged under pressure (SYS-021) |  |
| Chemistry lines | **not** part of this ICD. PTFE/PFA tubing inside the WET sub-enclosure only (DR-05, WET-BNC-R06) | |
| Exhaust | Ø100 mm rigid PP or PVC duct, inline fan outside the cell or at the outlet, airflow switch in the safety chain | WET-EXH-R02 |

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

Stations with many I/O lines (PRS, WET) may add a second, **signal-only** connector (sensors, valves on station).
SYS-021 counts this as part of the "1 power/data connector" only if it mates in the same housing: TBD-ELC-PWR.
Station valves sit on the **under-deck manifold** (§7.5), so the block carries already-switched lines.

### 7.4 Air balance and the wet sub-enclosure
* FFU supply at 0.1–0.3 m/s over a 300 × 300 mm filter is **32–97 m³/h** (C7).
* Wet extraction removes **≥ 120 m³/h** (WET-EXH-R02). If that air came from the cell, the cell would run negative relative to the room. That would contradict FRM-ENC-R03 (+2–5 Pa) and pull unfiltered air in (SYS-015).
* **Recommended (owner decision Q-05):** the WET sub-enclosure draws its make-up air **from the room** through a louvred grille with a coarse filter in the wet-side panel. The arm access opening between the cell and the wet sub-enclosure is kept small and has a face velocity **≥ 0.4 m/s** (WET-EXH-R01) into the wet zone. Its area is ≤ 0.083 m² at 120 m³/h if all extraction air came through it (C7); with room make-up air the opening only carries the cell-side share. The opening size is TBD-WET-EXH, the grille TBD-FRM-ENC.
* Alternative: an FFU at ≥ 0.37 m/s over 300 × 300 mm (C7) to cover the extraction alone, plus leakage. This needs a larger FFU and is louder (SYS-023).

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
| V8 | coater chuck vacuum | CTS | S1–S2 | vacuum supply, air supply | under deck |
| V9 | resist dispense | CTS | S3–S8 | PRS chuck, nozzle, paddle, prealigner, coater, wet chuck vacuum | stations |
| V10 | EBR solvent: PGMEA-based edge-bead remover (CTS-SPN-R04; SAF-HAZ 03-review) | CTS | S9 | wet pressure pot | WET |

**Conflict:** 19 valves and 9 sensors against **16** valve outputs and **6** sensor inputs on ELC-IOB-R04
(system-requirements G-17). Recommended: ELC-IOB rev with 24 valve outputs and 12 analog inputs, or an
expansion board on the I²C/SPI header (ELC-IOB-R06).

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

## 8. Verification
| Item | Method |
|---|---|
| Vacuum ≤ −65 kPa(g) at the worst consumer, all open | T: gauge at the PRS chuck with all vacuum valves open |
| Air 5.0 ± 0.2 bar(g) at the cell inlet; header pressure at the PRS block ≥ 4.5 bar(g) under a dispense pulse (0.5 bar regulator headroom, C7) | T: gauges at the inlet and the PRS block |
| Extraction ≥ 120 m³/h, face velocity ≥ 0.4 m/s | T: anemometer at the duct and the access opening (WET-EXH) |
| Cell +2–5 Pa with extraction on | T: differential manometer (FRM-ENC) |
| Peak AC ≤ 1.5 kW (SYS-018), mean ≤ 1.44 kW (ELC-PWR-R06) | T: power meter on the inlet during a TV-1 run |

## 9. Open items
| # | Item | Owner |
|---|---|---|
| 07-1 | Air supply 4 vs 5 bar | closed: 5.0 bar(g) (owner decision 15), supplied from outside the cell (decision 34, ADR-0017) |
| 07-2 | Wet make-up air path | owner decision Q-05; WET-EXH, FRM-ENC |
| 07-3 | IOB valve and sensor count | ELC-IOB |
| 07-4 | Quick-connect and connector part numbers | FRM-BAS, ELC-PWR |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-12-14 | One hotplate (owner decision 38, ADR-0021): §7.6 one 250 W hotplate: plausible peak 1156 → 878 W, the two-hotplate heat-up rule removed | agent:claude-arm-int for PGM-REQ ([MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/)) |
| 2026-12-14 | §7.5 wet pressure pot: regulator ≤ 0.5 bar(g), relief valve ≤ 0.7 bar(g), normally-open vent on WET PERMIT (SF-12); lockable inlet shut-off as the air isolation point; V10 EBR solvent PGMEA-based; FRM-BAS under-deck air zone (SAF-HAZ and FRM-BAS 03-review, Project Manager decisions) | agent:claude-saf-haz ([MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/)) |
| 2026-12-14 | §7.6 power budget at 1.5 kW without the compressor (D3: peak 1156 W, margin 344 W); §8 peak AC limit 1.2 → 1.5 kW (SYS-018 v1.1) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-14 | §7.1 compressed air 5.0 bar(g) at the cell inlet (decision 15 applied), compressor off the cell, site supply; §7.5 air path, on-board inlet shut-off, 5 µm filter and S2; §8 verification; 07-1 closed (owner decision 34, ADR-0017) | agent:claude-pgm-req (MCORE-61) |
| 2026-12-13 | §7.5 PRS chuck line: Ø 0.3 mm restrictor on the pump side of V1, V1 3/2 exhausting, S3 between V1 and the chuck (owner decision on PR #15, PRS-CHK Q8) | agent:claude-prs-chk (MCORE-25) |
| 2026-12-13 | First full draft: utility spec, connections, station block, air balance, valve map, power | agent:claude-pgm-req (MCORE-61) |
