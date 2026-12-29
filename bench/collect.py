#!/usr/bin/env python3
"""Collect min-of-N per metric from repeated bench.main output lines."""

import json
import sys

mins = {}
iterations = 0
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    for pair in line.split():
        if "=" not in pair:
            continue
        key, _, val = pair.partition("=")
        if key == "iterations":
            iterations = int(val)
            continue
        try:
            num = int(val)
        except ValueError:
            continue
        if key not in mins or num < mins[key]:
            mins[key] = num
print(json.dumps({"iterations": iterations, "metrics": mins}, separators=(",", ":")))
