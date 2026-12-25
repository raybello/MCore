# Contributing to the docs

Start with the source that owns the information. Edit unit stage Markdown, Plane manual sources, Python docstrings or TypeScript JSDoc in place. For generated reports, edit the generator and rerun it. The build replaces everything in `build/mkdocs`.

## Add a guide

Use this template. Front matter is optional. Keep the title and heading consistent, and start with what the reader can accomplish.

```markdown
---
title: Inspect a simulated run
description: Find the first failed step and its recorded inputs.
---

# Inspect a simulated run

Use the run record to locate the first failed step.

## Before you start

Identify the run and recipe version.

!!! note "Simulation only"
    A successful simulation does not authorize hardware operation.

## Check the result

Compare the recorded step with the recipe.

Continue to [Simulation and RL](index.md).
```

Register a new section in `tools/build_docs.py` where it assembles `SUMMARY.md`. Give each page one navigation entry and use four spaces per level. Link to Markdown files relative to the current source. Keep the landing page first.

For the RL training framework, put pages under `docs/simulation/framework/` with an `index.md`. Add ordered title and path pairs under `extra.simulation_nav` in `mkdocs.yml`, grouped beneath **RL training framework**. Paths start at the assembled root, for example `simulation/framework/index.md`. Use the same pattern for Isaac Sim decisions. Keep existing Isaac guides in the software manual registry.

## Draw a flow

Use a fenced Mermaid block. Prefer short labels and top-to-bottom flow for long sequences. Include a sentence explaining what to follow. For Plane software guides follow the diagram marker and regeneration procedure in the software guide tooling as well.

````markdown
The planner checks a proposed move before execution.

```mermaid
flowchart TD
    Plan[Propose move] --> Check{Clear?}
    Check -->|Yes| Execute
    Check -->|No| Stop
```
````

## Show a result

Use a generated SVG for a static diagram with a committed generator. The cell-render workflow runs `python3 tools/docs_diagrams.py` to export the electronics, process and orchestrator figures from their unit plotting scripts. For CAD, motion and recipe paths, update the live source and run `tools/generate_doc_visuals.py` per AGENTS.md. Never add a screenshot of a diagram or third-party UI.

```markdown
![Gripper position at the wafer handoff](img/handoff.gif)
```

Write meaningful alt text that also works as a caption. The site adds captions and a zoom viewer automatically. Avoid wrapping images in links. Check the enlarged view on a phone and in both themes. Use the close button or Escape to return.

## Verify locally

Install the docs requirements and SW-UI dependencies as in the docs-site workflow. Run from the repository root.

```sh
python3 tools/build_docs.py
mkdocs build --strict
python3 tools/check_docs.py
```

See [documentation recommendations](recommendations.md) for upcoming work.

## How changes reach readers

Pull requests build a preview. A push to main publishes Pages and syncs the registered manuals.

```mermaid
flowchart TD
    Inputs[CAD, placements and recipes] --> Render[cell-render]
    Render --> Assets[Generated visuals]
    Assets --> Build[Assemble Markdown and API docs]
    Sources[Unit docs and guides] --> Build
    Build --> Check[Strict build and link checks]
    Check --> Preview[PR preview]
    Check -->|main| Pages[GitHub Pages]
    Sources -->|main| Sync[Plane sync]
```
