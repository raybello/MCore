## Plane item
<!-- Link the work item itself, not the project issue list. Title must also start with [MCORE-n].
Plane: [MCORE-n](https://plane.raybello.com/voltpak/browse/MCORE-n/) (UNIT) -->

## Unit and stage
<!-- e.g. PRS-FST · design -->

## What changed

## Visuals
<!-- Required for anything physical (AGENTS.md 6a): renders of new/changed parts and assemblies (before/after when a
design changes), GIF/MP4 for anything that moves. Embed from raw.githubusercontent.com at the commit sha.
Software/docs-only PRs: write "n/a (no physical change)". -->

## Docs
- [ ] Docs updated in this PR: READMEs, AGENTS.md, runbooks, MkDocs pages (`docs/software/*.md`), and Plane wiki pages reflect the changes made — or write "n/a (no process, tooling or design change)"

## Gate
- [ ] `python3 tools/gate_check.py` passes
- [ ] If a gate was passed: `GATE.md` filled and `tools/unit.py advance` run in this PR
- [ ] Plane item state updated
- [ ] No orders placed or approved; no human-only gate touched
