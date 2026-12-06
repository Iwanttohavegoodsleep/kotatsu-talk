#!/usr/bin/env bash
# Wait until something happens on a pull request, then print what and exit.
# Run it in the background right after pushing; it wakes the agent on: a new comment
# or review, a CI result (pass or fail), or the PR being merged or closed.
# Usage: scripts/watch_pr.sh <PR number> [seconds between checks, default 120]
set -euo pipefail
pr=$1; every=${2:-120}
snap() {
  gh pr view "$pr" --json state,comments,reviews,statusCheckRollup,headRefOid \
    -q '[.state, .headRefOid, (.comments|length), (.reviews|length),
         ([.statusCheckRollup[]? | (.conclusion // .status)] | join(","))] | @tsv'
}
start=$(snap)
echo "watching PR #$pr: $start"
while sleep "$every"; do
  now=$(snap) || continue   # network hiccup: try again next round
  [ "$now" = "$start" ] && continue
  IFS=$'\t' read -r state _ comments reviews checks <<<"$now"
  echo "PR #$pr changed: state=$state comments=$comments reviews=$reviews checks=$checks"
  case "$checks" in *IN_PROGRESS*|*QUEUED*|*PENDING*) [ "$state" = OPEN ] && { start=$now; continue; } ;; esac
  if [ "$comments" != "$(cut -f3 <<<"$start")" ]; then
    gh pr view "$pr" --json comments -q '.comments[-1] | "latest comment by \(.author.login):\n\(.body)"' | head -c 6000
  fi
  exit 0
done
