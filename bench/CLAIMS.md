# aorte — validated claims

Every row cites a ledger record in `bench/ledger.jsonl` (commit, toolchain, host,
seed). A row without a ledger record is not a claim — delete it.

| Scenario | Metric | Budget | Ledger | Status |
|---|---|---|---|---|
| S1 | heap allocs, fixed-cardinality parse | 0 | — | pending |
| S1 | parse ns/token | ≤ 60 | — | pending |
| S2 | long lookup compares | ≤ 7 | — | pending |
| S3 | spill allocs (Many) | ≤ 1 | — | pending |
| S4 | startup vs std.cli | ≤ +5% | — | pending |
| S5 | stripped binary delta | ≤ +15 KB | — | pending |
| S6 | completion p95 | ≤ 15 ms | — | pending |
| S7 | help render | ≤ 2 ms | — | pending |
