#!/usr/bin/env bash
# Quiet-host benchmark for aorte.
#
# Refuses to run unless the 1-minute load average is under MAX_LOAD (default 8):
# a timing claim taken on a busy box is noise, not a measurement.
#
#   bash bench/quiet-bench.sh [--samples N] [--max-load L] [--append] [--json out.json]
#
# --samples N   how many runs to take (default 5); the summary keeps the minimum per metric
# --max-load L  refuse when the 1-minute load average is not below L (default 8)
# --append      append one ledger record per metric to bench/ledger.jsonl (toolchain + date + host)
# --json PATH   also write the raw samples to PATH
set -euo pipefail

samples=5
max_load=8
append=0
json=""

while [ $# -gt 0 ]; do
  case "$1" in
    --samples) samples="$2"; shift 2 ;;
    --max-load) max_load="$2"; shift 2 ;;
    --append) append=1; shift ;;
    --json) json="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

load_now() {
  uptime | sed 's/.*load averages*: *//' | awk '{print $1}'
}

load="$(load_now)"
if ! awk -v l="$load" -v m="$max_load" 'BEGIN { exit !(l + 0 < m + 0) }'; then
  echo "refusing to measure: 1-minute load is $load, guard is < $max_load" >&2
  exit 3
fi

export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_TOOLCHAIN="${BLOOD_TOOLCHAIN:-local}"

blood build bench -o /tmp/aorte_bench >/dev/null
host="$(hostname)"
toolchain="$(blood --version | awk '{print "blood " $2}')"
date_utc="$(date -u +%Y-%m-%d)"

echo "host=$host load=$load toolchain=$toolchain samples=$samples"

raw="["
i=1
while [ "$i" -le "$samples" ]; do
  echo "--- run $i (load $(load_now))"
  line="$(/tmp/aorte_bench)"
  echo "$line"
  raw="${raw}{\"run\":$i,\"load\":\"$(load_now)\",\"line\":\"$line\"},"
  i=$((i + 1))
done
raw="${raw%,}]"

if [ -n "$json" ]; then
  printf '%s\n' "$raw" > "$json"
fi

python3 - "$samples" "$host" "$toolchain" "$date_utc" "$load" "$append" "$raw" <<'PY'
import json, math, os, sys
samples, host, toolchain, date_utc, load, append, raw = sys.argv[1:8]
runs = json.loads(raw)
mins = {}
for run in runs:
    for pair in run["line"].split():
        if "=" not in pair:
            continue
        k, v = pair.split("=", 1)
        try:
            v = float(v)
        except ValueError:
            continue
        if k not in mins or v < mins[k]:
            mins[k] = v
print("min per metric (samples=%s, load=%s, %s, %s):" % (samples, load, host, toolchain))
for k in sorted(mins):
    v = mins[k]
    shown = int(v) if float(v).is_integer() else v
    print("  %-24s %s" % (k, shown))
if append == "1":
    ledger = os.path.join("bench", "ledger.jsonl")
    note = "min of %s runs on %s, load %s at start, quiet guard < 8" % (samples, toolchain, load)
    with open(ledger, "a") as fh:
        for k in sorted(mins):
            v = mins[k]
            row = {
                "scenario": "S1",
                "metric": k,
                "value": int(v) if float(v).is_integer() else v,
                "toolchain": toolchain,
                "date": date_utc,
                "host": host + " (arm64)",
                "note": note,
            }
            fh.write(json.dumps(row) + "\n")
    print("appended %d ledger records to %s" % (len(mins), ledger))
PY
