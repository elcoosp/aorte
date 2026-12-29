#!/usr/bin/env python3
"""Wall-clock runner for bench binaries: warmup, timed runs, median and p95."""

import argparse
import json
import subprocess
import time


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        raise SystemExit("measure.py: empty command")
    for _ in range(args.warmup):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    samples_ns = []
    for _ in range(args.runs):
        t0 = time.perf_counter_ns()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        samples_ns.append(time.perf_counter_ns() - t0)
    samples_ns.sort()
    median = samples_ns[len(samples_ns) // 2]
    p95 = samples_ns[min(len(samples_ns) - 1, int(len(samples_ns) * 0.95))]
    rec = {
        "label": args.label,
        "runs": args.runs,
        "median_ms": round(median / 1e6, 3),
        "p95_ms": round(p95 / 1e6, 3),
        "min_ms": round(samples_ns[0] / 1e6, 3),
        "max_ms": round(samples_ns[-1] / 1e6, 3),
    }
    print(json.dumps(rec, separators=(",", ":")))


if __name__ == "__main__":
    main()
