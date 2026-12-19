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
