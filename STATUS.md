# aorte — status

```yaml
updated: 2026-12-26
toolchain: blood 0.0.23
phase: R1
```

## Done

- R0 bootstrap: workspace, `aorte` package (deps: pkg/config), `blood-lint.json`,
  `registry.toml`, `specs/argv-golden-v1.schema.json`, bench skeleton.
- Spikes (see ARCHITECTURE.md §2.3): const tables with `str` legal (non-Copy);
  external deriver refused → `aorte.Ext` is a value; `cli.Arg` help private →
  `aorte.CommandDoc` parsed from `cli.help`; `cli.help` shape captured.
- WI-1.1 model: `aorte/model.blood` (`parse_help`, `CommandDoc`, `OptionDoc`,
  `ArgumentDoc`) + 4 tests.
- WI-2.1 entry point: `aorte/parse.blood` (`parse`, `parse_bytes`, `run`,
  `directive`) + `aorte/explain.blood` + `aorte/diag.blood` (distance, suggest,
  sanitize) + 12 tests.
- WI-2.3 measured: `aorte.parse<Ping>` = 10 heap allocs (ledger S1), recorded in
  `bench/CLAIMS.md`; budget test pins it at 10.

## In flight (swarm)

- docs (man + markdown), shells (completion emitters + `__complete`),
  testing (golden + transcripts), multicall + examples, sources + provenance.

## Next

- Integrate swarm branches, run the workspace finish gate.
- G1 differential lane against `cli.matches` on `specs/golden`.
- R6: verify model (`pkg/verify`) + bench harness.
