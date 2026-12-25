# Software

Trace a command from the console through the recipe engine, then compare the planned motion with the run record.

<div class="grid cards" markdown>

- **[Inside SW-ORC](orchestrator.md)**

    Follow one command through the engine.

- **[Deployment](architecture.md)**

    Locate the console, cell PC and simulation hosts.

</div>

```mermaid
flowchart TD
    UI[SW-UI] -->|Request run| API[SW-ORC API]
    API --> Engine[Recipe engine]
    Engine <-->|Validate path| Twin[Collision twin]
    Engine --> Devices[Device drivers]
    Devices -->|Camera frames| Vision[SW-VIS]
    Vision --> Engine
    Engine -->|Status and results| UI
```

| Task | Entry point |
| --- | --- |
| Understand control ownership and the twin | [Architecture](../manuals/software/architecture.md) |
| Inspect device handling | [SW-ORC design](../wiki/platform/software/SW-ORC/design.md) |
| Follow an operator action | [SW-UI design](../wiki/platform/software/SW-UI/design.md) |
| Review measurement logic | [SW-VIS design](../wiki/platform/software/SW-VIS/design.md) |
| Try a simulated recipe | [Simulation and RL](../simulation/index.md) |
| Look up functions and types | [API reference](../reference/index.md) |
