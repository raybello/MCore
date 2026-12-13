# ADR-0014 · One cell PC with USB device controllers; safety in hardware, not software

* Status: accepted (owner, 2026-12-13, MCORE-92) — records plan 3.3, ELC-PWR-R03/R04, FW-IO-R04, FW-MOT-R05
* Date: 2026-12-13
* Plane: MCORE-63
* Related: SYS-016, SW-ORC, ICD-06; risk R13

## Context
The cell has ~10 real-time devices (2 motion boards, IOB, TMB, arm, 3 cameras). Options: a PLC, a
real-time Linux host, or a non-real-time PC that only sequences microcontrollers which own their
real-time loops.

## Decision
* An N100-class mini PC running Ubuntu 24.04 and Python 3.12 is the only host. It sequences recipes
  and does vision; it never closes a servo or heater loop.
* Every real-time loop runs on a microcontroller: 30 kHz motion on RP2350 (ADR-0004), ≥ 2 kHz force
  loop (FW-MOT-R04), heater PID and spin control on the IOB.
* Links are USB (CDC G-code / JSON-lines, USB-CAN for the arm, USB3 for cameras) per ICD-06.
* **Safety never depends on software:** a dual-channel safety relay removes motor and heater power on
  e-stop, door open or loss of extraction in ≤ 100 ms (ELC-PWR-R03/R04); each heater has an
  independent comparator cut-off (DR-10, ELC-IOB-R02); devices go safe if the host is silent > 2 s
  (FW-IO-R04) and disable outputs ≤ 1 ms on the enable input (FW-MOT-R05).

## Consequences
* Cheap, simulator-friendly (SW-ORC-R01): agents can test the whole TV-1 flow without hardware.
* USB is the weak link: hubs, ground loops and EMI from motors/ESCs can drop devices. ELC-MCB-R04
  isolates USB on Rev B; the orchestrator must resume from the last completed step (SW-ORC-R04).
* The safety chain is part of the compliance case (SAF-HAZ-R04) and is verified at M3 and M5
  (SAF-HAZ-R03).
