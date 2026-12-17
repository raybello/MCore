# SW-UI · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-17 | agent | **Dry-run request streamlining & cache metadata** ([MCORE-256](https://plane.raybello.com/voltpak/browse/MCORE-256/)): parallelized `GET /recipes/<name>` and `POST /plan` in `openRecipe` (skipping redundant recipe fetch when already loaded), added `PlanCacheInfo` and `forceRecompute` (`force_recompute`) support to `OrcApi`, `store`, and `GuidedPanel` (`PlanChip` displays `· cached` and `data-cache="hit"|"miss"`, Shift+click forces recompute) | None | `02-design/app/src/types/api.ts`, `src/lib/api.ts`, `src/state/store.ts`, `src/components/GuidedPanel.tsx` |
