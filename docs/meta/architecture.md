# How the cell works

MCore is a desktop cell designed to turn a metal-coated silicon wafer into a tested circuit. The arm transports wafers and tools. At the precision station, a microscope tracks the wafer while stages position it under a fixed tool.

## System context

Follow a request from the operator to the cell. The twin checks planned motion. Hardware interlocks remain a separate safety boundary.

```mermaid
flowchart TD
    Operator --> UI[SW-UI · operator console]
    UI <-->|Commands and status| ORC[SW-ORC · recipe engine]
    ORC <-->|Check motion| Twin[Collision twin]
    ORC <-->|Measure features| Vision[SW-VIS · vision]
    ORC --> Drivers[Device drivers]
    Drivers --> Sim[Simulated devices]
    Drivers --> Cell[Physical stations]
    Interlocks[Hardware interlocks] --> Cell
    ORC --> Record[Run record and images]
```

Read the [software architecture](../manuals/software/architecture.md) for control ownership, device protocols and data flow. Inspect [cell placement](../overview/cell-layout.md) for the mechanical frame.

## Safety model

The software checks interlock readbacks before commands. The hardware safety chain acts independently. Review the [interlock design](../manuals/safety-interlocks.md), [PPE](../manuals/safety-ppe.md) and [safety procedures](../manuals/safety-sops.md) before planning physical work.

!!! warning "Check release status"
    A simulated run does not establish hardware readiness. Check the applicable [program gates](../program/index.md) and the unit’s review and verification evidence.
