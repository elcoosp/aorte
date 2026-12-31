# ABBA: comparative ratios that survive host load

Absolute timings from `bench/quiet-bench.sh` are only meaningful when the
1-minute load average is under 8. That test box is usually busier than that.
`bench/abba.sh` is the other instrument: an interleaved A,B,B,A comparison
whose output is a ratio, not a time.

## Usage

```sh
bash bench/abba.sh --a <cmd> --b <cmd> [--pairs 5] [--metric-a KEY] [--metric-b KEY] \
                   [--raw PATH] [--note TEXT]
```

- `--a`, `--b` — shell commands to compare.
- `--pairs N` — number of ABBA pairs (default 5; at least 5 is the crew rule).
- `--metric-a KEY`, `--metric-b KEY` — optional. When given, the sample is the
  `KEY=<number>` token the command prints (nanoseconds), not the command's
  wall clock. This is how the existing `bench` binary supplies its own
  per-call loop timings (`fast_scan_ns`, `parse_ns`). Without it the sample is
  wall-clock nanoseconds of the whole process.
- `--raw PATH` — where the raw sample JSON is written (default
  `$TMPDIR/aorte-abba/raw-<utc>-<pid>.json`). The path is recorded in the
  ledger.
- `--note TEXT` — free-form note stored in the ledger record.

Each pair runs the commands in the order A, B, B, A. One untimed warmup pass
per side runs first. The load average (1-minute) is recorded before the first
measured A and after the last measured A, and alongside every sample. The
per-pair ratio is `(A1 + A2) / (B1 + B2)`; the harness prints the median of
those pair ratios and the min..max spread over pairs, plus the median A and
median B sample values for orientation. It appends one `kind=ratio` record to
`bench/ledger.jsonl` with the commands, ratio, spread, pair count, unit,
metrics (if any), loads, raw samples path, toolchain, date and host.

## What a ratio claims

- On this host, in this run, with the same shared environment, command A took
  fraction *r* of the time of command B: `r < 1` means A was faster.
- The A,B,B,A order cancels monotonic drift shared by both sides (page-cache
  warming, a slowly rising or falling load, thermal state), so *r* is usable
  while load is far above 8 — precisely when an absolute number would not be.
- It is a relative comparison of the work the two commands actually perform;
  if the commands do the same work on the same input, the ratio is the
  relative cost of the implementation difference being tested.

## What a ratio does not claim

- It does not give an absolute time. Do not convert it to milliseconds, and do
  not compare it to a ledger's absolute `ns` metric from a quiet run.
- It does not say a result holds on another host, OS, architecture or
  toolchain. Those need their own ABBA run.
- A tight or wide spread is a noise report, not a significance test. Under
  heavy load individual pair ratios can vary by several times (see below); a
  wide spread means the run cannot resolve a small effect, not that the effect
  is proven.
- It does not check correctness, allocations, or that A and B run the same
  work.
- Metric mode measures only the loop the command times, not process startup or
  I/O unless the command's metric includes them. Wall mode includes process
  startup. Ratios from different modes or different metrics are not
  comparable with each other.
- Asymmetric interference (one side scheduled during a burst) survives ABBA
  and lands in the spread; that is why raw samples are kept.

## Proof on a real aorte comparison

Host: Mac-mini-2.local (arm64), Blood 0.0.28, 2026-12-31. The 1-minute load was
~65-72 throughout, so this run records ratios only, not absolute numbers.

### aorte.scan vs aorte.parse (metric mode, same `bench` binary)

```sh
bash bench/abba.sh --a /tmp/aorte-bench/aorte_bench --b /tmp/aorte-bench/aorte_bench \
  --metric-a fast_scan_ns --metric-b parse_ns --pairs 5
```

- ratio A/B = **0.0830** (median of 5 per-pair ratios; spread 0.0445..0.2119)
- load before 72.17, after 65.01
- median samples: fast_scan_ns 73 ns, parse_ns 848 ns
- raw samples: `/var/folders/qp/g5sz59qd7pd7dd9ghwn91h7r0000gn/T//aorte-abba/raw-20261231T173148Z-57412.json`
- ledger record: `kind=ratio`, metric_a `fast_scan_ns`, metric_b `parse_ns`

Reading: on a busy box, `aorte.scan` is roughly an order of magnitude cheaper
per call than `aorte.parse` for the same 3-token argv (`-n 2 --tls`). The
spread is wide because both figures are tiny and the host load was 65-72; the
claim is the order of magnitude, not the exact 0.083.

### aorte vs std.cli process startup (wall-clock mode)

```sh
bash bench/abba.sh --a "/tmp/aorte-bench/startup_aorte --version" \
  --b "/tmp/aorte-bench/startup_std --version" --pairs 5
```

- ratio A/B = **0.9049** (median of 5 per-pair ratios; spread 0.6509..1.4522)
- load before 66.4, after 66.4
- median samples: 21.85 ms vs 21.40 ms
- raw samples: `/var/folders/qp/g5sz59qd7pd7dd9ghwn91h7r0000gn/T//aorte-abba/raw-20261231T173253Z-70858.json`

Reading: the two startup paths are within ~10% on this loaded host; the
spread (0.65..1.45) is wider than that difference, so this run only supports
"not a multiple apart", not a winner.
