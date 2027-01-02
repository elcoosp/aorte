#!/usr/bin/env bash
# Campaign regression net: re-run the seeded differential campaign with fresh
# seeds, in a throwaway copy of the tree, and report whether every arm is
# still clean.
#
#   sh tools/campaign-net.sh [SEED]
#
# SEED seeds the new seeds (default: the epoch seconds, so two runs differ).
# One line per run is appended to bench/campaign-net.log in the working tree
# (never in the copy): UTC stamp, seed, arms, verdict.
#
# Verdicts: clean (every arm ran and passed), DIVERGENCE (a test failed),
# UNSURE (the runner refused or skipped work, so the run proved nothing).
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
SEED=${1:-$(date +%s)}
STAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/aorte-campaign-net.XXXXXX")
trap 'rm -rf "$WORK"' EXIT

export PATH="$HOME/.blood/bin:$PATH"

# A clean copy of the committed tree: the seeds are rewritten there, never in
# the working tree.
git -C "$ROOT" archive HEAD | tar -x -C "$WORK"

python3 - "$WORK" "$SEED" <<'PY'
import pathlib
import re
import sys

work = pathlib.Path(sys.argv[1])
seed = int(sys.argv[2])
subs = {
    "aorte/fast_tests.blood": [
        (r"0x5EEDC0DE20270101u64", f"{seed * 16 + 1}u64"),
        (r"0x5EEDC0DE20270102u64", f"{seed * 16 + 2}u64"),
        (r"0x5EEDC0DE20270103u64", f"{seed * 16 + 3}u64"),
        (r"0x5EEDC0DE20270104u64", f"{seed * 16 + 4}u64"),
        (r"0x5EEDC0DE20270105u64", f"{seed * 16 + 5}u64"),
        (r"0xA0E7E0000001u64", f"{seed * 16 + 6}u64"),
        (r"0xA0E7E0000002u64", f"{seed * 16 + 7}u64"),
        (r"0xA0E7E0000003u64", f"{seed * 16 + 8}u64"),
        (r"0xA0E7E0000004u64", f"{seed * 16 + 9}u64"),
        (r"0xA0E7E0000005u64", f"{seed * 16 + 10}u64"),
    ],
    "aorte/differential_tests.blood": [
        (r"0x5EEDC0DE20270106u64", f"{seed * 16 + 11}u64"),
        (r"6240187u64", f"{seed * 16 + 12}u64"),
    ],
}
for rel, pairs in subs.items():
    path = work / rel
    text = path.read_text()
    for pattern, repl in pairs:
        text, n = re.subn(pattern, repl, text, count=1)
        if n != 1:
            raise SystemExit(f"campaign-net: {rel}: {pattern} matched {n} time(s)")
    path.write_text(text)
PY

cd "$WORK"
ran=0
bad=0
unsure=0
for spec in "aorte/fast_tests.blood:campaign" "aorte/differential_tests.blood:seeded random"; do
    file=${spec%%:*}
    filter=${spec#*:}
    blood test "$file" -k "$filter" >"$WORK/out.log" 2>&1 || true
    state=$(python3 - "$WORK/out.log" <<'PY'
import re
import sys

text = open(sys.argv[1]).read()
lines = [l for l in text.splitlines() if "failed=" in l]
if not lines:
    print("unsure")
else:
    fields = dict(re.findall(r"(\w+)=(\d+)", lines[-1]))
    picked = int(fields.get("picked", 0))
    failed = int(fields.get("failed", 1))
    refused = int(fields.get("refused", 0))
    if picked == 0 or refused != 0:
        print("unsure")
    elif failed != 0:
        print("bad")
    else:
        print("ok")
PY
)
    case "$state" in
        ok) ran=$((ran + 1)) ;;
        bad) bad=$((bad + 1)); sed -n '1,40p' "$WORK/out.log" ;;
        *) unsure=$((unsure + 1)) ;;
    esac
done

verdict=clean
if [ "$bad" -ne 0 ]; then
    verdict=DIVERGENCE
elif [ "$unsure" -ne 0 ]; then
    verdict=UNSURE
fi
line="$STAMP seed=$SEED arms=$ran/2 verdict=$verdict"
echo "$line"
echo "$line" >> "$ROOT/bench/campaign-net.log"
if [ "$verdict" = DIVERGENCE ]; then
    exit 1
fi
if [ "$verdict" = UNSURE ]; then
    exit 2
fi
