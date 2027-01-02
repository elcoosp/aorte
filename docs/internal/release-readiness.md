<!-- internal: release readiness assessment, not part of the published docs site -->

# aorte — release readiness

State at 2027-01-02, `main` 0757c74, Blood 0.0.30, suite 408/408. This is the
final statement: the code side of the release is done, and the remaining items
are actions only a person can take.

## Verdict

**Ship it.** There is no open blocker in this repository. The package, its
proof register, its benchmarks and its release plumbing are all in a state the
gate agrees with: `blood check` ok, `blood lint` exit 0 with 0 warnings and 7
superset-contract advice, `blood test` 408/408, `blood test
aorte/inv_tests.blood` 12/12, CI green on `ci` (check, lint, test),
`sanitizers` (asan, ubsan, release) and `halyard`.

What is left is people work, listed under "Left for Louis" below.

## Left for Louis

1. **Tag and publish v0.1.3.** `aorte/package.blood` is `0.1.3` and
   `CHANGELOG.md` carries the `v0.1.3 — 2027-01-01` heading, so
   `git tag v0.1.3 && git push origin v0.1.3` is all it takes: the release
   workflow triggers on `push: tags: v*`, refuses a tag that disagrees with the
   manifest, runs the gate, builds the five example binaries plus the bench
   binary, tars them with README/CHANGELOG/LICENSE, writes `SHA256SUMS` and
   attaches everything to the release whose notes come from the matching
   CHANGELOG section. Nobody has tagged or published `v0.1.3` yet. The older
   tags `v0.1.1` and `v0.1.2` point at a `0.1.0` manifest and stay as they are.
2. **Launch checklist** (`docs/internal/launch.md`) — four open boxes: the
   fibrine CLI dogfood entry and the three community posts (Discord, HN,
   r/rust). People steps, not code.
3. **Docs site** — no published docs site is tracked in this repo; README
   renders standalone. Decide whether a published site is part of this ship or
   a separate deliverable.
4. **Optional: a quiet-host benchmark run.** Not a blocker. If an absolute
   performance figure is ever wanted on 0.0.30, it needs a host under load 8
   for `bench/quiet-bench.sh`; until then the claims stay ratio-only.

## Accepted caveats

- **Bench claims are ratio-only on 0.0.30** (accepted 2027-01-01: no quiet
  host exists — 1-minute load 42-272 across the 0.0.29 and 0.0.30 ledger
  records). `bench/CLAIMS.md` carries that caveat at the top and marks every
  absolute figure as a historical 0.0.26 (and earlier) measurement kept as
  provenance, not a claim about 0.0.30. What is claimed on 0.0.30: the
  interleaved ABBA ratio `fast_scan_ns` / `parse_ns` 0.0799 over 9 pairs
  (spread 0.0197..0.8583, every pair < 1) and the load-insensitive binary size
  (+18 B, S5 met). Three S1 rows stay **open**: `aorte.parse` allocates 10 heap
  blocks against a 0 target (0.0.23 record), `aorte.parse` measures 612 ns and
  `aorte.parse_prepared` 493 ns against a `<= 180 ns` budget (both 0.0.26
  numbers).

## Accepted escapes (documented, not blockers)

Every one of these is recorded in `PROOF_HOLES.md` with what would close it.
All but the lint residue are limited by what `std.cli` exposes:

- root-variant/default-action specs are unsupported on the fast path (`std.cli`
  exposes no requiredness accessor, on 0.0.29 and on 0.0.30);
- `SLOTS = 32` fixed capacity for hits and arity extras unless the caller opts
  into `Scratch.with_full_spill` (rest has `Scratch.with_spill`);
- pinned budgets `ping_count` 10, `describe_ping` 2, `toggle_attached_budget`
  19 (the toggle-kind probe needs one `std.cli` call), `fast_table_build` 37;
- parity grids are bounded proofs (argv length <= 4 in both lanes) and the
  bounded model-check limits stand;
- lint: 0 warnings, 7 advice, all on public names the superset contract forbids
  renaming (`parse_fast`, `line_is`, `multicall`, `spec_for`, `man_from_doc`,
  `markdown_from_doc`, `rich_render`).

## What is verified today

- **Invariants.** 23 at T0=8, T1=11, T2=4, T3=0, T4=0, gated by
  `aorte/inv_tests.blood` (registry, tier ratchet, doc comments, test counts).
- **Parity, exhaustive.** Both lanes (aorte.parse and the fast scanner) compare
  the same 43 959 vectors over the five grid alphabets up to argv length 4;
  the alternative entry points (`parse_prepared`, `parse_with`, `parse_bytes`)
  compare the 585-argv GridCli grid to length 3.
- **Parity, randomized.** 62 000 argvs with zero divergences: 40 000 random
  tokens on the fast scanner vs `std.cli`, 8 000 on the alternative entry
  points, 10 000 drawn by `aorte.draw` from seeded tapes (1 475 of the 2 000
  grid argvs accepted), and 4 000 byte-level argvs carrying invalid UTF-8 and
  NUL through `parse_bytes` vs `cli.parse_bytes` (more than 20 of them decode
  in both lanes, the rest are refused by both; no trap). The generators are
  deterministic — the seeds live in the tests.
- **Mutation sweeps** over 18 of the 19 library modules (`package.blood` is the
  manifest): every non-equivalent survivor is pinned by a test and the
  equivalent ones are recorded in `STATUS.md`.
- **`main` 0757c74:** `blood check` ok, `blood lint` exit 0 (0 warnings, 7
  advice), `blood test` 408/408, `blood test aorte/inv_tests.blood` 12/12.
- **CI green on 0757c74:** `ci`, `sanitizers`, `halyard`.
- **Release paths:** manifest 0.1.3, CHANGELOG v0.1.3, tag-gated
  `.github/workflows/release.yml`, pin Blood 0.0.30 in both workflows and in
  `workspace.blood`.

## Resolved since the first pass

- Version skew (manifest 0.1.0 -> 0.1.3 with the matching CHANGELOG heading).
- Release automation (the tag-triggered workflow above).
- Stale milestone front matter (`milestones/R2.md` and `R7.md` are `done`).
- The bench caveat is now stated for the shipped 0.0.30 toolchain.
