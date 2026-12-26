#!/usr/bin/env bash
# Visuals of the user guide "Build a recipe or sequence" (docs/software/recipe-builder.md), MCORE-261. Everything is
# taken from the live app driving a simulated SW-ORC by the Playwright project `builder`; nothing is drawn by hand.
#   docs/software/tools/builder_visuals.sh
# Needs: the operator app built (pnpm build), Playwright Chromium; SW-ORC importable by $MCORE_ORC_PY (default python3)
# with Pillow. Writes docs/software/img/builder/builder-0*.png and builder-flow.gif.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
APP="$ROOT/platform/software/units/operator-ui/02-design/app"
PY="${MCORE_ORC_PY:-python3}"
cd "$APP"
BUILDER_VISUALS=1 MCORE_E2E_CELLS=none MCORE_ORC_PY="$PY" pnpm exec playwright test --project=builder --no-deps
"$PY" -c "
import sys; sys.path.insert(0, '$ROOT/docs/software/tools')
from pathlib import Path
from runbook_charts import gif
n = gif(Path('$ROOT/.work/builder-frames'), Path('$ROOT/docs/software/img/builder/builder-flow.gif'), width=1100, ms=350)
print(f'builder-flow.gif: {n} frames')
"
