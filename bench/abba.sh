#!/usr/bin/env bash
# ABBA comparative harness: ratios that survive host load.
#
#   bash bench/abba.sh --a <cmd> --b <cmd> [--pairs 5] [--metric-a KEY] [--metric-b KEY]
#                      [--raw PATH] [--note TEXT]
#
# Each pair runs A,B,B,A, so a monotonic drift (warming cache, changing load)
# hits both sides in the same order twice and cancels in the ratio. The sample
# is wall-clock nanoseconds of the command unless --metric-a / --metric-b name
# a KEY=number token printed by the command; that mode lets the existing bench
# binary report its own per-call loop timing (fast_scan_ns vs parse_ns).
#
# The reported ratio is A/B = median of the per-pair ratios, with the min..max
# spread over pairs. Raw samples are kept in a JSON file and one kind=ratio
# record is appended to bench/ledger.jsonl.
#
# Absolute timings still need load < 8 (bench/quiet-bench.sh refuses above it);
# this harness does not refuse, because the ratio is what it claims.
set -euo pipefail

a=""
b=""
pairs=5
metric_a=""
metric_b=""
raw=""
note=""

usage() {
  echo "usage: bash bench/abba.sh --a <cmd> --b <cmd> [--pairs N] [--metric-a KEY] [--metric-b KEY] [--raw PATH] [--note TEXT]" >&2
  exit 2
}

while [ $# -gt 0 ]; do
  case "$1" in
    --a) a="$2"; shift 2 ;;
    --b) b="$2"; shift 2 ;;
    --pairs) pairs="$2"; shift 2 ;;
    --metric-a) metric_a="$2"; shift 2 ;;
    --metric-b) metric_b="$2"; shift 2 ;;
    --raw) raw="$2"; shift 2 ;;
    --note) note="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "unknown argument: $1" >&2; usage ;;
  esac
done

if [ -z "$a" ] || [ -z "$b" ]; then
  usage
fi
if [ "$pairs" -lt 1 ]; then
  echo "--pairs must be at least 1" >&2
  exit 2
fi

root="$(cd "$(dirname "$0")/.." && pwd)"
if [ -z "$raw" ]; then
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  raw="${TMPDIR:-/tmp}/aorte-abba/raw-${stamp}-$$.json"
fi
mkdir -p "$(dirname "$raw")"

export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_TOOLCHAIN="${BLOOD_TOOLCHAIN:-local}"
export ABBA_A="$a"
export ABBA_B="$b"
export ABBA_PAIRS="$pairs"
export ABBA_METRIC_A="$metric_a"
export ABBA_METRIC_B="$metric_b"
export ABBA_RAW="$raw"
export ABBA_LEDGER="$root/bench/ledger.jsonl"
export ABBA_NOTE="$note"

python3 - <<'PY'
import datetime
import json
import os
import re
import socket
import statistics
import subprocess
import time

a = os.environ["ABBA_A"]
b = os.environ["ABBA_B"]
pairs = int(os.environ["ABBA_PAIRS"])
metric_a = os.environ["ABBA_METRIC_A"]
metric_b = os.environ["ABBA_METRIC_B"]
raw_path = os.environ["ABBA_RAW"]
ledger_path = os.environ["ABBA_LEDGER"]
note = os.environ["ABBA_NOTE"]

metric_mode = bool(metric_a or metric_b)


def load1():
    try:
        return round(os.getloadavg()[0], 2)
    except OSError:
        return None


def run(cmd, metric):
    t0 = time.perf_counter_ns()
    if metric:
        proc = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True)
        elapsed = time.perf_counter_ns() - t0
        if proc.returncode != 0:
            raise SystemExit("abba: command failed (%d): %s" % (proc.returncode, cmd))
        m = re.search(r"(?:^|\s)" + re.escape(metric) + r"=([0-9]+(?:\.[0-9]+)?)(?=\s|$)", proc.stdout)
        if not m:
            raise SystemExit("abba: %r printed no %s=<number> token" % (cmd, metric))
        return float(m.group(1)), elapsed
    proc = subprocess.run(["bash", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elapsed = time.perf_counter_ns() - t0
    if proc.returncode != 0:
        raise SystemExit("abba: command failed (%d): %s" % (proc.returncode, cmd))
    return float(elapsed), None


def run_checked(cmd, metric):
    value, _ = run(cmd, metric)
    return value


# One untimed pass per side so page cache and the binary are warm before pair 1.
run_checked(a, metric_a)
run_checked(b, metric_b)

load_before = load1()
samples = []
pair_ratios = []
for pair in range(1, pairs + 1):
    got = []
    for side, cmd, metric in (("A", a, metric_a), ("B", b, metric_b), ("B", b, metric_b), ("A", a, metric_a)):
        value = run_checked(cmd, metric)
        samples.append({
            "pair": pair,
            "side": side,
            "value": value,
            "load": load1(),
        })
        got.append((side, value))
    a_sum = sum(v for side, v in got if side == "A")
    b_sum = sum(v for side, v in got if side == "B")
    pair_ratios.append(a_sum / b_sum)
load_after = load1()

ratio = statistics.median(pair_ratios)
lo = min(pair_ratios)
hi = max(pair_ratios)
a_values = [s["value"] for s in samples if s["side"] == "A"]
b_values = [s["value"] for s in samples if s["side"] == "B"]
median_a = statistics.median(a_values)
median_b = statistics.median(b_values)

raw = {
    "kind": "abba_raw",
    "a": a,
    "b": b,
    "pairs": pairs,
    "order": "A,B,B,A",
    "unit": "ns",
    "metric_a": metric_a or None,
    "metric_b": metric_b or None,
    "load_before": load_before,
    "load_after": load_after,
    "samples": samples,
    "pair_ratios": pair_ratios,
}
with open(raw_path, "w") as fh:
    json.dump(raw, fh, indent=2)
    fh.write("\n")


def blood_version():
    try:
        out = subprocess.run(["blood", "--version"], capture_output=True, text=True, timeout=10).stdout
        return "blood " + out.split()[1] if len(out.split()) > 1 else out.strip()
    except Exception:
        return ""


record = {
    "kind": "ratio",
    "a": a,
    "b": b,
    "ratio": round(ratio, 4),
    "spread": [round(lo, 4), round(hi, 4)],
    "pairs": pairs,
    "unit": "ns",
    "metric_a": metric_a or None,
    "metric_b": metric_b or None,
    "load_before": load_before,
    "load_after": load_after,
    "samples": raw_path,
    "toolchain": blood_version(),
    "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
    "host": socket.gethostname() + " (arm64)",
    "note": note,
}
with open(ledger_path, "a") as fh:
    fh.write(json.dumps(record) + "\n")

print("A: %s" % a)
print("B: %s" % b)
print("pairs=%d order=A,B,B,A mode=%s load before=%s after=%s" % (
    pairs, "metric" if metric_mode else "wall", load_before, load_after))
print("ratio A/B = %.4f (median of %d per-pair ratios, spread %.4f..%.4f)" % (ratio, pairs, lo, hi))
print("median A = %s ns  median B = %s ns" % (median_a, median_b))
print("raw samples -> %s" % raw_path)
print("appended kind=ratio record to %s" % ledger_path)
PY
