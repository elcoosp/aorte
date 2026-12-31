# Proof holes

Escapes that exist today, with why they are there and what would close them.
State at 2026-12-31 (Blood 0.0.28 local). This file shrinks; new escapes are
added here when an invariant has to be weakened.

## Lint allowances (`blood-lint.json`)

- `allow: ["clone_in_loop"]` - a workspace-wide lint exception. The index and
  fast-table builders (`aorte/fast.blood`, e.g. the flag/alias/name copies in
  `fast_table` and `add_node`, and the owned `str` fields they populate) copy
  borrowed spec spellings into owned table storage inside construction loops.
  The allowance is global, not site-pinned, so it also covers any future loop.
  Close it by pinning the specific sites, replacing them with moved values,
  views or capacity-reserved pushes, then deleting the allow and re-running
  `blood lint`.

No other lint allowances or inline suppression pragmas exist today.

## Non-zero `@budget` allowances

Zero-alloc proofs (`@budget(max_heap_allocs: 0)`) are not holes; they are the
T0 invariants INV-02 and INV-03. The pinned non-zero budgets are the escapes:

| Site | Budget | Test | Why | What closes it |
|---|---|---|---|---|
| `aorte/budget_tests.blood:14` (`ping_count`) | 10 | fixed-cardinality parse stays within the measured budget | `cli.describe<T>()` rebuilds the `cli.Spec` and std copies `Matches`/`Vec` on every `aorte.parse` | frozen/prepared spec path so parse no longer rebuilds `cli.Spec` (ARCHITECTURE.md section 9 S1), then budget 0 |
| `aorte/budget_tests.blood:29` (`describe_ping`) | 3 | spec describe stays within its measured budget | `cli.describe<T>` itself allocates inside `std.cli` | upstream std change or a cached spec owned outside aorte; not closable in aorte alone |
| `aorte/fast_tests.blood:765` (`text_long_at_budget`) | 2 | per-accessor allocation budgets hold | a value longer than the 23-byte SSO inline size must become an owned `str` | return a borrowed slice/view into argv or a caller-owned buffer |
| `aorte/fast_tests.blood:792` (`rest_budget`) | 1 | per-accessor allocation budgets hold | returns a fresh `Vec<str>` of rest operands | caller-owned destination vector (the `fill_rest_budget` path is already 0) |
| `aorte/fast_tests.blood:799` (`words_at_budget`) | 2 | per-accessor allocation budgets hold | `words_at` returns a fresh `Vec` after delimiter splitting | caller-owned split buffer |
| `aorte/fast_tests.blood:806` (`extras_at_budget`) | 1 | per-accessor allocation budgets hold | `extras_at` returns a fresh `Vec` | caller-owned extras buffer |
| `aorte/fast_tests.blood:835` (`fast_table_build_budget`) | 39 | fast-table build allocation budget holds | building the fast table copies flag, field, alias and delimiter strings out of `cli.Spec` / `Ext` into owned storage | build the table once at startup with a planned arena/borrowed views, then ratchet the budget down |

The 8 zero budgets in `aorte/fast_tests.blood` (lines 248, 715, 736, 743,
750, 757, 773, 780) back INV-02/INV-03 and are not escapes.

## Advice diagnostics and suppressions

No advice suppression exists: `blood-lint.json` holds only the `clone_in_loop`
allow above, and there is no inline advice/allow pragma in `aorte/`. `blood
lint` exits 0 with 0 warnings today, but it still emits advice-level
diagnostics (`needless_clone`, `bool_param_flag`, `unused_needs`,
`unmarked_copy`, ...) across `tools/`, `bench/`, `examples/`, `fuzz/` and parts
of `aorte/`. Those are unaddressed lint residue, not suppressions; each line's
fix is printed with the diagnostic. Any future suppression must be recorded
here with its justification, and the lint gate must stay at zero warnings.

## Bounded model check and model/code correspondence

- `aorte/scanner_tests.blood` checks the scanner phase model with
  `verify.spec` under `max_states: 16` and `max_depth: 8` (bounded
  exploration), not an unbounded proof. The model has 3 phases and 5 token
  classes, so the bound covers the reachable space today, but the bound is an
  escape. Close it by asserting the reachable closure or raising the limits to
  the full reachable state count.
- `aorte/scanner.blood` is a hand-written model of the lexer in
  `aorte/fast.blood`; the correspondence between the model's transitions and
  the implementation's scanner is not machine-checked. Close it by sharing one
  transition table between the model and the scanner, or by adding a
  translation-validation obligation.

## T4 residue (sampling and external oracles)

Every T4 entry in `inv.toml` carries a justification; the shared gap is that
the checked input space is sampled or fixture-based rather than modeled:

- INV-06/INV-07 (std.cli parity, fast-path parity): the reference is an
  external implementation (`std.cli`) and the corpus is pinned/generated
  sampling. Close by using one shared evaluator, formal language equivalence,
  or pinning every counterexample as a regression in the corpus.
- INV-09, INV-10, INV-13 (completion shape and shell escaping), INV-11/INV-12
  (roff/markdown escaping), INV-15 (provenance precedence), INV-16 (golden
  round-trip), INV-17 (transcript parsing), INV-18 (sanitization), INV-19
  (AOR registry), INV-20 (multicall dispatch): asserted on hostile or
  representative fixtures over unbounded strings. Close each by adding the
  bounded model named in its `inv.toml` justification (character-class
  exhaustive, 4-layer precedence lattice sweep, string round-trip model, ...)
  and lowering the tier.

## Gate environment note

`aorte/inv_tests.blood` and `aorte/differential_tests.blood` read repo files
through `provide { std.sys.Host }` with paths relative to the repository root
(`inv.toml`, `specs/golden/...`). Running `blood test` from another directory
fails closed (the read errors), not silently; closing the environmental
dependence would mean resolving paths from the package root or embedding the
registry text in the test.
