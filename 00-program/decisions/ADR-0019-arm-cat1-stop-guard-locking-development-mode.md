# ADR-0019 · Arm Cat 1 stop, front-door guard locking, and a key-switched development mode

* Status: accepted (owner decision 36, 2026-12-14, SAF-HAZ design review) — changes SYS-016
* Date: 2026-12-14
* Plane: [MCORE-60](https://plane.raybello.com/voltpak/browse/MCORE-60/) (SAF-HAZ), [MCORE-63](https://plane.raybello.com/voltpak/browse/MCORE-63/) (PGM-RSK)
* Related: SYS-016, ADR-0014 (safety in hardware), ADR-0015 (reBot B601-DM), ELC-PWR-R03/R04, FRM-ENC-R02,
  ARM-INT-R05, SAF-HAZ `02-design/interlocks.md` (SF-01, SF-02, SF-11, SF-14), FMEA M-01…M-03

## Context
SYS-016 asked for a Cat 0 stop (immediate removal of power) on every motor. The reBot B601-DM arm has no holding
brakes: Seeed's product page, wiki and BOM (`DM4310(V4) ×4, DM4340P(V4) ×3`) and Damiao's 2025 catalogue and
DM-J4340P-2EC manual list no brake or brake variant
([Seeed](https://www.seeedstudio.com/reBot-Arm-B601-DM-Bundle.html),
[BOM](https://github.com/Seeed-Projects/reBot-DevArm/blob/main/hardware/reBot_B601_DM/readme.md),
[DM-J4340P-2EC manual](https://f.foxtech.com/manual/DM-J4340P-2EC.pdf)); a static load is held by motor torque only
(Seeed performance test: 1.5 kg at full reach held 3 min before the joint-2 motor's over-temperature protection,
[test report](https://github.com/Seeed-Projects/reBot-DevArm/blob/main/hardware/reBot_B601_DM/performance_testing/Performance_Testing.md)).
The closest thing Seeed documents to a safe stop is a software slow return to a rest pose before disabling
([wiki](https://wiki.seeedstudio.com/rebot_b601_dm_getting_started/)). A Cat 0 stop of the arm therefore lets it fall
onto whatever is under it, including a hand that just opened a door (FMEA M-03). Development (teaching, tool-rack and
dock tuning) also needs the arm to move with a door open, which SYS-016 did not allow at all.

## Decision
1. **The arm alone gets a Cat 1 stop** (IEC 60204-1 stop category 1): on e-stop or a door request the arm is brought
   to a controlled stop / park pose by its own drives, then its power is removed by a delayed safety output of the
   ELC-PWR relay. Every other motor (stages, spin ESCs) and every heater stays Cat 0.
2. **Guard locking:** the front doors stay locked until the arm is parked and its power is off (SF-11). Opening a door
   is a request; the lock releases only on the hardware "arm power off" state.
3. **Development mode** lets the arm run with a front door open, under all of these conditions:
   * selected in the desktop software (SW-UI) **and** enabled only by a **hardware key switch** in the safety chain;
     software alone can never enter it;
   * arm TCP speed **≤ 250 mm/s** (ISO 10218-1 reduced speed; enforced by ARM-INT limits and checked by IT-14);
   * a **hold-to-run enabling button** (3-position enabling device) in the operator's hand; release = stop;
   * **every use logged** (who, when, key on/off, duration; SYS-019 record);
   * the **WET PERMIT is never available** in development mode: the key switch opens the WET PERMIT chain in hardware,
     so no chemistry, pot pressure or wet spin can run (ADR-0014: safety in hardware, not software).
4. SYS-016 is reworded accordingly (plan.md v1.2 change log row 12; `00-program/requirements/system-requirements.md`).

## Consequences
* ELC-PWR-R03 gains a delayed (Cat 1) arm output, the guard-lock release logic, the key-switch input and the SF-13
  heat/smoke input; FRM-ENC-R02 gains guard-locking switches on the front doors; ARM-INT implements the park and the
  250 mm/s limit; SW-UI provides the mode selection, the hold-to-run feedback and the log. SAF-HAZ adds SF-14 and IT-14.
* A Cat 1 stop is slower than Cat 0: the park time (≤ 5 s allocated, UNVERIFIED until IT-11) is added to the door
  unlock time, not to the SYS-016 100 ms motion/heater budget, which still applies to all Cat 0 axes and heaters.
* Residual risk: the arm still falls if its 24 V supply fails outright (no brake). The mechanical rest pose and the
  guard locking keep hands out of the fall zone in normal operation; the FMEA keeps M-03 as a medium residual risk.
* Supersedes nothing; relaxes SYS-016's "Cat 0 on motor power" for the arm only, which is why it is an ADR.
