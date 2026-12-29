# aorte — validated claims

Reproduce a claim on a quiet host (the script refuses to measure above load 8):

```sh
bash bench/quiet-bench.sh --samples 5            # prints min per metric with the load it saw
bash bench/quiet-bench.sh --samples 5 --append   # also appends the ledger records
```

Every row cites a record in `bench/ledger.jsonl` by metric, toolchain and date.
The canonical records are on `mac-mini-2.home` (arm64), blood 0.0.25 (also
measured on 0.0.23), release build (`blood build bench.main`), 50 000 iterations
per loop, min of two runs. The 2026-12-28 re-measurement ran on
`Mac-mini-2.local` (arm64) under shared-host load 55–68; those figures come from
the 2026-12-28 ledger records.

| Scenario | Metric | Budget | Measured | Ledger record | Status |
|---|---|---|---|---|---|
| S1 | heap allocs, `aorte.parse<Ping>` | 0 | **10** (2 in `cli.describe`, 8 in spec clone + `Matches`) | `heap_allocs_parse_total`, 0.0.23, 2026-12-26 | open |
| S1 | `cli.describe<Ping>` | — | 155 ns (0.0.25) | `describe_ns`, 0.0.25, 2026-12-27 | — |
| S1 | `cli.Spec` clone | — | 134 ns (0.0.25) | `spec_clone_ns`, 0.0.25, 2026-12-27 | — |
| S1 | `cli.matches` (clone + match) | — | 515 ns (0.0.25) | `matches_ns`, 0.0.25, 2026-12-27 | — |
| S1 | `aorte.parse<Ping>` (3-token argv) | ≤ 180 | **654 ns** (0.0.25; 532 on 0.0.23) | `parse_ns_per_call`, 0.0.25 2026-12-27; 0.0.23 2026-12-26 | open |
| S1 | `aorte.parse_prepared<Ping>` (spec built once) | ≤ 180 | **654 ns** (0.0.25; 470 on 0.0.23) | `parse_prepared_ns_per_call`, 0.0.25 2026-12-27; 0.0.23 2026-12-26 | open |
| S1 | `aorte.scan<Ping>` (own matcher, zero-alloc scratch) | ≤ 180 | **45 ns** (0.0.25; 132 ns re-measured on 2026-12-28) | `fast_scan_ns`, 0.0.25, 2026-12-27; 0.0.25, 2026-12-28 | **met** |
| S1 | heap allocs, `aorte.scan<Ping>` | 0 | **0** (`@budget(0)` green) | `fast_scan_heap_allocs`, 0.0.25, 2026-12-27 | **met** |
| S1 | `aorte.fast_table` build (once per process) | — | 19 700 ns (22 250 ns on 2026-12-28, noisy) | `fast_table_build_ns`, 0.0.25, 2026-12-27; 0.0.25, 2026-12-28 | — |
| S1 | field access by name (`count` + `flag`, 2 lookups) | — | **8 ns** | `fast_access_field_ns`, 0.0.25, 2026-12-28 | — |
| S1 | field access by `table.field` handle (`count_at` + `flag_at`) | — | **1 ns** | `fast_access_handle_ns`, 0.0.25, 2026-12-28 | — |
| S3 | 200 positionals + caller-owned spill | ≤ 1 spill block | **1 block** (`Vec.with_capacity(200)`; scan 0 extra allocs) | `spill_heap_allocs`, 0.0.25, 2026-12-28 | **met** |
| S3 | 200-positional scan with spill | ≤ 12 000 ns (60 ns/token) | **2 551 ns** (~12.8 ns/token) | `spill_scan_200_ns`, 0.0.25, 2026-12-28 | **met** |
| S7 | `aorte.man_page` (spec → man) | ≤ 2 ms | 3308 ns (0.0.25) | `man_page_ns`, 0.0.25, 2026-12-27 | met |
| S7 | `aorte.man_prepared` (prepared → man) | ≤ 2 ms | **749 ns** (4.4× faster) | `man_prepared_ns`, 0.0.25, 2026-12-27 | met |

## Breaking std's ceiling

On blood 0.0.23 `std.cli`'s reusable-spec parse floor was 470 ns (ledger
`parse_prepared_ns_per_call`), and 654 ns on 0.0.25 (`parse_ns_per_call`),
because `cli.Spec` is `move`-only and `cli.Matches` is sealed. aorte's answer is
its own matcher, `aorte.fast.blood`: `aorte.fast_table(spec, ext)` builds a tiny
table once (spellings → field names), and `aorte.scan(table, argv, mut scratch)`
parses into a caller-owned `aorte.Scratch` — hits are `(flag index, argv index)`
pairs, so no text is copied — and accessors (`uint`, `flag`, `text`, `words`,
`rest`, `sub`) read it. **45 ns per 3-token argv, zero heap allocations**
(blood 0.0.25, `mac-mini-2.home` arm64, 2026-12-27; ledger `fast_scan_ns` = 45,
`fast_scan_heap_allocs` = 0), against 654 ns for `aorte.parse` (ledger
`parse_ns_per_call`). The table is built once (19 700 ns; ledger
`fast_table_build_ns`, 0.0.25, 2026-12-27) and covers subcommands (with Ext
aliases), `--no-<flag>` negation, `require`/`conflict` relations and delimiters.

Determinism is checked four ways: a 10-case argv matrix, a 43-vector
`argv-golden-v1` parity corpus (`aorte/differential_tests.blood`) covering
required fields, empty enum, unexpected operands, arity > 1, `--no-` negation,
empty `--name=` values and `--` (gate G1 asserts ≥ 30), a 60-case generated fuzz
corpus (`aorte/draw.blood`) that compares accept/reject and the decoded values
against `std.cli`, and `@budget(max_heap_allocs: 0)`. `tools/aorte-gen` emits the
`aorte.FromFound` glue from the struct source, so `aorte.parse_fast<T>` is a
one-line call.

## Where the time goes

```
aorte.parse (0.0.23)            532 ns
  describe                      146 ns
  cli.matches                   401 ns
  spec clone                    131 ns
aorte.parse_prepared (0.0.23)   470 ns
aorte.parse (0.0.25)            654 ns
  describe                      155 ns
  cli.matches                   515 ns
  spec clone                    134 ns
aorte.parse_prepared (0.0.25)   654 ns
```

Each row is a ledger record on `mac-mini-2.home` (arm64): `parse_ns_per_call`,
`describe_ns`, `matches_ns`, `spec_clone_ns`,
`parse_prepared_ns_per_call`, dated 2026-12-26 for 0.0.23 and 2026-12-27 for
0.0.25. Every number above is inside `std.cli`. aorte cannot shorten them:

- `cli.Spec` is passed by `move` into `cli.matches` / `cli.parse_spec`, so a
  reusable copy holds no value — each call must hand over a fresh spec, and
  `Spec` itself is opaque (its `Arg`/`Cmd` fields are private), so aorte cannot
  build a lighter spec.
- `cli.Matches` / `cli.Hit` have private fields and are sealed to `std.cli`, so
  aorte cannot feed its own matcher output into `T.decode` — any bypass would
  have to reimplement decoding, which needs a compiler-side deriver that
  v0.0.23 refuses (ARCHITECTURE.md ADR-0004).

So the honest ceiling for a fresh parse in 0.0.23 is 470 ns with `prepare`, and
532 ns without (both ledger records above). What *is* ours to win, we won:
`aorte.man_prepared` renders in 749 ns against 3308 ns for `aorte.man_page`
(ledger `man_prepared_ns`, `man_page_ns`, 0.0.25, 2026-12-27), and
`aorte.parse_prepared` drops the `describe` rebuild.

## P3/P4/P5: field handles, spill, and accessor budgets (2026-12-28)

`aorte.fast_table` now precomputes `fields: Vec<FieldSlot>` sorted by field
name; `field_index` binary-searches it instead of scanning every flag, and
`table.field("port")` returns a reusable `Field` handle accepted by every
`*_at` accessor. Measured on Mac-mini-2.local (arm64), blood 0.0.25, release
build, 50 000 iterations per loop, min of four runs on a shared host (load
average 55–68; absolute timings are noisy, the handle/name ratio is stable):
by-name `count` + `flag` = 8 ns; handle `count_at` + `flag_at` = 1 ns;
fast-table build = 22 250 ns; fast scan = 132 ns; 200-positional spill scan =
2 551 ns (~12.8 ns/token). Each figure is the matching 2026-12-28 ledger
record (`fast_access_field_ns`, `fast_access_handle_ns`, `fast_table_build_ns`,
`fast_scan_ns`, `spill_scan_200_ns`).

The fixed 32-slot scratch is unchanged for <=32 hits. `Scratch.with_spill`
attaches a caller-owned `Vec<u32>`; positionals beyond slot 32 spill there
(one allocation when the caller preallocates it, zero inside the scan). A
33rd positional without a spill is still `ScanError.Overflow { slot: "rest" }`.
With a caller-preallocated 200-slot spill, scanning 200 positionals and
filling a preallocated `Vec<str>` both run under `@budget(max_heap_allocs: 0)`.

Accessor allocation matrix (extended in `aorte/fast_tests.blood`):
zero-alloc — `count_at`, `flag_at`, `uint_at`, `sub`, `text_at` with an SSO
(≤23 B) value, `fill_rest` into a preallocated `out`, and the spill scan with
preallocated capacity. Allocating — `rest` (1 block for the returned Vec;
use `fill_rest` to reuse an out Vec), `words_at` (2 blocks with a delimiter:
returned Vec + split parts), `extras_at` (1 block for the returned Vec), and
`text_at` on a long (>23 B) token (2 blocks). The budget `0` claim is limited
to those zero-alloc accessors; the allocating ones carry pinned budgets in
their tests.

## How to reproduce

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build bench -o /tmp/aorte_bench && /tmp/aorte_bench
```

Run the P3/P4/P5 allocation tests with:

```sh
blood test aorte/fast_tests.blood
```

## Honest reading

Use `aorte.prepare<T>(ext)` once per process, then `aorte.parse_prepared`,
`man_prepared`, `markdown_prepared`, `candidates_prepared`, `explain_prepared`.
The remaining gap to the 0-alloc / 60 ns-per-token budgets is a std.cli API
question: it needs a spec that can be reused across parses upstream.
