<div align="center">

<img src="https://cdn.jsdelivr.net/gh/elcoosp/aorte@main/docs/logo.png" width="300" alt="aorte logo">

**The CLI experience layer for Blood — docs, completions, config provenance and a 27 ns zero-allocation argv scanner (blood 0.0.26)**

Derive-first commands stay exactly as `std.cli` wrote them. aorte adds the layers std leaves out, and a fast path that cuts a 3-token parse from 612 ns to 27 ns (42 ns with the same per-call argv clone, 14.6×; historical 0.0.26 measurement, `Mac-mini-2.local` arm64, 2026-12-29, not re-measured on 0.0.29; `bench/ledger.jsonl` S1 `parse_ns_per_call`, `fast_scan_ns`, `fast_scan_clone_ns`). On Blood 0.0.29 re-measured on the fixed scanner (2027-01-01, the `long_bound` fix commit) the same bench binary's ABBA ratio `fast_scan_ns`/`parse_ns` is **0.0436** (median of 9 pairs, spread 0.0150..0.1114, load 53→47), so scan stays well under parse (about 23x at the median, at least 9x on the worst pair) without breaking a single test against it; the earlier 2026-12-31 record was 0.0514 (spread 0.0027..0.2089, load 126→118).

<a href="https://github.com/elcoosp/aorte/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/elcoosp/aorte/ci.yml?style=flat-square&label=ci" alt="CI status"/></a>
<a href="https://github.com/elcoosp/aorte/releases/latest"><img src="https://img.shields.io/github/v/release/elcoosp/aorte?style=flat-square" alt="Latest release"/></a>
<a href="LICENSE-MIT"><img src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue?style=flat-square" alt="License: MIT OR Apache-2.0"/></a>
<a href="workspace.blood"><img src="https://img.shields.io/badge/blood-0.0.29-B3122E?style=flat-square" alt="Blood toolchain 0.0.29"/></a>
<a href="STATUS.md"><img src="https://img.shields.io/badge/tests-378%20passing-brightgreen?style=flat-square" alt="Tests passing"/></a>
<a href="aorte/scanner.blood"><img src="https://img.shields.io/badge/proof-Proof.Proved-B3122E?style=flat-square" alt="Scanner proof"/></a>
<img src="https://img.shields.io/badge/unsafe-0-brightgreen?style=flat-square" alt="Zero unsafe"/>

<p align="center"><a href="#quickstart">Quickstart</a> • <a href="#features">Features</a> • <a href="#the-fast-path">Fast path</a> • <a href="#usage">Usage</a> • <a href="#status">Status</a></p>

</div>

## Quickstart

```sh
export PATH="$HOME/.blood/bin:$PATH"     # blood 0.0.29, Clang 16+
git clone https://github.com/elcoosp/aorte && cd aorte
blood check && blood test                  # 378 tests
blood build bench.main -o /tmp/aorte_bench && /tmp/aorte_bench
```

Your existing `@derive(cli.Command)` type already works — nothing to migrate:

```blood
@derive(cli.Command)
pub struct Greet {
    @cli.Command(short: "n", help: "How many times to greet")
    count: u64 = 1,
    @cli.Command(positional: true, help: "Who to greet")
    names: Vec<str>,
}

pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
    let ext = aorte.Ext.new("greet")
        .about("Greet people")
        .example("greet twice", "greet -n 2 ana")
        .bind_env("count", "greet.count", "GREET_COUNT")
    aorte.run<Greet>(ext) { g => greet(g) }
}
```

## Features

- **Docs from the same spec** — `aorte.man_page` emits a roff man page and
  `aorte.markdown_page` a markdown tree; both read the one model parsed from
  `cli.help`, so they cannot drift from your flags.
- **Six shells** — bash/zsh/fish through `std.cli`, plus powershell, elvish and
  nushell emitters, and the `__complete` reply protocol, which serves static doc
  spellings plus typed completion providers registered with `Ext.provider`.
- **Config with provenance** — `Cli > Env > File > Default`, every value keeps
  where it came from, secrets render `[redacted]`, and `--aorte-explain` prints
  the chain.
- **Multicall** — one binary, many names: argv0 dispatch, `--aorte-as`,
  busybox first-argument mode.
- **Diagnostics that teach** — edit-distance suggestions, rustc-style caret
  errors, control-character sanitization on every echo, an append-only `AOR-`
  registry.
- **Tested claims** — `argv-golden-v1` records, trycmd-style transcripts, a
  `pkg/verify` model of the scanner phases with `Proof.Proved` asserted in
  the tests, and a benchmark ledger instead of adjectives.
- **A fast path worth the name** — `aorte.scan` parses a 3-token argv in
  **27 ns with zero heap allocations** (42 ns with the same per-call argv clone;
  historical 0.0.26 measurement, `Mac-mini-2.local` arm64, 2026-12-29, not
  re-measured on 0.0.29; `bench/ledger.jsonl` S1
  `fast_scan_ns`, `fast_scan_clone_ns`, `fast_scan_heap_allocs`), against
  612 ns for `aorte.parse` (`parse_ns_per_call`) — still 0.0436× by ABBA on
  Blood 0.0.29 on the fixed scanner (2027-01-01, median of 9 pairs, spread
  0.0150..0.1114, load 53→47; the 2026-12-31 record was 0.0514, spread
  0.0027..0.2089, load 126→118) — with subcommands, aliases, negation and
  relations.

## The fast path

`std.cli`'s reusable-spec parse measured 493 ns on blood 0.0.26
(`bench/ledger.jsonl` S1 `parse_prepared_ns_per_call`; includes a per-call argv
clone; historical 0.0.26 measurement, not re-measured on 0.0.29), and
`cli.matches(spec.clone(), args)` 444 ns (`matches_ns`):
`cli.Spec` is `move`-only and `cli.Matches` is sealed. aorte's answer is its own
matcher.

```blood
let table = aorte.fast_table(aorte.spec_for<Greet>(ext), ext)  // once, 19.4 µs (0.0.26)
let s = aorte.Scratch.new()
let _ = aorte.scan(table, argv, mut s)?                        // 27 ns (42 w/ argv clone), 0 allocs (0.0.26)
let count = s.uint(table, argv, "count", 1)
let names = s.rest(argv)                                       // positionals
let cmd   = s.sub(table)                                       // chosen subcommand
```

With `impl aorte.FromFound for Greet` — ten lines, or generated by
`tools/aorte-gen/gen.py` from your struct source — it becomes one call:

```blood
let g = aorte.parse_fast<Greet>(table, argv)?
```

Parity with `std.cli` is checked on a 10-case argv matrix, a 43-vector
`argv-golden-v1` parity corpus covering required fields, empty enum, unexpected
operands, arity > 1, `--no-` negation, empty `--name=` values and `--` (gate G1
asserts ≥ 30), and a 60-case generated fuzz corpus comparing accept/reject
**and** the decoded values, and the zero-allocation claim is a
`@budget(max_heap_allocs: 0)` test.

Measured on `Mac-mini-2.local` (arm64), blood 0.0.26, release build, 50 000
iterations, min of five runs, in a quiet window (1-minute load average 7.79 at
start; `sh bench/run.sh /tmp/aorte-bench`); **historical 0.0.26 measurement,
not re-measured on 0.0.29**; each figure is the matching 0.0.26
`bench/ledger.jsonl` S1 record (`heap_allocs_parse_total` is the 0.0.23 record;
setup costs are measured separately as `argv_clone_ns` 16, `ext_build_ns` 21,
`scratch_new_ns` 9, so both parse and scan pay the same per-call argv clone):

| path | ns / call | heap allocs |
|---|---|---|
| `aorte.parse` (incl. ext build + argv clone) | 612 | 10 |
| `aorte.parse_prepared` (incl. argv clone) | 493 | 10 |
| `aorte.scan` | **27** (42 with argv clone) | **0** |
| `aorte.man_page` → `man_prepared` | 4052 → **1892** | — |

Startup, binary size (S4/S5) and a tiny Rust clap 4.6.10 CLI parsing the same
3-token argv (`bench/competitors/clap`, built only by `bench/run.sh`, never by
CI) were measured on blood 0.0.26 (2026-12-29); the startup/wall rows and the
clap column are historical 0.0.26 measurements and were not re-measured on
0.0.29. Binary size was re-measured on blood 0.0.29 (2026-12-31); process
startup on 0.0.29 is **unmeasured** (ABBA wall ratio 0.8383, spread
0.4805..1.1058, load 272 — the spread includes 1 and exceeds the 0.5-2.5×
self-comparison noise floor):

| metric | aorte | std.cli | clap |
|---|---|---|---|
| startup `--version`, median (0.0.26) | **3.856 ms** | 5.733 ms | 5.461 ms |
| process `-n 2 --tls`, median (0.0.26) | **4.513 ms** | 5.592 ms | 5.487 ms |
| binary size (0.0.29) | **583 178 B** (+18 B vs std.cli) | 583 160 B | 518 016 B (0.0.26) |
| in-process parse, with argv clone (0.0.26) | **493 ns** | 444 ns | 4005 ns |

On the historical 0.0.26 measurement aorte won on parse latency, process wall
time and binary size against std.cli; on 0.0.29 the parse lead still holds
(ABBA 0.0436 on the fixed scanner, 2027-01-01, load 53→47; the 2026-12-31
record was 0.0514) and binary size is still +18 B, inside the +15 KB S5 budget
after the explain stack became opt-in, while the startup wall difference is
unmeasured. It loses on command construction (`describe_ns` 175 vs clap's
113, 0.0.26) and clap was 115 435 B smaller than aorte in the 0.0.26
measurement. The ledger keys
are `startup_version_aorte_ms`, `startup_version_std_ms`,
`startup_version_clap_ms`, `parse_wall_aorte_ms`, `parse_wall_std_ms`,
`parse_wall_clap_ms`, `startup_aorte_bytes`, `startup_std_bytes`,
`startup_clap_bytes`, `binary_delta_bytes`, `parse_prepared_ns_per_call`,
`clap_parse_ns`, `describe_ns`, `clap_build_ns`, and `fast_scan_ns`.

The breakdown behind each number lives in [`bench/CLAIMS.md`](bench/CLAIMS.md)
with its ledger record.

### Fast path API

Public in `aorte/fast.blood` unless noted; design rationale in
[`ARCHITECTURE.md`](ARCHITECTURE.md) §6.2c.

| item | what it does |
|---|---|
| `fast_table(spec, ext)` | builds the table and **keeps the spec** (taken by move); a caller reusing a spec passes `spec.clone()` |
| `FastTable.has_version` | true when the spec carries a version, so `scan` answers `-V`/`--version` as `std.cli` does |
| `FlagSpec.aliases` | the option's extra long spellings from its help row (`@cli.Command(alias: ...)`), all resolving to the flag's one index |
| `ScanError.Help { level }` | a built-in `-h`/`--help`: `level` is `cli.HelpLevel` — Short for `-h`, Long for `--help`; `Scratch.node` holds the requested node |
| `ScanError.Version` | a built-in `-V`/`--version` on a table with `has_version` |
| `ScanError.InvalidValue { flag }` | a toggle-typed flag with a bad attached value, as `std.cli` reports it |
| `field_in(table, node, field)` | flag index of `field` inside `node`'s own range, else the table-wide first match (`-1` if absent) |
| `FastTable.field(name)` | a reusable `Field` handle for the `*_at` accessors |
| `text_view` / `text_view_at` | last value of the field as an `Option<view str>` borrowed from argv, no copy |
| `fill_words` / `fill_words_at` | fill a caller-owned `Vec` with every value, split on the declared delimiter, reusing its capacity |
| `fill_extras` / `fill_extras_at` | fill a caller-owned `Vec` with the extra tokens of an `arity > 1` option, reusing its capacity |
| `with_repeat(table, field)` | accept repeated occurrences of every flag named `field`, matching a repeatable field such as `Vec<str>` |
| `with_last_wins(table, field)` | opt every flag named `field` into last-wins (the help text carries no such bit) |
| `with_allow_hyphen_values(table, node_name)` | accept hyphen-leading values for the positionals of that node |
| `Scratch.with_spill(scratch, vec)` | attach a caller-owned `Vec<u32>` rest spill; lifts only the `SLOTS` (32) positional rest limit |
| `SLOTS` (32) | fixed capacity of one `Scratch` for hits, arity-extra values and positional rest indices; one more fails with `ScanError.Overflow { slot }` where `std.cli` accepts (documented escape, `PROOF_HOLES.md`) |

The spec-by-move change of `fast_table` is the `Changed` entry in
[`CHANGELOG.md`](CHANGELOG.md): `FastTable.spec` holds the spec, so a caller
that wants to keep using it passes `spec.clone()`.

## Usage

**Prepare once, parse or render many times**

```blood
let cmd = aorte.prepare<Greet>(ext())          // spec + model built once
let g   = aorte.parse_prepared<Greet>(cmd, argv)?
let man = aorte.man_prepared(cmd)
```

**Subcommands on one enum, one entry point**

```blood
@derive(cli.Command)
pub enum Cmd {
    Check { format: str = "tty", out: str = "" },
    Extract { locale: str = "en" },
    Doctor,
}

pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
    aorte.run<Cmd>(ext()) { c => match c {
        Cmd.Check { format, out } => check(format, out),
        Cmd.Extract { locale } => extract(locale),
        Cmd.Doctor => doctor(),
    } }
}
```

`aorte.run` reads the process args, dispatches the subcommand, answers `--help` and
`--version`, and exits `2` on a usage refusal — the body's `u8` is the exit code.
Annotate a variant field with `@cli.Command(short: "o", long: "out", help: "…")` to pick
its spelling. For a per-subcommand `Ext`, build one in the match arm and take its help
surface from `aorte.parse_help(cli.help(aorte.spec_for<Cmd>(ext), cli.ROOT_CMD, cli.HelpLevel.All), "tool")`.

**Config layers with provenance**

```blood
let ext = aorte.Ext.new("serve")
    .bind_env("port", "serve.port", "PORT")
    .bind_secret("token", "serve.token")
let rows = aorte.resolve(ext.binds, cli_values, env_values, file_values)
let lines = aorte.explain_rows(rows)           // secrets print [redacted]
```

**Multicall**

```sh
ln -s tool add && ln -s tool rm
tool --aorte-as rm file
```

**Everything else**

| Layer | Module |
|---|---|
| Model, metadata | `aorte/model.blood`, `aorte/ext.blood` |
| Entry points, directives | `aorte/parse.blood`, `aorte/prepared.blood` |
| Zero-alloc scanner, `FromFound` | `aorte/fast.blood`, `aorte/from_found.blood` |
| Sources, multicall | `aorte/source.blood`, `aorte/multicall.blood` |
| Docs, completion | `aorte/man.blood`, `aorte/markdown.blood`, `aorte/shells.blood` |
| Diagnostics, explain | `aorte/diag.blood`, `aorte/explain.blood` |
| Testing, proofs, bench | `aorte/golden.blood`, `aorte/transcript.blood`, `aorte/differential.blood`, `aorte/scanner.blood`, `bench/` |

**Retained surface** — `aorte.parse_with` parses an argv with a
caller-built spec (cloned, so the caller keeps it) and `aorte.run_layered_rich`
is `aorte.run_layered` with Rich error rendering. Both stay public and tested
for compatibility — they are not dead code.

## How it works

```mermaid
flowchart TD
    A["@derive(cli.Command)"] --> B["cli.Spec"]
    B --> C["cli.help(spec, root, .All)"]
    C --> D["aorte.CommandDoc"]
    D --> E["man · markdown · completion · explain · diagram · diagnostics"]
    B --> F["aorte.fast_table"]
    F --> G["aorte.scan(table, argv, scratch)<br/>27 ns · 0 allocs (0.0.26)"]
```

`aorte.CommandDoc` is parsed from the public help surface because `cli.Arg`'s
help, defaults and spellings are private to `std.cli`; the help-parity tests keep
that bridge honest. `aorte.Ext` carries the metadata std has no place for —
examples, config binds, aliases, relations, negations, delimiters.

## Status

- **Maturity:** v0.1.0, pre-alpha, pinned to Blood 0.0.29. `std.cli` is the
  semantic reference; the differential lane is the referee.
- **Platforms:** macOS 15+ arm64 and Linux (whatever Blood 0.0.29 builds on).
- **Known limits:** the zero-alloc fast path covers flat commands and
  subcommands — no env fallback, `arity > 1`, or grouped options; `aorte.parse`
  is bounded by `std.cli`. No argfiles, by design.
- **Issues and questions:** [GitHub issues](https://github.com/elcoosp/aorte/issues).

## Fuzzing

`fuzz/` is a workspace member that drives aorte with
[coag](https://github.com/elcoosp/coag) (`0.2.5`, pinned by tag `v0.2.5` in the
root `package.lock`; the dependency is declared in `fuzz/package.blood`).
Eleven targets:

| Target | Family | Property |
|---|---|---|
| `completion` | `shells.candidates_for` | candidates are exactly the doc spellings that start with the prefix, sorted and inside the prefix |
| `man_roff` | `man.man_from_doc` | a dot-leading line in any rendered value cannot reach the page as a raw roff request |
| `provenance` | `source.resolve`, `source.explain_rows` | the fixed precedence Cli > Env > File > Default, its shadowed layers, and the secret redaction |
| `config_file` | `source.load_file_values` | the line discipline (blank, comment, keyless) and the key/value shape |
| `scan_vs_cli` | `aorte.fast.scan`, `aorte.validate`, `aorte.parse` | a structured argv differential against std.cli (accept/reject, error kind, decoded values) |
| `bytes_total` | fast scanner | raw argv bytes and non-ASCII short clusters never trap |
| `determinism` | `aorte.run_case` | a doc-shaped argv never traps the parser and two runs agree |
| `layered` | `aorte.parse_layered` | CLI > env > file > default end to end |
| `completion_reply` | `aorte.complete_reply` | one sanitized candidate per line and a final `:directive` line |
| `golden` | `encode_golden`, `parse_golden_counted` | golden records round-trip every field |
| `transcript` | transcript parser | fences, commands, stderr prefixes, exit status and argv split |

```bash
blood test -k gate                  # the CI gate: 1024 execs per target + the ledger ratchet
blood build aorte.fuzz.main -o ./fuzz-run
FUZZ_EXECS=2000000 FUZZ_WORKERS=8 FUZZ_SEED=3232301065 ./fuzz-run
```

`fuzz/ledger/*.jsonl` is the reference run at the gate seed
(`0xC0A9_0001` = `3232301057`, 1024 execs; the ledger was recorded at 2 workers,
while the gate runs one worker so the ratchet baseline is stable). The gate test
runs the same campaign and fails on any `coag.report.ratchet` regression of
`edges`, `edge_buckets` or `milestones`.

Historical swarm run (when the gate covered the five original targets):
**8 seeds × 5 targets × 2,000,000 execs (80,000,000 executions), 0 failures**;
the gate itself at 1024 execs per target, 0 failures.

The properties found two defects in aorte, both fixed in
[986f5cf](https://github.com/elcoosp/aorte/commit/986f5cf): `roff_escape`
escaped a leading dot on the first line only (a multi-line value could inject a
roff request line) and no longer rewrites inner dots, and `load_file_values`
accepted a line with nothing before the `=` as a binding with an empty key.

## Learn more

- [ARCHITECTURE.md](ARCHITECTURE.md) — ground truth, design, ADRs
- [ROADMAP.md](ROADMAP.md) — milestones and gates
- [STATUS.md](STATUS.md) — handoff log
- [bench/CLAIMS.md](bench/CLAIMS.md) — the numbers and their ledger records
- [examples/](examples) — greet, todo, multicall, config-layered, orm
