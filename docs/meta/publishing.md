# How documentation reaches readers

The website and Plane use the same repository sources. Each publishing job reads a particular commit. A later visual refresh can therefore be newer than the site you are viewing.

```mermaid
flowchart TD
    CAD[Placements, CAD and recipes] --> Cell[cell-render]
    Results[Committed experiment summaries] --> Cell
    Scene[Isaac scene and scripts] --> GPU[isaac-rl-visuals on RBPC]
    GPU --> Dedupe[Compare outputs and discard noise]
    Dedupe --> Repo[Repository assets]
    Cell --> Repo
    Repo --> Site[docs-site]
    Guides[Guides and manuals] --> Site
    Site --> Check[Strict build and HTML checks]
    Check --> Preview[PR preview]
    Check -->|main| Pages[GitHub Pages]
    Guides --> Plane[plane-docs-sync]
    Plane --> Wiki[Plane manuals]
```

## What produces each image

- [cell-render](https://github.com/raybello/MCore/blob/main/.github/workflows/cell-render.yml) assembles the cell, draws station and unit views, follows recipe trajectories and exports design figures as SVG. Its CPU report step reads committed experiment summaries. Pull requests produce review artifacts. Only a push to main can write refreshed assets back to main.
- [isaac-rl-visuals](https://github.com/raybello/MCore/blob/main/.github/workflows/isaac-rl-visuals.yml) uses the RBPC GPU on selected main changes or manual dispatch. It waits for training to release the GPU. [The comparison script](https://github.com/raybello/MCore/blob/main/tools/visuals_dedupe.py) discards insignificant changes before committing to the triggering branch. Check the [runner guide](../manuals/rbpc-actions-runner.md) if the job cannot start.

## Where to investigate a stale page

1. **Check the source commit.** Compare the asset on the branch with the latest generator run. A preview uses the checked-out assets. A separate render job can finish later.
2. **Check Pages.** [docs-site](https://github.com/raybello/MCore/blob/main/.github/workflows/docs-site.yml) assembles Markdown, TypeDoc and Python reference pages. It runs a strict build and checks local links and anchors. Review the PR artifact or the main deployment for that commit.
3. **Check Plane separately.** [plane-docs-sync](https://github.com/raybello/MCore/blob/main/.github/workflows/plane-docs-sync.yml) refreshes guide captures when applicable and publishes the registered guides and manuals. Compare the page’s build stamp with the last relevant source change. Correct the Markdown or rerun the workflow instead of editing the published copy.

Return to [Contributing to the docs](contributing.md) for the local checks.
