# Changelog

## v0.1.3 — 2027-01-01

Toolchain pin 0.0.28 -> 0.0.29, the proof-first invariant registry, and the
parity grid that closed the last two T4 tiers.

### Upgrade notes
- Blood 0.0.30 (2027-01-01): pin moved 0.0.29 -> 0.0.30, `package.lock`
  refreshed (`config`/`toml`/`verify` moved), `blood rewrite --to 0.0.30`
  needed no source change, and check, lint and the full suite are clean on the
  new toolchain with no new lint finding.
- Blood 0.0.29: `package.lock` refreshed (`config`/`toml`/`verify` moved). New
  lint advice `trivial_alias` and `forwarding_twin` fires on six public
  entry points whose printed fix removes them; they are kept for the superset
  contract and recorded in `PROOF_HOLES.md`.

### Added
- Bounded parity across the alternative entry points: `parse_prepared`,
  `parse_with` and `parse_bytes` agree with `aorte.parse` on accept/reject,
  error kind and decoded field values over the 585-argv GridCli grid, and
  `parse_bytes` agrees with `cli.parse_bytes`. No divergence found.
- Fast scanner parity for the std.cli built-ins: `ScanError` gained
  `Help { level }` and `Version { }`, returned for `-h`/`--help` and (on a
  versioned spec) `-V`/`--version` exactly as `std.cli` returns
  `cli.UsageKind.Help` / `cli.UsageKind.Version`; `FastTable` gained
  `has_version`; the level distinguishes `-h` (Short) from `--help` (Long);
  a spec that declares its own `--help`/`--version` spellings keeps them as
  ordinary options. The built-in row is no longer registered as a flag with an
  empty field, and declared spellings are no longer dropped.
- `inv.toml` invariant registry (23 invariants) with `aorte/inv_tests.blood`
  and the committed tier ratchet `inv.baseline.toml`: a tier may only drop, and
  a drop must lower the baseline in the same change.
- Bounded exhaustive proofs replace fuzz residue for the 13 invariants that were
  T4 (tiers today T0=8, T2=15, T4=0).
- Third bounded parity grid: `Grid3Cli`, 1464 argvs over the short-cluster and
  attached-value grammar (INV-06 and INV-07). It found no new fast-scanner
  divergence from `std.cli`.
- Zero-allocation fast accessors: `fill_words_at`/`fill_words`,
  `fill_extras_at`/`fill_extras`, `text_view_at`/`text_view` (INV-22), and the
  `with_repeat` policy for repeated delimiter-split fields.
- `bench/abba.sh` comparative harness and `bench/ABBA.md`.
- `Scratch.with_full_spill`: attaches spill buffers that lift the fast scanner's
  hit and arity-extra capacities beyond `SLOTS` (32), so a scan that used to
  return `ScanError.Overflow { slot: "hits" | "extras" }` now matches
  `std.cli`. Opt-in: a caller that attaches nothing keeps the fixed capacity
  and the typed refusal, and the buffers are pre-allocated when the scratch is
  prepared, so the first 33 spills allocate nothing.
- Parity grids to argv length 4 in both lanes: `aorte.parse` and the fast
  scanner each compare the same 43 959 vectors over the five grid alphabets
  (GridCli 4681, Grid2Cli 11111, Grid2NestCli 4681, Grid3Cli 16105, AliasCli
  7381). No divergence found. The alternative entry points (`parse_prepared`,
  `parse_with`, `parse_bytes`) run the 585-argv GridCli grid to length 3.
- Mutation sweeps over 18 of the 19 library modules (`package.blood` is the
  manifest): every non-equivalent surviving mutant is pinned by a test, and
  the equivalent ones are recorded in `STATUS.md`.

### Fixed
- Fast scanner parity on a mixed node (a positional plus subcommands,
  hand-written through the public `cli.Spec` API): positionals are now counted
  per level, so `[add]` on a node with a required positional fails
  `MissingRequired` like `std.cli` instead of being accepted, and `[x, add]`
  is accepted like `std.cli` instead of failing `UnexpectedArgument`. Found by
  the 156-argv mixed-node parity grid.
- Fast scanner parity for an optional positional declared before a required
  one: requiredness is now read as a slot (tokens up to the last required
  row), so a defaulted optional positional fills in order like `std.cli`, and
  a node whose greedy `[NAME]...` rest positional precedes a required one is
  refused with `MissingRequired` like `std.cli` instead of accepting operands.
  Found by a 340-comparison grid.
- Fast scanner parity for a required option on an ancestor node: descending
  into a subcommand no longer forgets the parent's unmet required flags, so
  `add leaf` on a spec whose `add` requires `--name` fails `MissingRequired`
  like `std.cli`. Found by a 259-argv grid.
- Subcommand and long-option aliases declared on the spec (`@cli.Command(alias: ...)`,
  `cli.Attrs` `aliases`) are read from the help `Commands:` and `Options:` rows:
  the fast table split the `Commands:` row only on its first two-space run and
  dropped a node rendered as `rm, delete`, so `rm` and `delete` were refused
  where `std.cli` accepted them. Every comma-separated spelling after the
  canonical name now registers as an alias of the same node, and the aliased
  long spelling (`--strong`) resolves to the flag's one index. Found by the new
  820-argv AliasCli parity grid.
- Fast scanner parity with `std.cli` found by the 585-argv grid: unknown
  subcommand tokens, `--` at a subcommand-only root, value-before-duplicate
  error precedence, and repeated delimiter-split fields.
- Fast scanner parity found by the extended grids (1111 + 585 argvs): an
  attached value on a value-less or negated flag now raises the new
  `ScanError.UnexpectedValue`, an unknown long option on an
  `allow_hyphen_values` node is refused instead of swallowed, and an extra
  positional on a node without rest fails `UnexpectedArgument` immediately.
- `clear_hits` no longer indexes past the fixed hit mask on nodes with more
  than 512 flags.
- Fast table build allocation budget 39 -> 37; `describe_ping` budget 3 -> 2.

### Changed
- The workspace pin is Blood 0.0.30. `bench/CLAIMS.md` carries a 0.0.30
  ratio-only re-measurement: `fast_scan_ns`/`parse_ns` 0.0799 over 9 ABBA
  pairs (spread 0.0197..0.8583), binary size +18 B; the absolute timings stay
  historical 0.0.26 measurements because no quiet host was available.
- `aorte.fast_table(spec, ext)` now takes the spec by move and keeps it in the
  table: a caller that reuses a spec must pass `spec.clone()`. `ScanError`
  gained `InvalidValue` (a toggle-typed flag with a bad attached value, as
  `std.cli` reports it), `FastTable` carries the spec, and `FlagSpec` gained
  `aliases`. A bare scan still allocates nothing; an attached toggle value asks
  `std.cli` once and allocates.

- Lint advice residue cleared from 170 diagnostics to 7 documented,
  superset-forbidden ones.

## v0.1.2 — 2026-12-29

Blood 0.0.26, caps fixed for consumers, and the audit wave (S1-S8, D1-D8, P1-P7).

### Upgrade notes
- Blood 0.0.26: `package.lock` moved, `verify` is a real dependency of `aorte`.
- Caps ceiling is `[.Env, .Stdio, .Fs]` only: `.Tty` was never used, and the
  multicall entry point reads argv0 through `std.os.argv0_bytes()` (`.Env`).
- `Ext.explain = true` no longer dispatches the directives on its own — call
  `Ext.with_explain()`, which installs the dispatch hook. A binary that never
  opts in no longer links the explain stack (`+18 B` over `std.cli` instead of
  `+66 274 B`).

### Fixes
- `scan` refuses a non-ASCII short cluster instead of trapping on the byte slice;
  `--no-<flag>=v` is refused like `std.cli`.
- Fast path enforces required fields, operands, subcommands, arity > 1 and
  relations; `parse_fast` auto-validates.
- Renderers: roff escapes a leading `'` and every interpolated field; shell
  script names; markdown backticks and fences; golden JSON through
  `std.json.encode`.
- Config: secrets are redacted through `std.Redacted`, files load through
  `pkg/config` with the real path in `File` provenance, field-named env
  fallback is opt-in (`Bind.env_fallback`).
- `provenance_note` matches the option's bind; `--aorte-suggest` stops at `--`
  and is gated on `explain`; `rich_render` carets are unicode-aware; `sanitize`
  drops bidi and zero-width code points; multicall strips consumed tokens.
- Perf: binary-search long flags, direct short map, hit bitmask (27 ns pure
  scan, 42 ns with the argv clone); field handles, positional spill, per-accessor
  allocation budgets.

## v0.1.0 — 2026-12-27

First release. The CLI experience layer for Blood, a strict superset of `std.cli`.

### Model and metadata
- `aorte.CommandDoc` (`parse_help`, `OptionDoc`, `ArgumentDoc`) — a structured
  model parsed from `cli.help(spec, cmd, .All)`, the only public help surface.
- `aorte.Ext` — a value carrying aorte-only metadata: examples, config binds,
  providers, deprecations, relations, negations, delimiters, aliases.

### Entry points
- `aorte.parse`, `parse_bytes`, `parse_with`, `run`, hidden `--aorte-explain` /
  `--aorte-diagram` / `--aorte-suggest` directives.
- `aorte.prepare<T>` + `parse_prepared`, `man_prepared`, `markdown_prepared`,
  `candidates_prepared`, `explain_prepared`.

### Fast path
- `aorte.fast_table` + `aorte.scan` into a caller-owned `Scratch`:
  **45 ns per 3-token argv, zero heap allocations** (blood 0.0.25,
  `mac-mini-2.home` arm64, 2026-12-27; `bench/ledger.jsonl` S1 `fast_scan_ns`,
  `fast_scan_heap_allocs`), for `aorte.parse` 654 ns (`parse_ns_per_call`;
  10 allocs in `heap_allocs_parse_total` on 0.0.23). Subcommands with aliases,
  `--no-<flag>` negation, declared `require`/`conflict` relations, delimiters,
  typed accessors.
- `aorte.FromFound` + `parse_fast<T>`, with `tools/aorte-gen/gen.py` emitting
  the glue from the struct source.

### Layers
- Sources: Cli > Env > File > Default with provenance and `[redacted]` secrets.
- Multicall: argv0 dispatch, `--aorte-as`, busybox first-arg mode.
- Completion: bash/zsh/fish bridge plus powershell, elvish and nushell emitters
  and the `__complete` reply protocol, including typed completion providers
  registered with `Ext.provider`.
- Docs: roff man page and markdown tree from the same model.
- Diagnostics: edit-distance suggestions, control-character sanitization,
  rustc-style caret renderer, `registry.toml` reader.

### Proof and tests
- 118 tests; adversarial suite covering control bytes, multibyte UTF-8,
  malformed JSONL/registry/transcript input, and hostile argv.
- Differential lane: `argv-golden-v1` reader, 10-case parity matrix, a
  43-vector `argv-golden-v1` parity corpus covering required fields, empty enum,
  unexpected operands, arity > 1, `--no-` negation, empty `--name=` values and
  `--` (gate G1 asserts ≥ 30), and a 60-case generated fuzz corpus comparing
  the fast path against `std.cli`.
- `pkg/verify` model of the scanner phase FSM with `Proof.Proved` asserted on
  the scanner phases.
- Bench harness (`bench/`) with `bench/CLAIMS.md` and `bench/ledger.jsonl`.

### Known limits
- Zero-allocation and 60 ns/token budgets are met only on the opt-in fast path;
  `aorte.parse` is bounded by `std.cli` (spec clone + `Matches`).
- The fast path is flat-command + subcommand shaped: no env fallback, no
  `arity > 1`, no grouped options.
- No argfiles by design.
