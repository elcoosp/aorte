# aorte — validated claims

Every row cites a ledger record in `bench/ledger.jsonl`. A row without a ledger
record is not a claim. Measured on mac-mini-2.home (arm64), blood 0.0.23, release
build (`blood build bench.main`).

| Scenario | Metric | Budget | Measured | Status |
|---|---|---|---|---|
| S1 | heap allocs, `aorte.parse<Ping>` | 0 | **10** (2 in `cli.describe`, 8 argv + `Matches`) | open |
| S1 | parse ns per call (3-token argv) | ≤ 180 (60/token) | **435 ns** (~145 ns/token) | open |
| S1 | parse ns per call, prebuilt spec (`parse_with`) | ≤ 180 | **380 ns** | open |
| S7 | help render (`cli.help`, 154-byte page) | ≤ 2 ms | **1.05 µs** | met |

## How to reproduce

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build bench.main -o /tmp/aorte_bench && /tmp/aorte_bench
```

## S1 ledger records

```json
{"scenario":"S1","metric":"heap_allocs","value":10,"budget":0}
{"scenario":"S1","metric":"heap_allocs_describe","value":2,"budget":0}
{"scenario":"S1","metric":"parse_ns_per_call","value":435,"budget":180}
{"scenario":"S1","metric":"parse_ns_per_call_prespec","value":380,"budget":180}
```

The allocation number was found by raising `@budget(max_heap_allocs: N)` on
`aorte.ping_count` until the heap-budget trap stopped: N=9 traps, N=10 passes.
`cli.describe<Ping>` alone was narrowed the same way: N=1 traps, N=2 passes.

## Honest reading

aorte adds no measurable overhead over `std.cli`: `aorte.parse` is
`cli.describe` + `cli.parse_spec`. The remaining cost is std's spec build and
`Matches` copies in the 0.0.23 API (spec is passed by `move`, so it cannot be
cached across calls). Reaching 60 ns/token needs a frozen spec upstream.
