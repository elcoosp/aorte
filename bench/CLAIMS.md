# aorte — validated claims

> **Caveat — no quiet host since the 0.0.29 pin (recorded 2027-01-01, refreshed
> for 0.0.30 the same day).** The shared host has stood at 1-minute load 42-272
> across the 0.0.29 and 0.0.30 ledger records, so every absolute timing below is
> a **historical 0.0.26 (and earlier) measurement kept as provenance, not a
> claim about the shipped 0.0.30 toolchain**. What is claimed on 0.0.30 is
> ratio-only: the interleaved A,B,B,A scan-vs-parse ratio (`fast_scan_ns` /
> `parse_ns` **0.0799** over 9 pairs, spread 0.0197..0.8583, every pair < 1) and
> the load-insensitive binary size (`binary_delta_bytes` **+18 B**, S5 budget
> <= +15 KB met). Three S1 budget rows stay **open** and unverified on 0.0.30:
> `heap_allocs_parse_total` (10 against a 0 target), `parse_ns_per_call`
> (612 ns against a `<= 180 ns` budget) and `parse_prepared_ns_per_call`
> (493 ns against the same budget). They stay open until a quiet-host run of
> `bench/quiet-bench.sh` (it refuses at load >= 8) exists; treat any absolute
> 0.0.30 figure as unmeasured until then.

Reproduce a claim on a quiet host (the script refuses to measure above load 8):

```sh
bash bench/quiet-bench.sh --samples 5            # prints min per metric with the load it saw
bash bench/quiet-bench.sh --samples 5 --append   # also appends the ledger records
```

Every row cites a record in `bench/ledger.jsonl` by metric, toolchain, date and
host. The canonical 0.0.26 records were measured on `Mac-mini-2.local` (arm64)
on 2026-12-29 in a quiet window (1-minute load average 7.79 at start; the shared
host rose to 23.92 by the end of the run), release build, 50 000 iterations per
loop, min of five runs; process timings are median of 100 runs after 3 warmups.
The exact command was `sh bench/run.sh /tmp/aorte-bench`; each 0.0.26 record
carries that `command`, the host and the `load` in its ledger line. Older
0.0.25 and 0.0.23 records on `mac-mini-2.home` stay in the ledger as history.

## Blood 0.0.30 re-measurement (2027-01-01, ABBA ratios only)

The shipped toolchain is Blood 0.0.30. The bench binary (`blood build
bench.main`) and the two startup binaries build and print all 17 metrics, but
the shared host stood at 1-minute load 42-72 throughout, so the absolute values
are not publishable. Four interleaved A,B,B,A comparisons (`bench/abba.sh`)
were recorded instead; host `Mac-mini-2.local` (arm64), Blood 0.0.30,
2027-01-01.

| Comparison | Metric | 0.0.30 ABBA ratio A/B | Spread | Load before → after | Reading |
|---|---|---:|---|---|---|
| aorte scan vs aorte parse, same binary | `fast_scan_ns` / `parse_ns` | **0.0799** | 0.0197..0.8583 | 42.18 → 55.61 | scan well under parse (about 12.5x median, at least 1.17x on the worst pair); every pair ratio < 1 |
| aorte vs std.cli, `--version` wall | wall clock | 1.3850 | 0.9081..1.7592 | 43.19 → 43.19 | **unmeasured**: the spread includes 1 and is wider than the effect |
| self-comparison (noise floor) | `parse_ns` / `parse_ns` | 1.0148 | 0.9149..2.2880 | 56.01 → 61.60 | noise floor for this session |
| self-comparison (noise floor) | `fast_scan_ns` / `fast_scan_ns` | 0.8349 | 0.0969..1.2248 | 62.36 → 72.60 | noise floor; load rose mid-run |

The self-comparisons put the pair-ratio noise floor at roughly 0.83-2.29× on
this session, so only the scan-vs-parse ratio is claimed on 0.0.30: all nine
pairs were below 1 (max 0.86), so `aorte.scan` is still well under
`aorte.parse` (about 12.5x at the median, at least 1.17x on the worst pair).
The 0.0.26 startup wall-clock claim is **not re-established**: the 0.0.30 wall
ratio is unmeasured. Binary size is not load-sensitive and was re-measured on
0.0.30: `startup_aorte_bytes` 583 178 B vs `startup_std_bytes` 583 160 B =
`binary_delta_bytes` **+18 B** (same as 0.0.26 and 0.0.29; S5 budget <= +15 KB
still met). The four ABBA records are appended to `bench/ledger.jsonl` with
`toolchain: blood 0.0.30`, `date: 2027-01-01`, their loads and raw sample
paths; the three S5 records carry the same toolchain/date.

## Blood 0.0.29 re-measurement (2026-12-31, ABBA ratios only)

Every figure in the table below is the **historical 0.0.26 measurement**
(2026-12-29, quiet window) unless it says otherwise; none of the absolute
timings was re-measured on 0.0.29. On Blood 0.0.29 the bench binary
(`blood build bench.main`) still builds and prints all 17 metrics
(`argv_clone_ns`, `ext_build_ns`, `scratch_new_ns`, `describe_ns`, `parse_ns`,
`prepared_parse_ns`, `spec_clone_ns`, `matches_ns`, `fast_table_build_ns`,
`fast_table_build_avg_ns`, `fast_scan_ns`, `fast_scan_clone_ns`,
`fast_access_field_ns`, `fast_access_handle_ns`, `spill_scan_200_ns`,
`man_page_ns`, `man_prepared_ns`), but the shared host stood at 1-minute load
118-272, so its absolute values are not publishable. Only interleaved A,B,B,A
ratios (`bench/abba.sh`, 5 pairs) were recorded; host `Mac-mini-2.local`
(arm64), Blood 0.0.29, 2026-12-31.

| Comparison | Metric | 0.0.29 ABBA ratio A/B | Spread | Load before → after | Reading |
|---|---|---:|---|---|---|
| aorte scan vs aorte parse, same binary | `fast_scan_ns` / `parse_ns` | **0.0514** | 0.0027..0.2089 | 126.29 → 117.80 | scan well under parse (about 19x median, at least 4.8x on the worst pair); every pair ratio < 1 |
| aorte vs std.cli, `--version` wall | wall clock | 0.8383 | 0.4805..1.1058 | 272.36 → 272.36 | **unmeasured**: the spread includes 1 and is wider than the effect |
| self-comparison (noise floor) | `parse_ns` / `parse_ns` | 0.9512 | 0.5562..2.5253 | 124.14 → 126.99 | noise floor for this session |
| self-comparison (noise floor) | `fast_scan_ns` / `fast_scan_ns` | 0.9234 | 0.5057..2.1042 | 268.37 → 142.66 | noise floor; load fell mid-run |

The self-comparisons put the pair-ratio noise floor at roughly 0.5-2.5× on
this session, so only the scan-vs-parse ratio is claimed on 0.0.29: all five
pairs were below 1 (max 0.21), so `aorte.scan` is still well under
`aorte.parse` (about 19x at the median, at least 4.8x on the worst pair). The 0.0.26 startup wall-clock claim is **not
re-established**: the 0.0.29 wall ratio is unmeasured. Binary size is not
load-sensitive and was re-measured on 0.0.29: `startup_aorte_bytes` 583 178 B
vs `startup_std_bytes` 583 160 B = `binary_delta_bytes` **+18 B** (same +18 B
as 0.0.26; S5 budget ≤ +15 KB still met). The four ABBA records are appended
to `bench/ledger.jsonl` with `toolchain: blood 0.0.29`, `date: 2026-12-31`,
their loads and raw sample paths; the three S5 records carry the same
toolchain/date.

| Scenario | Metric | Budget | Measured | Ledger record | Status |
|---|---|---|---|---|---|
| S1 | heap allocs, `aorte.parse<Ping>` | 0 | **10** (re-measured by `@budget` bracketing on 0.0.29: 2 in `cli.describe`, 7 in `cli.parse_spec`, 1 argv literal; `prepare`/`parse_prepared` swap the 2 describe allocs for a 2-alloc `cli.Spec.clone`) | `heap_allocs_parse_total`, 0.0.23, 2026-12-26 | open |
| S1 | setup: argv clone | — | 16 ns | `argv_clone_ns`, 0.0.26, 2026-12-29 | — |
| S1 | setup: `ping_ext()` build | — | 21 ns | `ext_build_ns`, 0.0.26, 2026-12-29 | — |
| S1 | setup: `aorte.Scratch.new()` | — | 9 ns | `scratch_new_ns`, 0.0.26, 2026-12-29 | — |
| S1 | `cli.describe<Ping>` | — | 175 ns | `describe_ns`, 0.0.26, 2026-12-29 | — |
| S1 | `cli.Spec` clone | — | 138 ns | `spec_clone_ns`, 0.0.26, 2026-12-29 | — |
| S1 | `cli.matches` (clone + match) | — | 444 ns | `matches_ns`, 0.0.26, 2026-12-29 | — |
| S1 | `aorte.parse<Ping>` (3-token argv, incl. per-call ext build + argv clone) | ≤ 180 | **612 ns** | `parse_ns_per_call`, 0.0.26, 2026-12-29 | open |
| S1 | `aorte.parse_prepared<Ping>` (same argv clone, no ext build/describe) | ≤ 180 | **493 ns** | `parse_prepared_ns_per_call`, 0.0.26, 2026-12-29 | open |
| S1 | `aorte.scan<Ping>` (own matcher, reusable table + scratch, no clone) | ≤ 180 | **27 ns** | `fast_scan_ns`, 0.0.26, 2026-12-29 | **met** |
| S1 | `aorte.scan<Ping>` with the same per-call argv clone as parse | ≤ 180 | **42 ns** | `fast_scan_clone_ns`, 0.0.26, 2026-12-29 | **met** |
| S1 | heap allocs, `aorte.scan<Ping>` | 0 | **0** (`@budget(0)` green) | `fast_scan_heap_allocs`, 0.0.26, 2026-12-29 | **met** |
| S1 | `aorte.fast_table` build (once per process) | — | 19 417 ns | `fast_table_build_ns`, 0.0.26, 2026-12-29 | — |
| S1 | field access by name (`count` + `flag`, 2 lookups) | — | **8 ns** | `fast_access_field_ns`, 0.0.26, 2026-12-29 | — |
| S1 | field access by `table.field` handle (`count_at` + `flag_at`) | — | **1 ns** | `fast_access_handle_ns`, 0.0.26, 2026-12-29 | — |
| S2 | 40-option lookup compares max (long, short, subcommand) | ≤ 7 | **6** long; short direct-map **1** probe; 3-level subcommand **4** (miss probes included) | `lookup_compares_max`, 0.0.26, 2026-12-29 | **met** |
| S6 | completion p95 latency, `complete_with`, 40-option tree at 40-candidate prefix fan-out | ≤ 15 ms | **67 458 ns** p95 (39 708 ns p50) | `completion_with_p95_ns`, `completion_with_p50_ns`, 0.0.26, 2026-12-29, load 7.32 | **met** |
| S6 | completion p95 latency, `complete_reply` (40 candidates) | ≤ 15 ms | **3 875 ns** p95 (3 792 ns p50) | `completion_reply_p95_ns`, `completion_reply_p50_ns`, 0.0.26, 2026-12-29, load 7.32 | **met** |
| S3 | 200 positionals + caller-owned spill | ≤ 1 spill block | **1 block** (0.0.25 allocation test) | `spill_heap_allocs`, 0.0.25, 2026-12-28 | **met** |
| S3 | 200-positional scan with spill | ≤ 12 000 ns (60 ns/token) | **496 ns** (~2.5 ns/token) | `spill_scan_200_ns`, 0.0.26, 2026-12-29 | **met** |
| S4 | startup `--version` path, median wall ms | no regression > 5% vs std.cli | **3.856 ms** vs **5.733 ms** std.cli (−32.7%); clap **5.461 ms** | `startup_version_aorte_ms`, `startup_version_std_ms`, `startup_version_clap_ms`, 0.0.26, 2026-12-29 | **met** |
| S4 | startup `--version` path, p95 wall ms | — | **7.232 ms** vs **15.211 ms** std.cli; clap **9.639 ms** | `startup_version_aorte_p95_ms`, `startup_version_std_p95_ms`, `startup_version_clap_p95_ms`, 0.0.26, 2026-12-29 | — |
| S4 | process wall ms, argv `-n 2 --tls`, median | — | **4.513 ms** vs **5.592 ms** std.cli; clap **5.487 ms** | `parse_wall_aorte_ms`, `parse_wall_std_ms`, `parse_wall_clap_ms`, 0.0.26, 2026-12-29 | — |
| S5 | binary size, same Ping app | ≤ +15 KB vs std.cli | **633 451 B** vs **633 433 B** = **+18 B**, budget met; before the lazy explain hook **699 706 B** vs **633 432 B** = **+66 274 B (+64.7 KiB)**; clap **518 016 B** | `startup_aorte_bytes`, `startup_std_bytes`, `binary_delta_bytes`, `startup_clap_bytes`, 0.0.26, 2026-12-29 | **met** |
| C1 | clap `Command` build per call | — | 113 ns | `clap_build_ns`, 0.0.26, 2026-12-29 | — |
| C1 | clap `clone()` + `try_get_matches_from` (3-token argv) | — | 4005 ns | `clap_parse_ns`, 0.0.26, 2026-12-29 | — |
| S7 | `aorte.man_page` (spec → man) | ≤ 2 ms | 4052 ns | `man_page_ns`, 0.0.26, 2026-12-29 | met |
| S7 | `aorte.man_prepared` (prepared → man) | ≤ 2 ms | **1892 ns** (2.1× faster) | `man_prepared_ns`, 0.0.26, 2026-12-29 | met |

## Breaking std's ceiling

On blood 0.0.26 `std.cli`'s reusable-spec parse floor measured 493 ns
(`parse_prepared_ns_per_call`; includes a per-call argv clone and `spec.clone()`),
and 612 ns for `aorte.parse` (`parse_ns_per_call`, which also builds `ping_ext()`
and runs `cli.describe`). `cli.Spec` is still `move`-only and `cli.Matches` is
sealed. aorte's answer is its own matcher, `aorte.fast.blood`:
`aorte.fast_table(spec, ext)` builds a tiny table once (19 417 ns;
`fast_table_build_ns`), and `aorte.scan(table, argv, mut scratch)` parses into a
caller-owned `aorte.Scratch` — hits are `(flag index, argv index)` pairs, so no
text is copied — and accessors (`uint`, `flag`, `text`, `words`, `rest`, `sub`)
read it.

**27 ns per 3-token argv with zero heap allocations, 42 ns with the same per-call
argv clone the parse loop pays** (historical 0.0.26 measurement,
`Mac-mini-2.local` arm64, 2026-12-29, not re-measured on 0.0.29;
`fast_scan_ns`, `fast_scan_clone_ns`, `fast_scan_heap_allocs`), against 612 ns
for `aorte.parse` (`parse_ns_per_call`) and 493 ns for `aorte.parse_prepared`
(`parse_prepared_ns_per_call`). That is 14.6× like-for-like (42 ns vs 612 ns)
and 22.7× for the scan itself (27 ns vs 612 ns). On the shipped Blood 0.0.30
the re-established evidence is the ABBA ratio above: `fast_scan_ns`/`parse_ns`
= **0.0799** (9 pairs, spread 0.0197..0.8583, load 42→56), i.e. scan stays
well under parse (about 12.5x median, at least 1.17x on the worst pair). The
0.0.29 records (0.0436 and 0.0514) stay in the ledger as history.

Setup is now measured separately so parse and scan share the same footing:
`argv_clone_ns` 16, `ext_build_ns` 21, `scratch_new_ns` 9, `describe_ns` 175,
`spec_clone_ns` 138, `matches_ns` 444. Both the parse loops and the
`fast_scan_clone_ns` loop clone `args3` once per iteration; `fast_scan_ns` has
no clone and no accessor calls inside its timed loop (accessors are priced in
`fast_access_field_ns` / `fast_access_handle_ns`).

Determinism is checked four ways: a 10-case argv matrix, a 43-vector
`argv-golden-v1` parity corpus (`aorte/differential_tests.blood`) covering
required fields, empty enum, unexpected operands, arity > 1, `--no-` negation,
empty `--name=` values and `--` (gate G1 asserts ≥ 30), a 60-case generated fuzz
corpus (`aorte/draw.blood`) that compares accept/reject and the decoded values
against `std.cli`, and `@budget(max_heap_allocs: 0)`. `tools/aorte-gen` emits the
`aorte.FromFound` glue from the struct source, so `aorte.parse_fast<T>` is a
one-line call.

## Competitor comparison: clap 4.6.10

`bench/competitors/clap` is a tiny Rust `clap` CLI parsing the same 3-token
argv (`-n 2 --tls`). It is built only by `bench/run.sh`, never by CI. Same host,
same load window, release profiles. **All figures in this table are the
historical 0.0.26 measurement (2026-12-29); clap was not rebuilt on 0.0.29 or
0.0.30.** On 0.0.30 the startup wall comparison is unmeasured (ABBA ratio
1.3850, spread 0.9081..1.7592, load 43 — spread includes 1) and the binary
size was re-measured at 583 178 B aorte vs 583 160 B std.cli (+18 B).

| metric | aorte | std.cli | clap | ledger keys |
|---|---|---|---|---|
| in-process parse (with argv clone) | **493 ns** (`parse_prepared_ns_per_call`) | **444 ns** (`matches_ns`, clone+match only) | **4005 ns** (`clap_parse_ns`) | aorte 8.1× faster than clap |
| in-process scan (no clone) | **27 ns** (`fast_scan_ns`) | — | — | 148× faster than clap's parse |
| command build per call | 175 ns (`describe_ns`) | — | **113 ns** (`clap_build_ns`) | **clap wins** |
| startup `--version`, median | **3.856 ms** (`startup_version_aorte_ms`) | 5.733 ms (`startup_version_std_ms`) | 5.461 ms (`startup_version_clap_ms`) | aorte wins |
| process parse `-n 2 --tls`, median | **4.513 ms** (`parse_wall_aorte_ms`) | 5.592 ms (`parse_wall_std_ms`) | 5.487 ms (`parse_wall_clap_ms`) | aorte wins |
| binary size (same 3-token Ping app) | 633 451 B (`startup_aorte_bytes`) | 633 433 B (`startup_std_bytes`) | **518 016 B** (`startup_clap_bytes`) | **clap wins** |

Where aorte loses: clap builds a command 1.5× faster than `cli.describe` (113 vs
175 ns) and ships a binary 115 435 B smaller than aorte's (112.7 KiB; clap also
beats the std.cli baseline). Where aorte wins: parsing latency (27–493 ns vs
4005 ns) and, in the historical 0.0.26 measurement, process wall time under
the same load. On 0.0.30 the startup wall difference is unmeasured (see the
ABBA table above) and binary size was re-measured at 583 178 B vs 583 160 B
std.cli (+18 B); the 0.0.30 parse ratio `fast_scan_ns`/`parse_ns` is 0.0799.
The comparisons are like-for-like in the sense that each parse loop pays one
argv clone per call; clap's parse also clones its prebuilt `Command`,
mirroring aorte's `spec.clone()`.

## Where the time goes (0.0.26)

```
aorte.parse                     612 ns   (parse_ns_per_call)
  setup: argv clone              16 ns   (argv_clone_ns)
  setup: ext build               21 ns   (ext_build_ns)
  describe                      175 ns   (describe_ns)
  prepared parse (clone + match) 493 ns  (parse_prepared_ns_per_call)
aorte.parse_prepared            493 ns   (parse_prepared_ns_per_call)
  spec clone                    138 ns   (spec_clone_ns)
  cli.matches (clone + match)   444 ns   (matches_ns)
aorte.scan (no clone)            27 ns   (fast_scan_ns)
aorte.scan (+ argv clone)        42 ns   (fast_scan_clone_ns)
```

Each row is its own min-of-five measurement, so the parts do not sum exactly.
Every number above is inside `std.cli`. aorte cannot shorten them:

- `cli.Spec` is passed by `move` into `cli.matches` / `cli.parse_spec`, so a
  reusable copy holds no value — each call must hand over a fresh spec, and
  `Spec` itself is opaque (its `Arg`/`Cmd` fields are private), so aorte cannot
  build a lighter spec.
- `cli.Matches` / `cli.Hit` have private fields and are sealed to `std.cli`, so
  aorte cannot feed its own matcher output into `T.decode` — any bypass would
  have to reimplement decoding, which needs a compiler-side deriver that the
  toolchain refuses (ARCHITECTURE.md ADR-0004).

So the honest ceiling for a fresh std parse is 493 ns with `parse_prepared`, and
612 ns for `aorte.parse` (both ledger records above). What *is* ours to win, we
won: `aorte.man_prepared` renders in 1892 ns against 4052 ns for
`aorte.man_page` (ledger `man_prepared_ns`, `man_page_ns`, 0.0.26, 2026-12-29),
and `aorte.scan` parses in 27 ns (`fast_scan_ns`).

## P3/P4/P5: field handles, spill, and accessor budgets

`aorte.fast_table` precomputes `fields: Vec<FieldSlot>` sorted by field name;
`field_index` binary-searches it instead of scanning every flag, and
`table.field("port")` returns a reusable `Field` handle accepted by every
`*_at` accessor. 0.0.26 quiet-window numbers: by-name `count` + `flag` = 8 ns
(`fast_access_field_ns`); handle `count_at` + `flag_at` = 1 ns
(`fast_access_handle_ns`); fast-table build = 19 417 ns
(`fast_table_build_ns`); fast scan = 27 ns (`fast_scan_ns`); 200-positional
spill scan = 496 ns (`spill_scan_200_ns`).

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

## P6/P7: harness footing and double work (2026-12-29)

- `bench/main.blood` prices setup separately (`argv_clone_ns`, `ext_build_ns`,
  `scratch_new_ns`) and runs the scan loop with the same per-call `args3.clone()`
  as the parse loops (`fast_scan_clone_ns`); the pure scan loop no longer creates
  a `Scratch` or calls accessors inside the timed region.
- `aorte.parse_bytes` no longer calls `cli.matches_bytes` before
  `cli.parse_bytes`; it validates once (`aorte/parse_tests.blood`).
- `eq_at` in `aorte/fast.blood` uses one `find("=")` instead of `contains` +
  `find` (`aorte/fast_tests.blood`).
- S4 (startup), S5 (binary size) and a clap 4.6.10 competitor are measured.
- S2 (lookup compares) is now recorded: `bench/lookup_count.blood` wraps the
  aorte compare loops over a 40-option command (long and short) and a 3-level
  subcommand tree, and appends `lookup_compares_max` to the ledger.
- S6 (p95 completion) has a harness, `bench/completion_p95.blood`, measuring
  `complete_with` and `complete_reply` over 100 timed runs on a 40-option tree
  at 40-candidate prefix fan-out. Its first run on 2026-12-29 saw load 22.52
  (above the < 8 guard), so no record was written; a quiet-window run at load
  7.32 on the same day recorded `completion_with_p95_ns` 67 458,
  `completion_with_p50_ns` 39 708, `completion_reply_p95_ns` 3 875 and
  `completion_reply_p50_ns` 3 792 (commit 148cdb2) — the 15 ms budget is met.
- S5 is now met: the explain/diagram/suggest stack is no longer linked into a
  binary that does not call `Ext.with_explain()`. `Ext.with_explain` records the
  dispatch hook in `Ext.explain_hook`; `aorte.run` only invokes it indirectly, so
  the docs/explain code (`directive`, `parse_help`, `explain_text`, `diagram_*`,
  `suggest`, plus `cli.help` and `std.text`) stays out of non-explain binaries.

## How to reproduce

```sh
export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_TOOLCHAIN=local
sh bench/run.sh /tmp/aorte-bench
```

`bench/run.sh` builds `bench.main`, the two startup baselines
(`bench.startup_aorte.main`, `bench.startup_std.main`) and the Rust clap
competitor (not built by CI), then prints the in-process metrics (5 runs, min),
process wall-clock timings (100 runs), and binary sizes. Wait until `uptime`
shows the 1-minute load average below 8 before recording numbers.

S2 lookup counters (appends one ledger record with the exact command):

```sh
blood build bench.lookup_count.main -o /tmp/aorte_lookup_count
BENCH_LOAD=$(uptime | sed 's/.*load averages*: *//' | awk '{print $1}') \
  BENCH_COMMIT=$(git rev-parse --short HEAD) /tmp/aorte_lookup_count
```

S6 completion harness (only appends when the observed load is below the guard):

```sh
blood build bench.completion_p95.main -o /tmp/aorte_completion
BENCH_LOAD=$(uptime | sed 's/.*load averages*: *//' | awk '{print $1}') \
  BENCH_APPEND=1 BENCH_COMMIT=$(git rev-parse --short HEAD) /tmp/aorte_completion
```

Run the P3/P4/P5 allocation tests with:

```sh
blood test aorte/fast_tests.blood
```

## S5 binary size (2026-12-29)

Before: `699 706 B` aorte vs `633 432 B` std.cli = `+66 274 B`, budget missed.
The bytes were in the always-linked directive path, not in `aorte.parse`:
`aorte_aorte.directive` (13 248 B), `parse_help` (5 760 B), `sanitize`
(1 144 B), `bracketed`/`parse_rows`, and the `std.text`/`cli.help` code they
pull in (about 22 KB of `std` code). A build with the directive call removed
was `633 430 B` vs std.cli `633 428 B` (about +2 B), confirming the docs/explain
stack is the whole delta.

After: `Ext.with_explain()` now stores the dispatch function in
`Ext.explain_hook`; `aorte.run` / `run_args_style` call it indirectly only when
present, so a binary that never opts in does not link the docs stack. The
`aorte.run` path also builds its spec once, and `bench/startup_aorte.blood`
constructs `aorte.Ext` directly. Result: **633 451 B** aorte vs **633 433 B**
std.cli = **+18 B** (budget ≤ 15 360 B, met).

The exact measurement command:

```sh
blood build bench.startup_aorte.main -o /tmp/s5-aorte-final
blood build bench.startup_std.main -o /tmp/s5-std-final
wc -c /tmp/s5-aorte-final /tmp/s5-std-final
```

Ledger: `startup_aorte_bytes` 633451, `startup_std_bytes` 633433,
`binary_delta_bytes` 18 (0.0.26, 2026-12-29, `s5-binary-size`). Re-measured on
Blood 0.0.29 (2026-12-31): 583 178 B vs 583 160 B = **+18 B**
(`startup_aorte_bytes`, `startup_std_bytes`, `binary_delta_bytes`, 0.0.29,
2026-12-31); file size is not load-sensitive. The tradeoff is
that the hidden directives are enabled by the documented `Ext.with_explain()`
(which installs the hook); mutating `Ext.explain = true` directly no longer
dispatches them.

## Fast-table build: direct help scan (2026-12-29)

`aorte.fast_table` no longer builds a full `CommandDoc` through `parse_help`
for every node. It scans the `cli.help` text once, byte by byte, extracting
only the usage range, option spellings, argument rows and subcommand names, and
sorts flag/field indices instead of cloning names during comparisons. The
command-construction axis also had a measurement mismatch: the recorded 19 417
ns (`fast_table_build_ns`) is a *single cold call* per process, whereas clap's
113 ns (`clap_build_ns`) is an average over a warmed 50 000-iteration loop.
`bench/main.blood` now reports `fast_table_build_avg_ns` from a warmed
200-iteration loop on the same footing as clap, and no longer clones the
`cli.Spec` argument (`fast_table` takes the spec by move and keeps it in the table so an attached toggle value can be classified).

Structural counts on `FastServe` (2 flags, 1 node; `cli.Spec` built outside the
probe, 0.0.26):

| Count | Before | After |
|---|---:|---:|
| total heap allocs in `fast_table` | 74 | 37 |
| allocs inside `cli.help` (std) | 33 | 33 |
| allocs in `aorte/fast.blood` | 41 | 4 |
| passes over help text per node | 2 | 1 |
| `name_order` comparator string clones | 2 per compare | 0 |

The remaining 4 allocations are the output vectors (nodes, flags, long slots,
fields); the two sort buffers are gone (build_long_slots/build_fields insert
directly in name order). All table strings are SSO. A
`@budget(max_heap_allocs: 37)` test in `aorte/fast_tests.blood` pins the total,
and the existing `@budget(max_heap_allocs: 0)` scan budget and S2 40-flag
lookup bound (<=7 compares) remain green. Timing for `fast_table_build_ns` /
`fast_table_build_avg_ns` is **not re-recorded here**: the shared host stayed at
load 20-40 through the change (above the <8 guard), so no new ledger record was
written. Run `bench/quiet-bench.sh` on a quiet host to record it.

## Head re-measurement (2027-01-01, ABBA ratios only)

The 0.0514 record above was taken before fifteen waves of scanner changes
(parity grids, aliases, built-in `-h/--help` and `-V/--version`, node-local
field resolution, the attached-toggle probe, the hit-mask clamp). This section
re-measures `fast_scan_ns` / `parse_ns` on the fixed scanner (the `long_bound` fix), host
`Mac-mini-2.local` (arm64), Blood 0.0.29. The 1-minute load stayed in the
50s-70s for the whole session, so again only interleaved A,B,B,A ratios
(`bench/abba.sh`, same `bench` binary built from the tree) are recorded; the
nine new `kind=ratio` records are appended to `bench/ledger.jsonl` with
`toolchain: blood 0.0.29`, `date: 2027-01-01` and their loads.

| Comparison | Metric | ABBA ratio A/B | Spread | Load before → after | Reading |
|---|---|---:|---|---|---|
| head before the fix, 5 pairs | `fast_scan_ns` / `parse_ns` | 0.3735 | 0.0146..0.8881 | 61.78 → 68.03 | above 0.08: triggered the regression check |
| head before the fix, 9 pairs | `fast_scan_ns` / `parse_ns` | 0.3807 | 0.0155..2.3504 | 60.56 → 62.21 | same, noise-dominated |
| noise floor before the fix | `fast_scan_ns` / `fast_scan_ns` | 4.2745 | 0.0531..12.2340 | 66.14 → 70.24 | session noise floor for the scan side |
| noise floor before the fix | `parse_ns` / `parse_ns` | 0.7901 | 0.3750..1.8772 | 71.19 → 69.54 | parse side noise floor |
| base `634fd8a` vs head, 7 pairs | `fast_scan_ns` / `fast_scan_ns` | 0.5357 | 0.0786..1.6369 | 72.47 → 62.76 | inside the 4.3x scan noise floor; ABBA cannot resolve it |
| head after the fix, 5 pairs | `fast_scan_ns` / `parse_ns` | 0.1530 | 0.0440..1.0297 | 55.21 → 52.88 | one pair hit 1.03, inside the scan-side noise floor |
| **head after the fix, 9 pairs** | `fast_scan_ns` / `parse_ns` | **0.0436** | 0.0150..0.1114 | 53.39 → 47.09 | **scan well under parse (about 23x median, at least 9x on the worst pair); every pair ratio < 0.12** |
| noise floor after the fix | `fast_scan_ns` / `fast_scan_ns` | 0.2075 | 0.1107..1.7674 | 50.56 → 51.73 | scan side noise floor (spread includes 1) |
| noise floor after the fix | `parse_ns` / `parse_ns` | 1.0355 | 0.7247..1.9425 | 53.03 → 53.60 | parse side noise floor |

**What regressed.** Per-pair ABBA ratios of single-process averages of a
20-50 ns loop are noise-dominated (the scan self-comparison floor here has a
median of 0.21 and a spread reaching 1.77), so the regression was confirmed on
the lower envelope instead: 20 alternating runs of the bench binary, minimum
`fast_scan_ns` per tree. Base `634fd8a` 19 ns, head `217a6f7` 54 ns (54 ns in
all 20 runs), `parse_ns` unchanged (min 520 vs 494 ns). Root cause: the
`ensures` contract added to `lookup_long` calls `lookup_bound_ok`, which called
`search_bound` — a `for i in 0..64` totality loop that ran on every long-option
lookup (the `--tls` token in the bench argv): ~64 extra iterations, ~33 ns per
scan, 2.8x on the scan itself. Fix: `Node.long_bound` is computed once in
`add_node` (`search_bound(long_slots.len())`) and `lookup_bound_ok` compares
`r.compares <= n.long_bound`; same invariant, still checked, no behaviour
change. After the fix the same probe gives 21 ns minimum.

**Reading.** With the fix, the fresh 9-pair record is 0.0436 (spread
0.0150..0.1114, load 53→47): `aorte.scan` is still well under `aorte.parse`
(about 23x at the median, at least 9x on the worst pair), consistent with the
0.0514 record of 2026-12-31 (spread 0.0027..0.2089, load 126→118) that it
replaces as the headline. The 5-pair 0.153 median is not evidence of a
regression: the scan-side self-comparison spread in this session includes 1 and
one pair ratio reached 1.03 from a single preempted sample. The startup
wall-clock axis was not re-measured and stays **unmeasured**.

## Honest reading

Use `aorte.prepare<T>(ext)` once per process, then `aorte.parse_prepared`,
`man_prepared`, `markdown_prepared`, `candidates_prepared`, `explain_prepared`.
The remaining gap to the 0-alloc / 60 ns-per-token budgets is a std.cli API
question: it needs a spec that can be reused across parses upstream. The binary
size budget (S5, ≤ +15 KB) is now met: the aorte Ping binary is 18 B larger than
the std.cli Ping binary (`binary_delta_bytes`, both 0.0.26 and the 0.0.29
re-measurement), down from 66 274 B; clap was 115 435 B smaller than aorte in
the historical 0.0.26 measurement (`startup_clap_bytes` vs
`startup_aorte_bytes`, clap not rebuilt on 0.0.29 or 0.0.30). On 0.0.30 the
scan/parse ABBA ratio (2027-01-01) is 0.0799 over 9 pairs (spread
0.0197..0.8583, load 42→56), every pair below 1; the 0.0.29 records (0.0436
spread 0.0150..0.1114, and 0.0514 spread 0.0027..0.2089) stay in the ledger as
history. The process-startup ratio is unmeasured (1.3850, spread
0.9081..1.7592, noise floor 0.83-2.29× on the 0.0.30 self-comparisons).
