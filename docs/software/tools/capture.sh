#!/usr/bin/env bash
# Start a simulated SW-ORC with the web build, capture the guide screenshots and app measurements, stop the server.
#   docs/software/tools/capture.sh [extra capture_guide.mjs args]
# Needs: the operator app built (pnpm build) with Playwright Chromium and Electron installed; SW-ORC importable by
# $MCORE_ORC_PY (default python3). Writes docs/software/img/screens/*.png and docs/software/measure/results/app.json.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
APP="$ROOT/platform/software/units/operator-ui/02-design/app"
ORC="$ROOT/platform/software/units/orchestrator/02-design/orc"
PY="${MCORE_ORC_PY:-python3}"
PORT="${MCORE_CAPTURE_PORT:-8792}"
WORK="${TMPDIR:-/tmp}/mcore-capture-$$"
mkdir -p "$WORK/data"
PW="$("$PY" -c 'import secrets; print(secrets.token_hex(12))')"
MEASURE="${MCORE_CAPTURE_MEASURE:-$ROOT/docs/software/measure/results/app.json}"
export PYTHONPATH="$ORC${PYTHONPATH:+:$PYTHONPATH}"
"$PY" -c "import sys, pathlib; from mcore_orc.auth import Auth; Auth.write_user(pathlib.Path(sys.argv[1]) / 'users.yaml', 'op', sys.argv[2], 'operator')" "$WORK/data" "$PW"
SAMPLE=()
if [ -n "${MCORE_CAPTURE_SAMPLE:-}" ]; then   # sample the server's CPU and memory (system-requirements.md)
  SAMPLE=(python3 "$ROOT/docs/software/measure/sample_proc.py" --out "$MCORE_CAPTURE_SAMPLE.json" --series "$MCORE_CAPTURE_SAMPLE.csv" --)
fi
T0=$(date +%s)
${SAMPLE[@]+"${SAMPLE[@]}"} "$PY" -m mcore_orc.cli serve --sim --host 127.0.0.1 --port "$PORT" --speed 1 --data "$WORK/data" --ui-dir "$APP/out" > "$WORK/orc.log" 2>&1 &
ORC_PID=$!
cleanup() {
  local rc=$?
  pkill -TERM -P "$ORC_PID" 2>/dev/null || true; kill "$ORC_PID" 2>/dev/null || true; sleep 2
  pkill -KILL -f "mcore_orc.cli serve --sim --host 127.0.0.1 --port $PORT" 2>/dev/null || true; kill -9 "$ORC_PID" 2>/dev/null || true
  if [ "$rc" -ne 0 ] && [ -f "$WORK/orc.log" ]; then
    echo "--- tail of SW-ORC log ($WORK/orc.log) ---" >&2
    tail -n 40 "$WORK/orc.log" >&2 || true
  fi
  echo "SW-ORC log: $WORK/orc.log"
}
trap cleanup EXIT
HEALTHY=0
for _ in $(seq 1 600); do
  if curl -sf "http://127.0.0.1:$PORT/api/v1/health" > /dev/null; then
    HEALTHY=1
    break
  fi
  kill -0 "$ORC_PID" 2>/dev/null || { cat "$WORK/orc.log"; exit 1; }
  sleep 1
done
if [ "$HEALTHY" -ne 1 ]; then
  echo "SW-ORC did not become healthy within 600 s" >&2
  tail -n 60 "$WORK/orc.log" >&2 || true
  exit 1
fi
echo "SW-ORC /health after $(( $(date +%s) - T0 )) s"
MCORE_CAPTURE_PASSWORD="$PW" node "$ROOT/docs/software/tools/capture_guide.mjs" --cell "http://127.0.0.1:$PORT" --user op \
  --out "$ROOT/docs/software/img/screens" --measure "$MEASURE" --ws-py "$PY" "$@"
