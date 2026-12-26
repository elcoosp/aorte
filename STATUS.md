# aorte — status

```yaml
updated: 2026-12-26
toolchain: blood 0.0.23
phase: R1–R5 partial
tests: 52 passing
lint: 1 warning (intentional swallow in examples/config-layered/main.blood:44)
```

## Handoff log

- 2026-12-26 — Recon + spikes (see ARCHITECTURE.md §2.3): const tables with `str`
  are legal (not `@derive(Copy)`); external deriver refused (`schema trait without
  deriver`) → `aorte.Ext` is a value; `cli.Arg`/`Cmd` help is private → the model
  is parsed from `cli.help(spec, cmd, .All)`.

## Shipped

| WI | Module | Tests |
|---|---|---|
| 1.1 | `aorte/model.blood` — `CommandDoc`, `OptionDoc`, `ArgumentDoc`, `parse_help`, `names` | 4 |
| 2.1 | `aorte/parse.blood` — `parse`, `parse_bytes`, `run`, `directive`, `spec_for` | 4 |
| 2.1 | `aorte/explain.blood` — `explain_text`, `diagram_text`, `diagram_mermaid` | (via parse tests) |
| 2.1 | `aorte/diag.blood` — `distance`, `suggest`, `sanitize` | (via parse tests) |
| 2.3 | `aorte/budget_tests.blood` — measured 10 heap allocs, ledger S1 | 1 |
| 4.1 | `aorte/shells.blood` — bash/zsh/fish bridge + powershell/elvish/nushell, `__complete` reply | 8 |
| 4.3 | `aorte/man.blood`, `aorte/markdown.blood` — roff + markdown from `CommandDoc` | 6 |
| 3.2 | `aorte/multicall.blood` — `base_name`, `resolve_call`, `call_help` | 6 |
| 3.1 | `aorte/source.blood` — `resolve`, `explain_rows`, `load_file_values`, redaction | 6 |
| 6.3 | `aorte/golden.blood` — `argv-golden-v1` parse/encode | 3 |
| 6.3 | `aorte/transcript.blood` — console-block parser | 2 |
| 7.1 | `examples/greet`, `examples/multicall`, `examples/config-layered` | 10 |

## Open

- R5: Rich caret error renderer + AOR registry reader (registry.toml is seeded,
  not yet read by code).
- R6: `pkg/verify` scanner model (L1–L4), `testing/draw.blood` argv generator,
  differential harness running `specs/golden/*.jsonl` against `cli.matches`.
- R7: `examples/todo`; dogfood (clot, fibrine).
- S1 zero-alloc: measured 10 allocs (spec rebuild + std `Matches` copies); needs
  a frozen spec to hit 0.
- Swarm: the 5 subagents queued and never got a worker; their modules were
  implemented directly by the orchestrator instead.
