#!/bin/sh
# usage: ./run.sh script.py [args]  (shared venv, SW-ORC package, nice/background, TMPDIR in .work)
ROOT=$(cd "$(dirname "$0")/../../../.." && pwd)
export TMPDIR="$ROOT/.work/tmp" PYTHONPATH="$ROOT/platform/software/units/orchestrator/02-design/orc:$(dirname "$0")" MCORE_ROOT="$ROOT"
cd "$(dirname "$0")" && exec nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python "$@"
