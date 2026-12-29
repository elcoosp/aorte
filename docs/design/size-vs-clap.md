# Binary size: where the 115 435 B over clap come from

Status: measurement + design note, 2026-12-29, main @ 148cdb2, blood 0.0.26
(local toolchain), host `Mac-mini-2.local` (macOS arm64).

The S5 claim compares the same 3-token `Ping` app built two ways:

| Binary | Build | Bytes |
|---|---|---:|
| `startup_aorte` | `blood build bench.startup_aorte.main` (default release) | 633 450 |
| `startup_std` | `blood build bench.startup_std.main` (default release) | 633 432 |
| `startup_clap` | `cargo build --release` of `bench/competitors/clap` (opt-level 3, LTO, strip, panic=abort) | 518 016 |

`startup_aorte` − `startup_clap` = **115 434 B** in this rebuild; the recorded
ledger pair (`startup_aorte_bytes` 633 451, `startup_clap_bytes` 518 016) gives
the 115 435 B quoted in `bench/CLAIMS.md`. The ±1 B is build-to-build wobble,
not a section.

Two facts frame the rest of this note:

- aorte itself is **+18 B** over `std.cli` (`633 450` vs `633 432`). The lazy
  explain hook in `Ext.with_explain` already removed aorte's own contribution
  (it was +66 274 B in S5 before). The gap to clap is therefore almost entirely
  `std.cli` + the Blood toolchain, not aorte library code.
- With a size-oriented build profile the gap reverses: `blood build ...
  --opt z --lto full` gives **417 777 B**, smaller than clap built with
  opt-level `z` + LTO + strip (**419 744 B**) by 1 967 B, and 100 239 B smaller
  than the current clap bench binary. See "Options" below.

## 1. Section account (default aorte vs clap)

Mach-O segments, file sizes as printed by `otool -l`:

| Segment | aorte | clap | diff |
|---|---:|---:|---:|
| `__TEXT` | 589 824 | 475 136 | +114 688 |
| `__DATA_CONST` | 16 384 | 16 384 | 0 |
| `__DATA` | 16 384 | 16 384 | 0 |
| `__LINKEDIT` | 10 858 | 10 112 | +746 |
| **file total** | **633 450** | **518 016** | **+115 434** |

`__DATA_CONST` and `__DATA` are both page-rounded to 16 KiB, so their raw
content difference is absorbed; the whole gap lands in `__TEXT` (page-rounded)
and `__LINKEDIT`. Inside `__TEXT` the section contents differ by 118 087 B; the
file-visible difference is 114 688 B because clap has 3 399 B more alignment
padding (5 505 B vs 2 106 B).

| `__TEXT` section | aorte | clap | diff |
|---|---:|---:|---:|
| `__text` | 484 388 | 411 100 | +73 288 |
| `__cstring` | 35 768 | 8 855 | +26 913 |
| `__const` | 19 072 | 16 544 | +2 528 |
| `__blood_loc` | 27 334 | 0 | +27 334 |
| `__blood_blame` | 20 384 | 0 | +20 384 |
| `__init_offsets` | 4 | 0 | +4 |
| `__stubs` | 768 | 828 | −60 |
| `__stub_helper` | 0 | 852 | −852 |
| `__eh_frame` | 0 | 22 184 | −22 184 |
| `__unwind_info` | 0 | 5 408 | −5 408 |
| `__gcc_except_tab` | 0 | 3 860 | −3 860 |
| **section total** | **587 718** | **469 631** | **+118 087** |

(Other data-section differences — clap's `__DATA_CONST,__const` 13 560 and
`__DATA,__data` 2 632 and `__la_symbol_ptr` 552; aorte's `__common` 1 104 etc. —
net −15 144 B inside two page-rounded segments, so they show up as the 0 B
segment rows above.)

Read as a list of causes:

1. **Blood source metadata (+47 718 B)**: `__blood_loc` and `__blood_blame` do
   not exist in the stripped Rust binary. They are not symbol tables — aorte's
   binary is already stripped (`nm` shows only 67 dynamic imports). They are
   the location/blame tables the Blood runtime uses for panic/backtrace
   reporting. They scale with the amount of Blood code linked.
2. **Code (+73 228 B)**: `std.cli`'s spec, scanner, hit index, help renderer,
   error renderer, completion emitters, plus `std.text`/`std.rt` support. The
   Rust side pays for clap's own matcher and help/usage/error-context code, and
   is smaller.
3. **Strings (+26 913 B)**: help/usage/error prose, the embedded bash/zsh/fish
   completion templates (~14 KB of printable multi-line script text in
   `__cstring`), and `std` formatting strings. Clap with
   `default-features = false` ships no completion scripts.
4. **Constants (+2 528 B)**: static spec/completion tables.
5. **Offsetting Rust-only metadata (−32 304 B)**: clap carries `__eh_frame`,
   `__unwind_info`, `__gcc_except_tab` and a `__stub_helper`; Blood emits none
   of these.

## 2. Baseline subtraction: where the CLI layer cost sits

To separate "language runtime" from "CLI library", the same empty/simple apps
were built on both sides (blood 0.0.26 default release; Rust with the clap
bench's exact release profile):

| Binary | What it links | Bytes |
|---|---|---:|
| `min_blood` | empty `main() -> u8 { 0 }` | 152 758 |
| `min_io` | Blood `Env` + `Stdio` + `std.os.args()` | 186 147 |
| `startup_std` | `std.cli` Ping | 633 432 |
| `startup_aorte` | aorte Ping | 633 450 |
| `min_rust` | empty `fn main() {}` | 302 416 |
| `startup_clap` | clap Ping | 518 016 |

- CLI layer on Blood: `633 450 − 186 147 = 447 303 B` (app + `std.cli`).
- CLI layer on Rust: `518 016 − 302 416 = 215 600 B` (app + clap).
- `std.cli` costs **231 703 B more** than clap.
- But Blood's runtime floor is **116 269 B smaller** than Rust's (`186 147` vs
  `302 416`; even against bare `min_blood` it is 149 658 B smaller).
- Net: `231 703 − 116 269 = 115 434 B`. Exactly the observed gap.

So the gap is not Blood's runtime; it is `std.cli`'s linked code and strings,
plus Blood's 47.7 KB of source metadata.

## 3. What `std.cli` pulls that clap does not

The `__blood_loc` table in `startup_aorte` has 1 068 entries. Every one is from
`std/`; 697 are in `std/cli`. The top files are:

| Location table file | entries |
|---|---:|
| `std/cli/complete/bash.blood` | 159 |
| `std/cli/complete/zsh.blood` | 107 |
| `std/cli/help.blood` | 74 |
| `std/cli/error.blood` | 71 |
| `std/cli/hits.blood` | 62 |
| `std/cli/complete/fish.blood` | 56 |
| `std/cli/spec.blood` | 51 |
| `std/cli/scan.blood` | 44 |

`bench/startup_aorte.blood` only calls `aorte.run<Ping>` (parse + report). It
never calls `cli.complete` or `cli.help`, yet the bash/zsh/fish completion
emitters account for 322 of the 1 068 location entries and ~14 KB of script
text in `__cstring`. That is the single clearest cause: Blood links `std.cli`
at too coarse a granularity (whole module rather than only reachable
functions), so the completion emitters and help renderer come along for the
ride. Clap is not asked for completions (`clap_complete` is not a dependency),
so nothing equivalent is in the Rust binary.

Also note the direction of the comparison: the clap bench binary is built with
`lto = true`, `codegen-units = 1`, `panic = "abort"`, `strip = true`; the
aorte bench binary uses `blood build`'s default release profile (no LTO). That
asymmetry is worth 51.8 KB on its own (see below).

## 4. Honest options to close it

### Achievable without any API change

1. **Use the same build profile on both sides (zero code changes).** Measured
   on both apps (blood 0.0.26, structural file size, not load-sensitive):

   | Build | aorte | std.cli | clap |
   |---|---:|---:|---:|
   | default vs clap release | 633 450 | 633 432 | 518 016 |
   | `--lto full` | 581 678 | — | — |
   | `--opt z` | 467 917 | — | — |
   | `--opt z --lto full` | **417 777** | 417 791 | **419 744** (opt-level z) |

   With `--opt z --lto full` aorte is 1 967 B **smaller** than an equally
   size-optimized clap, and 100 239 B smaller than the current clap bench
   binary. `--lto full` alone closes 51 772 B (45% of the gap). This is a
   recipe decision, not an API change; the only cost is that `--opt z` must be
   re-validated against the S1/S4 latency claims if it becomes the release
   profile instead of the benchmark's comparison point.

2. **Upstream Blood toolchain: dead-strip reachable-only `std.cli` code.**
   Same `blood` binary, same std API, no aorte change. Dropping the unreachable
   completion emitters would remove their code, their script strings, and their
   share (322/1 068) of the location/blame tables. Estimate: tens of KB, exact
   number requires the toolchain change; this is the cleanest `std.cli` fix and
   belongs upstream (ADR-0015).

3. **Upstream Blood toolchain: make `__blood_loc` / `__blood_blame` optional or
   out-of-line.** They are 47 718 B in this binary (43 359 B above the 4 359 B
   in `min_blood`) and have nothing to do with aorte's API. A
   `--no-locations`/split-debug build option would close ~40% of the gap.

4. **aorte-side:** nothing meaningful is left. After the lazy explain hook
   aorte adds +18 B over `std.cli`. Further aorte trimming cannot touch
   `std.cli`'s bytes.

### Not achievable without an API break

1. **Reimplementing the parser/spec/help/completion to drop `std.cli`.** That
   forks semantics (`cli.Command`, `cli.Spec`, `cli.Matches`, `cli.Value`) and
   violates the superset contract (ADR-0002, ADR-0015). The toolchain also
   refuses external derivers (ADR-0004), so aorte cannot decode a
   `cli.Command` struct without `std.cli`. Any byte budget that assumes
   `std.cli` is absent is not honest.
2. **Making `cli.Spec` internals public** to read help directly would be an
   upstream API change and does not address the size question.
3. **Splitting `std.cli.complete.*` into separately imported modules** (so a
   parse-only binary never links them) is an upstream `std.cli` API change that
   aorte can propose but not make locally.
4. **Matching clap's 518 KB in the default build without toolchain changes.**
   Given +47.7 KB of Blood metadata and +118 KB of `__TEXT` content driven by
   `std.cli`, there is no aorte-only edit that gets there. The knobs are the
   build profile (available today) and the Blood toolchain's linkage/metadata
   options (upstream).

## 5. Reproduce

```sh
export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_TOOLCHAIN=local

blood build bench.startup_aorte.main -o /tmp/size-gap/startup_aorte
blood build bench.startup_std.main   -o /tmp/size-gap/startup_std
CARGO_TARGET_DIR=/tmp/size-gap/clap-target cargo build --release --locked \
  --manifest-path bench/competitors/clap/Cargo.toml
cp /tmp/size-gap/clap-target/release/aorte-bench-ping /tmp/size-gap/startup_clap

wc -c /tmp/size-gap/startup_aorte /tmp/size-gap/startup_std /tmp/size-gap/startup_clap
size -m /tmp/size-gap/startup_aorte
size -m /tmp/size-gap/startup_clap
otool -l /tmp/size-gap/startup_aorte | grep -A4 -E 'segname|sectname'

blood build bench.startup_aorte.main --opt z --lto full -o /tmp/size-gap/startup_aorte_oz_lto
CARGO_PROFILE_RELEASE_OPT_LEVEL=z CARGO_TARGET_DIR=/tmp/size-gap/clap-oz-target \
  cargo build --release --locked --manifest-path bench/competitors/clap/Cargo.toml
wc -c /tmp/size-gap/startup_aorte_oz_lto \
  /tmp/size-gap/clap-oz-target/release/aorte-bench-ping
```

File sizes are structural and were measured while the shared host was loaded
(load 16–60); no timing claim is made in this document from those runs.
