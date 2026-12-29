<!-- internal: launch kit, not part of the published docs site -->

# aorte — launch kit

## The one-line pitch

aorte is the CLI experience layer for Blood: your existing `@derive(cli.Command)`
type keeps working, and you get man pages, markdown docs, six-shell completion
scripts, config layering with provenance, argv0 multicall, and a golden-vector
differential lane — all from one spec.

## The three promises (and where the receipts live)

1. **DX** — one spec, many renderers. `aorte.CommandDoc` is parsed from
   `cli.help(spec, cmd, .All)` and feeds help, man, markdown, completion, explain
   and diagnostics. Receipts: `aorte/docs_tests.blood`, `aorte/shell_tests.blood`.
2. **Perf** — we publish numbers, not adjectives. `bench/CLAIMS.md` and
   `bench/ledger.jsonl` hold the only claims we make. Today: `aorte.parse<Ping>`
   allocates 10 heap blocks (2 in `cli.describe`, 8 in argv + std `Matches`)
   against a 0-alloc target that needs a frozen spec.
3. **Trust** — `std.cli` is the semantic reference. `aorte/differential.blood`
   runs `argv-golden-v1` records through `aorte.parse`, and
   `aorte/scanner.blood` model-checks the phase FSM with `pkg/verify`
   (`verify.Proof.assert_proved`).

## What is different from clap/fluff

- Blood's refinement types are the validation layer (`type Port = u16 where self > 0`),
  so aorte adds no second validation pass.
- The configuration chain is `Cli > Env > File > Default`, every resolved value
  carries its provenance, and `--aorte-explain` prints it (secrets `[redacted]`).
- Completion, docs and diagnostics all read the same model; there is no second
  declaration to drift.
- Goldens are a cross-language schema (`argv-golden-v1`), so other Blood CLIs and
  other parsers can consume the same vectors.

## Launch checklist

- [x] README opens with the code gallery and the three promises
- [x] `bench/CLAIMS.md` published with the ledger record behind it
- [x] `examples/{greet,todo,multicall,config-layered,orm}` build and test
- [x] `aorte.scanner` model proof in the test suite
- [x] dogfood: `clot.aorte` renders clot's man page, markdown and completions
      from `clot.cli.help_text()` (clot commit a486bdd)
- [ ] dogfood: fibrine CLI entry
- [ ] post to the Blood Discord showcase
- [ ] HN post: "a CLI layer with compiler-checked zero-alloc proofs"
- [ ] r/rust cross-post comparing against clap, respectfully

## Message drafts

**HN title**: aorte — a CLI layer for Blood where zero-alloc is a compiler-checked test

**HN body**: Blood ships a full `std.cli` (subcommands, env, conflicts, bash/zsh/fish
completion). aorte is a superset: the same `@derive(cli.Command)` types, plus
documentation emitters, powershell/elvish/nushell completion, config layers with
provenance you can print, argv0 multicall, and a golden-vector differential lane
against `std.cli` itself. The perf claims are a ledger — including one where we
miss the budget (10 allocs against a target of 0) and say so.

**Reddit r/rust body**: honest comparison section — clap has more users and more
years; aorte's bet is that refinement types, contracts at the edges, and a
in-language model checker make the parser's laws checkable rather than tested.
We publish the diff-corpus and the ledger.
