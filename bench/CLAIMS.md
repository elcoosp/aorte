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
| S1 | `aorte.fast_table` build (once per process) | — | 20 µs | — |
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

## How to reproduce

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build bench.main -o /tmp/aorte_bench && /tmp/aorte_bench
```

## Honest reading

Use `aorte.prepare<T>(ext)` once per process, then `aorte.parse_prepared`,
`man_prepared`, `markdown_prepared`, `candidates_prepared`, `explain_prepared`.
The remaining gap to the 0-alloc / 60 ns-per-token budgets is a std.cli API
question: it needs a spec that can be reused across parses upstream.
