# Getting started

Choose the result you need. Each walkthrough can be completed without moving hardware.

## Lab team · Check site readiness

1. Open [site requirements](../manuals/site-requirements.md). Mark the proposed cell position on the [deck plan](../overview/cell-layout.md) and list the required utilities beside the available connections.
2. Compare [protective equipment](../manuals/safety-ppe.md) and [safety procedures](../manuals/safety-sops.md) with your lab inventory. Assign someone to resolve each gap.
3. Read the [safety architecture](safety.md). Find the corresponding interlock tests in the [integration gate](../program/gates/M3.md) and flag missing evidence.

**Expected result** — a site checklist with open facilities and safety items, owners and evidence links. Physical operation requires separate approval.

## Builder · Trace a part to its build record

1. Find the stand in the [frame and enclosure group](../wiki/platform/frame-enclosure/index.md). Check its stage before using any build files.
2. Compare the [stand design](../wiki/platform/frame-enclosure/FRM-STD/design.md) with the [stand build guide](../manuals/cell-stand-build-guide.md). Match the stock list to the cutting diagrams and mark the pieces for each sheet.
3. Open the [build log](../wiki/platform/frame-enclosure/FRM-STD/build.md) and check which steps have recorded results. List any unresolved measurements before planning a cut.

**Expected result** — a stock and drawing list tied to a specific design and a clear record of what remains unverified.

## Contributor · Trace a simulated wafer

1. Follow [simulation setup](../manuals/software/simulation-setup.md). Connect the operator app and wait for **Live** in the status bar.
2. Select the [smoke recipe](../recipes/e2e-smoke.md) in simulation and follow [the run walkthrough](../manuals/software/run-a-recipe.md). Compare the first transfer with the activity tree.
3. Locate the completed run in the read-out. Trace the step through the [orchestrator](orchestrator.md) and compare its recorded destination with the recipe.

**Expected result** — the unit reaches **Complete** and the run record shows the wafer returning to the cassette. If the stream stays stale, check the WebSocket troubleshooting table in simulation setup.
