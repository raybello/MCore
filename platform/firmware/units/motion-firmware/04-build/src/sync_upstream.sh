#!/usr/bin/env bash
# FW-MOT (MCORE-52) re-sync the vendored upstream firmware to a newer upstream commit (fork-plan.md section 4).
# Usage: ./sync_upstream.sh <upstream-sha>
# Replaces vendor/MotionControllerRP and vendor/LICENSE-upstream with the upstream tree at <sha>, rewrites the
# manifest, and checks that firmware/patches/ still apply and every env builds. Review the upstream diff for G-code
# behaviour changes (FW-MOT-R01, ICD-06) and log the sync in UPSTREAM.md; the result goes in its own PR
# "[MCORE-52] FW-MOT · upstream sync <sha>". Nothing is ever pushed to the upstream repository.
set -euo pipefail
sha="${1:?usage: sync_upstream.sh <upstream-sha>}"
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone --quiet --filter=blob:none --no-checkout https://github.com/0x23/MicroManipulatorStepper.git "$tmp/up"
git -C "$tmp/up" checkout --quiet "$sha"
old="$(grep -m1 -o 'Commit | `[0-9a-f]*`' "$here/UPSTREAM.md" | grep -o '[0-9a-f]\{7,\}')"
echo "upstream $old -> $(git -C "$tmp/up" rev-parse HEAD)"
git -C "$tmp/up" diff --stat "$old" "$sha" -- firmware/MotionControllerRP LICENSE || true

rm -rf "$here/vendor/MotionControllerRP"
cp -R "$tmp/up/firmware/MotionControllerRP" "$here/vendor/MotionControllerRP"
cp "$tmp/up/LICENSE" "$here/vendor/LICENSE-upstream"
python3 "$here/upstream_manifest.py" --write

cd "$here/firmware"
rm -rf .pio/gen
pio test -e native
pio run -e pico -e mcb_a -e mcb_b
echo "Now update the Commit/date rows and the sync log in UPSTREAM.md."
