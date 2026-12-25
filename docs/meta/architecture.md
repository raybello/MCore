# System architecture

MCore turns a metal-coated wafer into a tested circuit. The arm moves the wafer between stations. At the precision station the tool stays fixed while the stages position the wafer against a microscope reference. This separates transfer accuracy from feature placement.

## Where commands run

Follow a request from the operator machine. The cell PC owns the run even when a browser displays its progress. RBPC runs separate physics experiments.

```mermaid
flowchart TD
    subgraph Operator machine
      UI[SW-UI · desktop or browser]
    end
    subgraph Cell PC
      API[SW-ORC API] --> Engine[Recipe engine]
      Engine <--> Twin[Collision twin]
      Engine --> Drivers[Device drivers]
      Engine --> Record[Run database and images]
    end
    UI -->|REST commands| API
    API -->|WebSocket updates| UI
    Drivers --> Devices[Arm and station controllers]
    Drivers --> Sim[Simulated devices]
    CAD[CAD and layout] --> Twin
    CAD --> Physics[RBPC · Isaac Sim and Isaac Lab]
```

## Deployment boundaries

- **Operator machine.** The desktop shell and browser share the API. A session can observe state while another holds the control lock. See [network and control ownership](../manuals/software/architecture.md).
- **Cell PC.** The [orchestrator](orchestrator.md) loads recipes, tracks devices and writes run records. The collision twin checks planned motion against the layout. The [hardware safety chain](safety.md) can remove power independently.
- **Stations.** The arm has its own driver. Motion boards speak G-code and the I/O board returns readbacks over JSON lines. Locate each assembly on the [station map](../wiki/map.md).
- **RBPC.** The [Isaac workflow](../manuals/software/isaac-sim-rl.md) converts geometry for physics and camera experiments. Its results inform development outside the live control path. See the [simulation decision](../program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md).

Follow a [wafer through TV-1](wafer.md), or compare the deployment with the [cell PC setup guide](../manuals/software/cell-pc-setup.md). The mechanical split comes from the [program plan, sections 1 and 3](https://github.com/raybello/MCore/blob/main/plan.md).
