#!/bin/sh
# The verification gate: runs every check, prints PASS / FAIL per check and
# "== done: ALL GREEN ==" or "== done: FAILURES PRESENT ==".  Commit only on
# ALL GREEN.  Usage: ./check.sh
#
# A check PASSES only if ALL of these hold:
#   1. the step exits 0 (a crash / traceback / missing file is a FAIL),
#   2. every expected "<marker> VERIFIED" line is present in its output,
#   3. the output contains no "DIVERGED" and no "Traceback".
# (A run that crashed before printing any verdict must never read as PASS.)
# Add a check: a tool that prints "[name] VERIFIED" / "[name] DIVERGED" and
# exits non-zero on failure, then one `check` line below.
set -u
set -f   # no globbing: markers like [boot] must stay literal
cd "$(dirname "$0")"
FAIL=0
OUT=$(mktemp)
trap 'rm -f "$OUT"' EXIT
say() { printf '%s\n' "$*"; }
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python

# check LABEL "MARKER..." CMD [ARGS...]
check() {
  label=$1; markers=$2; shift 2
  "$@" > "$OUT" 2>&1
  rc=$?
  why=""
  [ "$rc" -eq 0 ] || why="$why exit=$rc"
  for m in $markers; do
    grep -qF "$m VERIFIED" "$OUT" || why="$why missing:'$m VERIFIED'"
  done
  grep -qE 'DIVERGED|Traceback' "$OUT" && why="$why DIVERGED/Traceback-in-output"
  if [ -z "$why" ]; then
    say "PASS: $label"
  else
    say "FAIL: $label --$why"; FAIL=1
    sed -n '1,12p' "$OUT"
    say "  ... verdict/error lines:"
    grep -E 'VERIFIED|DIVERGED|Traceback|Error' "$OUT" | grep -v 'Errors: 0' | tail -8
  fi
}

check "[paths] no absolute machine paths" "[paths]" $PY tools/check_paths.py
check "[unzxp] the LZ decoder = the packer" "[unzxp]" $PY tools/test_unzxp.py
check "[asmdocs] a page for every source, every routine in it" "[asmdocs]" $PY tools/check_asmdocs.py
check "every Python tool compiles" "" $PY -m compileall -q tools
if [ "$FAIL" -eq 0 ]; then say "== done: ALL GREEN =="; else say "== done: FAILURES PRESENT =="; fi
exit $FAIL
