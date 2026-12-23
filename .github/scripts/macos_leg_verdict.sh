#!/usr/bin/env bash
# Verdict for a CI leg on a GitHub-hosted runner that can fail to start (MCORE-261).
#
# GitHub's hosted macOS arm64 pool sometimes never hands a job to a runner. GitHub then cancels the job itself after
# 15 minutes (900 s) with 0 steps run and the annotation "The job was not acquired by Runner of type hosted even
# after multiple attempts" (seen 15 times on code-units / twin-native (macos-latest), PRs #114-#120). No workflow
# setting changes that window: timeout-minutes only counts once a runner has the job.
#
# code-units.yml therefore runs the macOS leg, retries it once only when the first attempt never started, and calls
# this script to give one clear result:
#   pass  the leg ran and passed (first attempt or retry)
#   fail  the leg ran and failed: a real test failure
#   fail  the leg never ran on either attempt: GitHub capacity, said so plainly with GitHub's own annotation
#
# Inputs (environment): FIRST and RETRY = needs.<job>.result (success | failure | cancelled | abandoned | skipped;
# 'abandoned' is what a job GitHub gave no runner reports);
# FIRST_RAN = "true" when the first attempt ran its first step; JOB_PREFIX = start of the job names to look up;
# GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID, GITHUB_RUN_ATTEMPT (actions: read, checks: read).
set -euo pipefail

summary="${GITHUB_STEP_SUMMARY:-/dev/stdout}"
{
  echo "### ${JOB_PREFIX}: verdict"
  echo
  echo "| job | conclusion | steps run | GitHub annotations |"
  echo "|---|---|---|---|"
} >> "$summary"

not_acquired=0
jobs=$(gh api --paginate "repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/attempts/$GITHUB_RUN_ATTEMPT/jobs" \
  --jq ".jobs[] | select(.name | startswith(\"$JOB_PREFIX\")) | select(.name | test(\"verdict\") | not)
        | [.id, .name, (.conclusion // .status), (.steps | length)] | @tsv")
while IFS=$'\t' read -r id name concl steps; do
  [ -n "${id:-}" ] || continue
  notes=$(gh api "repos/$GITHUB_REPOSITORY/check-runs/$id/annotations" --jq '[.[].message] | join(" / ")' || echo "")
  case "$notes" in *"not acquired by Runner"*) not_acquired=$((not_acquired + 1)) ;; esac
  echo "| $name | $concl | $steps | ${notes:--} |" >> "$summary"
done <<< "$jobs"
echo >> "$summary"

say() { echo "$2" >> "$summary"; echo "::$1::$2"; }

if [ "$FIRST" = success ]; then
  say notice "Passed on the first attempt."
elif [ "$FIRST" = failure ]; then
  say error "The tests failed on the first attempt (it ran; see its log). This is a real failure."
  exit 1
elif [ "$FIRST_RAN" = true ]; then
  say error "The first attempt started and was then cancelled (timeout-minutes or a manual cancel), so it was not retried."
  exit 1
elif [ "$RETRY" = success ]; then
  say warning "GitHub did not start the first attempt (${not_acquired} not-acquired annotation(s)); the retry ran and passed."
elif [ "$RETRY" = failure ]; then
  say error "GitHub did not start the first attempt; the retry ran and the tests failed. This is a real failure."
  exit 1
else
  say error "Did not run: GitHub did not give the job a hosted runner on either attempt (first ${FIRST}, retry ${RETRY}; ${not_acquired} job(s) with GitHub's 'not acquired by Runner of type hosted' annotation). This is GitHub-hosted runner capacity, not a test result. Re-run the failed jobs; do not merge a change to the twin checker or SW-ORC without a green run."
  exit 1
fi
