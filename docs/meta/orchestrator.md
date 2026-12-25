# Inside SW-ORC

A recipe describes work. The orchestrator decides when a step can run, asks a driver to perform it and records what the device reported. Follow a transfer through the [orchestrator design](../wiki/platform/software/SW-ORC/design.md).

```mermaid
flowchart TD
    API[API · role and control lock] --> Engine[Engine · PackML state]
    Schedule[Recipe and scheduler] --> Engine
    Engine --> Plan[Plan action and check twin]
    Plan --> Check{Interlocks and readbacks valid?}
    Check -->|Yes| Driver[Device driver]
    Check -->|No| Fault[Refuse action and report reason]
    Driver -->|Observed state| Model[Wafer, station and tool model]
    Model --> Engine
    Driver --> Record[Run record]
    Fault --> Record
```

## From command to result

1. **Accept the request.** The [API](../reference/sw-orc/api.md) checks the session and control lock. The recipe loader validates the step list. The scheduler coordinates access to shared stations.
2. **Track the run.** The [engine](../reference/sw-orc/engine.md) owns the PackML state. Starting and Execute describe the cell. A wafer can still be on a busy hotplate while the arm serves another station. Compare the [PackML model](../assets/generated/diagrams/platform/software/units/orchestrator/02-design/img/packml_state_model.svg) with the [individual state machines](../assets/generated/diagrams/platform/software/units/orchestrator/02-design/img/cell_state_machines.svg).
3. **Plan the handoff.** Actions resolve poses and the twin checks swept geometry. Interlocks use device readbacks. A path can be collision-free while the destination is still occupied.
4. **Observe the outcome.** The driver translates the request into the board or arm protocol. Follow the exchanges below. The [recorder](../reference/sw-orc/record.md) stores run data in SQLite for the report and timeline.

![One wafer handoff from the orchestrator design](../assets/generated/diagrams/platform/software/units/orchestrator/02-design/img/wafer_sequence.svg)

## Why simulation can run faster

The engine uses the same clock interface in both modes. RealClock waits for wall time. SimClock advances when all registered actors are asleep, stepping the simulators together. Station processes sleep independently so a bake can overlap an arm transfer. Compare the [simulation walkthrough](../manuals/software/simulation-setup.md) with the [TV-1 sequence](wafer.md).
