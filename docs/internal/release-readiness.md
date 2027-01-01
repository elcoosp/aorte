<!-- internal: release readiness assessment, not part of the published docs site -->

# aorte — release readiness

State at 2027-01-01, `main` 9bf9d2d, Blood 0.0.29. One page: what is left
before aorte can ship, blockers first.

## Blockers (fix before cutting a release)

1. **Bench claims are not re-established on 0.0.29.**
   `bench/CLAIMS.md` publishes 0.0.26 absolute timings and says so; the only
   0.0.29 numbers are interleaved ABBA ratios (`fast_scan_ns` / `parse_ns`
   0.0514 over 5 pairs, spread 0.0027..0.2089) taken at 1-minute load
   118-272. Two S1 budget rows stay **open**: `aorte.parse` allocates 10 heap
   blocks against a 0 target and measures 612 ns against a `<= 180 ns` budget.
   Fix: a quiet-host run of `bench/quiet-bench.sh` (it refuses at load >= 8)
   before the tag, or ship the ratio-only caveat as final.

## Resolved since the first pass

- **Version skew.** `aorte/package.blood` now says `version: "0.1.3"` and
  `CHANGELOG.md` carries the `v0.1.3 — 2027-01-01` heading, so the next tag
  `v0.1.3` matches the manifest. The older tags `v0.1.1` and `v0.1.2` are
  left as they are (they point at a `0.1.0` manifest; only `v0.1.0` has a
  published release). Nobody has tagged or published `v0.1.3` yet.
- **No release automation.** `.github/workflows/release.yml` triggers on
  `push: tags: v*`: it installs Blood 0.0.29, refuses if the tag does not
  match the manifest version, runs `blood pkg fetch`, `blood load .`,
  `blood check`, `blood lint` and `blood test`, builds the five example
  binaries plus the bench binary, tars them with README/CHANGELOG/LICENSE,
  writes `SHA256SUMS`, and attaches everything to the release whose notes are
  cut from the matching CHANGELOG section.

## Should fix before shipping (not blocking)

1. **Milestone front matter is stale.** `milestones/R2.md` and `R7.md` still
   say `status: in-progress` although their WIs shipped (parse/explain/diag;
   five examples plus the clot dogfood). Update `status`/`evidence`.
2. **Launch checklist** (`docs/internal/launch.md`) has four open boxes:
   the fibrine CLI dogfood entry and the three community posts (Discord, HN,
   r/rust). The posts are people steps, not code.
3. **Docs site.** No published docs site is tracked in this repo; README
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

- `main` 9bf9d2d: `blood check` ok, `blood lint` exit 0 (0 warnings, 7 advice),
  `blood test` 403/403, `blood test aorte/inv_tests.blood` 12/12.
- CI green on 9bf9d2d: `ci` (check, lint, test), `sanitizers` (asan, ubsan,
  release), `halyard` (plan artifact).
- 18 of the 19 library modules have a mutation sweep on main (fast, model,
  golden, explain, multicall, source, transcript, markdown, man, diag, ext,
  shells, prepared, from_found, differential, parse, draw, scanner), with the
  real survivors pinned as tests. `package.blood` is the manifest and has no
  executable code to mutate.
