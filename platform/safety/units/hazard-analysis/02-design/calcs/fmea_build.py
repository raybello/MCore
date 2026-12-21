#!/usr/bin/env python3
"""Build ../fmea.md and ../fmea.csv from the rows below (IEC 60812-style FMEA, SAF-HAZ-R01/R06).

Run: python3 fmea_build.py   Ratings are edited here only; RPN and class are computed.
Scales and the "high" rule are documented in ../fmea.md and 01-requirements (SAF-HAZ-R06).
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent

# (id, area, item / hazard, effect, cause, S, O, D, design mitigation, O', D', owner units)
ROWS = [
    # ---- motion and pinch
    ("M-01", "motion", "arm strikes operator reaching through an open door during an auto run", "bruise / fracture",
     "door opened mid-run; interlock absent or defeated", 6, 5, 7,
     "SF-02 coded door switches PL d (magnet cannot defeat); SF-11 guard locking until the arm is parked (adopted, ADR-0019, FRM-ENC-R02)", 2, 1, "FRM-ENC, ELC-PWR"),
    ("M-02", "motion", "arm pinches fingers at tool rack / dock during manual teach with doors open", "crushed finger",
     "teach mode at full speed", 6, 4, 6,
     "teach only in development mode (SF-14, ADR-0019): hardware key switch + SW-UI selection, arm <= 250 mm/s (ISO 10218-1 reduced speed, clause UNVERIFIED), hold-to-run enabling button, every use logged", 2, 2, "ARM-INT, SW-UI, ELC-PWR"),
    ("M-03", "motion", "arm falls when power is removed (Cat 0) - B601-DM joints have no holding brakes (none in Seeed or Damiao docs, checked 2026-12-14)", "struck/pinched hand; tool and wafer damage",
     "e-stop or door trip removes arm power", 6, 6, 7,
     "arm Cat 1 stop: controlled park, then power off (adopted, ADR-0019, SYS-016); SF-11 doors locked until parked; mechanical rest pose", 2, 2, "ARM-INT, ELC-PWR"),
    ("M-04", "motion", "coarse/fine stage pinch at PRS", "minor pinch",
     "hand under bridge while stages move", 4, 3, 5, "SF-02 removes motion power on door open", 2, 1, "PRS-CXY"),
    ("M-05", "motion", "finger contact with spin chuck (up to 6000 rpm)", "laceration / fracture",
     "lid opened while rotor still turning", 7, 4, 6, "SF-04 lid locked until 0 rpm and spin power off", 1, 1, "CTS-SPN, WET-BNC"),
    ("M-06", "motion", "wafer breaks or leaves chuck at speed", "eye injury from fragments",
     "vacuum loss, cracked wafer", 8, 4, 8,
     "SF-09 vacuum interlock in ESC enable; bowl + locked lid (SF-04); 4 mm solid PC front doors and wet-door window (FRM-ENC-R01) as the second fragment barrier (two-wall PC walls are not counted as one)", 2, 2, "CTS-SPN, WET-BNC, FRM-ENC"),
    ("M-07", "motion", "unexpected restart after a trip is reset", "struck/pinched",
     "auto-resume when door closes", 6, 3, 6,
     "manual reset outside the hazard zone (ELC-PWR-R03); SW-ORC-R04 requires operator resume", 1, 2, "ELC-PWR, SW-ORC"),
    ("M-08", "motion", "arm drops wafer or tool", "shards, tool damage",
     "missed hand-off", 3, 5, 3, "DR-03 lead-ins, ICD-03 seats; vision check", 3, 3, "ARM-WEE"),
    ("M-09", "motion", "PRS chuck vents on any trip or power loss (V1 3/2 exhausting, owner decision 31)", "wafer unclamped on the stage; shifts or slides off; wafer damage",
     "safety trip or power loss removes V1 power", 3, 4, 3,
     "stages stop Cat 0 on the same trip, so nothing moves the unclamped wafer; PEEK edge locators keep it on the seat (PRS-CHK-R03); SW-ORC re-registers after reset", 3, 2, "PRS-CHK, SW-ORC"),
    ("M-10", "motion", "spin-chuck vacuum lost at a trip while the rotor is still coasting", "wafer leaves the chuck at speed; fragments",
     "chuck valve de-energised with the ESC", 8, 3, 3,
     "spin-chuck vacuum valves (ICD-07 V8, V11) hold vacuum when de-energised (not exhausting like V1) until 0 rpm; bowl + lid locked until 0 rpm (SF-04); 4 mm solid PC doors", 1, 3, "CTS-SPN, WET-BNC, ELC-IOB"),
    # PGM-REQ catch-up 2026-12-21 (MCORE-61): M-11 from MCORE-243/244, M-12 from the Isaac Sim P4 vacuum-loss study
    ("M-11", "motion", "power loss while the arm moves (mains drop, PS1 or F20 failure): the brakeless B601-DM loses torque mid-path; a mains drop leaves <= 40 ms of drive power and no ARM STOP, against 175-300 ms needed for the Cat 1 ramp (00-program/requirements/calcs/arm_cat1_holdtime.py B1)", "arm sags or falls from its path onto a station, tool or wafer; struck/pinched hand if a person is in reach (development mode, door open)",
     "mains failure or a supply fault during motion; the ELC-PWR delayed arm output (<= 0.5 s) only covers a safety-relay trip with the controller powered", 6, 4, 7,
     "auto runs: doors closed and guard locks power-to-unlock, so they stay locked through the drop (ICD-09 9.5); development mode: <= 250 mm/s with hold-to-run (SF-14); park cradle carries the final 15 mm (ARM-INT 6.2); on power restore the arm holds, then re-seats slowly (ARM-INT 6.2). Open to M5 (owner decision 2026-12-21): 24 V DC buffer ~0.5 F + mains-fail input that starts the Cat 1 stop (calc B2), decided at M5 from IT-11 sag and hold-up data; no buffer in rev 1. [MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/), [MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/)", 2, 7, "ARM-INT, ELC-PWR"),
    ("M-12", "motion", "wafer leaves the fork paddle in transit on paddle vacuum loss: the paddle tilts above the friction angle (twin bound 30 deg with a wafer), so the wafer slides off on most losses", "wafer broken or dropped into a station; shards (S-02); station contamination",
     "vacuum hose or fitting leak, pump trip, valve fault, power loss during a transit", 3, 4, 3,
     "paddle vacuum sensing <= 50 ms (ARM-WEE-R03) + stop along the path (SW-ORC); Isaac Sim P4 (PR #112 @ 2a3ac21, docs/software/isaac-sim-rl-training.md 'Vacuum loss: the physics envelope'): the best response (level at the 60 deg/s joint cap after 50 ms) saves the wafer on only 23 % / 33 % / 47 % / 64 % of the tilt-speed map for mu_s 0.12 / 0.175 / 0.25 / 0.35. Planned: a robust paddle vacuum supply (later revision)", 4, 2, "ARM-WEE, SW-ORC, ARM-INT"),
    # ---- heat
    ("T-01", "heat", "hotplate thermal runaway (SSR fails shorted, PT100 open)", "fire, severe burn",
     "control-path failure", 9, 4, 5, "SF-08 independent comparator + thermal cutoff per heater (DR-10)", 2, 1, "ELC-IOB, CUR-HOT"),
    ("T-02", "heat", "touching a hotplate (150-200 C) with doors open", "burn",
     "service right after a run", 6, 5, 6,
     "SF-02 heaters off on door open; plate temperature always shown on SW-UI; ISO 7010 W017 labels; CUR-HOT-R04 cool-down", 3, 3, "CUR-HOT, SW-UI"),
    ("T-03", "heat", "printed parts near a heater soften or ignite", "fire, part failure",
     "PLA/PETG too close to a hot surface", 7, 3, 6, "DR-06 >= 30 mm or PEEK standoffs; CUR-HOT-R08 housing <= 50 C; SF-08", 1, 4, "CUR-HOT"),
    ("T-04", "heat", "hot wafer picked by the arm", "end-effector damage, dropped wafer",
     "pick before cool-down", 3, 4, 4, "CUR-HOT-R04 <= 60 C before pick, recipe precondition", 2, 2, "CUR-HOT, SW-ORC"),
    ("T-05", "heat", "PGMEA vapour from the S1813 soft bake released over the hotplate (115-117 C plate)", "flash fire under the lid; burns",
     "resist solvent evaporates in a closed lid without purge (PRC-RCP Q16)", 9, 3, 5,
     "soft bake runs lid closed + purge 1 l/min (3 % LEL without purge, ADR-0021 H7; CUR-HOT-R03, CUR-HOT calcs F2-F4); plate <= 157.7 C and 215 C cutoff vs PGMEA AIT 315 C (SAF-HAZ-R10); heater rail drops with WET PERMIT, so no bake without extraction (ICD-09 9.9)", 1, 2, "CUR-HOT, PRC-RCP"),
    # ---- chemicals
    ("C-01", "chemical", "etchant splash to eyes while loading a bottle", "eye damage",
     "pot still pressurised; open bottle handling", 8, 4, 7,
     "sealed bottles with closed caps; pot vented before door unlock (SF-03, SF-12); waist-height wet-side door; face shield (ppe.md)", 2, 5, "WET-BNC, FRM-ENC"),
    ("C-02", "chemical", "line burst sprays etchant", "skin/eye burns",
     "over-pressure, tube attack", 8, 3, 6,
     "<= 0.5 bar + relief (SF-12); lines inside the wet sub-enclosure; DR-05 materials", 2, 3, "WET-BNC"),
    ("C-03", "chemical", "oxidiser (CAN/HNO3) mixes with solvent waste", "exotherm, fire, NOx",
     "shared drain, wrong bottle", 9, 4, 8,
     "R08: separate drain outlets per stream, separate containment compartments, keyed connectors per stream, labels", 1, 5, "WET-BNC, WET-EXH"),
    ("C-04", "chemical", "iodide etch meets oxidiser in the drain", "iodine release",
     "diverter in wrong position", 6, 3, 6, "diverter position sensing; DI rinse between chemistries; separate outlets", 2, 3, "WET-BNC"),
    ("C-05", "chemical", "solvent vapour inhaled during processing", "headache, dizziness (H336)",
     "no extraction", 4, 4, 6, "extraction 120 m3/h, face velocity >= 0.4 m/s, SF-05", 2, 2, "WET-EXH"),
    ("C-06", "chemical", "bottle or line leak", "corrosion, exposure",
     "fitting failure", 6, 4, 5, "containment >= 110 % per stream (calc 2); SF-06 leak sensors", 3, 1, "WET-EXH"),
    ("C-07", "chemical", "waste bottle overflow", "spill into containment",
     "bottle not emptied", 5, 5, 5, "SF-07 level inhibit; containment", 2, 2, "WET-EXH, SW-ORC"),
    ("C-08", "chemical", "skin contact with Cr etch while cleaning the bowl", "chemical burn",
     "residue in bowl", 7, 4, 6, "automatic DI rinse of bowl before door unlock; SOP + PPE", 2, 4, "WET-BNC, SW-ORC"),
    ("C-09", "chemical", "skin sensitisation from H20E epoxy", "allergic dermatitis",
     "repeated skin contact", 5, 4, 8, "epoxy only in closed syringes in the dispense tool; nitrile gloves; SOP", 2, 8, "PRS-T3D"),
    ("C-13", "chemical", "H20E cure fumes (150 C, 10 min) escape into the cell or to the operator", "respiratory/skin irritation, sensitisation; residue on optics",
     "cure off-gassing; lid opened hot (PRC-RCP Q16)", 4, 5, 6,
     "cure under the closed CUR-HOT lid; clean step after every cure: 2 min at 150 C, lid open, purge 3 l/min (CUR-HOT-R09, design 6); cell extraction; pick only <= 60 C (CUR-HOT-R04)", 2, 3, "CUR-HOT, PRC-RCP"),
    ("C-14", "chemical", "under-rinsed wafer leaves WET carrying etchant (KI/I2, CAN/HNO3) to the fork, PRS and CUR", "corroded fork/PRS parts, iodine stains; skin contact when the wafer is handled",
     "rinse cut short or DI quality low (PRC-RCP Q16)", 5, 4, 7,
     "rinse end-point >= 1.2 MOhm cm for 5 s in the AQ drain (WET-BNC-R04, ELC-IOB HB5); DI < 5 MOhm cm at the nozzle refuses the wet steps (E_DI_QUALITY, WET-BNC-R20); N2/air knife dry at 3000 rpm before the lid opens", 2, 2, "WET-BNC, ELC-IOB, PRC-RCP"),
    ("C-10", "chemical", "iodine / NOx fumes escape into the cell", "corroded optics/encoders, inhalation",
     "sub-enclosure not under negative pressure", 4, 5, 6, "WET-EXH-R01 >= 5 Pa below cell; SF-05", 2, 3, "WET-EXH"),
    ("C-11", "chemical", "wrong chemical loaded on a line", "violent reaction, wrong etch",
     "look-alike bottles", 9, 3, 7, "keyed connectors per stream, colour code, labels, SOP S1 double check", 1, 5, "WET-BNC"),
    ("C-12", "chemical", "exposure while carrying waste out", "splash",
     "open bottle carried", 6, 4, 6, "capped bottles carried in a secondary carrier; small volumes", 3, 5, "WET-EXH"),
    # ---- fire / explosion
    ("F-01", "fire", "solvent vapour ignited in the wet zone after a spill", "fire / flash",
     "ignition source near vapour", 10, 3, 6,
     "R05 no ignition sources in wet zone; SF-05/SF-06 heaters off; dilution <= 25 % LEL (calc 3); brushless fan with the motor outside the vapour stream (WET-EXH-R02, adopted v1.1); spin motor/ESC outside the vapour space (WET-BNC-R08, adopted)", 1, 2, "WET-EXH, WET-BNC, ELC-PWR"),
    ("F-02", "fire", "electrical fire during an unattended run", "cell fire",
     "overload, loose terminal", 9, 3, 7, "fuse per rail and heater channel; listed PSUs; SF-13 heat/smoke detector on the MAIN relay (adopted, ELC-PWR-R03 v1.2)", 2, 2, "ELC-PWR"),
    ("F-03", "fire", "enclosure panels feed a fire (4 mm solid PC doors, 6 mm two-wall PC walls and top, FRM-ENC-R01)", "fire spread",
     "combustible polycarbonate; the thin walls of two-wall sheet ignite and spread flame more easily than solid sheet", 8, 2, 8,
     "PC grades with a UL 94 rating at the actual wall thickness, two-wall included (FRM-ENC to confirm, UNVERIFIED); flutes sealed; no heater within 30 mm of a panel (DR-06); SF-13 drops all rails", 1, 2, "FRM-ENC"),
    ("F-04", "fire", "solvent reaches a hot surface", "ignition",
     "spill or vapour on hotplate", 10, 2, 5, "cutoff >= 100 C below lowest AIT (calc 4; CUR-HOT-R01 cutoff 215 C, v1.2); SF-08", 1, 1, "CUR-HOT"),
    ("F-05", "fire", "oxidiser contacts combustible (wipes, PLA)", "fire",
     "wipe used on Cr etch put in bin", 8, 3, 7, "R08 segregation; DR-05 no printed wetted parts; SOP: rinse oxidiser wipes", 1, 5, "WET-BNC"),
    # ---- electrical
    ("E-01", "electrical", "shock from mains during service", "electrocution",
     "live terminals exposed", 10, 3, 7,
     "mains only inside the power enclosure, finger-safe (IP2X) covers; DR-10 <= 24 V outside; inlet switch lock-out; ET-01/ET-02", 1, 3, "ELC-PWR"),
    ("E-02", "electrical", "lost PE bond on a panel", "touch voltage on fault",
     "loose bonding strap", 10, 2, 8, "ET-01 PE continuity at M3, M5 and after service; bonding to deck and frame (ELC-PWR-R01)", 1, 4, "ELC-PWR, FRM-ENC"),
    ("E-03", "electrical", "short on a 24 V high-current rail", "burn, fire",
     "pinched cable", 7, 3, 5, "fuse / electronic breaker per rail; DR-12 cable routing", 2, 2, "ELC-PWR"),
    ("E-04", "electrical", "liquid drips into electronics under the deck", "short, fire",
     "leak under wet zone", 7, 3, 6, "no electronics below the wet zone; drip barrier; SF-06", 2, 2, "FRM-BAS, WET-EXH"),
    # ---- pressure / gas
    ("P-01", "pressure", "air hose blows off (5 bar(g) customer supply, ICD-07)", "eye injury",
     "unrated fitting or customer line", 5, 3, 5, "rated push-fit fittings; customer regulator and dryer at source (ICD-07, ADR-0017); lockable inlet shut-off; SOP S6 connect/isolate", 2, 4, "PGM-REQ ICD-07, FRM-BAS"),
    ("P-02", "pressure", "N2 purge displaces oxygen", "asphyxiation",
     "large leak in a closed room", 3, 2, 6, "low flow; cell extraction 120 m3/h to outdoors", 1, 6, "CUR-HOT"),
    ("P-03", "pressure", "stored pressure released during service (pressure pot, air header, chuck lines)", "chemical spray, eye injury, hose whip",
     "line or fitting opened without isolating the air supply", 7, 3, 6,
     "lockout/tagout: lockable inlet shut-off that vents the cell side (ICD-07 7.5) + SOP S6; pot normally-open vent on WET PERMIT (SF-12) and relief <= 0.7 bar (calc 7)", 1, 3, "FRM-BAS, WET-BNC, GTM-DOC"),
    # ---- sharps / handling
    ("S-01", "sharps", "diamond tip or probe needle punctures finger", "puncture",
     "hand tool change", 4, 5, 7, "tip guard caps on tools in rack; handle by tool body; SOP", 2, 5, "PRS-T1S, PRS-T2P"),
    ("S-02", "sharps", "cut by wafer shards", "laceration",
     "broken wafer clean-up", 4, 5, 5, "bowl + lid catch fragments; tweezers + sharps box; SOP S3", 3, 5, "WET-BNC"),
    ("S-03", "handling", "dropping the granite plate or the PRS station (<= 30 kg unit, 34.74 kg loaded) during assembly or a station swap", "foot/hand crush",
     "one-person lift", 7, 2, 7, "two-person lift (calc 8: >= 2 people at <= 23 kg each) in the build plan and SOP S7; safety shoes", 1, 7, "PRS-MFR, GTM-DOC"),
    ("S-04", "handling", "moving or lifting the complete cell (<= 170 kg, SYS-024)", "back injury, crushed feet",
     "cell lifted by hand with the stations in", 7, 3, 5,
     "SOP S7: stations out first, frame + enclosure (about 56 kg) by >= 3 people or on a lift table / pallet jack (calc 8); cell mass on the rating plate", 1, 5, "GTM-DOC, FRM-BAS"),
    ("S-05", "handling", "cell tips when the deck edge is loaded (feet inset 250 mm in X, FRM-BAS C9)", "crushed feet, cell damage",
     "leaning or placing a station on the deck overhang during service", 7, 2, 6,
     "tip load 1276 N with stations, 463 N without (FRM-BAS C9); SOP S7: no load on the overhang with stations out; doors keep people off the deck in use", 1, 5, "FRM-BAS, GTM-DOC"),
    # ---- software / operation
    ("SW-01", "software", "software dispenses with lid open", "chemical spray",
     "code bug", 7, 4, 7, "WET PERMIT hardware chain (adopted, ELC-PWR-R03) includes the lid switch (SF-04) - independent of software", 1, 1, "ELC-PWR, SW-ORC"),
    ("SW-02", "software", "orchestrator crash with heater on", "overheat",
     "software hang", 7, 4, 6, "SF-10 watchdog; SF-08 hardware cutoff", 1, 1, "FW-IO"),
    ("SW-03", "software", "remote LAN user starts motion while someone is in the cell", "struck/pinched",
     "remote access", 7, 3, 7, "door open removes motion power whatever software does (SF-02); login (SW-UI-R03)", 1, 1, "SW-UI, ELC-PWR"),
    ("SW-04", "software", "development mode misused: arm runs fast with a door open, or chemistry runs during it", "struck/pinched; chemical exposure",
     "mode selected in software only; operator leaves the key in", 7, 3, 5,
     "SF-14 (ADR-0019): mode needs the hardware key switch, arm <= 250 mm/s, hold-to-run enabling button (release = stop), WET PERMIT opened in hardware, every use logged", 1, 2, "ELC-PWR, ARM-INT, SW-UI"),
    ("U-01", "operation", "unattended overnight run, nobody responds to an alarm", "fire grows",
     "SYS-010/011 unattended mode", 9, 4, 7, "SF-13 (adopted) + any alarm drops all rails; remote notification; no unattended chemistry before the M5 safety sign-off; M4 runs with an operator present (plan 10.2, owner decision 37)", 2, 2, "SW-ORC, ELC-PWR"),
    ("U-02", "operation", "kit customer miswires an interlock", "any of the above unprotected",
     "assembly by a non-designer", 9, 4, 7, "commissioning test IT-01..IT-14 mandatory; SW-ORC refuses chemistry until a commissioning record exists", 2, 3, "SW-ORC, GTM-DOC"),
]


def rpn(s, o, d):
    return s * o * d


def klass(s, o, d):
    r = rpn(s, o, d)
    if r >= 100 or (s >= 9 and o >= 3):
        return "HIGH"
    if r >= 50 or s >= 7:
        return "medium"
    return "low"


def main() -> None:
    header = ["ID", "Area", "Hazard / failure mode", "Effect", "Cause", "S", "O", "D", "RPN", "Class",
              "Design mitigation", "O'", "D'", "RPN'", "Class'", "Owner"]
    table = []
    for (i, area, item, eff, cause, s, o, d, mit, o2, d2, owner) in ROWS:
        table.append([i, area, item, eff, cause, s, o, d, rpn(s, o, d), klass(s, o, d), mit, o2, d2,
                      rpn(s, o2, d2), klass(s, o2, d2), owner])
    with open(DESIGN / "fmea.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(table)
    pre = sum(1 for r in table if r[9] == "HIGH")
    post = [r[0] for r in table if r[14] == "HIGH"]
    lines = [
        "# Cell FMEA (SAF-HAZ-R01, R06)",
        "",
        "Generated by `calcs/fmea_build.py` (edit ratings there, rerun). Same data as `fmea.csv`.",
        "Method: IEC 60812-style FMEA at cell level; severity is unchanged by mitigation (S' = S),",
        "occurrence and detection are re-rated after the design mitigation.",
        "",
        "**Scales.** S: 10 fatal without warning · 9 fatal/irreversible · 8 permanent injury (eye, 3rd-degree burn) ·",
        "7 serious reversible · 6 needs medical treatment · 5 first aid + major damage · 4 first aid · 3 major damage only ·",
        "2 minor damage · 1 none. O: 1 never in cell life · 2 once in cell life · 3 once in a few years · 4 yearly ·",
        "5 quarterly · 6 monthly · 7 weekly · 8 daily · 9 every run · 10 continuous. D: 1 hardware interlock detects and acts ·",
        "2 automatic detection + alarm · 3 software detection · 4 routine check · 5–6 operator inspection · 7–8 operator",
        "unlikely to notice · 9–10 undetectable.",
        "",
        "**Class rule (SAF-HAZ-R06):** HIGH = RPN ≥ 100, or S ≥ 9 with O ≥ 3. medium = RPN ≥ 50 or S ≥ 7. Else low.",
        "Every HIGH row must carry a design mitigation (SF-xx, a design rule, or a requirement on a hardware unit) and",
        "drop below HIGH after it.",
        "",
        f"**Summary:** {len(table)} rows; {pre} HIGH before mitigation; "
        f"{len(post)} HIGH after mitigation{(' (' + ', '.join(post) + ')') if post else ''}.",
        "Ratings are engineering judgement at design stage (no field data yet); they are re-rated at M3 and M5 with",
        "test results and the build as made.",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for r in table:
        lines.append("| " + " | ".join(str(c) for c in r) + " |")
    lines += [
        "",
        "## Residual risks (accepted at the 03-review, 2026-12-14, by the Project Manager under owner delegation)",
        "* Accepted once owner decision 36 (arm Cat 1 stop, guard locking, development mode; ADR-0019), SF-13 (heat/smoke",
        "  detector on the ELC-PWR MAIN relay) and the CUR-HOT 215 C cutoff were in: all three are now plan requirements",
        "  (SYS-016, ELC-PWR-R03, FRM-ENC-R02, CUR-HOT-R01). WET PERMIT, the brushless fan outside the vapour stream and",
        "  WET-BNC-R07/R08 were adopted in plan v1.1. No mitigation in this table is still 'proposed'.",
        "* If an owning unit fails to implement one of them, these rows return to HIGH: M-01/M-03 (SF-11, Cat 1), F-02 and",
        "  U-01 (SF-13), F-01 (fan/ESC placement), F-04 (215 C cutoff), SW-04 (SF-14 key switch).",
        "* M-03 keeps a residual: the brakeless arm still falls if its 24 V supply fails outright; guard locking and the",
        "  rest pose keep hands out of the fall zone.",
        "* M-11 (power loss during arm motion, [MCORE-243](https://plane.raybello.com/voltpak/browse/MCORE-243/)): the ELC-PWR delayed arm output (<= 0.5 s) and the Cat 1 ramp",
        "  cover a safety-relay trip with the controller powered (ramp 175/300 ms vs K5 >= 403 ms). A mains drop or a PS1",
        "  failure leaves <= 40 ms of drive power, so the arm falls or coasts from wherever it is; the cradle sag analysis",
        "  covers the final 15 mm only. Residual open to M5 (owner decision 2026-12-21): the buffer is decided at M5 from the IT-11 sag and hold-up data (00-program/gates/M5.md); no buffer in the rev-1 BOM ([MCORE-244](https://plane.raybello.com/voltpak/browse/MCORE-244/) calc B2).",
        "* M-12 (wafer off the paddle on vacuum loss): residual until the robust paddle vacuum supply; damage only.",
        "* C-09 (epoxy sensitisation), S-01/S-02 (sharps) and S-03/S-04/S-05 (handling) rely mainly on PPE and SOPs;",
        "  design reduces exposure only.",
        "* F-01 relies on R05 (no ignition sources in the wet zone) being met by the WET-EXH, WET-BNC and FRM-BAS layouts",
        "  (FRM-BAS-R16 keeps electronics out from under the WET zone).",
    ]
    (DESIGN / "fmea.md").write_text("\n".join(lines) + "\n")
    print(f"{len(table)} rows, {pre} HIGH before, {len(post)} HIGH after: {post}")


if __name__ == "__main__":
    main()
