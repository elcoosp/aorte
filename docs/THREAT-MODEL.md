# aorte threat model

This document describes what aorte protects, which inputs it treats as
untrusted, where the trust boundaries sit, and which mitigations are enforced in
code. It is paired with the adversarial suite in `aorte/adversarial_tests.blood`
and the differential/fuzz lanes.

## Assets

- **The host process and its terminal.** Error rendering, explain output,
  completion replies and generated scripts are written to a terminal or a shell
  startup file; a user-controlled byte must not paint the terminal, move the
  cursor, or inject commands into the shell.
- **Secrets supplied to a command.** Values bound with `Ext.bind_secret` /
  `Bind.secret` are kept behind `std.Redacted<str>` and must never appear in
  provenance, explain output, `Show`, or normal error text.
- **The effective configuration and its provenance.** Which layer (CLI, env,
  file, default) supplied a value, and which layers it shadowed, must stay
  truthful so callers can audit it.
- **The parsed command value.** `aorte.parse`, `parse_layered` and the fast
  scanner must either decode the documented argv or refuse with a typed error;
  they must never trap, truncate silently, or accept input that `std.cli`
  rejects.
- **Generated artefacts.** Help, man pages, markdown docs, shell completion
  scripts and golden JSONL streams are produced from a spec and from corpus
  text; escaping must keep them structurally intact.
- **The AOR registry and fuzz/golden ledgers.** Decoders read them as data; a
  malformed line must not silently become a trusted record.

## Untrusted inputs

- **argv bytes.** Option/operand tokens, flags, values, subcommand names,
  `--aorte-*` directives, and completion words. They can be empty, very long,
  non-ASCII (including multibyte short clusters), unusable as UTF-8 upstream,
  or carry C0/C1 control bytes, DEL and ANSI escape sequences.
- **Environment values.** Values read through `std.sys.Env` for `Bind.env` /
  `env_fallback`; they are arbitrary strings chosen by the environment.
- **Config files.** TOML and dotenv documents read through `pkg/config`
  snapshots, and the legacy `key = value` loader. The file content is untrusted
  even when the path is fixed by the caller; the path itself may contain
  hazardous characters in diagnostics.
- **Help text parsed from `cli.help`.** `aorte` cannot read `cli.Arg` metadata,
  so docs and the fast table parse the rendered help text. The text is
  developer-authored via a spec, but the parsers and renderers treat each line
  as data and must not let a hostile spelling escape a section, table cell,
  man-page request or shell literal.
- **Documentation and corpus text.** `docs` markdown console fences for
  transcript tests, golden JSONL lines, and registry entries may be malformed.
- **Dynamic completion providers.** A `Provider` returns `Item`s from an app
  callback; values and descriptions are untrusted for terminal output.

## Trust boundaries

- **Capability ceiling:** `aorte/package.blood` grants only `.Env`, `.Stdio`,
  `.Tty`, `.Fs`. The library has no `.Net` or `.Process` capability, no
  `unsafe`, and no FFI; the parser, scanner, decoders and renderers are pure
  functions over values.
- **Host effects live at the edge:** `run`/`run_args_style`, `layer`,
  `sample_env`, `sample_file`, `rich_color_wanted` and the multicall entry
  points are the only paths that touch the environment, the filesystem or a
  terminal. Everything downstream sees the sampled values.
- **`std.cli` is the semantic reference.** aorte mirrors `cli.Spec` semantics
  and delegates final decoding to `std.cli`; `std.cli` itself is outside this
  audit's scope (report upstream bugs to the Blood project).
- **Config parsing boundary:** TOML/dotenv syntax is parsed by `pkg/config`;
  aorte turns the resulting snapshot into provenance rows and applies the
  fixed precedence CLI > env > file > default.
- **Trusted inputs:** the `cli.Spec` and `Ext` passed by the application author
  (option declarations, bindings, examples), and the toolchain/std library.

## Mitigations in code

- **Typed refusals instead of traps:** the fast scanner rejects unknown flags,
  missing values, missing required options, unexpected operands and unknown
  subcommands, refuses non-ASCII bytes in short clusters before slicing, and
  reports capacity overflow (`SLOTS = 32` hits/extras, 512-flag hit mask) as
  `ScanError.Overflow` rather than truncating. `parse_help`, `load_file_values`,
  `parse_golden`, `transcript_cases` and `roff_escape` slice only at delimiters
  and clamp scan positions.
- **Differential parity:** `aorte/parity_tests.blood` and the fuzz targets
  compare the fast scan/`parse` with `std.cli` on accepted forms, values and
  error kinds; `aorte/differential.blood` freezes argv-golden vectors.
- **Sanitization:** `diag.sanitize` strips C0 controls, DEL, C1 controls,
  bidi controls, zero-width joiners, line/paragraph separators, word joiners,
  invisible operators and Unicode tag characters without splitting a multibyte
  sequence. `rich_render` sanitizes echoed argv, the caret column, and each
  line of the `cli.render_error` block. Completion replies sanitize every
  candidate and description. Multicall help sanitizes the argv0 and call names.
- **Structured escaping:**
  - **roff:** `man.roff_escape` doubles backslashes and prefixes line-leading
    `.` or `'` with `\&` on every line of every interpolated field.
  - **markdown:** table cells escape backslashes before pipes, backticks and
    line breaks; code fences grow past any backtick run in their content.
  - **shell:** POSIX/Elvish literals double-quote single quotes; PowerShell
    doubles `'`; Nushell escapes backslashes and double quotes; script header
    names and completion vocabularies are sanitized before interpolation.
  - **JSONL:** golden records are encoded through `std.json.encode`; malformed
    lines are counted by `parse_golden_counted`, and a null/missing `spec` is
    rejected.
- **Redaction:** secret binds keep the real value in a private
  `std.Redacted<str>`, render `[redacted]` in `Resolved.value`, `Show`,
  `explain_rows` and provenance, and leave the real bytes only through
  `Resolved.reveal`. The layered entry point reveals the real value only for
  the effective argv while provenance still shows the redacted row.
- **Config hardening:** no environment fallback unless explicitly opted in;
  `load_file_values` skips keyless and comment lines; snapshot origins carry
  the real path; duplicate/unknown keys are ignored by binding lookup.
- **Adversarial corpus:** `aorte/adversarial_tests.blood` fixes the hostile
  fixtures (control bytes in argv, bidi/zero-width/tag codepoints, multibyte
  short clusters, hostile completion candidates, malformed golden/transcript
  text, attached values on negated flags, secret layering).
- **Fuzz lane:** `fuzz/` runs `coag` targets for completion, man/roff,
  provenance, config files and argv bytes/scan differentials; `blood test -k
  gate` ratchets against the ledger.

## Residual risks

- **Unbounded input size.** Parsers and decoders are linear in their inputs but
  aorte does not impose global length or count quotas on argv, help text,
  config values, markdown transcripts, golden lines or completion provider
  output. A caller accepting megabytes of attacker text is responsible for its
  own request-size limit; `diag.suggest`/`distance` is quadratic in the typo
  and candidate lengths (candidates come from the spec).
- **Help text is developer data, not end-user data.** The help-text parser and
  markdown/roff prose renderers escape the constructs they know about, but
  markdown prose (about, usage, examples) is not HTML-sanitized; rendering
  generated markdown in a browser must use a trusted renderer. ANSI in help
  text only leaves developer-authored markup.
- **Terminal display beyond bytes.** `sanitize` is an allowlist of known
  invisible code points, not a Unicode normalization pass; unusual confusable
  characters, combining marks and display-width tricks remain visible text.
  Callers rendering untrusted tokens in a graphical context should add their
  own escaping.
- **Secrets at the OS boundary.** aorte never stores or transmits secret
  values, but they necessarily pass through argv/env/config on the way in and
  are visible to the host process; `Resolved.reveal` is the only intentional
  output path and must be used deliberately.
- **std.cli and toolchain behaviour.** Error spellings, help-text layout and
  UTF-8 decoding are owned by `std`; a pin change can alter the help parser's
  bridge or error text. The differential lane is the detector, not a runtime
  sandbox.
- **Host/edge failures.** `sample_file`/`sample_env` treat unreadable or
  malformed sources as empty and emit an advisory on stderr; the advisory is a
  diagnostic, not a security boundary, and callers should pass trusted paths to
  it.
- **No side-channel or memory-security claims.** aorte is a pure library over
  Blood values; timing, allocator behaviour and compiler/toolchain issues are
  outside its scope.
