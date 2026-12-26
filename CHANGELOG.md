# Changelog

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
  **57 ns per 3-token argv, zero heap allocations** (vs 530 ns / 10 allocs for
  `aorte.parse`). Subcommands with aliases, `--no-<flag>` negation, declared
  `require`/`conflict` relations, delimiters, typed accessors.
- `aorte.FromFound` + `parse_fast<T>`, with `tools/aorte-gen/gen.py` emitting
  the glue from the struct source.

### Layers
- Sources: Cli > Env > File > Default with provenance and `[redacted]` secrets.
- Multicall: argv0 dispatch, `--aorte-as`, busybox first-arg mode.
- Completion: bash/zsh/fish bridge plus powershell, elvish and nushell emitters
  and the `__complete` reply protocol.
- Docs: roff man page and markdown tree from the same model.
- Diagnostics: edit-distance suggestions, control-character sanitization,
  rustc-style caret renderer, `registry.toml` reader.

### Proof and tests
- 118 tests; adversarial suite covering control bytes, multibyte UTF-8,
  malformed JSONL/registry/transcript input, and hostile argv.
- Differential lane: `argv-golden-v1` reader, 10-case parity matrix and a
  60-case generated fuzz corpus comparing the fast path against `std.cli`.
- `pkg/verify` model of the scanner phase FSM, proved.
- Bench harness (`bench/`) with `bench/CLAIMS.md` and `bench/ledger.jsonl`.

### Known limits
- Zero-allocation and 60 ns/token budgets are met only on the opt-in fast path;
  `aorte.parse` is bounded by `std.cli` (spec clone + `Matches`).
- The fast path is flat-command + subcommand shaped: no env fallback, no
  `arity > 1`, no grouped options.
- No argfiles by design.
