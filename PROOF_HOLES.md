# Proof holes

Escapes that exist today, with why they are there and what would close them.
State at 2027-01-01 (Blood 0.0.30 local). This file shrinks; new escapes are
added here when an invariant has to be weakened.

## Lint allowances (`blood-lint.json`)

No lint allowances exist: the `allow` list is empty and no inline suppression
pragma is used. The former workspace-wide `clone_in_loop` exception was closed
by borrowing instead of copying at every flagged site. The clone benchmarks in
`bench/main.blood` keep their per-iteration clone through named `clone_args` /
`clone_spec` helpers so the measured cost stays intact; the `man_page` loop's
copy was redundant (the callee borrows) so `man_page_ns` now measures slightly
less work than before. `blood lint` stays at 0 warnings.

## Non-zero `@budget` allowances

Zero-alloc proofs (`@budget(max_heap_allocs: 0)`) are not holes; they are the
T0 invariants INV-02 and INV-03. The pinned non-zero budgets are the escapes:

| Site | Budget | Test | Why | What closes it |
|---|---|---|---|---|
| `aorte/budget_tests.blood:18` (`ping_count`) | 10 | fixed-cardinality parse stays within the measured budget | Re-measured on blood 0.0.29 (2026-12-31) by `@budget` bracketing: 1 is the test's inline argv array literal; 2 are inside `cli.describe<Ping>` (`cli.root`'s `Cmd` vector plus the `Spec` args vector); 0 are in `cli.with_version` (empty version); 7 are inside `cli.parse_spec` (`std.cli`'s matcher: step state, hits, matches index and decode). aorte's own `parse` path allocates nothing; the prepared route (`parse_prepared`, measured on a spec obtained from `prepare`) also totals 10 per parse because it swaps `cli.describe`'s 2 allocs for `cli.Spec.clone`'s 2, while `prepare` itself allocates separately for help and doc parsing | an upstream borrowed/frozen `cli.Spec` path in `std.cli` (`cli.parse_spec` takes `move` and `cli.Spec` fields are private, so aorte cannot reuse a spec without cloning it); not closable in aorte alone |
| `aorte/budget_tests.blood:36` (`describe_ping`) | 2 | spec describe stays within its measured budget | Re-measured on blood 0.0.29 (2026-12-31): 2 heap allocs, both inside `std.cli`'s `cli.describe<Ping>` (`cli.root`'s `Cmd` vector and the `Spec` args vector); ratcheted from 3 to 2 | upstream std change or a cached spec owned outside aorte; not closable in aorte alone |
| `aorte/fast_tests.blood` (`toggle_attached_budget`) | 19 | `INV-02 attached toggle value scan allocation is pinned` | an attached value on a toggle-typed flag (`--toggle=true`) must know whether the option is a toggle, and `std.cli` exposes no kind accessor (the help row is byte-identical for `Kind.Toggle` and `Kind.Flag`, `cli.Arg.kind` is sealed), so `attached_is_toggle` runs one `cli.matches` probe per such token | an upstream public kind accessor or an argv-free kind probe in `std.cli`; not closable in aorte alone |
| `aorte/fast_tests.blood:880` (`fast_table_build_budget`) | 37 | fast-table build allocation budget holds (INV-23) | 33 allocations happen inside `std.cli.help` (std-owned; the only public way to read option spellings) and 4 are the table's output vectors (`nodes`, `flags`, per-node `long_slots`, `fields`); the sort buffers are gone | expose a `cli.Spec` spelling accessor upstream (ADR-0015) or build the table once at startup from pre-rendered help/doc storage; either removes the 33-alloc help call and closes this hole |

The zero budgets in `aorte/fast_tests.blood` back INV-02/INV-03/INV-22 and are
not escapes. The owning `rest`/`words_at`/`extras_at` wrappers still allocate
their returned `Vec` by contract (pinned at 1, 2 and 1 by the
`owning_*_budget` functions in `aorte/fast_tests.blood`, and the owning
`text_at` on a value past the 23-byte SSO inline size pinned at 2 by
`owning_text_long_budget`, so a regression there is caught); the zero-alloc
paths are the caller-owned
`fill_rest`/`fill_words`/`fill_extras` destinations, and the borrowed
`text_view_at`/`text_view` accessor for values longer than the 23-byte SSO
inline size.

## Fast scanner fixed capacities (INV-07)

`aorte.Scratch` stores hits, arity-extra values and positional rest indices in
fixed `[u32; 32]` arrays (`SLOTS = 32`); `ScanError.Overflow { slot }` is the
typed refusal when one more would be needed and no spill is attached. Pinned at
the boundary in `aorte/fast_tests.blood` (`INV-07 capacity:` tests): at 32 the
fast scanner and `std.cli` both accept, at 33 the bare scanner fails with
`Overflow { slot: "hits" | "extras" | "rest" }` while `std.cli` still accepts.

The divergence is opt-in rather than fixed. `Scratch.with_spill` attaches a
caller-owned `Vec<u32>` for positional rest indices (pinned at 33 and at 200)
and `Scratch.with_full_spill` attaches the buffers for hits and arity extras
(pinned at 33 hits and 48 extra values, where the scan now succeeds and the
accessors return the spilled values). Those buffers are pre-allocated at
`SLOTS + 1` entries when the scratch is prepared, so the first 33 spills cost
no allocation; beyond that the vectors grow on demand and the growth does
allocate inside the scan. The zero-allocation promise therefore covers the
no-spill path in full and the spill path only up to the pre-allocated
capacity; a caller with a hard zero-allocation bound keeps `Scratch` without a
spill and stays inside 32. A caller that attaches neither keeps the fixed
capacity and the typed refusal, which is what makes the escape opt-in: the
capacities stay 32 for the default `Scratch.new()` and the memory cost is paid
only by callers who need more. The bounded parity grids never reach the
boundary (their argvs have length <= 4).

## Subcommand alias resolution order

`sub_index` matches canonical child names across all children first, then
aliases, so an `Ext.alias` on one subcommand can no longer shadow another
subcommand's canonical name (this was order-dependent before, a pre-existing
divergence from `std.cli` found by the alias grid). An alias colliding with a
canonical name is now deterministic: the canonical name wins.

## Advice diagnostics and suppressions

No advice suppression exists: `blood-lint.json` has an empty `allow` list,
and there is no inline advice/allow pragma in `aorte/`. `blood lint` exits 0
with 0 warnings. Blood 0.0.29 added `trivial_alias` and `forwarding_twin`, so
the advice residue is 7, all skipped for the same reason: their printed fix
removes or renames a public entry point, which the superset contract forbids.
They are `lex_banned_suffix` on `aorte.parse_fast`, `trivial_alias` on
`aorte.line_is`, `aorte.multicall` and `aorte.spec_for`, and
`forwarding_twin` on `aorte.man_from_doc`, `aorte.markdown_from_doc` and
`aorte.rich_render`. The 169 advice diagnostics cleared earlier were fixed at
the source (`needless_clone`, `unused_needs`, `unmarked_copy`,
`bool_param_flag`, `lex_stutter_type`, `clone_then_clear`,
`discarded_allocating_call`), and the four `bool_param_flag` findings 0.0.29
raised in `fuzz/fuzz.blood` were fixed by grouping the three layer booleans
into `aorte.fuzz.LayerHits`. Any future suppression must be recorded here with
its justification, and the lint gate must stay at zero warnings.

## Parity grid scope (INV-06, INV-07)

The grids are T2 bounded proofs, not language-equivalence proofs. INV-06
compares `aorte.parse` with `cli.parse_spec`, which it wraps, so the grids
exercise the wrapper and `Ext` plumbing rather than an independent evaluator;
INV-07 compares the fast scanner, which is independent, against the same
reference. Both lanes run all five bounded grids to length <= 4: the
4681-argv `GridCli` grid over `-n`, `--name=ana`, `--tag=a,b`, `--no-tls`,
`add`, `--`, `x` and `--nope`; the 11111-argv `Grid2Cli` grid over `--pair`,
`--pair=x`, `x`, `--opt=a`, `--opt=b`, `--item=a`, `--no-tls`, `--no-tls=1`,
`-1` and `--nope` (arity-2 pair, last-wins option, repeated non-delimited Vec,
negated flag with an attached value, allow_hyphen_values positionals); the
4681-argv `Grid2NestCli` grid over `add`, `rm`, `-f`, `db`, `vacuum`, `--full`,
`x` and `--nope` (`rm -f`, operand list, nested `db`/`vacuum`/`purge`
subcommands); the 16105-argv `Grid3Cli` grid over `-v`, `-p`, `-vp`, `-pv`,
`-vv`, `-p=80`, `80`, `--port=80`, `--`, `-z` and `x` (short clusters over one
boolean and one value-taking short, with a separated and an attached value,
a repeated boolean short, the attached-equals short spelling, `--`, an
unknown short and an operand list); and the 7381-argv `AliasCli` grid over
`rm`, `delete`, `dele`, `-f`, `--force`, `--strong`, `-n`, `x` and `--nope`.
The `with_repeat`, `with_last_wins` and `with_allow_hyphen_values` policy bits
are opt-in on the fast table because the help text carries no such bit, so the
second grid mirrors the derived spec's declared attributes explicitly; the
third grid table needs no opt-in because `Grid3Cli` declares no such argument.
What the bounded grids still do not reach — argvs longer than 4 tokens, flags
on nodes deeper than the alphabets exercise together, and byte-level hostile
tokens — is covered by the conformance corpus, the fuzz lane, the adversarial
tests and a seeded random campaign: `INV-07 campaign` in
`aorte/fast_tests.blood` draws 8 000 argvs of length 0 to 6 per grid spec
(40 000 in all) from a linear congruential generator over each alphabet plus
the empty string, a blank, a unicode operand, a lone dash, `--nope=é` and
`--=x`, and compares the fast scanner with std.cli on outcome, error kind and
decoded field values. A second arm (`INV-06 entry points` in
`aorte/differential_tests.blood`) draws 8 000 argvs from the same generator
family and compares `parse_prepared`, `parse_with` and `parse_bytes` against
`aorte.parse`, and `parse_bytes` against `cli.parse_bytes`. A third arm
(`INV-07 campaign: the generated argv drawer agrees with std.cli over seeded
tapes` in `aorte/fast_tests.blood`) drives `aorte.draw`'s `argv_for` from a
seeded replaying tape — 2 000 drawn argvs per grid spec, 10 000 in all — and
prefixes the specs that need a subcommand (`add` for GridCli and Grid2NestCli,
`rm` for AliasCli) so the arm exercises well-formed argvs: 1 475 of the 2 000
grid argvs are accepted, against 50 without the prefix. A fourth arm
(`INV-06 bytes` in `aorte/differential_tests.blood`) feeds 4 000 argvs of
random bytes — 0x80, 0xFF, a lone 0xC3, a lone 0xA9, truncated emoji bytes and
NUL among them — through `aorte.parse_bytes` and `cli.parse_bytes` and compares
outcome, error kind and decoded fields. Half the argvs are prefixed with the
bytes of `add`, so more than 20 of them decode through both lanes and the rest
are refused by both; no divergence and no trap either way. No arm found
a divergence. The campaign is deterministic — the seeds live in the tests, so a
failure reproduces exactly. `tools/campaign-net.sh [SEED]` re-runs the whole
campaign with fresh seeds in a throwaway copy of the committed tree (the seeds
are rewritten there, never in the working tree) and appends one line per run to
`bench/campaign-net.log`: date, seed, arms, verdict — clean only when both arms
ran with no refusal, UNSURE when the runner refused work, DIVERGENCE on a
failure.

The `-h`/`--help`/`-V`/`--version` built-ins are outside the five grid
alphabets and covered by their own bounded comparison (the INV-06/INV-07
builtin tests): 1131 argvs of length <= 3 over the 10-token alphabet
{-h, --help, -V, --version, -vh, --nope, x, --, -n, add} plus 20 hand-written
cluster forms, for the unversioned grid, the grid with a version string and a
spec that declares its own `--help`/`--version` spellings. `std.cli` returns a
`cli.Usage` with kind `Help { level }` or `Version` — no printing, no field
decode — and the fast scanner returns `ScanError.Help { level }` /
`ScanError.Version` for the same argvs: the level pins `-h` (Short) against
`--help` (Long), the first built-in in a short cluster wins, an unknown byte in
the cluster outranks a built-in (`-hx` is `UnknownFlag`), `--help=x` is
`UnexpectedValue`, a value-taking flag consumes the token (`-n --help` is a
value), a declared spelling shadows the built-in, and `-V`/`--version` are
refused as `UnknownFlag` on an unversioned spec.

- **Root-variant / default-action commands are unsupported on the fast path.**
  A spec whose command carries a default action (`cli.default_sub`, an enum
  root variant) renders its default-action options in the parent's help under
  a collapsed `Usage: <name> [OPTIONS] [COMMAND]` line, so the help-text
  requiredness signal is lost. `cli.Arg` exposes only `field`; there is no
  public std.cli accessor for an argument's requiredness (checked against
  `cli.help` at every level and `cli.usage` on blood 0.0.29). The fast table
  therefore does not resolve default-action options and the scanner keeps the
  pre-existing false reject (`MissingSubcommand`) for a default-action spec; a
  fast accept was tried and reverted because it falsely accepted an empty argv
  where std.cli rejected `MissingRequired`. Root-variant specs must use
  `aorte.parse` (std.cli) until std exposes argument requiredness or a default
  action accessor.

## Bounded model check and model/code correspondence

- `aorte/scanner_tests.blood` checks the scanner phase model with
  `verify.spec` under `max_states: 16` and `max_depth: 8` (bounded
  exploration), not an unbounded proof. The model has 3 phases and 5 token
  classes, so the bound covers the reachable space today, but the bound is an
  escape. Since INV-08's transition law is now a T1 `ensures` contract on
  `Scanner.next_phase`, the model check is belt-and-braces; close the bound by
  asserting the reachable closure or raising the limits to the full reachable
  state count.
- `aorte/scanner.blood` is a hand-written model of the lexer in
  `aorte/fast.blood`; the correspondence between the model's transitions and
  the implementation's scanner is not machine-checked. Close it by sharing one
  transition table between the model and the scanner, or by adding a
  translation-validation obligation.

## T1 contracts and what stays at T2

The escaping and sanitization invariants moved from T2 to T1 (`ensures`
postconditions, enforced at every call of the function):

- INV-18 `sanitize` — no control (C0, DEL, C1), bidi, zero-width or
  line-separator code point in the returned string.
- INV-10 `complete_reply_items`, `complete_no_desc_reply` — no such code point
  outside the reply's own newline and tab separators, one newline per item and
  one tab per described item.
- INV-11 `roff_escape` — no line of the escaped value starts with `.` or `'`.
- INV-12 `cell` — no newline or carriage return, every backslash starts an
  escape, no unescaped pipe or backtick; `fence` — three or more backticks,
  nothing else, longer than any backtick run in the content.
- INV-13 `quoted`, `pw_quote`, `nu_quote`, `elvish_name` — the literal matches
  its shell's escape rule and carries no control character.
- INV-04 `lookup_long` — compare count never exceeds ceil(log2(n + 1)) for the
  node's n long slots (6 for 40 flags), and a hit index lies inside the flag
  table.
- INV-09 `complete_reply`, `complete_reply_items`, `complete_no_desc_reply` —
  no control byte beyond the newline (and tab) separators, one newline per
  candidate, and the reply ends with the `:directive` line.
- INV-15 `build_row` — the chosen origin is the present layer of minimum rank
  (default when none) and `shadowed` holds exactly the present layers strictly
  below it in precedence order.
- INV-19 `error_code` — the code is one of the registered usage codes
  (`AOR-0003`, `AOR-0008`); `rich_render_color` — the render carries the
  `error[<code>]:` envelope.
- INV-20 `resolve_call`, `resolve_call_args` — any selected `Some` name is a
  call declared in the call table (or there is no selection).
- INV-08 `Scanner.next_phase` (the transition `verify.Model.step` delegates to)
  — the scanner token-class FSM laws: from `AfterDoubleDash` every token yields
  `AfterDoubleDash` (never `Options`), a `DDash` token yields
  `AfterDoubleDash`, `Trailing` yields `Trailing` for a non-`DDash` token, and
  with `trailing` on an `Operand` in `Options` yields `Trailing`. A `None`
  result fails the contract because no rejecting transition exists in the model.
  What stays at T2: the bounded `verify.spec` exploration (`max_states: 16`,
  `max_depth: 8`) and the model/code correspondence to `aorte/fast.blood`.

What the contracts do not state, and the bounded T2 tests still check: the
wiring around those functions. INV-11's "man page interpolates each field
through roff_escape" is a property of `man_render`'s template rather than a
predicate on a returned string (the page body legitimately contains lines that
begin with roff macros), INV-13's script templates around the quoted literal
(prefix, suffix and where the literal is placed) are shape assertions, and
INV-18's "every renderer routes user input through sanitize" is a statement
about each renderer's call, not about one returned value. Those remain
bounded-exhaustive T2 mechanisms in the registry.

The same split applies to the wave-6 contracts:

- INV-04's contract states the compare bound for any slot count; the concrete
  40-flag table assertion and hit/miss sweep remain in the T2 test.
- INV-09's contract states the line shape and directive tail; the cobra bitmask
  values and the exact reply text over all 512 bounded combinations remain T2.
- INV-15's contract states the precedence and shadow law on the row builder;
  the eight-combination fixture with exact values and origin texts remains T2.
- INV-19's contract names the closed usage-code set and the render envelope;
  the live `registry.toml` read (every row maps to its AOR code) remains T2
  because a contract cannot read a file.
- INV-20's contract states that a selected name must be declared. The contract
  language's totality rules refuse `argv0` basename slicing and arbitrary
  string indexing at contract time, so the full argv0/`--aorte-as`/busybox
  precedence relation and the consumed-argument check remain T2.

## T4 residue (sampling and external oracles)

No T4 entries remain: every invariant now has a T0-T2 mechanism.

Closed by bounded character-class exhaustive proofs (T4 -> T2, now T1): INV-10,
INV-11, INV-12, INV-13 and INV-18 enumerate every string of length <= 4
over an 8-character alphabet containing the dangerous bytes (4681 strings
each) and assert the escaped/sanitized postcondition for every one. They now
sit at T1 on `ensures` contracts (see the section above); the bounded runs
stay in the mechanism list as the T2 belt-and-braces.

Closed by bounded-domain exhaustive proofs (T4 -> T2): INV-15 enumerates all
8 presence combinations of the cli/env/file layers (asserting winner, value
and exact ordered shadow list); INV-16 enumerates all 259 strings of length
<= 3 over {a, double quote, backslash, LF, TAB, ESC} in every string field
and both outcomes; INV-19 enumerates all 12 cli.ParseError variants against
the live registry.toml plus every registry row; INV-20 enumerates 5 argv0
forms x 31 argument vectors (155 inputs), asserting the selected call, the
consumed arguments and the None case.

Closed by bounded-domain exhaustive proofs (T4 -> T2, wave 3): INV-09
enumerates candidate counts 0..3 over {empty, a, b} x description present or
absent x all 64 directive bitmask values (512 replies per reply form) and
asserts the exact reply text for complete_reply, complete_reply_items and
complete_no_desc_reply plus the six cobra constants as distinct powers of two
covering 63; INV-17 enumerates all 37449 transcripts of length <= 5 over the
8-line-kind console alphabet {fence console, fence close, $ greet -n 2, out,
? err, [exit: 2], [exit: x], prose} and asserts the exact parsed cases
(command, argv, expected, stderr, exit status, including a malformed exit
line resetting the status to 0) against an independent token-table oracle,
the exact rewrite text for both trailing-newline forms under two
actual-output regimes, the reparse of the rewrite, and rewrite idempotence.

Closed by bounded-domain exhaustive proofs (T4 -> T2, wave 4): INV-06 and
INV-07 enumerate all 585 argvs of length <= 3 over the 8-token alphabet
{-n, --name=ana, --tag=a,b, --no-tls, add, --, x, --nope} for the GridCli spec
(subcommand add/rm, short and long flags, attached values, a delimiter-split
Vec, a negated flag, --, positional operands, unknown token), comparing
accept/reject, the error kind and the decoded field values against the std.cli
reference. The grid exposed four fast-scanner divergences, all fixed in
aorte/fast.blood: the subcommand token must be rejected immediately when it is
not a known child, after `--` an operand on a subcommand-only root is
UnexpectedArgument (not UnknownSubcommand), a missing option value outranks a
duplicate hit, and repeated occurrences of a repeatable field are collected
through the new with_repeat policy instead of refused as Duplicate.

## Sanitizer lane

- Commands: `blood test --asan` and `blood test --ubsan` on Blood 0.0.29
  (dev profile), plus the optimised profile `blood test --release` (no
  sanitizer), all wrapped by `sh tools/sanitize.sh` (`--release-test` adds the
  release lane; `--release` composes the sanitizer flags with the release
  profile). On 2027-01-01 the whole workspace suite reported 297/297 passed
  under `--asan` and `--ubsan` with no sanitizer report, and 319/319 passed
  under `--release` in 117s wall on a Mac mini (7.6s warm re-run; release test
  lane added after the other two runs, the count grew with the parity-grid
  tests).
- CI: the `sanitizers` job in `.github/workflows/ci.yml` runs both sanitizer
  lanes and the release lane on every push and pull request, with the same
  checkout/install/fetch/load bootstrap as the `blood` job.
- Covers: AddressSanitizer memory errors and UndefinedBehaviorSanitizer
  checks reachable from the test functions across the workspace members
  (library, examples, bench and fuzz test targets), and the optimised build
  of the same 319 tests (integer overflow, assume-based miscompiles, the
  zero-allocation and fast-scanner paths at `-O3`).
- Does not cover: paths no test executes (benchmark loops, long fuzz
  campaigns), leak freedom as a stated contract, or timing/performance.
  `--release --asan`/`--ubsan` is not in the lane: the local `--release
  --asan` run took 1108s and the Blood verdict store refused 14 tests with
  `superseded`/I/O-fault entries, a toolchain-cache issue rather than a repo
  defect. `--release` strips `dbg`, so the witness/regression diagnostics in
  `fuzz/fuzz_tests.blood` and the problem counts in `aorte/inv_tests.blood`
  are not printed in that lane; the assertions they accompany still run and
  the run emits one `dbg_in_release` warning.

## Gate environment note

`aorte/inv_tests.blood` and `aorte/differential_tests.blood` read repo files
through `provide { std.sys.Host }` with paths relative to the repository root
(`inv.toml`, `specs/golden/...`). Running `blood test` from another directory
fails closed (the read errors), not silently; closing the environmental
dependence would mean resolving paths from the package root or embedding the
registry text in the test.
