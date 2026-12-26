# aorte — status

```yaml
updated: 2026-12-26
toolchain: blood 0.0.23
phase: R1–R6
tests: 76 passing (+4 in clot)
lint: clean (0 warnings)
```

## Handoff log

- 2026-12-26 — Recon + spikes (see ARCHITECTURE.md §2.3): const tables with `str`
  are legal (not `@derive(Copy)`); external deriver refused (`schema trait without
  deriver`) → `aorte.Ext` is a value; `cli.Arg`/`Cmd` help is private → the model
  is parsed from `cli.help(spec, cmd, .All)`.
- 2026-12-26 — Second pass: differential harness, rich caret renderer + AOR
  registry reader, argv draw generator, `pkg/verify` scanner model, todo example.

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
| 6.2 | `aorte/scanner.blood` — `verify.Model` over Phase × Tok, proved | 4 |
| 6.3 | `aorte/golden.blood`, `aorte/transcript.blood`, `aorte/differential.blood` (lane reads `specs/golden/greet-v1.jsonl`) | 3 + 2 + 4 |
| 7.1 | `examples/greet`, `examples/multicall`, `examples/config-layered`, `examples/todo`, `examples/orm` | 17 |

## Open

- S1 zero-alloc: measured 10 allocs (spec rebuild + std `Matches` copies); needs
  a frozen spec.
- R7: fibrine dogfood and the launch posts.
- Dogfood: `pkg/clot.aorte` in the clot repo (commit a486bdd) derives the man
  page, markdown and completion candidates from `clot.cli.help_text()` — additive,
  no second command table, 4 tests, lint clean. The `clot.cli` parser itself was
  left alone: its error strings are a frozen contract in `adversarial_tests.blood`.
  Launch copy is in `docs/launch.md`.
