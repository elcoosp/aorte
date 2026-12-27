# aorte — ROADMAP.md

Generated from ARCHITECTURE.md §12. Front matter per `milestones/R*.md` is the
machine-readable ratchet; this file is the human view.

```yaml
doc-id: aorte-roadmap
version: 0.2.0
date: 2026-12-26
toolchain: blood 0.0.25
```

Session slicing rule: each agent session takes 1–3 contiguous WIs. Recon is
`ARCHITECTURE.md` — do not re-derive it. Update `milestones/R*.md` front matter
and `STATUS.md` in the same commit. Finish gate once at the end:
`blood check && blood lint && blood test`.

---

## R0 — Pin & bootstrap (1d, G0)

| WI | Title | Exit evidence |
|---|---|---|
| 0.1 | Repo bootstrap: `package.blood`, workspace, `blood-lint.json`, toolchain pin 0.0.25 | `blood check` green |
| 0.2 | Feasibility spikes (done in recon): const tables, `@derive(Copy)`+`str`, external deriver, `cli.help` shape | ADR-0004 / ADR-0009 recorded |
| 0.3 | `argv-golden-v1` schema + registry seed + bench skeleton | schema file present; registry parses as TOML |

## R1 — Model & core (3d, G1)

| WI | Title | Exit evidence |
|---|---|---|
| 1.1 | `aorte.CommandDoc` model: parse `cli.help` into options/arguments/subcommands | `model_tests.blood` green |
| 1.2 | Lookup: binary search longs, O(1) shorts, alias folding | counter test: ≤ 7 compares for 40 flags (S2) |
| 1.3 | Differential skeleton: `cli.matches` vs `aorte.parse` on the seed corpus | ≥ 30 vectors green |

## R2 — Superset entry point (2d, G2)

| WI | Title | Exit evidence |
|---|---|---|
| 2.1 | `aorte.parse<T>` / `parse_bytes<T>` / `run<T>` / `parse_self<T>` funneling to `cli` | parity suite green |
| 2.2 | `aorte.Ext` value + `validate` hook + refinement-safe error text | hook test; no-trap totality fuzz |
| 2.3 | `@budget(max_heap_allocs: 0)` proof on the fixed-cardinality path (S1) | `@budget` test green |

## R3 — Sources, multicall (2d, G3)

| WI | Title | Exit evidence |
|---|---|---|
| 3.1 | Source chain (Cli > Env > File > Default) over `pkg/config`, provenance per value | precedence goldens |
| 3.2 | Multicall argv0 dispatch + `--aorte-as` + first-arg mode | argv0 matrix tests |
| 3.3 | Redaction: `secret` binds never leak in errors/explain | redaction goldens |

## R4 — Completions & docs (3d, G4/G5)

| WI | Title | Exit evidence |
|---|---|---|
| 4.1 | powershell/elvish/nushell emitters from the same spec | byte goldens per shell |
| 4.2 | `__complete` protocol + directive bitmask + sanitization | protocol goldens; injection tests |
| 4.3 | `docs.help_text` parser + man roff + markdown tree | parity lint green; `man` renders |

## R5 — Diagnostics & explain (2d, G6)

| WI | Title | Exit evidence |
|---|---|---|
| 5.1 | AOR registry + Rich caret renderer + color caps + sanitization | golden renders (plain + color) |
| 5.2 | `--aorte-explain` / `--aorte-diagram` text + JSON | explain goldens |
| 5.3 | Suggestion ranking (std first, alias-aware multi-suggest) | typo corpus |

## R6 — Proof & bench (3d, G7/G8)

| WI | Title | Exit evidence |
|---|---|---|
| 6.1 | `testing/draw.blood`: Spec-derived argv generator + fuzz lane | fuzz clean; shrinks committed |
| 6.2 | `verify/scanner.blood`: token-class FSM model + L1–L4 proved | `Proof.Proved` asserted |
| 6.3 | Transcript runner + `--update`; bench harness + `slo.toml` + `CLAIMS.md` validator | `blood bench` ledger records |

## R7 — Examples & dogfood (2d, G10)

| WI | Title | Exit evidence |
|---|---|---|
| 7.1 | `examples/greet`, `examples/todo`, `examples/multicall`, `examples/config-layered` | each builds + transcripts pass |
| 7.2 | Dogfood: clot + fibrine CLI entries on aorte | both ship aorte-based entries |
| 7.3 | Launch kit: README pitch + CLAIMS receipts | checklist done |

---

## Gates

| Gate | Definition |
|---|---|
| G0 | toolchain pinned; `blood check && blood lint && blood test` green; spikes in ADRs |
| G1 | differential parity on ≥ 30 seed vectors; lookup compares ≤ 7 |
| G2 | `@budget(max_heap_allocs: 0)` green for S1; refinement totality fuzz clean |
| G3 | precedence + provenance goldens green; redaction never leaks |
| G4 | per-shell completion byte-goldens green; injection suite green |
| G5 | man/md/help fact-parity lint green; examples transcript-tested |
| G6 | registry append-only lint; Rich renders golden; sanitization green |
| G7 | scanner laws proved; fuzz lane clean; alloc budgets green |
| G8 | CLAIMS.md validator green; ledger present |
| G10 | dogfood CLIs ship aorte-based entries |

## Version tags

- **v0.1** after R2
- **v0.2** after R5
- **v0.3** after R7
