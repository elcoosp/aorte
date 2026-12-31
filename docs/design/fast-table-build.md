# Fast-table build: profiling and design

Scope: `aorte.fast_table(spec, ext)` in `aorte/fast.blood`, measured by
`bench/main.blood` as `fast_table_build_ns`. Related claims: `bench/CLAIMS.md`
rows for `aorte.fast_table` and the S1/C1 comparison.

## 1. Where the number comes from

`fast_table_build_ns` is a **single cold call** at the top of `bench.main`
(19 417 ns in the 0.0.26 quiet-window record). The clap number it was compared
against (`clap_build_ns`, 113 ns) is an **average over 50 000 loops** of
`Command::new(...).arg(...)` after warm-up. That 100x+ "loss" mixes two
different measurements: the first call in a process pays lazy binding, page
faults and one-time runtime setup, while clap's loop pays only command
construction. On the shared host (load 25-31, too high to publish) a repeated
`fast_table` call averaged ~2.7 us while the first call measured ~23 us, which
confirms the gap is mostly cold-start, not per-build work.

Still, steady-state table build was ~2.7 us against 113 ns for clap, so there
was real work to cut. `bench/main.blood` now also records
`fast_table_build_avg_ns` (average of 200 builds after one warm-up, same
footing as clap's loop) and passes `spec` without a needless `.clone()`.

## 2. Brainstorm: options considered

1. **Build the table from `cli.Spec` alone without rendering help.** Rejected:
   `cli.Arg`'s role/spellings (`short`, `long`, `value_name`, positional) and
   `cli.Cmd`'s hidden/test fields are private to `std.cli`; only
   `cli.Spec.field`/`find_option`/`find_child` and `cli.help` are public
   (ARCHITECTURE.md §2.1, ADR-0009). Asking upstream for a spelling accessor
   would be an ADR-0015 upstream-first change, outside this scope.
2. **Cache `FastTable` globally or behind a prepared type.** Rejected for this
   change: `fast_table` returns an owned table and the API contract is a fresh
   table per call; a cache needs a new type/keying design and does not reduce
   the build itself (it would also hide the cost from the benchmark).
3. **Keep `parse_help` / `CommandDoc`, trim its allocations.** Rejected:
   `parse_help` is shared with man/markdown/explain and must keep the full
   `CommandDoc` shape. The fast table needs only usage, option spellings,
   arguments and subcommand names, so the intermediate is wasted work.
4. **Direct single-pass byte parser over `cli.help` output.** Chosen: one pass
   over the help text, no `CommandDoc`, no `lines()` Vec, no per-line trim
   copies, no `split` allocations, and index-only sorting for the lookup
   tables.
5. **Pre-size all table vectors once** (chosen alongside 4): nodes bounded by
   `spec.cmds.len()`, flags by `spec.args.len()`, long slots by the node's flag
   range, field order/out by the flag count.

## 3. Chosen design

`add_node` still calls `cli.help(spec, cmd, .All)` once per node (the only
public bridge for spellings), then scans the returned string byte by byte:

- Lines are found by `\n`; leading/trailing ASCII whitespace is skipped by
  index. Section headers (`Usage:`, `Arguments:`, `Options:`, `Commands:`) are
  compared bytewise in place. No `Vec<str>` of lines and no `trim()` copies.
- The `Usage:` line is stored as a `(start, end)` range into the help text.
  `usage_has(text, ua, ub, spelling)` scans that range outside `[...]` and
  compares tokens by index: no token `Vec`, no `tokens_has(req.clone())` per
  option.
- Each `Options:` row is split in one pass over the row: comma-separated
  commas and the first space in each part are found by index; `--long`/`-short`
  are copied once into their final `FlagSpec`, and the value bounds are kept
  instead of copying the metavar. `value_arity_range` counts space-separated
  non-whitespace segments directly.
- `spec.find_option` is called once per flag (as before), but the spelling is
  passed as a read-borrow with no per-flag clone. `negated_by`/`delimiter_of`
  borrow the field the same way.
- `build_long_slots` binary-searches the sorted output and inserts each
  `LongSlot` directly (one output buffer, no order-index buffer), cloning the
  name once when inserting. `build_fields` does the same for the binary-search
  table and keeps the first flag index per distinct field.
- `build_short_slots` reads `flags[i].short` in place (no per-flag clone).
- `fast_table` pre-sizes `nodes`, `flags`, `fields`; `build_long_slots` and
  `build_fields` pre-size their single output buffer with `Vec.with_capacity`.

## 4. Structural profile (0.0.26, `FastServe`: 2 flags, 1 node)

Measured with `@budget(max_heap_allocs: N)` binary search on a helper that
receives a pre-built `cli.Spec` (so `cli.describe` is excluded):

| Count | Before | After | Change |
|---|---:|---:|---:|
| heap allocations, total build | 74 | 37 | -37 (-50%) |
| heap allocations inside `cli.help` (std) | 33 | 33 | unchanged |
| heap allocations in `aorte.fast.blood` | 41 | 4 | -37 (-90%) |
| passes over help text per node | 2 (`lines()` + section walk) | 1 (byte walk) | -1 |
| `CommandDoc` strings per option | 6 + help/env/default scans | 0 | eliminated |
| per-option `req.clone()` / token scans | 2 `Vec` clones + 2 scans | 0 allocs, 2 direct scans | eliminated |
| `value_arity` splits per option | 1 `Vec` + trims | 0 allocs | eliminated |
| string clones in `name_order` comparisons | 2 per compare (`long` + `fields` tables) | 0 | eliminated |
| string clones per flag in slot tables | `short` + shifted `long`/field names | 1 output clone per long slot/field | eliminated shifts |
| `spec.find_option` calls per option | 1 | 1 | unchanged |
| `ext.negations`/`delimiters` scans per option | 1 each | 1 each | unchanged |

The remaining 4 allocations are the output storage itself: the `nodes`,
`flags`, `long_slots`, `fields` vectors. All strings in the 2-flag table are
SSO (<=23 B). The 33 allocations in `cli.help` are std-owned and cannot be
removed from `aorte` (option 1): they are a hard floor for any build that
takes a `cli.Spec`, because `cli.Arg` exposes only `field` and the spellings
are reachable only through rendered help.

S2 is unchanged: `fast_tests.blood` still asserts 40 long flags resolve in <=7
binary-search compares, the short path is still the direct byte map, and the
3-level subcommand lookup bound test stays green.

## 5. Proof / checks

Structural proof (host busy, load >8, so no timing claim is published):

- `blood test aorte/fast_tests.blood` - 28 tests, including the
  `@budget(max_heap_allocs: 37)` build budget and the existing
  `@budget(max_heap_allocs: 0)` scan budget.
- `blood test aorte/parity_tests.blood aorte/adversarial_tests.blood
  aorte/from_found_tests.blood aorte/differential_tests.blood
  bench/lookup_count_tests.blood` - all green (differential/fuzz parity with
  `std.cli` unchanged).
- `blood check` and `blood lint` - check ok; lint introduces no new warnings
  (total advice lines 211 -> 197; the changed build code is lint-clean).

Timing is deliberately not claimed here: the shared Mac stayed at load 20-40
through the change. `bench/quiet-bench.sh` (which refuses load > 8) is the
tool to record `fast_table_build_ns` and the new `fast_table_build_avg_ns` in
`bench/ledger.jsonl` when the host is quiet.

## 6. What remains

- `cli.help` is now the whole remaining cost of table construction (33 of 37
  allocations and most of the time), once per node in the command tree. Cutting
  it needs either an upstream `cli.Spec` spelling accessor (upstream-first) or
  a caller-owned cached table built from pre-rendered help, both outside this
  change.
- The cold first-call figure will always include one-time std/runtime setup;
  compare `fast_table_build_avg_ns` to `clap_build_ns` when recording the
  command-construction axis.
