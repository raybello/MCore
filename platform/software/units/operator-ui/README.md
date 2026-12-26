# SW-UI · Operator UI

| | |
|---|---|
| Plane | [MCORE-57] |
| Release by gate | M5 |
| Kind | code |

Current stage: see `unit.yaml`. Lifecycle and rules: plan.md section 12.2 and AGENTS.md.
Work only in the folder of the current stage; later stage folders stay empty until `python3 tools/unit.py advance SW-UI`.

## Live camera stream ([MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/))

The camera inset (`src/components/Viewport.tsx`) opens SW-ORC `/ws/camera/{role}` and draws every frame on a canvas
(`src/lib/camstream.ts`: wire format, gray-to-RGBA, rolling fps and glass-to-UI latency). The inset shows
`<fps> fps · <latency> ms` and exposes `data-live`, `data-fps` and `data-latency-ms` for tests. If the socket gives
no frame it falls back to polling `GET /cameras/{role}/frame` at 2 Hz as before. With the Isaac Sim bridge running
(`docs/software/isaac-sim-rl.md`) the frames are rendered RTX images of cam-scope, cam-up and cam-spare.

## Recipe and sequence builder ([MCORE-261](https://plane.raybello.com/voltpak/browse/MCORE-261/))

The **Sequence editor** tab (`src/components/SequenceEditor.tsx`, logic in `src/lib/builder.ts`) builds recipes and
free sequences from React Flow nodes. It can:

* open a recipe from the cell or a file unchanged (canonical-equal export);
* save a recipe to the cell under a version (`POST /recipes`) and dry run it there (`POST /plan {recipe, version}`);
* run it in Production, or run a sequence in Manual.

It offers undo / redo, insert after the selection, move up / down, delete with the chain re-linked, connections
checked as they are drawn, and arguments checked against the action schema as you type. User guide:
[docs/software/recipe-builder.md](../../../../docs/software/recipe-builder.md).

Tests:

* unit: `tests/unit/builder.test.ts` (tv1 and e2e-smoke round trip, chain edits, connection rules, history);
* e2e: the Playwright project `builder` (`e2e/builder.spec.ts`) on its own simulated cell. It builds a sequence from
  scratch, rebuilds e2e-smoke node by node, saves it as 0.1.1, and checks that its plan and cycle time equal the
  built-in's. It also covers the TV-1 round trip, upload validation and the viewer role. Run it alone with
  `MCORE_E2E_CELLS=none pnpm exec playwright test --project=builder --no-deps` (no flow cells started).
