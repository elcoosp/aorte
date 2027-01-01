<!-- internal: release readiness assessment, not part of the published docs site -->

# aorte — release readiness

State at 2027-01-01, `main` d9a6152, Blood 0.0.29. One page: what is left
before aorte can ship, blockers first.

## Blockers (fix before cutting a release)

1. **Version skew.** `aorte/package.blood` still says `version: "0.1.0"`,
   but the repo carries tags `v0.1.1` and `v0.1.2` (both tagged with that same
   `0.1.0` manifest) and is 110 commits past `v0.1.2`. Only `v0.1.0` has a
   published GitHub release. Fix: bump the manifest, turn
   `CHANGELOG.md`'s "Unreleased — Blood 0.0.29" into a version heading, tag,
   publish.
2. **No release automation.** `.github/workflows/ci.yml` and `halyard.yml`
   trigger on `push` and `pull_request` only; nothing builds or attaches
   release artifacts on a tag, so `v0.1.0` was made by hand. Fix: add a
   tag-triggered release job, or document the manual steps in this file.
3. **Bench claims are not re-established on 0.0.29.**
   `bench/CLAIMS.md` publishes 0.0.26 absolute timings and says so; the only
   0.0.29 numbers are interleaved ABBA ratios (`fast_scan_ns` / `parse_ns`
   0.0514 over 5 pairs, spread 0.0027..0.2089) taken at 1-minute load
   118-272. Two S1 budget rows stay **open**: `aorte.parse` allocates 10 heap
   blocks against a 0 target and measures 612 ns against a `<= 180 ns` budget.
   Fix: a quiet-host run of `bench/quiet-bench.sh` (it refuses at load >= 8)
   before the tag, or ship the ratio-only caveat as final.

## Should fix before shipping (not blocking)

4. **Milestone front matter is stale.** `milestones/R2.md` and `R7.md` still
   say `status: in-progress` although their WIs shipped (parse/explain/diag;
   five examples plus the clot dogfood). Update `status`/`evidence`.
5. **Launch checklist** (`docs/internal/launch.md`) has four open boxes:
   the fibrine CLI dogfood entry and the three community posts (Discord, HN,
   r/rust). The posts are people steps, not code.
6. **Docs site.** No published docs site is tracked in this repo; README
   renders standalone from the repo's own files. Decide whether a published
   docs site is part of the ship gate or a separate deliverable.

## Accepted escapes (documented, not blockers)

- `PROOF_HOLES.md`: root-variant/default-action specs are unsupported on the
  fast path (std exposes no requiredness accessor); `SLOTS = 32` fixed capacity
  for hits and extras (rest has `Scratch.with_spill`); pinned budgets
  `ping_count` 10, `describe_ping` 2, `toggle_attached_budget` 19,
  `fast_table_build` 37; parity grids bounded to argv length <= 3; the bounded
  model-check limits.
- Lint: 0 warnings, 7 advice, all on public names the superset contract forbids
  renaming (`parse_fast`, `line_is`, `multicall`, `spec_for`, `man_from_doc`,
  `markdown_from_doc`, `rich_render`).
- 23 invariants at T0=8, T1=11, T2=4, T3=0, T4=0, gated by
  `aorte/inv_tests.blood` (registry, tier ratchet, doc comments, test counts).

## What is already green

- `main` d9a6152: `blood check` ok, `blood lint` exit 0 (0 warnings, 7 advice),
  `blood test` 397/397, `blood test aorte/inv_tests.blood` 12/12.
- CI green on d9a6152: `ci` (check, lint, test), `sanitizers` (asan, ubsan,
  release), `halyard` (plan artifact).
- 16 of the 19 library modules have a mutation sweep on main (fast, model,
  golden, explain, multicall, source, transcript, markdown, man, diag, ext,
  shells, prepared, from_found, differential, parse), with the real survivors
  pinned as tests. Unswept: `draw.blood` (the argv generator, exercised by the
  fuzz lane), `scanner.blood` (the model proof) and `package.blood` (the
  manifest).
