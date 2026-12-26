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

Follow the [publishing pipeline](publishing.md) to diagnose stale assets or a missed sync.

## Check generated pages

Run `bash tools/doc_overviews.sh` in the shared CAD environment after a stand STEP, unit registry or ICD-06 link change. Commit the stand PNG and controller SVG under `docs/generated/`. The cell-render workflow repeats this step.

Keep each numbered segment in [the wafer walkthrough](wafer.md) in the form **Front.** followed by a code span containing the station IDs separated by ` → `. The site assembler compares the complete route and segment order with TV-1. Preserve the historical MV table when updating evidence. Its current counts come from unit stages.

After a strict build with TypeDoc, serve `build/site` on loopback port 8765 and run `node tools/docs_browser.cjs` with the operator app’s Playwright Chromium installed. Stop the server afterwards. The docs-site job checks module names in search and opens every Mermaid diagram by keyboard at phone width.

The [manual index](../manuals/index.md) checks Plane on trusted main builds. A stale row means the last source commit is absent from the stamped commit’s history. Check plane-docs-sync and rerun the site after sync. Offline builds show unchecked copies.

The weekly docs-links workflow requests public HTTPS Markdown destinations with GET and an Accept header. It waits at least two seconds between requests and retries unresolved destinations after a minute. It skips query strings, private hosts, contact links and repository services.

- **Dead** means both passes returned HTTP 404, HTTP 410 or explicit DNS NXDOMAIN. Review the source lines in the unit’s GitHub issue and close it after correcting or confirming the links.
- **Unverifiable** links appear only in the Actions job summary. These include known bot-blocking retailers, redirects, access denials, throttling, server errors, timeouts and connection failures. Inspect these manually before changing a reference. A successful retry clears the result.

To reproduce the audit, set `GITHUB_STEP_SUMMARY` to a fresh file and run `python3 tools/audit_links.py` with authenticated GitHub CLI access. The command creates or updates live issues. The DNS check uses `dig` when available. Run `python3 -m pytest tools/tests/test_audit_links.py` for offline checks.
