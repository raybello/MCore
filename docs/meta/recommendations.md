# Documentation recommendations

These priorities come from a review of all eight sections. S means a focused page or template edit, M a tooling or workflow change and L work across teams. The last column indicates whether the change affects training documentation or its evidence.

| Priority and section | Problem | Proposed change | Effort | Owner | RL training |
| --- | --- | --- | --- | --- | --- |
| 1 · Program | The MV evidence table includes a dated count of units still in requirements. | Keep the dated evidence and generate a separate current count from the registry next to it. | M | Program | No |
| 2 · Simulation and RL | Experiment charts can outlive the configuration that produced them. | **Done (PR MCORE-266):** `p4_report.py` writes run ID, source commit, twin hashes, and scenario on each report; superseded Isaac experiments are linked from [Design decisions](../simulation/framework/decisions.md#superseded-isaac-experiments). | S | RL maintainers | Yes |
| 3 · Software | The architecture inventory describes Isaac phases as planned while training reports already show later experiments. | **Done (PR MCORE-266):** `mcore-rl docs generate` renders live Isaac phase status from `mcore_isaac_rl.manifest.PHASE_ROADMAP` and evidence files into [Software architecture](../manuals/software/architecture.md#12-isaac-sim-rl-phase-status). | M | SW-ORC | Yes |
| 4 · Operations | A reader tracking a stopped run must move between the run guide and interlock manual. | Add a read-only troubleshooting walkthrough from a simulated refusal to the matching interlock record and escalation point. | M | Safety and SW-UI | No |
| 5 · Stations | FRM-STD has no visual on its unit landing page despite the stand manual’s cutting diagrams. | Generate an assembly overview from the stand design and link it to the existing cutting plan. | M | Frame team | No |
| 6 · Stations | The FW-MOT and FW-IO unit indexes lack a visual of the controller boundary. | Generate a board-to-firmware map from the device registry and protocol references. | M | Firmware | No |
| 7 · Recipes | Process steps appear in both recipe tables and narrative walkthroughs. | Check the walkthrough’s segment names and station order against TV-1 YAML in CI. | M | Process and SW-ORC | No |
| 8 · Reference | Repeated function and type names are hard to distinguish in search. | Prefix TypeDoc page titles with their module and test representative search queries. | S | SW-UI | No |
| 9 · Home | The unit registry is a long table on phones. | Add a stage filter and a link to each filtered result while retaining the full static table. | M | Docs | No |
| 10 · Program | Requirement targets and verified results are several clicks apart. | Generate a requirement-to-evidence matrix linked to verification records and gate decisions. | L | Program and unit owners | Yes |
| 11 · Simulation and RL | A new reader can confuse a smoke run, physics validation and training. | **Done (PR MCORE-266):** Added the [framework prerequisites matrix](../simulation/framework/machine-setup.md#framework-prerequisites-matrix) with host, runtime, expected artifacts, wall time, and links to the first successful runs. | S | RL maintainers | Yes |
| 12 · Operations | The manual index repeats software guide navigation without showing the last successful sync. | Compare source commits with Plane build stamps and display stale or missing copies. | M | Docs infrastructure | Yes |
| 13 · Reference | The HTML checker cannot detect a Mermaid runtime error or cropped diagram. | Exercise the viewer, keyboard and narrow-screen layout for every diagram in browser CI. | M | Docs | Yes |
| 14 · All sections | External URLs can drift after a successful local build. | Run a rate-limited scheduled audit and route persistent failures to source owners. | M | Infrastructure | No |
