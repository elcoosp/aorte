# aorte — agent protocol

This is a Blood workspace. `blood` is at `~/.blood/bin/blood` (v0.0.30 pinned in `workspace.blood`).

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

## Proof-first doctrine (mandatory)
Every property aorte guarantees is an invariant in `inv.toml`, enforced at the
lowest tier on the ladder: T0 construction/compiler theorem (linear/smart
constructors, `needs`/`fails`, `@budget`, comptime), T1 contracts (`ensures`),
T2 bounded/exhaustive (model-check, SMT, small-domain), T3 unbounded/kernel,
T4 residue (fuzz, conformance corpora, external oracles). Every T4 entry must
carry a justification for why it cannot be T0-T3; the ratchet only lowers the
tier. A feature ships only with its invariants; a test exists only with an
INV-id. `aorte/inv_tests.blood` gates the registry (non-empty, every
`file::test` mechanism resolves, T4 justified), and `PROOF_HOLES.md` lists the
current escapes. Adding an invariant is documented in `docs/PROOF-FIRST.md`.

## Layout
- `aorte/` — the library package. Modules are namespaced `aorte` (files in the
  package folder, e.g. `aorte/index.blood`).
- `examples/<name>/` — example packages in the workspace.
- `milestones/R*.md` — machine-readable front matter; update `status`/`evidence`.
- `STATUS.md` — handoff log (append a line per session).
