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
     "SF-02 coded door switches PL d (magnet cannot defeat); SF-11 guard locking (proposed)", 2, 1, "FRM-ENC, ELC-PWR"),
    ("M-02", "motion", "arm pinches fingers at tool rack / dock during manual teach with doors open", "crushed finger",
     "teach mode at full speed", 6, 4, 6,
     "teach only with hold-to-run enable on SW-UI and arm speed <= 250 mm/s (ISO 10218-1 reduced speed, clause UNVERIFIED)", 2, 3, "ARM-INT, SW-UI"),
    ("M-03", "motion", "arm falls when power is removed (Cat 0) - B601-DM joints have no brakes (UNVERIFIED)", "struck/pinched hand; tool and wafer damage",
     "e-stop or door trip removes arm power", 6, 6, 7,
     "SF-11 controlled park before door unlock; arm Cat 1 stop for e-stop (proposed ADR); mechanical rest pose", 2, 2, "ARM-INT, ELC-PWR"),
    ("M-04", "motion", "coarse/fine stage pinch at PRS", "minor pinch",
     "hand under bridge while stages move", 4, 3, 5, "SF-02 removes motion power on door open", 2, 1, "PRS-CXY"),
    ("M-05", "motion", "finger contact with spin chuck (up to 6000 rpm)", "laceration / fracture",
     "lid opened while rotor still turning", 7, 4, 6, "SF-04 lid locked until 0 rpm and spin power off", 1, 1, "CTS-SPN, WET-BNC"),
    ("M-06", "motion", "wafer breaks or leaves chuck at speed", "eye injury from fragments",
     "vacuum loss, cracked wafer", 8, 4, 8,
     "SF-09 vacuum interlock in ESC enable; bowl + locked lid (SF-04); polycarbonate enclosure as second barrier", 2, 2, "CTS-SPN, WET-BNC"),
    ("M-07", "motion", "unexpected restart after a trip is reset", "struck/pinched",
     "auto-resume when door closes", 6, 3, 6,
     "manual reset outside the hazard zone (ELC-PWR-R03); SW-ORC-R04 requires operator resume", 1, 2, "ELC-PWR, SW-ORC"),
    ("M-08", "motion", "arm drops wafer or tool", "shards, tool damage",
     "missed hand-off", 3, 5, 3, "DR-03 lead-ins, ICD-03 seats; vision check", 3, 3, "ARM-WEE"),
    # ---- heat
    ("T-01", "heat", "hotplate thermal runaway (SSR fails shorted, PT100 open)", "fire, severe burn",
     "control-path failure", 9, 4, 5, "SF-08 independent comparator + thermal cutoff per heater (DR-10)", 2, 1, "ELC-IOB, CTS-HOT, CUR-HOT"),
    ("T-02", "heat", "touching a hotplate (150-200 C) with doors open", "burn",
     "service right after a run", 6, 5, 6,
     "SF-02 heaters off on door open; plate temperature always shown on SW-UI; ISO 7010 W017 labels; CUR-HOT-R04 cool-down", 3, 3, "CTS-HOT, CUR-HOT, SW-UI"),
    ("T-03", "heat", "printed parts near a heater soften or ignite", "fire, part failure",
     "PLA/PETG too close to a hot surface", 7, 3, 6, "DR-06 >= 30 mm or PEEK standoffs; CTS-HOT-R05 housing <= 50 C; SF-08", 1, 4, "CTS-HOT, CUR-HOT"),
    ("T-04", "heat", "hot wafer picked by the arm", "end-effector damage, dropped wafer",
     "pick before cool-down", 3, 4, 4, "CUR-HOT-R04 <= 60 C before pick, recipe precondition", 2, 2, "CUR-HOT, SW-ORC"),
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
    ("C-10", "chemical", "iodine / NOx fumes escape into the cell", "corroded optics/encoders, inhalation",
     "sub-enclosure not under negative pressure", 4, 5, 6, "WET-EXH-R01 >= 5 Pa below cell; SF-05", 2, 3, "WET-EXH"),
    ("C-11", "chemical", "wrong chemical loaded on a line", "violent reaction, wrong etch",
     "look-alike bottles", 9, 3, 7, "keyed connectors per stream, colour code, labels, SOP S1 double check", 1, 5, "WET-BNC"),
    ("C-12", "chemical", "exposure while carrying waste out", "splash",
     "open bottle carried", 6, 4, 6, "capped bottles carried in a secondary carrier; small volumes", 3, 5, "WET-EXH"),
    # ---- fire / explosion
    ("F-01", "fire", "solvent vapour ignited in the wet zone after a spill", "fire / flash",
     "ignition source near vapour", 10, 3, 6,
     "R05 no ignition sources in wet zone; SF-05/SF-06 heaters off; dilution <= 25 % LEL (calc 3); EC fan motor out of airstream (open question 5)", 1, 2, "WET-EXH, ELC-PWR"),
    ("F-02", "fire", "electrical fire during an unattended run", "cell fire",
     "overload, loose terminal", 9, 3, 7, "fuse per rail and heater channel; listed PSUs; SF-13 heat/smoke detector (proposed)", 2, 2, "ELC-PWR"),
    ("F-03", "fire", "enclosure panels feed a fire", "fire spread",
     "combustible polycarbonate", 8, 2, 8, "PC sheet with a UL 94 rating (FRM-ENC to confirm, UNVERIFIED); SF-13", 1, 2, "FRM-ENC"),
    ("F-04", "fire", "solvent reaches a hot surface", "ignition",
     "spill or vapour on hotplate", 10, 2, 5, "cutoff >= 100 C below lowest AIT (calc 4, CUR-HOT cutoff 215 C proposed); SF-08", 1, 1, "CTS-HOT, CUR-HOT"),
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
    ("P-01", "pressure", "air hose blows off (4 bar)", "eye injury",
     "unrated fitting", 5, 3, 5, "rated push-fit fittings, regulator at source (ICD-07)", 2, 4, "PGM-REQ ICD-07"),
    ("P-02", "pressure", "N2 purge displaces oxygen", "asphyxiation",
     "large leak in a closed room", 3, 2, 6, "low flow; cell extraction 120 m3/h to outdoors", 1, 6, "CUR-HOT"),
    # ---- sharps / handling
    ("S-01", "sharps", "diamond tip or probe needle punctures finger", "puncture",
     "hand tool change", 4, 5, 7, "tip guard caps on tools in rack; handle by tool body; SOP", 2, 5, "PRS-T1S, PRS-T2P"),
    ("S-02", "sharps", "cut by wafer shards", "laceration",
     "broken wafer clean-up", 4, 5, 5, "bowl + lid catch fragments; tweezers + sharps box; SOP S3", 3, 5, "WET-BNC"),
    ("S-03", "handling", "dropping the granite plate during assembly", "foot/hand crush",
     "one-person lift", 7, 2, 7, "two-person lift in build plan; cell mass <= 90 kg (FRM-BAS-R04)", 1, 7, "PRS-MFR"),
    # ---- software / operation
    ("SW-01", "software", "software dispenses with lid open", "chemical spray",
     "code bug", 7, 4, 7, "WET PERMIT hardware chain includes lid switch (SF-04) - independent of software", 1, 1, "ELC-PWR, SW-ORC"),
    ("SW-02", "software", "orchestrator crash with heater on", "overheat",
     "software hang", 7, 4, 6, "SF-10 watchdog; SF-08 hardware cutoff", 1, 1, "FW-IO"),
    ("SW-03", "software", "remote LAN user starts motion while someone is in the cell", "struck/pinched",
     "remote access", 7, 3, 7, "door open removes motion power whatever software does (SF-02); login (SW-UI-R03)", 1, 1, "SW-UI, ELC-PWR"),
    ("U-01", "operation", "unattended overnight run, nobody responds to an alarm", "fire grows",
     "SYS-010/011 unattended mode", 9, 4, 7, "SF-13 + any alarm drops all rails; remote notification; no unattended chemistry before M5 sign-off", 2, 2, "SW-ORC, ELC-PWR"),
    ("U-02", "operation", "kit customer miswires an interlock", "any of the above unprotected",
     "assembly by a non-designer", 9, 4, 7, "commissioning test IT-01..IT-13 mandatory; SW-ORC refuses chemistry until a commissioning record exists", 2, 3, "SW-ORC, GTM-DOC"),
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
        "## Residual risks the owner accepts (or not) at 03-review",
        "* Rows whose mitigation is marked *proposed* (SF-11, SF-13, Cat 1 arm stop, EC fan) are only valid if the",
        "  owning units adopt them; otherwise M-03, F-02, U-01 and F-01 return to HIGH.",
        "* C-09 (epoxy sensitisation) and S-01/S-02 (sharps) rely mainly on PPE and SOPs; design reduces exposure only.",
        "* F-01 relies on R05 (no ignition sources in the wet zone) being met by WET-EXH and FRM-BAS layouts.",
    ]
    (DESIGN / "fmea.md").write_text("\n".join(lines) + "\n")
    print(f"{len(table)} rows, {pre} HIGH before, {len(post)} HIGH after: {post}")


if __name__ == "__main__":
    main()
