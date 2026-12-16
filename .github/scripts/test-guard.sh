#!/usr/bin/env bash
# test-guard.sh <base> <head>
#
# CI guard: block PRs that weaken existing tests between <base> and <head>.
# Fails (exit 1) when an existing test file loses or changes lines, is
# deleted or renamed, gains a skip/todo marker, or when anything under
# tests/acceptance/ changes at all. Pure additions to tests and new test
# files pass. Set ALLOW_TEST_CHANGES=1 to override (the test-guard
# workflow sets it when the PR carries the allow-test-changes label).
set -u

if [ "${ALLOW_TEST_CHANGES:-}" = "1" ]; then
  exit 0
fi

BASE=${1:?usage: test-guard.sh <base> <head>}
HEAD=${2:-HEAD}

# Same patterns as the harness test-file-guard hook.
TEST_RE='(^|/)(tests?|__tests__)/|\.(test|spec)\.[A-Za-z0-9]+$|(^|/)test_[^/]+\.py$|_test\.(py|go)$|(^|/)conftest\.py$'
ACCEPT_RE='(^|/)tests/acceptance/'
SKIP_RE='\.skip\(|\bxit\(|\bxdescribe\(|\bxtest\(|\.todo\(|pytest\.mark\.skip|pytest\.skip\(|unittest\.skip|@Ignore\b|t\.Skip\('

fail=0
report() { echo "test-guard: $1: $2"; fail=1; }

count_skips() {
  printf '%s\n' "$1" | grep -Ec "$SKIP_RE" || true
}

check_modified() {
  path=$1
  diff=$(git --no-pager diff --no-color "$BASE" "$HEAD" -- "$path")
  if printf '%s\n' "$diff" | grep -q '^Binary files'; then
    report "$path" "existing test file changed (binary diff)"
    return
  fi
  added=$(printf '%s\n' "$diff" | grep '^+' | grep -v '^+++' || true)
  removed=$(printf '%s\n' "$diff" | grep '^-' | grep -v '^---' || true)
  if [ -n "$removed" ]; then
    report "$path" "existing test lines lost or changed (only pure additions are allowed)"
    return
  fi
  if [ "$(count_skips "$added")" -gt "$(count_skips "$removed")" ]; then
    report "$path" "adds a skip/todo marker to an existing test"
  fi
}

for ref in "$BASE" "$HEAD"; do
  if ! git rev-parse --verify -q "${ref}^{commit}" >/dev/null 2>&1; then
    echo "test-guard: cannot resolve ref: $ref" >&2
    exit 1
  fi
done

while IFS=$'\t' read -r status p1 p2; do
  code=${status%%[0-9]*}
  case "$code" in
    R|C)
      if printf '%s\n%s\n' "$p1" "$p2" | grep -Eq "$ACCEPT_RE"; then
        report "$p1 -> $p2" "changes under tests/acceptance/ are forbidden"
      elif printf '%s' "$p1" | grep -Eq "$TEST_RE"; then
        report "$p1" "existing test file renamed to $p2"
      fi
      ;;
    *)
      if printf '%s' "$p1" | grep -Eq "$ACCEPT_RE"; then
        report "$p1" "changes under tests/acceptance/ are forbidden"
      elif [ "$code" = "D" ]; then
        if printf '%s' "$p1" | grep -Eq "$TEST_RE"; then
          report "$p1" "existing test file deleted"
        fi
      elif [ "$code" = "M" ] || [ "$code" = "T" ]; then
        if printf '%s' "$p1" | grep -Eq "$TEST_RE"; then
          check_modified "$p1"
        fi
      fi
      ;;
  esac
done < <(git --no-pager diff --name-status -M --no-color "$BASE" "$HEAD")

exit "$fail"
