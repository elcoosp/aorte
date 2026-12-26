# aorte — validated claims

Every row cites a ledger record in `bench/ledger.jsonl`. A row without a ledger
record is not a claim.

| Scenario | Metric | Budget | Measured | Status |
|---|---|---|---|---|
| S1 | heap allocs, fixed-cardinality `aorte.parse` | 0 | **10** | open — 2 in `cli.describe`, 8 in argv + std `Matches`; needs a frozen spec |
| S1 | parse ns/token | ≤ 60 | — | pending |
| S2 | long lookup compares | ≤ 7 | — | pending (no custom index: model is help-derived) |
| S3 | spill allocs (Many) | ≤ 1 | — | pending |
| S4 | startup vs std.cli | ≤ +5% | — | pending |
| S5 | stripped binary delta | ≤ +15 KB | — | pending |
| S6 | completion p95 | ≤ 15 ms | — | pending |
| S7 | help render | ≤ 2 ms | — | pending |

## S1 ledger record

```json
{"scenario":"S1","metric":"heap_allocs","value":10,"budget":0,"toolchain":"blood 0.0.23","date":"2026-12-26","host":"mac-mini-2.home (arm64)","note":"aorte.parse<Ping>: cli.describe spec build + std Matches copies"}
```

Found by raising `@budget(max_heap_allocs: N)` on `aorte.ping_count` until the
heap-budget trap stopped: N=9 traps, N=10 passes.
