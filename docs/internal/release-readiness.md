<!-- internal: release readiness assessment, not part of the published docs site -->

# aorte — release readiness

State at 2027-01-01, `main` 6f893ad, Blood 0.0.29. One page: what is left
before aorte can ship, blockers first.

## Blockers (fix before cutting a release)

None open.

## Accepted caveats

- **Bench claims are ratio-only on 0.0.29** (accepted 2027-01-01: no quiet
  host exists — 1-minute load 47-272 across the sixteen 0.0.29 ledger records).
  `bench/CLAIMS.md` now carries that caveat at the top and marks every
  absolute figure as a historical 0.0.26 (and earlier) measurement kept as
  provenance, not a claim about 0.0.29. What is claimed on 0.0.29: the interleaved ABBA ratio
  `fast_scan_ns` / `parse_ns` 0.0514 over 5 pairs (spread 0.0027..0.2089, every
  pair < 1) and the load-insensitive binary size (+18 B, S5 met). Three S1 rows
  stay **open**: `aorte.parse` allocates 10 heap blocks against a 0 target
  (0.0.23 record), `aorte.parse` measures 612 ns and `aorte.parse_prepared`
  493 ns against a `<= 180 ns` budget (both 0.0.26 numbers). If a
  published claim ever needs an absolute 0.0.29 figure, it waits for a
  quiet-host run of `bench/quiet-bench.sh` (refuses at load >= 8).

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
- **Stale milestone front matter.** `milestones/R2.md` and `R7.md` now say
  `status: done` with evidence that names the shipped WIs and what stays open
  outside this repo (the fibrine entry and the community posts).

## Should fix before shipping (not blocking)

1. **Launch checklist** (`docs/internal/launch.md`) has four open boxes:
   the fibrine CLI dogfood entry and the three community posts (Discord, HN,
   r/rust). The posts are people steps, not code.
2. **Docs site.** No published docs site is tracked in this repo; README
   renders standalone from the repo's own files. Decide whether a published
   docs site is part of the ship gate or a separate deliverable.

## Accepted escapes (documented, not blockers)

- `PROOF_HOLES.md`: root-variant/default-action specs are unsupported on the
  fast path (std exposes no requiredness accessor); `SLOTS = 32` fixed capacity
  for hits and extras unless the caller opts into `Scratch.with_full_spill`
  (rest has `Scratch.with_spill`); pinned budgets
  `ping_count` 10, `describe_ping` 2, `toggle_attached_budget` 19,
  `fast_table_build` 37; parity grids bounded to argv length <= 4 for the fast
  scanner and for parse on `GridCli` (<= 3 for parse on the other four); the bounded
  model-check limits.
- Lint: 0 warnings, 7 advice, all on public names the superset contract forbids
  renaming (`parse_fast`, `line_is`, `multicall`, `spec_for`, `man_from_doc`,
  `markdown_from_doc`, `rich_render`).
- 23 invariants at T0=8, T1=11, T2=4, T3=0, T4=0, gated by
  `aorte/inv_tests.blood` (registry, tier ratchet, doc comments, test counts).

## What is already green

- `main` 6f893ad: `blood check` ok, `blood lint` exit 0 (0 warnings, 7 advice),
  `blood test` 403/403, `blood test aorte/inv_tests.blood` 12/12.
- CI green on 6f893ad: `ci` (check, lint, test), `sanitizers` (asan, ubsan,
  release), `halyard` (plan artifact).
- 18 of the 19 library modules have a mutation sweep on main (fast, model,
  golden, explain, multicall, source, transcript, markdown, man, diag, ext,
  shells, prepared, from_found, differential, parse, draw, scanner), with the
  real survivors pinned as tests. `package.blood` is the manifest and has no
  executable code to mutate.
