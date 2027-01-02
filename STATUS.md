# aorte — status

```yaml
updated: 2027-01-01
toolchain: blood 0.0.30
phase: R1–R6
tests: 409 passing
lint: clean (0 warnings, 7 advice)
```

## Handoff log

- 2026-12-26 — Recon + spikes (see ARCHITECTURE.md §2.3): const tables with `str`
  are legal (not `@derive(Copy)`); external deriver refused (`schema trait without
  deriver`) → `aorte.Ext` is a value; `cli.Arg`/`Cmd` help is private → the model
  is parsed from `cli.help(spec, cmd, .All)`.
- 2026-12-26 — Second pass: differential harness, rich caret renderer + AOR
  registry reader, argv draw generator, `pkg/verify` scanner model, todo example.
- 2027-01-01 — Release profile lane: `blood test --release` is clean (319/319,
  117s) and now runs in `tools/sanitize.sh --release-test` and the CI
  `sanitizers` job; see the section at the end of the log.

## Shipped

| WI | Module | Tests |
|---|---|---|
| 1.1 | `aorte/model.blood` — `CommandDoc`, `OptionDoc`, `ArgumentDoc`, `parse_help`, `names` | 4 |
| 2.1 | `aorte/parse.blood` — `parse`, `parse_bytes`, `run`, `directive`, `spec_for` | 7 |
| 2.1 | `aorte/explain.blood` — `explain_text`, `diagram_text`, `diagram_mermaid` | — |
| 2.3 | `aorte/budget_tests.blood` — measured 10 heap allocs, ledger S1 | 1 |
| 3.1 | `aorte/source.blood` — `resolve`, `explain_rows`, `load_file_values`, redaction | 6 |
| 3.2 | `aorte/multicall.blood` — `base_name`, `resolve_call`, `call_help` | 6 |
| 4.1 | `aorte/shells.blood` — bash/zsh/fish bridge + powershell/elvish/nushell, `__complete` | 8 |
| 4.3 | `aorte/man.blood`, `aorte/markdown.blood` | 6 |
| 5.1 | `aorte/diag.blood` — `distance`, `suggest`, `sanitize`, `rich_render`, `parse_registry`, `code_for` | 5 + 2 |
| 6.1 | `aorte/draw.blood` — Spec-shaped random argv from `std.Tape` | 3 |
| 6.2 | `aorte/scanner.blood` — `verify.Model` over Phase × Tok, proved, transition law on `ensures` | 5 |
| 6.3 | `aorte/golden.blood`, `aorte/transcript.blood`, `aorte/differential.blood` (lane reads `specs/golden/greet-v1.jsonl`) | 3 + 2 + 4 |
| 7.1 | `examples/greet`, `examples/multicall`, `examples/config-layered`, `examples/todo`, `examples/orm` | 17 |

## Security & performance (this pass)

- Adversarial suite: `aorte/adversarial_tests.blood` — 21 tests over control
  chars, multibyte UTF-8, NULs, hostile argv, malformed JSONL/registry/transcript
  input, path-shaped argv0, large operand lists and a 200-line golden stream.
- Found and fixed a real trap: `sanitize` sliced argv per byte and trapped on any
  multibyte character (`utf8_boundary`). Now char-aware, drops C0/DEL/C1, keeps
  text intact. Same class of fix applied to `quoted` (elvish) and `near_miss`.
- Every echo surface sanitizes: `rich_render`, `explain_text`, `explain_rows`
  (plus secret redaction), `call_help`, `complete_reply`.
- Perf: `bench/main.blood` measures parse and help render; ledger records
  435 ns/call (380 ns with a prebuilt spec via the new `parse_with`), help render
  1.05 µs. Budgets in `bench/slo.toml`; S7 is met, S1 ns/token and allocations
  stay open and are documented in `bench/CLAIMS.md`.

## Performance pass

- New `aorte.Prepared` (`aorte/prepared.blood`): `prepare`, `parse_prepared`,
  `man_prepared`, `markdown_prepared`, `candidates_prepared`, `explain_prepared`.
- Measured (release, 50k iters): parse 532 ns → 470 ns with `prepare`; man render
  2.86 µs → 0.67 µs (4.3×). Breakdown in `bench/CLAIMS.md`: describe 146 ns,
  spec clone 131 ns, `cli.matches` 401 ns, decode ~60 ns — all inside std.cli.
- Ceiling documented: `cli.Spec` is `move`-only and opaque, `cli.Matches`/`Hit`
  are sealed, so a >4× parse win needs a compiler-side deriver (ADR-0004).

## Fast path (broke the ceiling)

- `aorte/fast.blood`: own scanner `aorte.fast` / `aorte.scan` / `aorte.Found`
  with typed accessors. Bench: **80 ns** per 3-token argv (vs 470 prepared,
  530 parse) and **3 heap allocs** (vs 10), pinned by `@budget(3)`.
- Differential parity with `aorte.parse` on a 10-case argv matrix (flags,
  `--name=value`, clusters, `--`, unknown, missing value).
- Reference implementation read at `~/.capy/work/blood-ref/std/cli/*` (matches,
  parse, hits) to confirm the ceiling is the `move`-only spec + sealed `Matches`.

## Fast path v2 (zero alloc, full table)

- `aorte/fast.blood` rewritten: `FastTable` (tree), `Scratch` (32 slots,
  argv-index hits), `scan` (long, `=value`, `--no-`, clusters, `__dd__`,
  subcommands, rest), typed accessors, `validate` for relations.
- `aorte/from_found.blood`: `FromFound` trait + `parse_fast<T>`.
- `tools/aorte-gen/gen.py`: emits the `FromFound` impl from the struct source;
  `examples/greet/fast.blood` is its output and is tested against `aorte.parse`.
- Measured: **57 ns**, **0 allocs** (`@budget(0)`), table build 24 µs once —
  vs 530 ns / 10 allocs for `aorte.parse`. Parity: 10-case matrix + 60-case
  generated fuzz corpus + value comparison against std.
- `Ext` gained `require`, `conflict`, `negate`, `delimiter`, `alias`.

## 0.0.25 upgrade (2026-12-27)

- `workspace.blood` now pins `toolchain: "0.0.25"`; `blood pkg update` re-pinned
  config/toml/verify. `blood rewrite --to 0.0.24 --from 0.0.23` previewed as 0
  files.
- One 0.0.25 fallout fixed: `markdown_from_doc` kept example field views in the
  output vec (`view_escapes`); the two held fields are cloned now.
- `blood check` ok, `blood lint` 0 warnings, 118 tests pass.
- Bench on 0.0.25 (noisy shared machine, min of 4): `scan` 45 ns / 0 allocs,
  `parse` 654 ns, `man_prepared` 750 ns.

## Open

- S1 zero-alloc: measured 10 allocs (spec rebuild + std `Matches` copies); needs
  a frozen spec.
- R7: fibrine dogfood and the launch posts.
- Dogfood: `pkg/clot.aorte` in the clot repo (commit a486bdd) derives the man
  page, markdown and completion candidates from `clot.cli.help_text()` — additive,
  no second command table, 4 tests, lint clean. The `clot.cli` parser itself was
  left alone: its error strings are a frozen contract in `adversarial_tests.blood`.
  Launch copy is in `docs/internal/launch.md` (formerly `docs/launch.md`).

## Fuzzing (coag dogfood)

- `fuzz/` is a workspace member driving five coag targets (completion, man_roff, provenance,
  config_file, argv) with coag 0.1.0 pinned by tag in `fuzz/package.lock`; `fuzz/ledger/*.jsonl`
  is the reference run (seed 0xC0A9_0001, 1024 execs, 2 workers) and `blood test -k gate` ratchets
  against it. Swarm: 8 seeds × 5 targets × 2M execs, 0 failures.
- The properties found two defects, fixed in 986f5cf: `roff_escape` escaped only the first line's
  leading dot, and `load_file_values` accepted a keyless `= value` line.

## Audit wave R8 (swarm)

- S1: `scan` sliced a multibyte short cluster by byte and trapped; now refuses any non-ASCII byte in a
  short cluster with `ScanError.UnknownFlag` before slicing (932d783, repro tests in adversarial_tests).
- S2: `FastTable` carries policy bits (required, arity, last_wins, positionals, requires_subcommand,
  relations); `scan` enforces them, `parse_fast` auto-validates relations, `aorte/parity_tests.blood`
  compares accepts, values and error kinds with std.cli (fe6a02a).
- S3/S6: `roff_escape` guards a leading `'` too and every interpolated roff field is escaped; shell
  script names escaped; nushell stops mutating help text; markdown backticks/fences; golden JSON via
  `std.json.encode` with a malformed-line count (d22c8b1).
- S8b/c/d/e: `provenance_note` matches the option's bind; `--aorte-suggest` stops at `--` and is
  gated on `ext.explain`; `rich_render` carets are unicode-aware on sanitized text; `sanitize` drops
  bidi and zero-width; `multicall` `base_name` handles `\` and trailing separators and
  `resolve_call_args` strips consumed tokens (e25e717).
- S5: coag targets `scan_vs_cli`, `bytes_total`, `determinism` replace the std-only argv target
  (1f5524d); the gate runs one worker so the ratchet baseline is stable.
- `verify` is a real dependency so an external consumer can build aorte; verified from an empty
  directory at a413e0e (pkg lock -> check -> test).
- Open from the audit: S4 (Redacted), S7 (real TOML + file path provenance), D1 run_layered, D2-D8,
  P1-P7, S8a/h/i.

## Audit wave (second)

- S4: `Resolved` keeps the secret behind `std.Redacted`; the rendered value is `[redacted]` for
  secret binds and the Show impl redacts, so a renderer cannot leak by accident.
- S7: config files go through `pkg/config` snapshot loaders and the `File` origin carries the real
  path; `load_file_values` no longer mangles quotes.
- S8a: a bind without `env` no longer reads an environment variable named like the field; opt in
  with `Bind.env_fallback` / `Ext.bind_field_env`.
- D1: `aorte.run_layered<T>(ext, sources, body)` and `parse_layered` wire `ext.binds` into the entry
  point (Cli > Env > File > Default through `resolve`, `--aorte-explain` prints the real chain);
  `examples/config-layered` no longer hand-rolls an argv scanner. `aorte.run` and `aorte.parse`
  signatures unchanged.
- P1/P2: long flag names binary-searched from a per-node sorted slot list, shorts a direct byte
  map, duplicate detection a per-node hit bitmask instead of cloning `Scratch`; S2 (<=7 compares
  at 40 flags) is now a test. Measured 57 -> 40 ns on this host, 0 heap allocs.
- CI: `ci.yml` runs install + `blood pkg fetch` + load/check/lint/test on ubuntu; halyard job paused
  until prebuilt binaries land.

## Audit wave (third)

- D3: typed dynamic completion — `Provider { field, source: fn(Query) -> Vec<Item> }`, `complete_with`
  that descends to the subcommand node and resolves the field under the cursor, `cand\tdesc` replies,
  cobra directive bitmask, `--aorte-complete` / `__complete` dispatch.
- D4: man and markdown render a page per subcommand at every level (`man_pages` / `markdown_pages`),
  ENVIRONMENT from the real binds, SEE ALSO / anchors; root output unchanged.
- D5: opt-in Rich error style on the entry point (`ErrorStyle.Rich`, `run_rich`, `run_args_style`,
  colour only on a tty without `NO_COLOR`), AOR codes in the envelope, exit codes 0/1/2 tested.
- D7: `run_multicall<T>` one-call dispatch (consumed tokens stripped, per-call Ext, help on unknown).
- P3/P4/P5: sorted field table + `table.field(...)` handles and `*_at` accessors, caller-owned
  positional spill (`Scratch.with_spill`) for >32 positionals, `fill_rest`, per-accessor allocation
  budgets pinned in the tests + re-measured claims (field-name 8 ns vs handle 1 ns).

## Blood 0.0.26 upgrade

- `blood pkg update` (config/toml/verify moved), workspace pin 0.0.25 -> 0.0.26, rewrite applied.
- 0.0.26's undeclared-dep rule (#8925) made the coag packages direct deps of `aorte.fuzz` (campaign,
  corpus, report, fit, cov) with their own caps; the workspace grants for them are gone.
- coag blocked 0.0.26 at first (`coag.cov` used `verify.Proof` without declaring the dep); pinned
  coag **v0.1.1** once COAG-1 shipped the fix. `fuzz/` is back in the workspace members.
- Gate after the upgrade: `blood check` ok, `blood lint` 0 warnings, **232/232 tests**, fuzz gate and
  ratchet still green on the existing ledger.
- README badge and pins 0.0.25 -> 0.0.26; halyard job back on, installing the prebuilt binary.

## Blood 0.0.28 upgrade

- `blood pkg update` (config/toml/verify moved), pin 0.0.26 -> 0.0.28, rewrite applied, README bumped.
- coag v0.1.1 did not compile on 0.0.28 (`coag.report.fit_end` ownership); pinned **v0.2.5** and the
  `fuzz/` member is back in the workspace with `coag.cov` granted `.Fs`.
- Gate on 0.0.28: `blood check` ok, `blood lint` 0 warnings, **250/250 tests** including the 11 fuzz
  targets and their ledger ratchet.

## Lint advice cleanup

- Cleared 169 of 170 advice diagnostics at the source (needless clones, unused needs, Copy derives,
  fuzz private helpers/renames, discarded interpolation, clone-then-clear); only the public-API
  `lex_banned_suffix` on `aorte.parse_fast` remains, recorded in `PROOF_HOLES.md`.
- Gate: `blood check` ok, `blood lint` 0 warnings (1 advice), **263/263 tests**.
- Fast-table build budget: removed the two sort-buffer allocations in
  `build_long_slots`/`build_fields` (direct ordered insert); build ratchets
  39 -> 37 pinned by INV-23. Remaining 33 allocations are inside `std.cli.help`
  (std-owned spelling source), recorded in `PROOF_HOLES.md`.

## Parse-latency pass (ABBA)

- Profiled `aorte.parse` / `parse_prepared`: both are `cli.describe` + `cli.parse_spec`
  (`parse_prepared` adds the unavoidable `Spec.clone`); `cli.Matches`/`cli.Hit` are
  sealed and `cli.Spec` is `move`-only, so the per-call time is std.cli's and cannot
  be shortened from aorte without a fork. A baseline-vs-baseline ABBA record measured
  the noise floor (0.8734, spread 0.4837..6.4590, load 126..196).
- Attacked the aorte-owned scanner instead (`aorte/fast.blood`): long spellings are
  looked up through a `view str` slice (the owned `str` is built only on the error
  paths), short tokens read their byte once and build the `-c` text only on a
  duplicate, `name_order` compares through one `[u8]` view per operand, and
  `clear_hits` zeroes only the words the node's flag span can set.
- Scan probe (200k iters, 5 internal rounds, min, 15 alternating process runs per
  side, measured while the 1-minute load sat near 180): 21 -> 19 ns per 3-token
  scan, labelled indicative only. ABBA record for `fast_scan_ns` appended
  (0.3617, spread 0.0903..2.9235, load 185): the spread is wider than the
  harness can resolve here, so the ratio is unmeasured, not a claim.

## Tier ratchet (T4 -> T2 bounded counts)

- Lowered INV-10, INV-11, INV-12, INV-13 and INV-18 from T4 to T2 with
  bounded exhaustive character-class proofs (4681 strings each, 8-char
  alphabet, length <= 4); the hostile-fixture tests stay as belt-and-braces.
  Tier counts: T0=8, T1=0, T2=7, T3=0, T4=8. `blood check`, `blood lint`
  (0 warnings, 1 deliberate advice), `blood test` (269 passed) green.

## Tier ratchet wave 2 (T4 -> T2 bounded counts)

- Lowered INV-15 (all 8 cli/env/file layer presence combinations), INV-16
  (259 strings of length <= 3 over {a, quote, backslash, LF, TAB, ESC} in
  every string field and both outcomes), INV-19 (all 12 cli.ParseError
  variants against live registry.toml plus every registry row) and INV-20
  (5 argv0 forms x 31 argument vectors = 155 dispatch inputs). T4 now holds
  INV-06, INV-07, INV-09, INV-17.
  Tier counts: T0=8, T1=0, T2=11, T3=0, T4=4.

## Blood 0.0.29 upgrade

- `blood toolchain install 0.0.29`, pin 0.0.28 -> 0.0.29 in `workspace.blood`, `blood pkg update`
  refreshed the lock (config/toml/verify moved to e81cbcb1b714). README badge and maturity
  pins, PROOF_HOLES state line and the CI install step updated.
- Gate on 0.0.29: `blood check` ok, `blood lint` 0 warnings, **273/273 tests** (including the
  11 fuzz targets and the ledger ratchet).
- 0.0.29 lint additions: `trivial_alias` (3) and `forwarding_twin` (3) hit public entry points
  whose fix removes them, so they are kept and recorded in PROOF_HOLES.md; the four
  `bool_param_flag` findings in `fuzz/fuzz.blood` were fixed by grouping the layer booleans
  into `aorte.fuzz.LayerHits`.

## Tier ratchet wave 3 (T4 -> T2 bounded counts)

- Lowered INV-09 (candidate counts 0..3 over {empty, a, b} x description
  presence x all 64 directive values, 512 replies per reply form, exact text
  for complete_reply/complete_reply_items/complete_no_desc_reply plus the
  cobra six constants as distinct powers of two) and INV-17 (all 37449
  transcripts of length <= 5 over an 8-line-kind console alphabet, parsed
  cases against an independent token-table oracle and the exact rewrite
  round trip/idempotence, including a malformed exit after a valid one).
  T4 now holds only INV-06 and INV-07 (std.cli parity).
  Tier counts: T0=8, T1=0, T2=13, T3=0, T4=2.


## Parse allocation escape re-measurement (2026-12-31, blood 0.0.29)

- Bracketed both `@budget` sites: `aorte.parse<Ping>` = 10 (1 argv literal,
  2 `cli.describe`, 0 `cli.with_version`, 7 `cli.parse_spec`), all std/caller
  owned; `cli.describe<Ping>` = 2, ratcheted from 3 to 2. No aorte allocation
  exists on either path; `parse_prepared`'s `cli.Spec.clone` costs the same 2
  allocations as `cli.describe`. PROOF_HOLES and bench/CLAIMS.md record the
  measured breakdown.

## Tier ratchet wave 4 (T4 -> T2 bounded argv grids)

- Lowered INV-06 (aorte.parse vs std.cli reference: accept/reject, error kind
  and decoded field values) and INV-07 (fast scanner vs std.cli: accept/reject,
  error kind and decoded field values) over all 585 argvs of length <= 3 from
  the 8-token alphabet {-n, --name=ana, --tag=a,b, --no-tls, add, --, x,
  --nope} for the GridCli spec.
- The grid exposed and fixed four fast-scanner divergences: unknown subcommand
  at a position before subcommand descent, `--` operand error kind, missing
  value vs duplicate precedence, and repeated hits on a repeatable field
  (with_repeat policy on FlagSpec). Existing corpus and fuzz mechanisms stay.
- Tier counts: T0=8, T1=0, T2=15, T3=0, T4=0. No T4 residue remains.

## Fresh-eyes audit (2027-01-01, blood 0.0.29)

- Documentation drift fixed against the tree: README test badge/quickstart (275 -> 277),
  fuzz section (coag 0.2.5, root `package.lock`, eleven targets, gate worker count),
  AGENTS/ARCHITECTURE toolchain pins (0.0.25 -> 0.0.29), ARCHITECTURE repo layout and
  historical perf labels, PROOF-FIRST T4 example.
- Verified state: `blood check` ok, `blood lint` 0 warnings with 7 deliberate advice
  (listed in PROOF_HOLES.md), `blood test` 277 passed; inv.toml 23 entries,
  tiers T0=8, T1=0, T2=15, T3=0, T4=0; PROOF_HOLES budget sites at
  aorte/budget_tests.blood:18/:36 and aorte/fast_tests.blood:880.
- Open finding (not changed, public API): `aorte.parse_with` and `aorte.run_layered_rich`
  have no callers or tests. (Resolved by the Captain's ruling and the next session:
  kept as retained surface, documented and covered - see below.)

## Retained surface coverage (2027-01-01, blood 0.0.29)

- Documented `aorte.parse_with` and `aorte.run_layered_rich` as retained public
  surface in ARCHITECTURE.md §6.1 and README's Usage section: kept for
  compatibility under the superset contract, not dead code.
- Added tests: `parse_with` decodes the same fields as `parse`, keeps the
  caller's spec usable, and refuses an invalid argv with the same error kind
  (INV-06); `run_layered_rich` returns the body's exit code on a valid argv
  (INV-15) and renders the rich error envelope carrying AOR-0008 on an invalid
  one (INV-19).
- Fixed the stale launch path: STATUS.md and milestones/R7.md now point at
  `docs/internal/launch.md`.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  281 passed, `blood test aorte/inv_tests.blood` passed.

## Tier ratchet wave 5 (T2 -> T1 contracts)

- Lowered INV-10, INV-11, INV-12, INV-13 and INV-18 to T1 by stating their
  postcondition as an `ensures` contract on the emitting function; the bounded
  4681-string exhaustive tests stay in each mechanism list as belt-and-braces.
- `aorte/diag.blood`: `sanitize` ensures `text_clean(r, 0, 0)` — no control
  (C0, DEL, C1), bidi, zero-width or line-separator code point, naming the
  exact set. `aorte/shells.blood`: `complete_reply_items` and
  `complete_no_desc_reply` ensure no such code point outside the reply's own
  newline/tab separators plus one newline per item and one tab per described
  item; `quoted` ensures the POSIX literal rule (`posix_quoted`), `pw_quote`
  every single-quote run is even, `nu_quote` every quote and backslash is
  escaped, `elvish_name` a bare safe key or a POSIX literal.
  `aorte/man.blood`: `roff_escape` ensures no line starts with `.` or `'`.
  `aorte/markdown.blood`: `cell` ensures no raw newline and every backslash,
  pipe and backtick escaped; `fence` ensures at least three backticks, nothing
  else, longer than any backtick run in the content.
- Enforcement was checked by mutation (removing the C0 filter from `sanitize`,
  the sanitize call from `complete_reply_items`, the `\&` insertion from
  `roff_escape`, the pipe escape from `cell`, the fence growth from `fence`,
  the single-quote escape from `quoted`, the quote doubling from `pw_quote`,
  the escaping from `nu_quote`, and the quoting from `elvish_name`): every one
  trapped with `ensures_violation` in the named function.
- Added nine mechanism tests; the contracts fire on the existing ones too.
- Tier counts: T0=8, T1=5, T2=10, T3=0, T4=0.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  290 passed, `blood test aorte/inv_tests.blood` passed.

## Tier ratchet wave 6 (T2 -> T1 contracts)

- Lowered INV-04, INV-09, INV-15, INV-19 and INV-20 to T1 by adding `ensures`
  contracts: `lookup_long` compare bound, completion reply shape and directive
  tail, `build_row` provenance precedence and shadow order, `error_code` closed
  usage-code set and `rich_render_color` code envelope, and `resolve_call` /
  `resolve_call_args` declared-name selection. Each contract was proven to fire
  by mutation (trap `ensures_violation`), and the bounded T2 tests stay in the
  mechanism lists as belt-and-braces. What the contracts cannot state (live
  registry read, full multicall precedence) remains recorded in
  `PROOF_HOLES.md`.
- Tier counts: T0=8, T1=10, T2=5, T3=0, T4=0. `blood check`, `blood lint`
  (0 warnings, 7 advice) and the full suite pass; `blood test
  aorte/inv_tests.blood` passes.

## Sanitizer lane (2027-01-01, blood 0.0.29)

- `blood test --asan` and `blood test --ubsan` both ran the full workspace
  suite clean: 297 passed, 0 failed, no sanitizer report (helper:
  `sh tools/sanitize.sh`).
- Added a `sanitizers` CI job (same bootstrap as the `blood` job) that runs
  both lanes on push and pull request; the existing `ci` job is unchanged.
- `--release` with `--asan` is not in the lane: 1108s and 14 verdict-store
  refusals (toolchain cache, not a repo defect). Coverage limits are recorded
  in `PROOF_HOLES.md`.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  297 passed, `blood test aorte/inv_tests.blood` passed.

## Parity grid wave 2 (2027-01-01, blood 0.0.29)

- Extended the bounded parity grid to the areas the first alphabet did not
  reach: `Grid2Cli` (1111 argvs from `--pair`, `--pair=x`, `x`, `--opt=a`,
  `--opt=b`, `--item=a`, `--no-tls`, `--no-tls=1`, `-1`, `--nope`: arity-2
  pair, last-wins option, repeated non-delimited Vec, negated flag with an
  attached value, allow_hyphen_values positionals) and `Grid2NestCli` (585
  argvs from `add`, `rm`, `-f`, `db`, `vacuum`, `--full`, `x`, `--nope`: rm
  `-f`, operand list, nested db/vacuum/purge subcommands).
- The grid found three fast-scanner divergences from `std.cli`: an attached
  value on a flag that takes none (including a negated flag) reported
  `UnknownFlag` instead of `UnexpectedValue`, an unknown long option on an
  `allow_hyphen_values` node was captured as an operand instead of
  `UnknownFlag`, and an extra positional on a node without `has_rest` was
  reported after later tokens instead of at the overflowing token (so
  `add x --nope` reported `UnknownFlag` instead of `UnexpectedArgument`).
- Fixed in `aorte/fast.blood`: `ScanError.UnexpectedValue` added and raised
  for attached values on value-less and negated flags; long options no longer
  consult `allow_hyphen_values` (single-hyphen tokens still do); `push_rest`
  now reports `UnexpectedArgument` at the overflowing token.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  302 passed, `blood test aorte/inv_tests.blood` passed.

## Parity grid wave 3 (2027-01-01, blood 0.0.29)

- Added the third bounded parity grid, `Grid3Cli` (1464 argvs of length <= 3
  from the 11-token alphabet `-v`, `-p`, `-vp`, `-pv`, `-vv`, `-p=80`, `80`,
  `--port=80`, `--`, `-z`, `x`): a boolean short, a value-taking short with a
  long spelling, clusters with a separated value (`-vp 80`) and an attached
  value (`-pv`), a repeated boolean short (`-vv`), the attached-equals short
  (`-p=80`, decoded as `=80` like `std.cli`), the long attached equals, `--`,
  an unknown short and an operand list.
- The grid found no new fast-scanner divergence: `aorte/fast.blood` was not
  changed. A wider probe over the same spec (39 cluster spellings, 60 880
  argvs) also matched `std.cli` on every vector.
- `inv.toml` INV-06 and INV-07 statements name the new alphabet and its 1464
  vectors; the two new mechanism tests are in both lists. Tiers and
  `inv.baseline.toml` are unchanged; the third grid table needs no policy
  opt-in.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  304 passed, `blood test aorte/inv_tests.blood` passed.


## Accessor edge cases (2027-01-01, blood 0.0.29)

- Gap 1 (shared policy names) from the blind review of node-local field
  resolution closed: `with_repeat` and `with_last_wins` resolved a field name
  through the table-wide first match, so on a spec reusing a field name across
  nodes (SharedPolicyCli `tag`/`opt` on `add` and `rm`) `rm --tag=a --tag=b`
  errored Duplicate where std.cli appends. The setters now apply to every flag
  carrying that field name; single-name behaviour is unchanged.
- Gap 2 (root-variant / default-action flags) was reverted after the second
  blind review: aorte cannot read cli.Arg requiredness through the public
  std.cli surface (the root help Usage line collapses a default action's
  required option to `[OPTIONS]`), so supporting default actions made the fast
  scanner accept an empty argv where std.cli rejects MissingRequired. The
  existing false reject (MissingSubcommand) is kept and the escape is recorded
  in PROOF_HOLES.md; INV-07 makes no root-variant parity claim.
- Regression test attached to INV-07; tier and `inv.baseline.toml` unchanged;
  README/STATUS test count updated to 306.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  306 passed, `blood test aorte/inv_tests.blood` passed.

## Negatable flag spelling (2027-01-01, blood 0.0.29)

- Bug (blind review, pre-existing): a hand-written `cli.Command` with a
  negatable flag (`cli.ArgRole.Flag { long: "tls", negatable: true }`) renders
  its help option row as `--[no-]tls`; `push_option_row` stored that spelling
  verbatim as the long name with an empty field, so the fast scanner rejected
  `--tls` as `UnknownFlag` where std.cli accepts it (and rejects `--tls=x` /
  `--no-tls=x` as `UnexpectedValue`). std.cli accepts `--tls` (text none) and
  `--no-tls` (text `false`) with or without a default.
- Fix: `push_option_row` detects the `--[no-]name` row spelling, registers
  the positive `--name` long spelling with the row's field, and sets
  `negate`, so the existing `--no-` scanner path handles the negated form.
  Derived-command rows (normal form) are unchanged.
- Regression test attached to INV-07 (nine-vector set with and without a
  default); tier and `inv.baseline.toml` unchanged; README/STATUS test count
  updated to 307.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  307 passed, `blood test aorte/inv_tests.blood` passed.

## Toggle value kind and negatable aliases (2027-01-01, blood 0.0.29)

- Gap 1 (blind review, pre-existing): a `cli.Kind.Toggle` option renders the
  same help row as a plain flag; the fast scanner reported
  `ScanError.UnexpectedValue` for `--tls=x` where std.cli reports
  `ParseError.InvalidValue`, and rejected `--tls=true` / `--tls=false` that
  std accepts. `FastTable` now carries the built `cli.Spec` (taken by move) and
  on the attached-value path asks std once whether the option is a toggle:
  valid booleans record the hit, other values fail `ScanError.InvalidValue`,
  and a genuine value-less flag still fails `ScanError.UnexpectedValue`.
  Negated spellings (`--no-tls=x`) keep `ScanError.UnexpectedValue` like std.
- Gap 2 (blind review, pre-existing): a negatable flag with aliases renders
  `--[no-]tls, --[no-]secure`; the row parser registered only the last part,
  so `--tls`/`--no-tls` were UnknownFlag. `push_option_row` now collects every
  comma-separated long spelling (normalizing each `--[no-]name`) and
  `build_long_slots` registers all of them as aliases of the same flag index
  and field.
- Regression tests attached to INV-07 (toggle vectors with and without
  negation and a plain flag control; aliased negatable vectors including
  invalid attached values); tier and `inv.baseline.toml` unchanged;
  README/STATUS test count updated to 309.
- Verified: `blood check` ok, `blood lint` 0 warnings (7 advice), `blood test`
  309 passed, `blood test aorte/inv_tests.blood` passed.

## Tier ratchet wave 7: scanner FSM contract (INV-08 T2 -> T1)

- The scanner token-class FSM laws are now an `ensures` contract on
  `Scanner.next_phase` (the transition `verify.Model.step` delegates to):
  from `AfterDoubleDash` every token yields `AfterDoubleDash`, a `DDash`
  token yields `AfterDoubleDash`, `Trailing` yields `Trailing` for a
  non-`DDash` token, and with `trailing` on an `Operand` in `Options`
  yields `Trailing`. `ensures` cannot sit on a trait impl method in blood
  0.0.29 (`not_built_yet`), so the transition body moved to the contracted
  method and `step` delegates in one line.
- Mutation-checked: making `AfterDoubleDash` return `Options`, making a
  `DDash` token return `Options`, or making trailing capture return
  `Options` each trap `ensures_violation` in `Scanner.next_phase`.
- The two bounded `verify.spec` checks stay in the mechanism list as
  belt-and-braces; the new test "scanner step contract holds for every phase
  and token" drives all 3 x 5 x 2 transitions through the contract.
- Tier counts: T0=8, T1=11, T2=4, T3=0, T4=0. `blood check`, `blood lint`
  (0 warnings, 7 advice) and the full suite pass; `blood test
  aorte/inv_tests.blood` passes.

## Toggle allocation pinned (2027-01-01, blood 0.0.29)

- The attached-toggle scan path (`--toggle=true`) allocates 19 heap allocations because
  `attached_is_toggle` runs one `cli.matches` probe to learn the option kind; std.cli exposes
  no kind accessor and the help row is identical for `Kind.Toggle` and `Kind.Flag`.
- Pinned with `@budget(max_heap_allocs: 19)` in `aorte/fast_tests.blood`
  (`toggle_attached_budget`), recorded as an escape in PROOF_HOLES.md and named in the INV-02
  statement, which no longer claims a blanket zero allocation on the happy path.

## Built-in help and version on the fast path (2027-01-01, blood 0.0.29)

- Truth established by probe: `std.cli` (`cli.parse_spec`) returns a
  `cli.Usage` with kind `Help { level }` (`-h` Short, `--help` Long) or
  `Version` (`-V`/`--version`, only when the spec carries a version string):
  no printing, no field decode, and `aorte.parse` carries the same outcome.
  The fast scanner reported `UnknownFlag` for every one of them, and on a
  versioned spec it registered the `-V, --version` help row as a flag with an
  empty field (root scan then failed `MissingSubcommand` or accepted).
- `ScanError` gained `Help { level }` and `Version { }`; `FastTable` gained
  `has_version`; the help/version row is no longer registered as a flag and a
  declared `--help`/`--version` spelling keeps shadowing the built-in.
  Mirrored std semantics: first built-in in a short cluster wins, an unknown
  byte in the cluster outranks it (`-hx` is `UnknownFlag`), `--help=x` is
  `UnexpectedValue`, a value-taking flag consumes the token (`-n --help` is a
  value), and the built-in refusal path allocates nothing (`@budget(0)`).
- Covered by a new INV-07 builtin comparison (1131 argvs over a 10-token
  alphabet and 20 cluster forms, three specs) and an INV-06 pinned outcome
  test; PROOF_HOLES.md parity-scope section updated; README/STATUS counts 311
  -> 315; `blood check`, `blood lint` (0 warnings, 7 advice), `blood test` and
  `blood test aorte/inv_tests.blood` pass.

## Alternative entry-point parity (2027-01-01, blood 0.0.29)

- Added the bounded parity test `INV-06 entry points...` in
  `aorte/differential_tests.blood`: the 585 argvs of the GridCli grid (8-token
  alphabet, length <= 3) go through `parse_prepared` (one `prepare`d command
  reused), `parse_with` (`spec_for` spec) and `parse_bytes` (argv re-encoded as
  raw `Bytes`); each is compared with `aorte.parse` on accept/reject, error
  kind and decoded fields, and `parse_bytes` is also compared with
  `cli.parse_bytes`. No divergence found, so `aorte/parse.blood` is unchanged.
- Prepared-spec probe: `prepare<T>` derives its own spec from `Ext` and never
  builds a `FastTable`; `parse_prepared` borrows the caller's `Prepared` and
  clones `p.spec` only to satisfy `cli.parse_spec`'s move parameter, so callers
  that clone a `Prepared` keep using it. The `fast_table` spec move does not
  reach the prepared path.
- README/STATUS counts 315 -> 316; `blood check`, `blood lint` (0 warnings, 7
  advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Alias parity grid (2027-01-01, blood 0.0.29)

- Added the bounded `AliasCli` parity grid attached to INV-06 and INV-07
  (820 argvs of length <= 3 from the 9-token alphabet
  {rm, delete, dele, -f, --force, --strong, -n, x, --nope}): one subcommand
  carrying the `delete` alias, a boolean flag with the short `-f`, the long
  `--force` and the aliased long `--strong`, a value short `-n` and an operand
  list. `aorte.parse` and the fast scanner compare with `std.cli` on
  accept/reject, error kind and decoded values for every vector.
- Divergence found (pre-existing on main): the fast table's `Commands:` row
  parser took the whole head `rm, delete` as the subcommand name, so
  `spec.find_child` missed it and the node was never added; the fast scanner
  refused `rm` and `delete` (`UnexpectedArgument` on the root) where `std.cli`
  accepts both. `add_node` now splits the help `Commands:` row on commas,
  registers the first token as the canonical name and the rest plus any
  `Ext.alias` as the node's aliases, and passes them down to child nodes.
- Tier and `inv.baseline.toml` unchanged; README/STATUS counts 316 -> 318;
  `blood check`, `blood lint` (0 warnings, 7 advice), `blood test` and
  `blood test aorte/inv_tests.blood` pass.

## Release profile lane (2027-01-01, blood 0.0.29)

- `blood test --release` (optimised `-O3` profile, no sanitizer) ran the full
  workspace suite clean twice on a Mac mini: 319 picked, 319 executed, 319
  passed, 0 failed, 0 refused, in 117s wall cold and 7.6s on the warm cache.
  One `dbg_in_release`
  warning per run: `--release` strips `dbg`, so the witness/regression text in
  `fuzz/fuzz_tests.blood` and the problem counts in `aorte/inv_tests.blood` are
  not printed; their assertions still run. No verdict-store refusal appeared
  in either run (the 1108s `--release --asan` cache failures stay recorded in
  `PROOF_HOLES.md`).
- `tools/sanitize.sh` gained a `--release-test` flag that appends the plain
  `blood test --release` lane after the `--asan`/`--ubsan` lanes; the existing
  `--release` flag (sanitizers in the release profile) is unchanged. The CI
  `sanitizers` job runs the release lane as a final step with the same
  bootstrap.
- No release-only defect surfaced: no behaviour change, no test or budget
  touched. `PROOF_HOLES.md` Sanitizer lane section records the command,
  profile, counts and the `dbg` caveat. README/STATUS counts unchanged at 319;
  `blood check`, `blood lint` (0 warnings, 7 advice), `blood test` and
  `blood test aorte/inv_tests.blood` pass.
- 2027-01-01 — Pinned the fast scanner capacity boundary (`SLOTS` = 32): at 32
  hits / arity extras / rest tokens fast and std.cli both accept; at 33 the fast
  scanner returns `ScanError.Overflow` (hits, extras, rest) while std.cli
  accepts, documented as an escape in `PROOF_HOLES.md` and in the `scan` doc
  comment, ARCHITECTURE §6.2c and the README fast-path table. Four `INV-07
  capacity:` tests pin the boundary and that `Scratch.with_spill` lifts only the
  rest capacity. README/STATUS test count updated to 323; tiers and
  inv.baseline.toml unchanged. Gate: `blood check` ok, `blood lint` 0 warnings
  (7 advice), 323 passed, `blood test aorte/inv_tests.blood` passed.

## Mutation sweep over aorte/fast.blood (2027-01-01, blood 0.0.29)

- 25 hand-picked mutations over the fast scanner/table (`aorte/fast.blood`):
  off-by-one bounds (`search_bound` span, `lookup_long` hi, missing-value
  arity, rest overflow, rest spill threshold, rest marker cut), wrong
  comparisons (`takes_value`, hit-mask test, inverted required check),
  dropped checks (`negatable_row`, duplicate-short guard, duplicate-field
  guard, `last_wins` in the duplicate test, `field_in` fallback), mis-set
  values (`push_hit` extra start, `clear_hits` word count), arity
  (`value_arity_range` fixed at 1), delimiter advance, `with_last_wins` only
  first index, unknown-subcommand condition, `is_ws` tab, negatable length.
- Each mutant was applied alone in a scratch copy and run against
  `aorte/fast_tests.blood`, `aorte/parity_tests.blood` and
  `aorte/differential_tests.blood`: 14 killed by the existing suite, 11
  survived.
- 8 survivors were real behaviour changes; one focused test each kills it
  (all attached to INV-07 or INV-23, tiers and `inv.baseline.toml`
  unchanged):
  - INV-07 a reused scratch clears the hit mask between scans (kills the
    `clear_hits` span/64 word count);
  - INV-07 repeated arity-2 extras keep their own start (kills the
    `push_hit` extra start);
  - INV-07 a multi-byte delimiter splits a repeated value (kills the single
    byte fill_words advance);
  - INV-07 a field absent from the selected node falls back to the
    table-wide index (kills the dropped `field_in` fallback);
  - INV-07 descending into a subcommand clears the parent's hit mask (kills
    the dropped `clear_hits` on descent);
  - INV-23 duplicate short spellings keep the first flag (kills the
    last-wins short slot);
  - INV-23 shared field names appear once in the field table (kills the
    dropped duplicate check in `build_fields`);
  - INV-07 a mixed node (a positional plus subcommands, hand-written through
    the public `cli.Spec` API) rejects an unknown token with
    `MissingSubcommand` like std.cli (kills the dropped `positional_count ==
    0` clause in the unknown-subcommand condition — the earlier sweep had
    classified that survivor as equivalent; blind review showed it is not, and
    the test fails `UnknownSubcommand != MissingSubcommand` under the
    mutant).
- 3 survivors are equivalent on reachable inputs: `is_ws` whitespace class
  (std.cli help text is space-separated only), the `...` rest marker cut >= 4
  (a marker always follows a value name) and the negatable-length bound
  (`len >= 7` needs an empty flag name).
- A pre-existing (unmutated) mixed-node divergence stays open and is recorded
  in PROOF_HOLES.md: a `Kind.One` positional on a node that also has
  subcommands is accepted by the fast scanner for `[add]` where std.cli
  answers `MissingRequired`.
- README/STATUS counts 323 -> 331; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mixed-node positionals collected per level (2027-01-01, blood 0.0.29)

- The fast scanner counted the positional rest against the *final* node only, so
  a hand-written mixed node (a positional plus subcommands, reachable through
  the public `cli.Spec` API) diverged from std.cli on both sides: `[add]` was
  accepted where std.cli answers `MissingRequired`, and `[x, add]` was refused
  with `UnexpectedArgument` where std.cli accepts. The scanner now keeps a
  per-level rest count (`Scratch.level_rest`) and an `ancestor_missing` flag:
  a subcommand descent resets the level count and records whether the parent's
  required positionals (`<NAME>` rows of the help `Arguments:` block) were
  satisfied, the extra-argument check uses the level count, and the final
  required check fails when the last level or any ancestor is short. The
  descent does not fail eagerly: on a spec whose root has a required
  positional and whose subcommand has no positionals of its own, `[add, x]`
  reports `UnexpectedArgument` on both sides (`[add]` alone is
  `MissingRequired`), so a hard error inside the subcommand keeps precedence
  over the parent's missing positional.
- The same per-level check covers a required option on an ancestor: a
  subcommand descent records the first missing required flag of the parent
  (`Scratch.ancestor_field`, checked in the same flag order as the final node)
  and the end of the scan reports `MissingRequired` with that field, so
  `add leaf` on a spec whose `add` requires `--name` is refused like std.cli
  where the pre-fix scanner accepted it. New bounded grid `INV-07 a required
  option on a parent node is not satisfied by a subcommand descent` over 259
  argvs (length <= 3, alphabet {add, leaf, --name, n, --, x}).
- New bounded grid `INV-07 mixed node: positionals are collected per level like
  std.cli` over 156 argvs (length <= 3, alphabet {x, add, rm, --, leaf}) for a
  spec with a required `Kind.One` positional, an optional `Kind.Many`
  positional, a subcommand carrying its own required positional plus a nested
  leaf subcommand, and a sibling subcommand: accept/reject and error kind match
  std.cli on every case, with four pinned expectations (`[add]` and `[x, add]`
  `MissingRequired`, `[x, add, y]` `MissingSubcommand`, `[x, add, leaf]`
  `MissingRequired`). The grid fails 42 of 156 cases on the pre-fix scanner.
- The PROOF_HOLES escape for the mixed-node positional requiredness is closed
  and removed; the mutation-sweep test for the unknown-token path stays. One
  pre-existing escape was recorded: an optional positional declared before a
  required one makes the count model answer `MissingSubcommand` where std.cli
  answers `MissingRequired` (closed in the next session).
- README/STATUS counts 331 -> 333; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Optional positional before a required one (2027-01-01, blood 0.0.29)

- Positional requiredness is now a slot, not a count: the node requires
  tokens up to its last required `<NAME>` row, which fixes the
  optional-before-required shape for a defaulted `Kind.One` positional
  (`[MAYBE]` then `<NEED>`: `[x]` is `MissingRequired` on both sides, `[x, y]`
  is accepted).
- The table marks a node `positional_blocked` only when its help `Arguments:`
  block lists a greedy rest row (`[NAME]...`, the `Kind.Many` positional)
  before a required row: std.cli never accepts such a node (the greedy
  positional takes every operand, so the required slot can never be filled)
  and the scanner answers `MissingRequired` at the end of the scan and across
  a subcommand descent, where it previously accepted `[x]` and `[x, add]` and
  reported `MissingSubcommand` for `[x]`. A plain optional row before a
  required one is not treated as blocked (blind review caught the first cut
  treating it so: that made `[x, y]` a false reject).
- New grid `INV-07 an optional positional before a required one matches
  std.cli in both shapes`: 340 comparisons (85 argvs of length <= 3 from
  {x, y, add, --} on a greedy-first and a defaulted-optional-first spec, each
  flat and with an `add` subcommand); fails on the pre-fix scanner, eight
  pinned expectations.
- The PROOF_HOLES escape for the shape is closed and removed.
- README/STATUS counts 333 -> 334; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/model.blood (2027-01-01, blood 0.0.29)

- 25 hand-picked mutations over the help-text model (`aorte/model.blood`:
  `two_spaces` bounds and space test, `bracketed` guard/close/keep, `untagged`
  trim and tag cut, `split_spellings` long/short test, tail and trim,
  `parse_options` rest/help/env/default, `parse_rows` help, `CommandDoc.names`
  short and command pushes, `parse_help` usage/arguments matching, about/usage
  first-wins, line trim and the `Usage:` offset), each applied alone and run
  against `model_tests`, `docs_tests`, `draw_tests`, `explain_tests`,
  `adversarial_tests`, `shell_tests` and `diag_tests`: 16 killed by the
  existing suite, 9 survived.
- 7 survivors were real behaviour changes and now have a test each in
  `aorte/model_tests.blood`: `CommandDoc.names` lists the long then short
  spelling of every option and then every subcommand (kills the dropped short
  push and the dropped command loop), the first non-empty line before a
  section is the about (kills about-last-wins), the first continuation line of
  an empty `Usage:` header wins (kills usage-last-wins), an option row
  mentioning `Usage:` does not open the usage section (kills a `contains`
  match), a help string mentioning `env:` outside brackets sets no env, and an
  `Arguments:` line with trailing text stays an argument row instead of
  opening a section. The last two were classified equivalent in the first cut;
  blind review showed the `[env: ` prefix and the exact `Arguments:` header
  comparison are observable through user help strings, so both carry a test.
- 2 survivors are equivalent on reachable help text: the `two_spaces` loop
  bound (rows are trimmed before the scan, so no trailing space reaches it)
  and the space-followed-by-control test (std.cli collapses tabs, and help
  rows carry no control bytes).
- README/STATUS counts 334 -> 340; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over golden and explain rendering (2027-01-01, blood 0.0.29)

- 28 hand-picked mutations over `aorte/golden.blood` (record decode defaults,
  expect-ok test, err-kind default, malformed counting, blank-line skip, argv
  separator, encoded expect shape, schema version, line trim, null-spec guard)
  and `aorte/explain.blood` (explain header/usage/argv sanitizing, option loop,
  field-of prefixes, provenance env fallback and unset, first-binding wins,
  note suffix, diagram option arrow and short fallback, argument and command
  loops, mermaid heading/root/option/command rows), each applied alone and run
  against the golden, explain, differential, diag, parse, adversarial, docs and
  draw suites: 11 killed by the existing suite, 17 survived.
- 16 survivors were real behaviour changes and now have a test each: five in
  `aorte/explain_tests.blood` (explain_text sanitizes the header, the usage and
  the argv; an option line carries the provenance note inline with its help;
  the first binding for a field wins the note; `diagram_text` renders options,
  arguments and commands, including the short-only fallback and the value
  arrow; `diagram_mermaid` renders the root, option and command rows — both
  diagram renderers were untested before) and three in
  `aorte/golden_tests.blood`, registered under INV-16 (encode writes the exact
  `argv-golden-v1` record shape for an ok and an error record; a record
  without origin or err kind takes the defaults; a null spec is counted
  malformed; a whitespace-only line is blank, not malformed). The golden
  defaults/shape tests kill the default, separator, expect-shape and
  schema-version mutants.
- 3 survivors were classified; blind review showed the golden line trim is
  observable: the trim drives the blank-line skip, so a whitespace-only line
  flips the documented malformed count of `parse_golden_counted`. A fourth
  golden test, "a whitespace-only line is blank, not malformed", now pins it.
  The other two are equivalent: the null-spec guard (decoding the null spec
  fails into the malformed count without it) and `field_of`'s short-spelling
  branch (only reached with long spellings: `provenance_note` is called with
  `OptionDoc.long` only).
- README/STATUS counts 340 -> 349; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/multicall.blood (2027-01-01, blood 0.0.29)

- 18 hand-picked mutations over the multicall dispatch module (base_name
  trailing-separator strip, last-segment offset, POSIX-only separators, name
  matching length check and byte compare, `listed`, the argv0 / --aorte-as /
  first-argument branches and their slices, call_help sanitizing, usage line
  and AOR code, unknown-call exit status), each applied alone and run against
  `multicall_tests`, `parse_tests` and `layered_tests`: 12 killed by the
  existing suite, 6 survived.
- All 6 survivors were real and now have a test each in
  `aorte/multicall_tests.blood`, registered under INV-20: call matching is by
  exact bytes (`listed` and `same_text` accept the declared name and refuse a
  prefix, an extension and the empty string — the contract helpers had no
  direct test) and `call_help` sanitizes the program name and every call name
  and ends with the exact `usage: <shown> --aorte-as <name> [args]` line.
- README/STATUS counts 349 -> 351; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/source.blood (2027-01-01, blood 0.0.29)

- 20 hand-picked mutations over the config-resolution module (origin ranks,
  `lookup` bounds, `env_lookup` explicit env and field fallback, the secret
  marker, shadowed env/file pushes, cli/file lookup keys, snapshot lookup key,
  explain-row and Show sanitizing, `origin_text` spelling and shape,
  `.env` path dispatch, `load_file_values` comment and quote handling,
  `Resolved.reveal`, shadow-row spacing), each applied alone and run against
  `source_tests`, `layered_tests`, `explain_tests` and `diag_tests`: 13 killed
  by the existing suite, 7 survived.
- 7 survivors were real and now have a test each in `aorte/source_tests.blood`:
  `Resolved.reveal` returned the marker instead of the stored secret for a
  secret row (registered under INV-14), `explain_rows` and the `Show` rendering
  did not sanitize a hostile non-secret value, `origin_text` echoed an
  unsanitized cli/env/file spelling, a `.env` path only dispatched to dotenv
  for `.dotenv`, `load_file_values` parsed a comment containing `=`, and the
  `if r.secret` branch in the `Show` implementation is observable through an
  empty secret value (build_row stores `""` for a zero-length secret, so the
  branch is what prints `[redacted]`; a test now pins the empty-secret row in
  both the `Show` rendering and `explain_rows`, registered under INV-14). The
  last one was classified equivalent in the first cut; blind review showed the
  empty-secret path. Registered under INV-15 except the two INV-14 tests.
- README/STATUS counts 351 -> 358; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/transcript.blood (2027-01-01, blood 0.0.29)

- 20 hand-picked mutations over the transcript parser and rewriter
  (`split_command` multibyte, tab separator, quote close, escapes in and out
  of quotes, empty-token push and the tail push, `transcript_cases` fence
  opening, `[exit:` parsing, the bare `?` line and stdout indentation,
  `wildcard_match` branches, `matches_stream` newline, `push_actual_lines`
  blank stderr markers and the trailing-newline strip, the rewrite exit line,
  trailing newline and stale-expectation skip), each applied alone and run
  against `transcript_tests` and `docs_tests`: 9 killed by the existing
  37449-transcript bounded proof, 11 survived.
- 9 of the 11 survivors were real and now have a test each in
  `aorte/transcript_tests.blood`, all registered under INV-17: tabs split
  `split_command` tokens, an empty quoted argument is kept mid-command as well
  as at the ends, backslash escapes inside double quotes and outside quotes,
  a ````sh` fence parses like a ```console fence, a bare `?` line starts the
  stderr stream, stdout keeps its indentation, a blank stderr line rewrites to
  a bare `?` and a trailing newline in actual output produces no extra blank
  line. The survivors show the bounded proof's line-kind alphabet never varies
  indentation or trailing newlines and never opens a `sh` fence.
- 2 survivors are equivalent: the `parts.len() <= 1` branch of
  `wildcard_match` is unreachable (`matches_stream` only calls it when the
  expectation contains `[..]`) and the `rest.len() < p.len()` guard is
  redundant because `ends_with` already answers false for a short rest.
- README/STATUS counts 358 -> 367; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/markdown.blood (2027-01-01, blood 0.0.29)

- 18 hand-picked mutations over the markdown renderer and its escaping
  predicates: `cell_escaped` (any escape accepted, the CR test, the backtick
  test, the trailing-backslash test), `backtick_run` (last run instead of the
  longest, missing reset), `backtick_fence` (equal length allowed, backtick
  check dropped), `cell` (pipe, newline and backtick replacements dropped),
  `fence` (grow once), the render fallbacks (about always from the ext, usage
  always from the doc), the example heading level and fence language, the
  exit-status table text and the see-also link — each applied alone and run
  against `docs_tests`, `explain_tests`, `parse_tests` and `shell_tests`:
  12 killed by the existing suite, 6 survived.
- 3 survivors were real render gaps and now have a test each in
  `aorte/docs_tests.blood`: the fallback from `ext.about` to the doc about and
  from a missing doc usage to the ext name, and the exact exit-status table
  rows (registered under INV-21).
- 3 survivors sat in the `ensures` predicates (`cell_escaped`, `backtick_run`,
  `backtick_fence`) and changed no output, so no rendered text could catch
  them: three direct predicate tests now pin them (a raw pipe, backtick, LF or
  CR and an unknown or trailing escape are refused; `backtick_run` returns the
  longest run; `backtick_fence` refuses an equal-length fence and a non-pure
  fence), registered under INV-12.
- README/STATUS counts 367 -> 373; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/man.blood (2027-01-01, blood 0.0.29)

- 17 hand-picked mutations over the man renderer and its escaping: the
  backslash doubling and the line-leading `.`/`'` escapes, the
  `at_line_start` reset and both `roff_safe` refusals, the env-binds loop and
  field fallback, `flag_column`'s separator, the about fallback, the NAME line
  dash, the option value gap, the Default line, the exit-status text, the
  examples `.nf`, the See-also summary and the multibyte step table, each
  applied alone and run against `docs_tests`, `shell_tests`, `explain_tests`
  and `diag_tests`: 12 killed by the existing suite, 5 survived.
- 3 survivors were real render gaps and now have a test each in
  `aorte/docs_tests.blood` (registered under INV-21): the about falling back
  from the ext to the doc about, the exact man exit-status sentences, and the
  See-also summary line (a page must end with `.SH SEE ALSO\n.TP\n.B
  <ref>(1)\n<about>` — the earlier tests only saw the subcommand listing).
- 2 survivors sat in the `roff_safe` predicate and in the multibyte step table
  of `roff_escape`: two direct tests now pin them (a leading `.`/`'`, a
  line-leading one after a newline and a mid-line dot; a 3-byte and a 4-byte
  character survive escaping intact), registered under INV-11.
- README/STATUS counts 373 -> 378; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/diag.blood (2027-01-01, blood 0.0.29)

- 12 hand-picked mutations over the diagnostics module (Levenshtein cost and
  substitution, the suggestion threshold, the suggestion cap and its sort,
  sanitize's C1, hidden and DEL tests, `char_count` bytes over characters,
  `carets` length and `blanks` fill), each applied alone and run against
  `diag_tests`, `parse_tests`, `explain_tests` and `adversarial_tests`:
  10 killed by the existing suite, 2 survived.
- Both survivors were real suggestion gaps and now have a test in
  `aorte/diag_tests.blood`, registered under INV-19: `suggest` caps at three
  matches and orders them best first (exact match, then the alphabetically
  first distance-1 candidates), where the suite never ran a typo with more
  than two matches and never shuffled the candidate order.
- README/STATUS counts 378 -> 379; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/ext.blood (2027-01-01, blood 0.0.29)

- 18 hand-picked mutations over the `Ext` builder (about, version,
  man_section, the example push and its swap, example_with's output,
  bind/bind_env/bind_field_env/bind_secret, provider_for's field match,
  deprecate's swap, require/conflict kinds, negate, delimiter and alias
  swaps, with_explain's hook, no_complete), each applied alone and run
  against `ext_tests`, `parse_tests`, `docs_tests`, `explain_tests`,
  `diag_tests`, `shell_tests`, `layered_tests`, `fast_tests`,
  `parity_tests`, `prepared_tests`, `multicall_tests` and `source_tests`:
  15 killed by the existing suite, 3 survived.
- 3 survivors were real API gaps and now have a test each in
  `aorte/ext_tests.blood` (ext_tests are not registered under an INV-id,
  matching the existing ext_tests pattern): `Ext.man_section(5)` puts `5`
  in the `.TH` line where the default is `1`, `Ext.no_complete()` makes
  `complete_directive` answer `None` where the default answers `Some`, and
  `Ext.deprecate(field, note)` keeps the two apart (the `deprecated` vector
  is public metadata no renderer consumes yet).
- README/STATUS counts 379 -> 382; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/shells.blood (2027-01-01, blood 0.0.29)

- 16 hand-picked mutations over the completion engine (candidate filtering
  drops for shorts, subcommands and the sort, a `contains` prefix test,
  `spelling_field`'s long offset, `option_value_field`'s value-less guard,
  `scan_context`'s `--` separator and pending reset, `value_cursor`'s
  `--name=` branch and its tail, `doc_candidates`' shorts and sort, the
  `complete_with` prefix extraction, the completed-word loop, the provider
  prefix filter and the returned directive), each applied alone and run against
  `shell_tests`, `shells_tests`, `parse_tests` and `docs_tests`: 7 killed by
  the existing suite, 9 survived.
- All 9 survivors were real; `complete_with` and `candidates_for` were barely
  covered (candidates_for only via two `candidates_for` assertions and
  complete_with not at all). Six tests now pin the engine in
  `aorte/shell_tests.blood`, registered under INV-09: candidates list short
  spellings, subcommands and only exact prefixes; `complete_with` lists the
  spellings for an empty prefix and returns the no-file-comp directive; a
  value-less flag leaves the next word a candidate word; a `--` word keeps
  later flags out of the option scan; a value word ends the pending option;
  and a provider's items are filtered by the value prefix.
- README/STATUS counts 382 -> 388; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over the small entry modules (2027-01-01, blood 0.0.29)

- 10 hand-picked mutations over `aorte/prepared.blood` (the man/markdown
  prepared renderers swapped, `candidates_prepared` ignoring its prefix,
  `explain_prepared` dropping the argv), `aorte/from_found.blood` (the relation
  check and the scan call dropped from `parse_fast`) and
  `aorte/differential.blood` (`run_case` always ok, `check_golden` inverted,
  the MissingSubcommand kind and the Help outcome renamed), each applied alone
  and run against `prepared_tests`, `from_found_tests`, `differential_tests`,
  `parse_tests` and `docs_tests`: 7 killed by the existing suite, 3 survived.
- All 3 survivors were real and now have a test each: `candidates_prepared`
  filters by prefix (`aorte/prepared_tests.blood`), `explain_prepared` lists
  every argv token (`aorte/prepared_tests.blood`), and `parse_fast` enforces
  the ext require relation (`aorte/from_found_tests.blood`, a MissingDependency
  for `--shout` without `--count`). Neither test file is registered under an
  INV-id, matching their existing pattern.
- README/STATUS counts 388 -> 391; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/parse.blood (2027-01-01, blood 0.0.29)

- 14 hand-picked mutations over the entry module (`has_flag`'s separator and
  scan loop, `flag_value`'s token offset, the `ext.explain` gate on `directive`,
  the mermaid branch of `diagram_usage`, the suggestion body, the three
  `rich_color` terms, `strip_directives`' diagram flag, `cli_values_from`'s
  winning text, `parse_with`'s spec clone, `parse_bytes`' ext touch and
  `suggest_usage`'s hits), each applied alone and run against `parse_tests`,
  `explain_tests`, `layered_tests`, `diag_tests`, `docs_tests` and
  `adversarial_tests`: 6 killed by the existing suite, 8 survived.
- 6 of the 8 survivors were real and are pinned by five new tests in
  `aorte/parse_tests.blood`: "has_flag stops at the separator and scans past
  the first token" kills both `has_flag` mutants; "diagram directive renders
  mermaid when asked" and "suggest directive answers no suggestion when
  nothing is close" (both INV-06); "resolve_layered strips both hidden
  directives" and "the last occurrence of a repeated option wins in the
  layered cli values" (both INV-15). A sixth new test, "directive needs
  ext.explain even with the flag", pins the gate as a contract but does not
  kill its mutant, because `explain_directive` re-checks.
- The 2 remaining survivors are equivalent: the outer `ext.explain` gate on
  `directive` is repeated inside `explain_directive`, and the `parse_bytes` ext
  touch is a deliberate link-keeping no-op.
- README/STATUS counts 391 -> 397; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

## Mutation sweep over aorte/draw.blood and aorte/scanner.blood (2027-01-01, blood 0.0.29)

- `aorte/draw.blood` (the argv generator): 17 hand-picked mutations over
  `near_miss` (cut offset, continuation-byte skip, zero guard), `long_or_short`,
  `with_value`, `with_empty_value`, `negated` and every roll branch of
  `argv_for` (value, near miss, `--`, subcommand, empty value, negation, the
  arity pair, the token cap), run against `draw_tests`: 1 killed, 16 survived —
  the module had three tests, none of which pinned a generated argv.
- `aorte/scanner.blood` (the phase model): 14 mutations over `result_is`,
  `step_law`'s four clauses, every `next_phase` branch, `init` and the three
  `actions` pushes, run against `scanner_tests`, `adversarial_tests` and
  `fast_tests`: 10 killed by the verified model, 4 survived (a rejected
  transition satisfying the law, the model starting in the wrong phase, and two
  token classes missing from the action list).
- All 20 survivors were real and now have a test each: four in
  `aorte/draw_tests.blood` (a multibyte `near_miss`, the option helpers, a
  deterministic tape per roll pinning every generated argv, and a reachability
  test over all rolls — the generator's branches were unreachable for the
  suite before) and two in `aorte/scanner_tests.blood` (a rejected transition satisfies no law; the
  model starts in Options and offers all five token classes). Neither test
  file is registered under an INV-id, matching their existing pattern.
- `aorte/package.blood` is the manifest and has no executable code to mutate;
  it is recorded as unswept-by-design in `docs/internal/release-readiness.md`.
- README/STATUS counts 397 -> 403; `blood check`, `blood lint` (0 warnings,
  7 advice), `blood test` and `blood test aorte/inv_tests.blood` pass.

- 2027-01-01 — Release blockers 1 and 2: `aorte/package.blood` is `0.1.3` and
  `CHANGELOG.md` carries the `v0.1.3 — 2027-01-01` heading, so the next tag
  matches the manifest; `.github/workflows/release.yml` triggers on
  `push: tags: v*`, refuses a tag that disagrees with the manifest, runs the
  gate, builds the five example binaries plus the bench binary, tars them with
  README/CHANGELOG/LICENSE, writes `SHA256SUMS` and attaches them to the
  release cut from the matching CHANGELOG section. No tag and no publish here.
  `docs/internal/release-readiness.md` now lists only the bench-claims blocker
  and records the two fixes.

- 2027-01-01 — Milestones and bench caveat: `milestones/R2.md` and `R7.md`
  are `status: done` with evidence naming the shipped WIs (fibrine and the
  community posts stay open people steps in `docs/internal/launch.md`).
  `bench/CLAIMS.md` opens with the ratio-only caveat — no quiet host since the
  0.0.29 pin (1-minute load 47-272 across the 0.0.29 ledger records), so every
  absolute timing is a historical 0.0.26 (and earlier) measurement kept as
  provenance, and only the ABBA `fast_scan_ns` / `parse_ns` ratio 0.0514 and the
  load-insensitive +18 B binary size are claimed on 0.0.29. Three S1 rows stay
  open (`heap_allocs_parse_total`, `parse_ns_per_call`,
  `parse_prepared_ns_per_call`). The readiness page has no open blocker,
  records the caveat as accepted, and lists the milestone fix.

- 2027-01-01 — Parity grids one level deeper: the fast scanner now runs all five
  bounded grids to argv length <= 4 (GridCli 4681, Grid2Cli 11111, Grid2NestCli
  4681, Grid3Cli 16105, AliasCli 7381 — about 44 000 argvs) and the parse lane
  runs GridCli to length <= 4 (4681). No divergence found in either lane. The
  grids stay T2 bounded proofs; INV-06 and INV-07 statements and the
  PROOF_HOLES parity-scope paragraph carry the new counts and state exactly
  which lane reaches which length. No test was added or renamed, so the count
  stays 403.

- 2027-01-01 — Fast scanner spill for hits and extras: `Scratch.with_full_spill`
  attaches buffers that lift the hit and arity-extra capacities beyond
  `SLOTS` (32), so a scan that used to return `ScanError.Overflow` now agrees
  with `std.cli`. The buffers are pre-allocated at `SLOTS + 1` entries when the
  scratch is prepared, so the first 33 spills allocate nothing; past that the
  vectors grow on demand and the growth does allocate inside the scan (a
  zero-budget probe holds at 70 repeated hits and fails at 100 — recorded in
  PROOF_HOLES). Callers who attach nothing keep the fixed capacity, which keeps
  the escape opt-in.
  Two tests pin it (`INV-07 capacity: the full spill lifts the hit limit` at 33
  hits, `... the extra limit` at 48 extra values), the read sites go through
  `hit_slot`/`text_slot`/`off_slot`/`start_slot`/`count_slot`/`extra_slot`,
  and PROOF_HOLES, the INV-07 statement and the readiness page describe the
  escape as opt-in instead of permanent. Counts 403 -> 405.

- 2027-01-01 — Blood 0.0.30 upgrade: pin 0.0.29 -> 0.0.30 in `workspace.blood`,
  `blood pkg update` moved `config`/`toml`/`verify`, `blood pkg fetch` verified
  the eight dependencies, `blood rewrite --to 0.0.30` reported no files to
  change, and the toolchain bumps in `.github/workflows/ci.yml` and
  `release.yml` plus the AGENTS/ARCHITECTURE/README pins follow. Gate on
  0.0.30: `blood check` ok, `blood lint` exit 0 with 0 warnings and the same 7
  advice, `blood test` 405/405, `blood test aorte/inv_tests.blood` 12/12 — no
  behaviour change and no new lint finding surfaced.

- 2027-01-01 — Parity grids symmetric: the parse lane now runs the other four
  grids to argv length <= 4 as well (Grid2Cli 11111, Grid2NestCli 4681,
  Grid3Cli 16105, AliasCli 7381, alongside GridCli 4681), so INV-06 and INV-07
  compare the same ~44 000 vectors each. No divergence found in either lane.
  The lane-split caveat in PROOF_HOLES and the readiness page is gone: both
  lanes are bounded to argv length <= 4. No test added or renamed, count stays
  405. (The alternative entry points — parse_prepared, parse_with, parse_bytes
  — still run the 585 argv GridCli grid up to length 3.)

- 2027-01-01 — Bench re-measure on Blood 0.0.30 (fresh `blood pkg fetch`
  first): the bench binary and the two startup binaries build; four ABBA
  comparisons recorded on `Mac-mini-2.local` (arm64) at 1-minute load 42-72,
  `toolchain: blood 0.0.30`, `date: 2027-01-01`.
  scan vs parse `fast_scan_ns`/`parse_ns` **0.0799** over 9 pairs (spread
  0.0197..0.8583, every pair < 1; about 12.5x median, at least 1.17x on the
  worst pair); self-noise floors parse 1.0148 (0.9149..2.2880) and scan 0.8349
  (0.0969..1.2248); aorte vs std.cli `--version` wall 1.3850 (0.9081..1.7592),
  unmeasured because the spread includes 1. Binary size is load-insensitive and
  was re-measured: startup_aorte 583 178 B vs startup_std 583 160 B = +18 B (S5
  met). CLAIMS.md gains a 0.0.30 section and its caveat now speaks about the
  shipped 0.0.30 toolchain; README's live claims and the readiness-page caveat
  follow. The three open S1 rows stay open (no quiet host).

- 2027-01-02 — v0.1.3 changelog completed: the release notes now cover the
  session's additions (`Scratch.with_full_spill`, parity grids to argv length
  4 in both lanes, the mutation sweeps over 18 of the 19 modules) and the
  0.0.30 pin with the ratio-only bench re-measurement. No source change.

- 2027-01-02 — Seeded random differential campaign: a new test in
  `aorte/fast_tests.blood` draws 8 000 argvs of length 0 to 6 for each of the
  five grid specs from a seeded linear congruential generator (40 000 argvs
  total) over the grid alphabet plus hostile tokens the bounded grids do not
  enumerate — the empty string, a single space, a unicode operand, a lone
  dash, `--nope=é` and `--=x` — and compares the fast scanner with std.cli on
  outcome, error kind and decoded field values. No divergence found; the grid
  arm also asserts that more than 200 of its argvs are accepted (non-vacuous).
  INV-07 gains the mechanism; PROOF_HOLES notes the campaign under the parity
  scope. Counts 405 -> 406.

- 2027-01-02 — The seeded campaign now covers the alternative entry points
  too: the generator (campaign_next / campaign_pool / campaign_argvs) moved to
  `aorte/differential_tests.blood` as public helpers and a second campaign
  test draws 8 000 argvs from the same seed family (seed 0x5EEDC0DE20270106)
  and compares `parse_prepared`, `parse_with` and `parse_bytes` against
  `aorte.parse` and `parse_bytes` against `cli.parse_bytes` on outcome, error
  kind and decoded field values, with the same non-vacuity floor. No
  divergence found. INV-06 gains the mechanism; PROOF_HOLES records the
  second arm. Counts 406 -> 407.

- 2027-01-02 — Third campaign arm, draw-based: a new test feeds `aorte.draw`'s
  `argv_for` from seeded replaying tapes (2 000 drawn argvs per grid spec,
  10 000 in all) and compares the fast scanner with std.cli on outcome, error
  kind and decoded field values. The specs that require a subcommand get the
  drawn argv prefixed with one (`add` for GridCli and Grid2NestCli, `rm` for
  AliasCli) so the arm exercises well-formed argvs: 1 475 of the 2 000 grid
  argvs are then accepted, against 50 without the prefix. No divergence found.
  INV-07 gains the mechanism, PROOF_HOLES records the third arm. Counts
  407 -> 408.

- 2027-01-02 — Final readiness statement: `docs/internal/release-readiness.md`
  is rewritten as the one-page verdict — no open blocker, ship it — with an
  explicit "Left for Louis" list (tag and publish v0.1.3 through the
  tag-gated workflow, the four launch-checklist people steps, the docs-site
  decision, an optional quiet-host bench run), the accepted caveats and
  escapes (all std.cli-limited but the lint residue), and what is verified
  today: 23 invariants, the 43 959-vector exhaustive parity in both lanes, the
  58 000-argv randomized campaign with zero divergences, the mutation sweeps
  over 18 of 19 modules, the 408/408 suite, CI green on 0757c74 and the
  release plumbing. No code change.

- 2027-01-02 — Fourth campaign arm, byte level: a new test in
  `aorte/differential_tests.blood` draws 4 000 argvs of 0 to 4 tokens with
  random bytes of length 0 to 5 from an alphabet that includes the invalid
  UTF-8 bytes (0x80, 0xFF, a lone 0xC3, a lone 0xA9, truncated emoji bytes)
  and NUL, and compares `aorte.parse_bytes` with `cli.parse_bytes` on outcome,
  error kind and decoded field values. Half the argvs are prefixed with the
  bytes of `add` so more than 20 of them decode through both lanes; the rest
  are refused by both. No divergence and no trap found; the arm also asserts
  more than 1 000 of its argvs are non-empty. INV-06 gains the
  mechanism, PROOF_HOLES records a fourth arm. Counts 408 -> 409.

- 2027-01-02 — Campaign regression net: `tools/campaign-net.sh [SEED]` copies
  the committed tree to a temp dir, rewrites every campaign seed from SEED,
  runs both campaign test files there and appends one line to
  `bench/campaign-net.log` (date, seed, arms, verdict). A run is clean only
  when both arms picked tests, none were refused and none failed; a refusal
  gives UNSURE (exit 2) and a failure DIVERGENCE (exit 1). Six fresh seeds ran
  today — 1798854662, 7, 424242, 20270102, 99 and 12345 — all clean (2/2 arms
  each). The seeded tests themselves are unchanged; the net is the light-duty
  check to re-run on each wave and before verifying a release.

- 2027-01-02 — v0.1.3 shipped: annotated tag `v0.1.3` (object 298bc22) on commit
  d92c279, pushed; the tag-gated release workflow published the GitHub release
  (not a draft, Latest) with the CHANGELOG notes and eight assets
  (aorte-bench, aorte-config-layered, aorte-greet, aorte-multicall, aorte-orm,
  aorte-todo, the linux-x86_64 tarball and SHA256SUMS), and `release`, `ci`
  and `halyard` all succeeded on the tag push. Readiness page records it and
  now says Shipped.
