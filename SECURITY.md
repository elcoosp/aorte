# Security

## Reporting a problem

Report a vulnerability through a private GitHub security advisory on
[elcoosp/aorte](https://github.com/elcoosp/aorte/security/advisories/new) rather than in a
public issue. Include the affected package (`aorte`), the commit, and the smallest input that
shows the problem. Expect an acknowledgement within a few days; a fix and an advisory follow once
the report is confirmed.

## Supported versions

aorte is pre-1.0 and has one supported line: the latest commit on `main`.

## Scope and trust boundary

- **No `unsafe`, no FFI, no GC.** aorte bounds host access in the package manifest
  (`caps: [.Env, .Stdio, .Tty, .Fs]`) and does not execute external programs.
- **Threat model.** Assets, untrusted inputs, trust boundaries, existing
  mitigations and residual risks are documented in
  [docs/THREAT-MODEL.md](docs/THREAT-MODEL.md).
- **Input handling.** The parser and the zero-allocation fast path reject malformed argv with
  typed errors instead of panicking; the differential lane runs `std.cli` and `aorte.parse` over
  the same inputs and fails on any mismatch in accepted forms, error spellings, or exits.
- **Config provenance** records where a resolved value came from (flag, env, file, default) so
  callers can audit which layer supplied it; aorte does not store or transmit values itself.
- **Out of scope:** vulnerabilities in the Blood toolchain or in `std` packages (report those to
  [anomalyco/blood](https://github.com/anomalyco/blood)).
