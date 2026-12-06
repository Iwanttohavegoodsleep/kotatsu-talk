#!/usr/bin/env bash
# Wait until something happens on a pull request, then print what and exit.
# Run it in the background right after pushing (and after your own reply comment); it
# wakes the agent on: a new comment or review, a check finishing (pass or fail, including
# the grok-review status), or the PR being merged or closed. While checks are only
# starting or running, it keeps waiting.
# Usage: scripts/watch_pr.sh <PR number> [seconds between checks, default 120]
set -euo pipefail
pr=$1; every=${2:-120}

# One line: state, head SHA, comment count, review count, check results.
# A check run has .conclusion ("" while running, then SUCCESS/FAILURE...) and .status;
# a commit status (grok-review) has only .state (PENDING/SUCCESS/FAILURE).
snap() {
  gh pr view "$pr" --json state,comments,reviews,statusCheckRollup,headRefOid \
    -q '[.state, .headRefOid, (.comments|length), (.reviews|length),
         ([.statusCheckRollup[]? | ((.name // .context) + "=" +
            (if (.conclusion // "") != "" then .conclusion
             elif .state then .state else (.status // "?") end))] | join(","))] | @tsv'
}

fails=0
until start=$(snap); do
  fails=$((fails + 1)); [ "$fails" -ge 5 ] && { echo "gh keeps failing for PR #$pr (auth? PR number?)"; exit 1; }
  sleep 10
done
echo "watching PR #$pr: $start"
IFS=$'\t' read -r _ _ c0 r0 _ <<<"$start"

while sleep "$every"; do
  if ! now=$(snap); then
    fails=$((fails + 1))
    [ "$fails" -ge 5 ] && { echo "gh failed 5 times in a row for PR #$pr (auth? rate limit?)"; exit 1; }
    continue
  fi
  fails=0
  [ "$now" = "$start" ] && continue
  IFS=$'\t' read -r state _ comments reviews checks <<<"$now"
  # Only checks moved, and some are still running: keep waiting for them to finish.
  if [ "$state" = OPEN ] && [ "$comments" = "$c0" ] && [ "$reviews" = "$r0" ] \
     && grep -qE '=(IN_PROGRESS|QUEUED|PENDING|WAITING|REQUESTED|EXPECTED)(,|$)' <<<"$checks"; then
    start=$now; continue
  fi
  echo "PR #$pr changed: state=$state comments=$comments reviews=$reviews"
  echo "checks: $checks"
  if [ "$comments" != "$c0" ]; then
    gh pr view "$pr" --json comments -q ".comments[$c0:][] | \"--- comment by \(.author.login):\n\(.body)\"" | head -c 12000
  fi
  if [ "$reviews" != "$r0" ]; then
    gh pr view "$pr" --json reviews -q ".reviews[$r0:][] | \"--- review by \(.author.login) (\(.state)):\n\(.body)\"" | head -c 6000
  fi
  exit 0
done
