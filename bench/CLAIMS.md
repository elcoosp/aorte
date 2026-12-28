# aorte — validated claims

Every row cites a ledger record in `bench/ledger.jsonl`. Measured on
mac-mini-2.home (arm64), blood 0.0.25 (was also measured on 0.0.23), release build (`blood build bench.main`),
50 000 iterations per loop, min of two runs.

| Scenario | Metric | Budget | Measured | Status |
|---|---|---|---|---|
| S1 | heap allocs, `aorte.parse<Ping>` | 0 | **10** (2 in `cli.describe`, 8 in spec clone + `Matches`) | open |
| S1 | `cli.describe<Ping>` | — | 155 ns (0.0.25) | — |
| S1 | `cli.Spec` clone | — | 134 ns (0.0.25) | — |
| S1 | `cli.matches` (clone + match) | — | 515 ns (0.0.25) | — |
| S1 | `aorte.parse<Ping>` (3-token argv) | ≤ 180 | **654 ns** (0.0.25; 530 on 0.0.23) | open |
| S1 | `aorte.parse_prepared<Ping>` (spec built once) | ≤ 180 | **654 ns** (0.0.25; 465 on 0.0.23) | open |
| S1 | `aorte.scan<Ping>` (own matcher, zero-alloc scratch) | ≤ 180 | **45 ns** (~15 ns/token) | **met** |
| S1 | heap allocs, `aorte.scan<Ping>` | 0 | **0** (`@budget(0)` green) | **met** |
| S1 | `aorte.fast_table` build (once per process) | — | 20 µs (22.25 µs on 2026-12-28, noisy) | — |
| S1 | field access by name (`count` + `flag`, 2 lookups) | — | **8 ns** (2026-12-28, min of 4) | — |
| S1 | field access by `table.field` handle (`count_at` + `flag_at`) | — | **1 ns** (2026-12-28, min of 4) | — |
| S3 | 200 positionals + caller-owned spill | ≤ 1 spill block | **1 block** (`Vec.with_capacity(200)`; scan 0 extra allocs) | **met** |
| S3 | 200-positional scan with spill | ≤ 12 000 ns (60 ns/token) | **2 551 ns** (~12.8 ns/token; noisy host) | **met** |
| S7 | `aorte.man_page` (spec → man) | ≤ 2 ms | 3.3 µs (0.0.25) | met |
| S7 | `aorte.man_prepared` (prepared → man) | ≤ 2 ms | **0.75 µs** (4.4× faster) | met |

## Breaking std's ceiling

`std.cli` cannot go below ~470 ns because `cli.Spec` is `move`-only and
`cli.Matches` is sealed. aorte's answer is its own matcher,
`aorte.fast.blood`: `aorte.fast(spec, ext)` builds a tiny table once (spellings →
field names), and `aorte.scan(table, argv, mut scratch)` parses into a caller-owned
`aorte.Scratch` — hits are `(flag index, argv index)` pairs, so no text is
copied — and accessors (`uint`, `flag`, `text`, `words`, `rest`, `sub`) read it.
**45 ns per 3-token argv, zero heap allocations**, 14× faster than `aorte.parse` (654 ns).
The table is built once (24 µs) and covers subcommands (with Ext aliases),
`--no-<flag>` negation, `require`/`conflict` relations and delimiters.

Determinism is checked three ways: a 10-case argv matrix, a 60-case generated
fuzz corpus (`aorte/draw.blood`) that compares accept/reject and the decoded
values against `std.cli`, and `@budget(max_heap_allocs: 0)`. `tools/aorte-gen`
emits the `aorte.FromFound` glue from the struct source, so `aorte.parse_fast<T>`
is a one-line call.

## Where the time goes

```
aorte.parse        ≈ 532 ns = describe 146 + clone 131 + match ~270 + decode ~60 … into one number
aorte.parse_prepared ≈ 470 ns = (clone 131 + match ~270 + decode ~60)
cli.matches alone   ≈ 401 ns = clone 131 + match ~270
```

Every number on the right of the `=` is inside `std.cli`. aorte cannot shorten
them:

- `cli.Spec` is passed by `move` into `cli.matches` / `cli.parse_spec`, so a
  reusable copy holds no value — each call must hand over a fresh spec, and
  `Spec` itself is opaque (its `Arg`/`Cmd` fields are private), so aorte cannot
  build a lighter spec.
- `cli.Matches` / `cli.Hit` have private fields and are sealed to `std.cli`, so
  aorte cannot feed its own matcher output into `T.decode` — any bypass would
  have to reimplement decoding, which needs a compiler-side deriver that
  v0.0.23 refuses (ARCHITECTURE.md ADR-0004).

So the honest ceiling for a fresh parse in 0.0.23 is ~470 ns with `prepare`, and
~530 ns without. What *is* ours to win, we won: rendering from a prepared
command is 4.3× faster, and `aorte.parse_prepared` drops the `describe` rebuild.

## P3/P4/P5: field handles, spill, and accessor budgets (2026-12-28)

`aorte.fast_table` now precomputes `fields: Vec<FieldSlot>` sorted by field
name; `field_index` binary-searches it instead of scanning every flag, and
`table.field("port")` returns a reusable `Field` handle accepted by every
`*_at` accessor. Measured on Mac-mini-2.local (arm64), blood 0.0.25, release
build, 50 000 iterations per loop, min of four runs on a shared host (load
average 55–68; absolute timings are noisy, the handle/name ratio is stable):
by-name `count` + `flag` = 8 ns; handle `count_at` + `flag_at` = 1 ns;
fast-table build = 22 250 ns; fast scan = 132 ns; 200-positional spill scan =
2 551 ns (~12.8 ns/token).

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
