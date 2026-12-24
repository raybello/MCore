#!/usr/bin/env bash
# Visuals of the runbook "Run a test vehicle or e2e recipe" (docs/software/run-a-recipe.md), MCORE-261. Everything is
# taken from the live app driving a simulated SW-ORC, and from the run SW-ORC recorded; nothing is drawn by hand.
#   docs/software/tools/runbook_visuals.sh            # all three cases (e2e-smoke, TV-1 slot 1, TV-1 slots 1-2)
#   docs/software/tools/runbook_visuals.sh "TV-1 slot 1"   # one case (Playwright -g filter)
# Needs: the operator app built (pnpm build), Playwright Chromium; SW-ORC importable by $MCORE_ORC_PY (default python3)
# with matplotlib and Pillow. Writes docs/software/img/runbook/rb-0*.png and rb-05-playback.gif, rb-06-clearance.png.
# Screenshots come from the TV-1 slot 1 case; the clearance chart from every case that ran.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
APP="$ROOT/platform/software/units/operator-ui/02-design/app"
PY="${MCORE_ORC_PY:-python3}"
FILTER="${1:-}"
rm -f "$ROOT"/.work/runbook-perf-*.json
cd "$APP"
RUNBOOK_VISUALS=1 MCORE_ORC_PY="$PY" pnpm exec playwright test --project=recipes --no-deps ${FILTER:+-g "$FILTER"}
"$PY" "$ROOT/docs/software/tools/runbook_charts.py" --frames "$ROOT/.work/runbook-frames" \
  --perf "$ROOT/.work" --out "$ROOT/docs/software/img/runbook"
