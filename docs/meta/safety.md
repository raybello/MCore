# Safety architecture

The [power and safety design](../wiki/platform/electronics/ELC-PWR/design.md) separates the hardware controller that switches power from the software that checks readbacks. An operator command alone cannot energize a station.

## What removes power

This diagram summarizes the normal operating mode. The [wiring drawing](../assets/generated/diagrams/platform/electronics/units/power-safety/02-design/img/safety_wiring.svg) shows the full guard, reset and contact feedback logic.

```mermaid
flowchart TD
    Inputs[Emergency stops and guards] --> Controller[Safety controller]
    Controller --> Motion[SO1 · motion]
    Controller --> Arm[SO2 · delayed arm isolation]
    Motion --> Wet[SO3 · wet permit]
    Sensors[Airflow, leak and lid inputs] --> Wet
    Wet --> Heat[SO4 · heat]
    Motion --> Heat
    Motion -->|Auxiliary contacts| IO[Station I/O]
    IO -->|Readback| ORC[SW-ORC checks]
```

**Motion and arm.** SO1 opens the motion contactors and signals ARM STOP through the I/O board. The arm has a separate delayed power path so it can decelerate before isolation. Guard locking and the development-mode exception are specified in [ADR-0019](../program/decisions/ADR-0019-arm-cat1-stop-guard-locking-development-mode.md).

**Wet and heat.** Wet permission also depends on sustained airflow, leak inputs and lid state. Heat requires both motion and wet permission. The hotplate has a local cutoff. The [interlock manual](../manuals/safety-interlocks.md) describes the checks for each protective function.

## Read the timing budget

The [ELC-PWR calculations, section 4](../wiki/platform/electronics/ELC-PWR/design.md) estimate heater rail removal at 44 ms and motion rail decay below 2.4 V at 79 ms. The 20 ms ARM STOP signal budget is separate from the calculated 403–448 ms contactor opening interval.

![Calculated stop sequence for motion, heat and arm isolation](../assets/generated/diagrams/platform/electronics/units/power-safety/02-design/img/stop_timing.svg)

!!! warning "Design estimates"
    These figures depend on controller response and rail discharge assumptions. Check the [integration evidence](../program/gates/M3.md) and [safety procedures](../manuals/safety-sops.md) before physical work. Simulated timing cannot establish a safe stop.
