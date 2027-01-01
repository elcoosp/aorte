# aorte — ARCHITECTURE.md

```yaml
doc-id: aorte-architecture
version: 0.2.0
status: ACTIVE
date: 2026-12-26
language-pin: blood v0.0.30 in workspace.blood (reconnoitred on v0.0.23; toolchain at ~/.blood/bin/blood)
license: MIT OR Apache-2.0
ratchet: STATUS.md + milestones/R*.md (front matter machine-readable)
companion: ROADMAP.md, AGENTS.md, bench/CLAIMS.md
```

> **aorte** is the CLI experience layer for Blood: provenance-tracked configuration,
> multicall dispatch, dynamic multi-shell completion, man/markdown docs, typed
> diagnostics, and a proof-carrying test stack — built as a strict **superset of
> `std.cli`**, never a fork. Every claim is a test, every budget is a gate.

---

## 0. How to read this document

- §1–2: positioning + **verified ground truth** (what Blood v0.0.23 actually does).
- §3: what we steal from the CLI ecosystem and what we refuse.
- §4–9: the design. §10: DX gallery. §11–12: roadmap + gates. §13: ADRs.
- Agents: read §2, §11, §14 and `AGENTS.md` before touching code. This document
  **is** the recon; do not re-derive it.

---

## 1. Mission, positioning, non-goals

### 1.1 Mission

Make Blood the language with the best CLI DX on the planet — better than clap —
while being *more* Blood-idiomatic than clap is Rust-idiomatic: refinement-typed
values, typed effects at the edges, ticked-off observability, and differential
equivalence against `std.cli`.

Three promises, each machine-checkable:

1. **DX** — a derive-first API where the type *is* the CLI; errors that teach;
   help/unwrap/man/markdown produced from one source of truth; config layering
   with provenance you can `--aorte-explain`.
2. **Perf** — zero heap allocation on the parse happy path for fixed-cardinality
   commands, **proven in-language** with `@budget(max_heap_allocs: 0)`; O(1)
   short dispatch, binary-searched long dispatch; a measured claims ledger.
3. **Trust** — observationally equivalent to `std.cli` on a shared golden corpus
   (differential testing), fuzzed with the built-in shrinker, model-checked
   scanner laws with `pkg/verify`, byte-faithful argv per the `cli.testing` contract.

### 1.2 What `std.cli` already is (do not rebuild it)

`@derive(cli.Command)` on structs/enums/functions; subcommands, flatten, option
groups; `env`, `require`, `conflicts`, `exclusive`; aliases, negation, count
flags, arity, delimiters, `last_wins`, `expand`, `prescan`, `early_exit`; tiered
help; bash/zsh/fish completions with value hints; `ErrorStyle.{Clap, Compact,
Json}`; suggestions; lossless OS-byte positionals (`cli.RawOperand`,
`std.path.OsPath`); compile-time collision checks; defaults from field
initializers. **aorte reuses all of it.**

### 1.3 The seven real gaps aorte fills

| # | Gap | Evidence (v0.0.23) | aorte answer |
|---|---|---|---|
| G-1 | Spec internals are private (`cli.Arg`/`Cmd` help, defaults, spellings) | std.sig 861–862 | `aorte.CommandDoc`: a public structured model parsed from `cli.help` (§6.2) |
| G-2 | No multicall (busybox) dispatch | 0 hits `multicall` | argv0 dispatch table (§7.3) |
| G-3 | Static completions only; bash/zsh/fish only | `cli.Shell { Bash, Zsh, Fish }` | powershell/elvish/nushell emitters + `__complete` protocol (§7.4) |
| G-4 | No man/markdown/docs generation | no roff/markdown emitters | `aorte.docs.man` + `aorte.docs.markdown` over the same CLI (§7.5) |
| G-5 | `env` fallback only; no file layering, no provenance | `cli.EnvVal` sampled at entry; `pkg/config` exists but unwired | source chain over `pkg/config` + `--aorte-explain` (§7.1, §7.6) |
| G-6 | No transcript/snapshot CLI testing | `testing/contract.blood` covers byte fidelity only | trycmd-style transcripts + `argv-golden-v1` (§8.3) |
| G-7 | No allocation/perf proof harness | none | `@budget` proofs + bench ledger + gates (§9) |

### 1.4 Non-goals (v0.1)

- **No argfiles / response files.** Explicitly out of scope (dropped 2026-12-26).
- Not an app framework (no plugins/hooks/auto-update).
- Not a TUI/prompt library (`pkg/tui`, `pkg/terminal` exist).
- No i18n of messages. No runtime reflection. No regex in the hot path. No shell
  execution, ever.
- No fork of `std.cli` semantics. Divergence is a bug (ADR-0015).

### 1.5 Relationship to the ecosystem

- **`std.cli`**: semantic reference + upstream target. aorte's matcher and
  envelope are differential-tested against `cli.matches`.
- **`pkg/config`**: reused for TOML/.env parsing and provenance-tracked
  snapshots (`std.Redacted<T>` secret-safe errors).
- **`pkg/ansi` / `pkg/terminal`**: control-char scanning, sanitization.
- **`pkg/verify`**: model checking of the scanner FSM.
- **Dogfood**: `clot`, `fibrine` CLIs (bjv is out of scope for aorte).

---

## 2. Ground truth (verified 2026-12-26 on blood 0.0.23, re-verified on 0.0.25 2026-12-27; current pin 0.0.30)

### 2.1 Facts verified by spike (code run, not read)

| Fact | Verification | Consequence for aorte |
|---|---|---|
| `const` tables of structs with `str` fields are legal: `pub const T: [Entry; 3] = [...]` | spike1: compiles, indexes, `==` on `str` works | Static tables are the storage for shell spellings and the AOR registry (§6.2) |
| `@derive(Copy)` is refused on a struct holding `str` (`invalid_copy`) | spike1: `[contract] rejected invalid_copy` | Frozen/index structs are **not** `Copy`; pass by `view`/borrow |
| An external package cannot register a deriver: `@derive(aorte.Ext)` → `schema trait without deriver (Ext_for_Serve)` — with the deriver in the same package, same namespace, same signature as `http.derive_api` | spikews | **U-1 = NO.** `aorte` metadata is a value (`aorte.Ext`), not a derive key (ADR-0004) |
| `cli.describe<T>("name") -> cli.Spec` returns the whole spec; `cli.help(spec, cmd, level)`, `cli.complete(spec, shell)`, `cli.usage(spec, cmd)`, `cli.render_error`, `cli.matches`, `cli.prescan` are public | spike1 run output | Docs/completion layers read the Spec through these public surfaces |
| `cli.Arg` and `cli.Cmd` carry private `help`, `default`, `form`, `value_name`, `section`, `choices`, `complete` → **not readable** by another package | std.sig lines 861–862 | aorte cannot read arg help from a Spec. Docs render by parsing `cli.help(spec, cmd, .All)`, which is structured (`Usage:` / `Arguments:` / `Options:`), and aorte-only metadata comes from `aorte.Ext` |
| `cli.help` output shape: `Usage: serve [OPTIONS] [FILES]...`, `Arguments:` block, `Options:` block with `-p, --port <PORT>  Listen port [env: PORT] [default: 8080]` | spike1 stdout | The help-text parser in `docs/` is regex-free, line-based |
| `blood test` reports `ok listed=N picked=N executed=N passed=N`; `dbg` output is swallowed in tests | spike1 | Test evidence must assert, not print |
| `let` has no `mut`; `1 == 1` needs an annotated binding; `dbg(x)` returns its argument | spike1 compile errors | Idioms in §11 follow the 0.0.23 syntax |

### 2.2 Language facts that shape the design

| Fact | Consequence |
|---|---|
| Refinement types: `type Port = u16 where self > 0`; `Port(n)` traps, `Port.check(n) -> Option` | Value validation = `.check`, never the trapping constructor on user input (ADR-0007) |
| Effects: `needs { S } fails { E }` **after** `-> T`; `provide { Layer }` | Pure core; all I/O at the edge behind `std.sys.{Env,Fs,Stdio,Tty}` |
| `std.os.args()[0]` is the **first argument**, not the program name; `std.sys.Process.self_path()` | Multicall uses `self_path()` |
| `@budget(max_heap_allocs: 0)` in test wrappers | Zero-alloc claims are compiler-enforced tests |
| `str` ≤ 23B inline (SSO); `view str` borrows; `linear`; `Shared<T>` | Model tables hold `str` fields (SSO), hits hold indices |
| `Map`/`Set` unseeded | No hash maps on argv |
| `main() -> u8` is the exit status; `blood test` exits 2 on zero matches | Exit-code convention §7.7 |
| `blood bench --compare`, `blood profile --alloc` | Native perf tooling |
| Toolchain pinning: `blood toolchain use 0.0.30`, `--frozen` | ADR-0013 |

### 2.3 Feasibility questions (resolved)

| # | Question | Answer |
|---|---|---|
| U-1 | External-package derive registration | **NO** in 0.0.23 → `aorte.Ext` is a value, not a derive key |
| U-2 | `const` tables with `[T; N]` + `str` | **YES**, but not `@derive(Copy)` |
| U-3 | `view str` in struct fields | not needed: hits are index pairs anyway |
| U-4 | Reading arg help from `cli.Spec` | **NO** (private) → help-text parsing + `aorte.Ext` |
| U-5 | `std.sys.Tty` width surface | fallback `with_wrap(0)` + `COLUMNS` env |
| U-6 | `prescan` semantics | mirror it, never invent (§6.3) |

---

## 3. Steal matrix (what we take, from whom)

| Library (lang) | Steal | Reject |
|---|---|---|
| clap 4.6 (Rust) | one IR for help/completion/man/docs; did-you-mean; `-h` vs `--help` tiers | runtime builder churn; macro creep |
| lexopt / clap_lex (Rust) | lex layer separated from the match policy | manual-match UX as the primary API |
| zig-clap + Flags (Zig) | comptime param table; caller decides error rendering | — |
| picocli (Java) | compile-time model, no reflection; negatable options | reflection default |
| System.CommandLine (.NET) | `[parse]`/`[diagram]`/`[suggest]` directives | late API churn as a model |
| cobra/pflag (Go) | `__complete` + `ShellCompDirective` bitmask; docs tree gen | global state, `init()` magic |
| urfave/cli v3 + altsrc (Go) | **value sources chain** with precedence | framework scope |
| kong / go-arg (Go) | declarative resolvers | struct-tag stringly typing |
| oclif / stricli (TS) | precomputed manifest → O(1) command lookup | plugin runtime, hooks |
| clipanion (yarn) | declarative exclusivity groups with rich errors | class-heavy API |
| click / typer (Py) | ctx tree for nested state; eager params | runtime decoration cost |
| argparse (Py) | `allow_abbrev` as an explicit knob (we default OFF) | abbreviation by default |
| Swift ArgumentParser | single decoding protocol; post-parse `validate()` | property-wrapper magic |
| clikt 5.2 (Kotlin) | eager `--version` before required checks; typo tips | delegate magic |
| cligen (Nim) | CLI from a fn signature (std already ships this) | — |
| cmdliner (OCaml) | man pages from the parser; ENV/EXIT STATUS/EXAMPLES sections | applicative curve |
| carapace (Go) | one spec → bash/zsh/fish/powershell/elvish/nushell | external binary dependency |
| figment/viper + trycmd/insta | precedence + **provenance**; transcript snapshots | — |

---

## 4. Design principles

- **P1 — Superset, never fork.** Any `T: cli.Command` works unchanged. `cli.Value`
  is *the* decoding protocol. `cli.Usage` is *the* error envelope.
- **P2 — One IR, many renderers.** Help, usage, errors, completion, man, markdown,
  explain all read the same `cli.Spec`.
- **P3 — Pure core, effects at the edge.** Matching is pure over
  `(spec, argv, sampled sources)`. Sampling `Env`/`Fs`/`Tty` happens once at entry
  (ADR-0008).
- **P4 — State a fact once.** Defaults = field initializers; spellings checked by
  std at compile time; opinions live in `aorte.Ext`.
- **P5 — Borrow, don't clone.** The model holds `str` fields (SSO); renderers borrow
  the doc and never re-parse argv.
- **P6 — Zero-alloc is a proof, not a claim.** `@budget(max_heap_allocs: 0)` tests
  gate the happy path.
- **P7 — Refinement-first validation.** `.check` at runtime; predicate text in
  errors.
- **P8 — Errors are data.** `cli.ParseError` + an append-only `AOR-xxxx` registry;
  renderers never re-word facts.
- **P9 — Byte fidelity is law.** The `cli.testing` contract holds for every entry
  point.
- **P10 — Pre-alpha humility.** Pin the toolchain, lock deps, upgrade in a
  dedicated lane (§14).

---

## 5. Repository layout

```
aorte/
├── aorte/package.blood      # Package { name: "aorte", caps: [.Env, .Stdio, .Fs] }
├── workspace.blood          # Workspace { toolchain: "0.0.30", members: [...] }
├── blood-lint.json          # { "lexicon": true, "allow": [] }
├── registry.toml            # append-only diagnostic code registry (parsed by aorte/diag_tests.blood)
├── aorte/
│   ├── ext.blood            # aorte.Ext (value) + Provenance + Item + Query
│   ├── model.blood          # CommandDoc: cli.help text → structured options/arguments/subcommands
│   ├── parse.blood          # parse / parse_bytes / parse_with / run + directives
│   ├── prepared.blood       # Prepared: prepare, parse_prepared, man_prepared, ...
│   ├── fast.blood           # FastTable, Scratch, scan and typed accessors
│   ├── from_found.blood     # FromFound trait + parse_fast<T>
│   ├── source.blood         # source chain (Cli > Env > File > Default) over pkg/config
│   ├── multicall.blood      # argv0 dispatch
│   ├── explain.blood        # --aorte-explain / --aorte-diagram (text + JSON)
│   ├── diag.blood           # AOR-xxxx registry rendering; rich caret renderer; suggestions
│   ├── shells.blood         # shell emitters (bash/zsh/fish bridge + powershell/elvish/nushell) + dynamic completion
│   ├── man.blood            # roff emitter
│   ├── markdown.blood       # markdown tree emitter
│   ├── golden.blood         # argv-golden-v1 reader/writer
│   ├── transcript.blood     # trycmd-style transcript runner (--update)
│   ├── differential.blood   # frozen-vs-oracle differential lane
│   ├── draw.blood           # Spec-derived argv generator
│   ├── scanner.blood        # pkg/verify model of the token-class FSM + laws
│   ├── inv_tests.blood      # inv.toml registry gate
│   └── *_tests.blood        # sibling test modules
├── examples/{greet,todo,multicall,config-layered,orm}/
├── specs/golden/greet-v1.jsonl
├── bench/{ledger.jsonl,slo.toml,CLAIMS.md,main.blood,...}
├── fuzz/                    # coag campaigns + ledger
├── tools/{aorte-gen,aorte-transcript}/
├── milestones/R0.md … R7.md
└── ARCHITECTURE.md ROADMAP.md STATUS.md AGENTS.md
```

Deps (all first-party Blood): `std`, `pkg/config`, `pkg/verify` (test-only).
No FFI. Caps ceiling: `.Env .Stdio .Fs`.

---

## 6. Core architecture

### 6.1 One IR, layered

```
      @derive(cli.Command)  ──►  cli.Spec  ──►  cli.matches (oracle)
                                    │
                   aorte.parse_help(cli.help(spec, .All))  (CommandDoc)
                                    │
      aorte.Ext (value) ────────────┼──►  help / errors / completion / man / md / explain
                                    │
                          aorte.parse<T>  ──►  cli.parse_spec (decoding stays std's)
```

Because Blood 0.0.23 refuses external derivers (U-1), aorte does **not** ship a
derive. The user's existing type is unchanged; aorte adds:

1. `aorte.CommandDoc` — a structured model parsed from `cli.help(spec, .All)`.
   Every renderer (docs, completion, explain, diagram, diagnostics) reads it; the
   help-parity lint keeps it honest.
2. `aorte.Ext` — a value carrying aorte-only metadata: config keys, examples,
   dynamic completion providers, deprecation notes, groups, man section.
3. `aorte.parse<T>(ext, args)` — the superset entry point: layers sources, runs
   std's matcher/decoder, renders enriched errors, handles directives.

**Retained surface.** `aorte.parse_with<T>(spec, args)` parses an argv with a
`cli.Spec` the caller already built, skipping the per-call `cli.describe`; it
clones the spec so the caller keeps using it, and it decodes and refuses exactly
like `aorte.parse`. `aorte.run_layered_rich<T>(ext, sources, body)` is
`aorte.run_layered` with Rich error rendering. Neither has internal callers
today; both are kept as public API for compatibility (the superset contract
guards them), not dead code, and are covered by `aorte/parse_tests.blood` and
`aorte/layered_tests.blood`.

### 6.2 Model: the public window into a `cli.Spec`

A deciding fact from §2.1: `cli.Arg` / `cli.Cmd` keep their help, defaults,
value names and spellings **private**. Another package can only read `Spec.args[i].field`
and `Spec.cmds[i].name`. So aorte's structured model is derived from the public
help surface:

```
cli.describe<T>(name) ──► cli.Spec ──► cli.help(spec, ROOT_CMD, .All)
                                              │
                                       aorte.parse_help
                                              │
                                        aorte.CommandDoc
                        { name, about, usage, arguments[], options[], commands[] }
```

`aorte.CommandDoc` is what docs, completion, explain, diagram, suggestions and
diagnostics all consume — one structured model, many renderers (P2). Help-text
parsing is line-based and regex-free; the help-parity lint (gate G5) keeps the
bridge honest against `cli.Spec` drift.

Consequence for performance: aorte does **not** re-implement std's matcher or
decoder (that path is already fast and typed). aorte's allocations happen only on
the cold paths (docs, completion, explain). The zero-alloc gate applies to the
parse+decode path through `aorte.parse<T>`, which delegates to `cli.parse_spec`.

Verified: `const` tables with `str` fields are legal (non-Copy) — used for
static spelling lists in the shell emitters and the AOR registry.

### 6.2b Prepared commands (the fast path)

`aorte.prepare<T>(ext)` builds the spec, the `CommandDoc` and the `Ext` once and
returns an `aorte.Prepared`. `parse_prepared`, `man_prepared`,
`markdown_prepared`, `candidates_prepared` and `explain_prepared` then skip the
`cli.describe` rebuild and the help-text reparse. Measured (0.0.26,
`bench/CLAIMS.md`): `man_prepared` 1892 ns vs `man_page` 4052 ns, and
`parse_prepared` 493 ns vs `parse` 612 ns. The remaining parse cost (spec clone + std's
matcher + decode) is inside `std.cli` and cannot be shortened from outside it —
see `bench/CLAIMS.md`.

### 6.2c `aorte.fast` — our own matcher, zero-alloc

`std.cli` cannot get below ~470 ns a parse: `cli.Spec` is `move`-only and
`cli.Matches` is sealed (§9). `aorte/fast.blood` breaks that ceiling by not
using `Matches` at all.

- `aorte.fast_table(spec, ext)` takes the spec **by move** (kept in
  `FastTable.spec`; a caller reusing a spec passes `spec.clone()`, see the
  CHANGELOG) and builds the command **tree** once: per node a flag range of
  `FlagSpec { field, long, short, aliases, takes_value, negate, delim, required,
  arity, last_wins, repeat }`, child nodes and Ext-declared aliases.
  `FastTable.has_version` marks a table built from a versioned spec.
- `aorte.scan(table, argv, mut scratch)` walks argv into a caller-owned
  `aorte.Scratch` of 32 slots: hits are `(flag index, argv index, offset)`
  triples, so no text is copied and nothing is allocated. Overflow is a typed
  `ScanError.Overflow`, never truncation. The fixed capacity is `SLOTS` = 32
  each for hits, arity-extra values and positional rest indices: at 33 the
  fast scanner reports `ScanError.Overflow` while `std.cli` accepts, a
  documented escape in `PROOF_HOLES.md`. `Scratch.with_spill` (a caller-owned
  `Vec<u32>` of rest indices) lifts only the rest capacity; hits and extras
  have no spill.
- Handles long, `--name=value`, `--no-<flag>` negation, short clusters,
  `--` provenance, subcommand descent and the positional rest. The built-ins
  `-h`/`--help` and (with `has_version`) `-V`/`--version` are outcomes, not
  refusals: `ScanError.Help { level }` distinguishes `-h` (Short) from `--help`
  (Long) and leaves the requested node in `Scratch.node`, exactly as `std.cli`
  returns `cli.UsageKind.Help`/`Version`; a spec declaring its own spelling
  keeps it as an ordinary option. `ScanError.InvalidValue` mirrors std's
  refusal of a bad attached value on a toggle-typed flag, and
  `ScanError.UnexpectedValue` refuses an attached value on a value-less or
  negated flag.
- Accessors: `uint`, `flag`, `text`, `text_view` (borrowed `view str`), `words`
  (delimiter-aware), `extras` (arity > 1), `rest`, `sub`, `count`;
  `fill_words`, `fill_extras` and `fill_rest` fill a caller-owned `Vec` reusing
  its capacity. `FastTable.field` and `field_in(table, node, field)` resolve a
  `Field` handle for the `*_at` variants. `validate(table, ext)` checks
  `require`/`conflict`. `with_repeat`, `with_last_wins` and
  `with_allow_hyphen_values` opt a field or node in on the table.
- `aorte.FromFound` + `aorte.parse_fast<T>` decode into your own struct; the
  glue is 10 lines and `tools/aorte-gen/gen.py` emits it from the source.

Measured (0.0.26, historical: not re-measured on 0.0.29): 27 ns per 3-token
argv (42 ns with the per-call argv clone) and **0 heap allocations**
(`@budget(0)`), against 612 ns / 10 allocs for `aorte.parse` (0.0.29 ABBA
`fast_scan_ns`/`parse_ns` ratio 0.0436 on the fixed scanner, 2027-01-01; the
earlier record was 0.0514). Parity with std is checked on a
10-case argv matrix, a 43-vector `argv-golden-v1` parity corpus and a 60-case
generated fuzz corpus comparing accept/reject and the decoded values.

### 6.3 Token classes (documented once)

| Token | Class | Policy (mirrors `cli.scan`) |
|---|---|---|
| `--name` | Long | direct; `--no-x` negation on negatable; unknown → suggestion |
| `--name=v` | LongEquals | value attached |
| `-abc` | ShortCluster | each byte a short; last may take an attached value |
| `-` | StdinOperand | `RawOperand.is_stdin` semantics preserved |
| `--` | DDash | everything after is positional, `after_double_dash: true` |
| `@file` | **nothing special** | no argfiles: it is a plain operand |
| `-1`, `-.5` | NonLetterHyphen | accepted iff `allow_non_letter_hyphens`/`allow_hyphen_values` |
| other | Operand | positional / subcommand / `trailing_var_arg` |

Abbreviations: **OFF** (ADR-0012). GNU interspersed: default. `prescan` semantics
mirrored (U-6), never invented.

### 6.4 Decode

Decoding stays std's (`cli.Command.decode`, `cli.Value.read`): no parallel decode
path to drift. aorte's decode layer only adds: source filling (`aorte.source`),
refinement-safe error text, and the post-parse `validate` hook in `aorte.Ext`
(a `Some(msg)` becomes `cli.refuse(msg)` — same envelope).

### 6.5 Correctness oracle

`std.cli` is the semantic reference. For every golden vector and fuzzed argv,
`aorte.parse` must produce the same outcome as `cli.matches` + `decode` modulo
**documented extensions** (sources, directives). Divergence is a release blocker.

### 6.6 `aorte.Ext` (the additive metadata value)

```blood
pub struct Ext {
    pub name: str = "",
    pub about: str = "",
    pub version: str = "",
    pub man_section: u8 = 1,
    pub examples: Vec<Example> = [],       // EXAMPLES section in help/man/md
    pub binds: Vec<Bind> = [],             // config key ↔ field, env, sources
    pub providers: Vec<Provider> = [],     // dynamic completion candidates
    pub deprecated: Vec<Deprecated> = [],  // accepted, warned, documented
    pub groups: Vec<Group> = [],
    pub explain: bool = false,             // --aorte-explain / --aorte-diagram
    pub complete: bool = true,             // __complete hidden subcommand
}

pub struct Bind { pub field: str, pub key: str, pub env: str = "", pub secret: bool = false }
pub struct Provider { pub field: str, pub source: str }   // fn item name, see §7.4
pub struct Example { pub title: str, pub command: str, pub output: str = "" }
```

Construction is a fluent const-ish builder: `aorte.Ext.new("serve").bind(...)…`.
No derive keys; nothing to collide with `@cli.Command`.

---

## 7. Feature layers

### 7.1 Sources & configuration (G-5)

Precedence, written once, provenance-tracked:

```
CLI flag  >  env (cli key `env` or Ext bind env)  >  project file  >  user file  >  field initializer
```

- Built on `pkg/config`: `Loader.with_toml_file(path, optional)` /
  `with_dotenv_file` → `Snapshot` (provenance-tracked, deterministic merge,
  `std.Redacted<T>`).
- Sampling happens at entry (`needs { std.sys.Env, std.sys.Fs }`); decode stays pure.
- Every resolved value carries `Provenance { kind: .Cli | .Env{name} |
  .File{path,key} | .Default, shadowed: Vec<Provenance> }` — rendered by
  `--aorte-explain` and available programmatically.
- Custom sources are testable: `provide { std.sys.MemFs }` + a snapshot builder.

### 7.2 (removed) Argfiles

Out of scope. `@file` is an ordinary operand. No prefix policy, no quotas, no
`AOR-01xx` argfile codes.

### 7.3 Multicall (G-2)

- `aorte.multicall(table)` dispatches on `basename(self_path())` (`cli.parse_self`
  mechanism), with `--aorte-as <name>` override and busybox-style first-arg mode.
- The dispatch table is a static table of `{ name, run }`; unknown argv0 → help
  listing all call names (`AOR-0009`).
- Symlink-farm docs included in the example.

### 7.4 Completions (G-3)

**Static**: bridge to `cli.complete` for bash/zsh/fish (std-generated, one source
of truth) and add emitters for **powershell**, **elvish**, **nushell** from the
same Spec. Emitted scripts are golden-tested byte-for-byte (G5).

**Dynamic** (cobra protocol): hidden `__complete` / `__completeNoDesc`
subcommand; input = words + cursor; output = candidate lines + `:directive`
bitmask (`NoFileComp`, `NoSpace`, `KeepOrder`, `FilterFileExt`).
- Candidates come from `cli.Value.choices()`-style data the spec exposes, the
  `complete:` hints already in the spec, or `Ext.providers` mapping a field to a
  provider fn item (`fn(q: aorte.Query) -> Vec<aorte.Item>`; non-capturing, so it
  can declare `needs { std.sys.Fs }` for branch listing).
- Latency budget: ≤ 15 ms p95 for static candidates (S6).
- Sanitization: every candidate passes control-char stripping (`pkg/ansi` /
  `CMPL_CTRL` precedent) — completion is an injection surface (§10).

### 7.5 Docs generation (G-4)

- `aorte.docs.man(ext, spec) -> str`: roff with NAME/SYNOPSIS/DESCRIPTION/OPTIONS/
  SUBCOMMANDS/ENVIRONMENT/FILES/EXIT STATUS/EXAMPLES.
- `aorte.docs.markdown(ext, spec) -> Vec<Page>`: one page per command, stable
  anchors, cross-links.
- Both read the same Spec via `cli.help(spec, cmd, .All)` (the only public help
  surface — §2.1) plus `aorte.Ext` for examples/ENV/EXIT STATUS. Help-parity
  lint: every fact in man/md exists in help and vice versa (G6).

### 7.6 Explain / diagram

- `--aorte-explain`: prints the parse trace — token → class → arg → value →
  **provenance** — as human text or one JSON object (`--format=json`).
- `--aorte-diagram`: prints the command tree + relations as text + a mermaid block.
- `--aorte-suggest <typo>`: the suggestion engine as a directive (debuggable DX).
- Opt-in per command (`Ext.explain`), hidden from normal help, listed in
  `--help-all` — the way std hides `--completions`.

### 7.7 Diagnostics

- Envelope: `cli.Usage` / `cli.ParseError` unchanged (P1). aorte adds variants only
  via `ParseError.Custom` + structured `AOR-xxxx` codes in `registry.toml`
  (append-only): source errors, multicall errors, deprecations, completion
  injection.
- Renderers: std's `ErrorStyle.{Clap, Compact, Json}` reused verbatim; aorte adds
  **Rich**: echoes the offending command line with a caret span under the exact
  token (rustc-style), colored only when `NO_COLOR`/`TERM=dumb`/piped say yes.
- Suggestions: std's built-in first; multi-candidate tips (`did you mean --verbose,
  --verify?`) ranked without allocations; subcommand suggestions include aliases.
- Exit codes: `0` success/help/version/completions, `2` parse refusal (std law),
  `1` app error. Document that `blood test` also exits 2 on zero matches (CI
  disambiguation note).

### 7.8 Help polish

Tiers/wrapping/sections/hidden stay std's. aorte adds: EXAMPLES (from `Ext`),
ENVIRONMENT (from `env` + config keys), EXIT STATUS block, deprecation markers,
and width autodetection via `COLUMNS` fallback (U-5). One canonical page — no
runtime theme engine; color on/off only.

---

## 8. Testing & proof stack

### 8.1 Unit + contract
Every module ships sibling `*_tests.blood`. The `cli.testing` byte-fidelity
contract is imported, not re-worded (P9).

### 8.2 Golden vectors — `argv-golden-v1` (cross-language)
`specs/golden/*.jsonl`, one record per line (schema in `specs/`):
`{ "schema", "spec", "argv" | "argv_b64", "env", "files", "expect": {"ok"|"err"}, "origin", "seed" }`.
Raw-byte cases use `argv_b64`. Shared with other-language parsers; code never shared.

### 8.3 Transcript tests (trycmd steal)
`examples/*/tests/*.md`: fenced `console` blocks (`$ app --port 0` → expected
stdout/stderr/exit). Runner forces plain output, diffs byte-for-byte, `--update`
rewrites. Transcripts double as documentation.

### 8.4 Property / fuzz (built-in)
`testing/draw.blood`: a `std.Draw`-based argv generator derived from the Spec
(valid spellings, near-miss typos, clusters, `--`, non-UTF-8 bytes, duplicate and
conflicting combos). Laws: no trap on any argv (totality), byte fidelity, oracle
equivalence, idempotent re-parse.

### 8.5 Model checking (`pkg/verify`)
`verify/scanner.blood`: model the token-class FSM and prove:
- L1: after `--`, no token is ever classified as an option.
- L2: a pending value is never satisfied by a subcommand token.
- L3: `trailing_var_arg` capture never re-enters Options.
- L4: the lexer always terminates within the argv length bound.

Verdicts asserted `is verify.Proof.Proved` in tests.

### 8.6 Allocation proofs
`@budget(max_heap_allocs: 0)` on fixed-cardinality parse+decode paths. `Many`
fields: budget = documented spill policy. The budget number **is** the claim.

### 8.7 Differential harness
For every golden/fuzzed argv: run `cli.parse_spec` (oracle) and `aorte.parse`
(frozen) over the same spec; compare outcomes structurally (values + error kind
+ code), ignoring rendered prose. Divergence fails CI with a minimized replay.

---

## 9. Performance & size program (claims ledger)

Honest framing: argv parsing is rarely an app's bottleneck; **startup, binary
size, and allocation behavior** are where CLI libs hurt. We measure and ratchet
them. Format: `bench/ledger.jsonl`, budgets in `bench/slo.toml`, validated
`bench/CLAIMS.md`.

| Scenario | Metric | v0.1 budget | Method |
|---|---|---|---|
| S1 tiny (5 flags, 2 positionals) | heap allocs | 0 target; **measured 10** in v0.1, re-measured 10 on 0.0.29 (2 `cli.describe` + 7 `cli.parse_spec` + 1 argv literal) | `@budget` test (ledger S1) |
| S1 | parse ns per call (3-token argv) | ≤ 180 (60/token) | **measured 612 ns** (`parse_ns_per_call`, historical 0.0.26); scan 27 ns (`fast_scan_ns`), 0.0.29 ABBA scan/parse ratio 0.0436 (earlier record 0.0514) | `blood build bench.main` (ledger S1) |
| S1 | parse ns/argv token | ≤ 60 ns/token (native, release) | `blood bench --compare` |
| S2 medium (40 flags, 3 subcommand levels) | long lookup compares | ≤ 7 | counter test |
| S3 heavy (200 positionals + Many) | spill allocs | ≤ 1 arena block | `@budget` + `profile --alloc` |
| S4 startup (`--version` path) | wall ms vs std.cli baseline | no regression > 5% | hyperfine, 100 runs |
| S5 binary delta vs std.cli same app | stripped size | ≤ +15 KB | `blood build` + size |
| S6 completion static candidates | p95 latency | ≤ 15 ms | bench harness |
| S7 help render (40 flags, wrap 80) | ms | ≤ 2 ms | bench — measured 4052 ns (`man_page_ns`) and 1892 ns (`man_prepared_ns`), historical 0.0.26 |

Rules: every CLAIMS.md row cites a ledger record (commit, toolchain, host, seed);
regressions > 5% fail the gate; improvements ratchet the budget down.

---

## 10. Security & robustness

- **Argv echo sanitization**: any renderer echoing user tokens (Rich carets,
  errors, explain, completion candidates) strips/escapes control chars first
  (`pkg/ansi`). A filename with ANSI escapes must never paint the terminal.
- **Completion injection**: emitted scripts escape descriptions/words; control
  chars rejected (`CMPL_CTRL` precedent extended to new shells).
- **UTF-8 fail-closed**: canonical `cli.Utf8Error` sentence everywhere; never
  U+FFFD.
- **No hash maps on untrusted input**: static sorted tables only.
- **Homograph policy**: non-ASCII flag names rejected by std at compile time;
  suggestions never cross script boundaries.
- **Secrets**: values marked `secret` stay `std.Redacted<T>` through
  provenance/explain — explain prints `[redacted]`, never values.
- **Caps ceiling**: `.Env .Stdio .Fs`; no `.Net`, `.Process` in the library.

---

## 11. DX gallery

**1. Works with any existing std-derived type — zero migration:**
```blood
@derive(cli.Command)
pub struct Greet {
    @cli.Command(short: "n", help: "How many times to greet")
    count: u64 = 1,
    @cli.Command(positional: true, help: "Who to greet")
    names: Vec<str>,
}

pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
    aorte.run<Greet>(aorte.Ext.new("greet"), std.os.args(), { g => greet(g) })
}
```

**2. Refinement types are the validation layer:**
```blood
type Port = u16 where self > 0
// $ serve --port 0
// error: invalid value '0' for '--port <PORT>'
//   expected: port in 1..=65535 (where self > 0)
```

**3. Provenance you can see:**
```
$ serve --aorte-explain
port = 9000   ← env PORT                          [shadowed: ./serve.toml server.port=8080]
tls  = true   ← cli --tls                         [shadowed: ./serve.toml server.port=... ]
```

**4. Dynamic completion with effects:**
```blood
fn branches(q: aorte.Query) -> Vec<aorte.Item> needs { std.sys.Fs } { ... }
// Ext.provider("branch", "app.branches")
```

**5. Zero-alloc as a compiler-checked test:** see §8.6.

**6. Multicall:** one binary, `ln -s aorte-tool add; ln -s aorte-tool rm` — argv0
dispatch, `--aorte-as` override.

**7. Tested docs:** every EXAMPLES block in help/man/md is a transcript test.

---

## 12. Gates (machine-checkable)

| Gate | Definition |
|---|---|
| G0 | toolchain pinned; `blood check && blood lint && blood test` green; spikes decided in ADRs |
| G1 | differential parity: 100% of the seed corpus frozen-vs-oracle; lookup compares ≤ 7 |
| G2 | `@budget(max_heap_allocs: 0)` green for S1; refinement totality fuzz clean |
| G3 | precedence + provenance goldens green; redaction never leaks |
| G4 | multicall argv0 matrix green; completion byte-goldens per shell; injection suite green |
| G5 | man/md/help fact-parity lint green; examples transcript-tested |
| G6 | registry append-only lint; Rich renders golden (plain+color); sanitization green |
| G7 | scanner laws proved; fuzz lane clean; allocation budgets green |
| G8 | CLAIMS.md validator green; ledger present; 2-host record |
| G9 | emitted scripts/docs byte-identical across macOS-arm64 / Linux-x86_64 |
| G10 | dogfood CLIs (clot/fibrine) ship aorte-based entries |

---

## 13. ADRs

- **0001 — Name: aorte.** PyPI/npm/crates.io 404 (2026-12-27); runners-up: veine,
  cruor, fibrin.
- **0002 — Superset, never fork.** `cli.Value`/`cli.Command`/`cli.Usage`
  compatibility is law; aorte keys live only in `aorte.Ext`.
- **0003 — `cli.Spec` is the semantic reference.** The index is an optimization of
  the same semantics; the differential lane is the referee.
- **0004 — No derive; `Ext` is a value.** Verified: external derivers are refused
  in 0.0.23 (`schema trait without deriver`). aorte metadata is constructed with a
  fluent `Ext` value and passed to `aorte.parse`. Revisit when the compiler gains
  external derivers; the API would stay the same (`Ext` becomes derive-emitted).
- **0005 — Zero-alloc defined.** Happy path = fixed-cardinality parse, 0 heap
  allocs; `Many` fields: one arena block spill, documented per command.
- **0006 — No argfiles.** Dropped 2026-12-26. `@file` is a plain operand.
- **0007 — Refinements via `.check`.** Never the trapping constructor on user
  input; predicate text in errors.
- **0008 — Sources sampled at entry, decode pure.** CLI > env > project > user >
  initializer; provenance mandatory.
- **0009 — Docs read `cli.help`.** `cli.Arg` help is private; the help-text parser
  is the bridge, and help-parity lint guarantees the bridge stays honest.
- **0010 — Completion: static bridge + cobra-style `__complete`.** New shells
  emitted from the same spec; sanitization mandatory.
- **0011 — AOR-xxxx registry, append-only.** Codes never reused.
- **0012 — Abbreviations OFF by default.** GNU interspersed default.
- **0013 — Pre-alpha pinning.** Toolchain 0.0.30 pinned; `--frozen` CI; upgrades
  via `blood rewrite --to` + `api-diff.txt`.
- **0014 — Golden vectors cross languages, code never.**
- **0015 — Upstream-first.** std bugs → PRs with vectors; never patch std locally.

---

## 14. Risks & mitigations

| Risk | L | Mitigation |
|---|---|---|
| Blood pre-alpha churn breaks `cli.Spec`/`help` text | High | ADR-0013 pin + help-parity lint catches drift |
| Help-text parsing is brittle | Med | line-based parser with goldens against `cli.help`; Ext carries aorte-only facts |
| Deriver lands upstream | Low | ADR-0004: `Ext` becomes derive-emitted, API unchanged |
| Perf claims don't materialize | Med | ledger-first: budgets are gates, not marketing |
| Semantic drift index-vs-oracle | Med | differential lane on every build |
| Completion injection / argv echo attacks | Med | §10 sanitization suite |

---

## 15. Upstream & launch

- **Upstream lane**: differential-found std bugs → `anomalyco/blood` PR with the
  golden vector; propose the external-deriver capability we needed (U-1).
- **Launch**: README opens with §11; `bench/CLAIMS.md` as receipts; "your existing
  `@derive(cli.Command)` type already works" as the hook.
- **AGENTS.md session protocol**: bounded recon (this doc), contiguous WI slices,
  ratchet updates in-commit, finish gate `blood check && blood lint` once at end.

---

## Appendix A — Registry seed (registry.toml)

```toml
[AOR-0001] kind = "source-file-invalid"    severity = "error"
[AOR-0002] kind = "source-conflict"        severity = "error"
[AOR-0003] kind = "refinement-violation"   severity = "error"
[AOR-0004] kind = "deprecated-option"      severity = "warning"
[AOR-0005] kind = "multicall-unknown-name" severity = "error"
[AOR-0006] kind = "completion-injection"   severity = "error"
[AOR-0007] kind = "provider-failed"        severity = "error"
[AOR-0008] kind = "validator-refused"      severity = "error"
```

## Appendix B — argv-golden-v1 record schema (JSONL)

```json
{
  "schema": "argv-golden-v1",
  "spec": "greet-v1",
  "argv": ["-n", "2", "ana"],
  "argv_b64": null,
  "env": {"PORT": "9000"},
  "files": {"serve.toml": "c2VydmVyLnBvcnQ9ODA4MA=="},
  "expect": {"ok": {"count": 2, "names": ["ana"]}, "err": null},
  "expect_err": {"kind": "InvalidValue", "code": 2, "aor": "AOR-0003", "arg": "port"},
  "provenance": {"port": {"kind": "Env", "name": "PORT"}},
  "origin": "clap/tests/derive ported, case 41",
  "seed": null
}
```

`ok` xor `err`; `argv_b64` overrides `argv` for raw-byte cases; `files` are b64
fixtures loaded into MemFs; `provenance` is optional.

## Appendix C — Setup runbook (macOS 15+ arm64, Clang 16+)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version                      # 0.0.30
blood check && blood lint && blood test
blood build aorte.examples.greet.main -o ./greet
```
