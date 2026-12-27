# aorte — agent protocol

This is a Blood workspace. `blood` is at `~/.blood/bin/blood` (v0.0.25 pinned).

## Read first
- `ARCHITECTURE.md` §2 (verified ground truth), §12 (gates), §13 (ADRs).
- `ROADMAP.md` for the WI list; `STATUS.md` for what is done.
- The recon in ARCHITECTURE.md **is** the recon. Do not re-audit `std.cli`.

## Rules
- Superset, never fork: `cli.Value`, `cli.Command`, `cli.Usage` compatibility is law.
- No argfiles. `@file` is a plain operand.
- No external deriver: `aorte.Ext` is a value, not a `@derive` key (ADR-0004).
- `@derive(Copy)` cannot hold `str` fields — index structs are affine.
- `cli.Arg` help is private: docs go through `cli.help(spec, cmd, .All)`.
- Every module ships a sibling `*_tests.blood`.
- Never write `let mut` (write `let`); one statement per line; `//` comments only.
- Inner loop: `blood test <file-or-pattern>`. Finish gate once at the end:
  `blood check && blood lint`.

## Layout
- `aorte/` — the library package. Modules are namespaced `aorte` (files in the
  package folder, e.g. `aorte/index.blood`).
- `examples/<name>/` — example packages in the workspace.
- `milestones/R*.md` — machine-readable front matter; update `status`/`evidence`.
- `STATUS.md` — handoff log (append a line per session).
