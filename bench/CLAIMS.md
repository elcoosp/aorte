# aorte — validated claims

Every row cites a ledger record in `bench/ledger.jsonl`. Measured on
mac-mini-2.home (arm64), blood 0.0.23, release build (`blood build bench.main`),
50 000 iterations per loop, min of two runs.

| Scenario | Metric | Budget | Measured | Status |
|---|---|---|---|---|
| S1 | heap allocs, `aorte.parse<Ping>` | 0 | **10** (2 in `cli.describe`, 8 in spec clone + `Matches`) | open |
| S1 | `cli.describe<Ping>` | — | 146 ns | — |
| S1 | `cli.Spec` clone | — | 131 ns | — |
| S1 | `cli.matches` (clone + match) | — | 401 ns | — |
| S1 | `aorte.parse<Ping>` (3-token argv) | ≤ 180 | **532 ns** (~177 ns/token) | open |
| S1 | `aorte.parse_prepared<Ping>` (spec built once) | ≤ 180 | **470 ns** (12% faster) | open |
| S1 | `aorte.scan<Ping>` (aorte's own matcher, opt-in) | ≤ 180 | **80 ns** (~27 ns/token) | **met** |
| S1 | heap allocs, `aorte.scan<Ping>` | 0 | **3** | open (hits + rest + one spill) |
| S7 | `aorte.man_page` (spec → man) | ≤ 2 ms | 2.86 µs | met |
| S7 | `aorte.man_prepared` (prepared → man) | ≤ 2 ms | **0.67 µs** (4.3× faster) | met |

## Breaking std's ceiling

`std.cli` cannot go below ~470 ns because `cli.Spec` is `move`-only and
`cli.Matches` is sealed. aorte's answer is its own matcher,
`aorte.fast.blood`: `aorte.fast(spec, ext)` builds a tiny table once (spellings →
field names), and `aorte.scan(table, argv)` parses into an `aorte.Found` you read
with `uint`, `flag_or`, `text`, `words`, `count` — **80 ns per 3-token argv**,
6× faster than `parse_prepared`, 3 heap allocs instead of 10, and its
accept/reject decisions are differential-tested against std (`aorte.fast_tests`,
10 argv cases). It is opt-in: the fast path maps argv to values, the caller
builds the struct; `aorte.parse` stays the drop-in path.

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
