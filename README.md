# aorte

The CLI experience layer for [Blood](https://github.com/anomalyco/blood): a strict
superset of `std.cli`. Your existing `@derive(cli.Command)` type already works —
aorte adds the layers std leaves out.

```blood
@derive(cli.Command)
pub struct Greet {
    @cli.Command(short: "n", help: "How many times to greet")
    count: u64 = 1,
    @cli.Command(positional: true, help: "Who to greet")
    names: Vec<str>,
}

pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
    let ext = aorte.Ext.new("greet")
        .about("Greet people")
        .example("greet twice", "greet -n 2 ana")
        .bind("count", "greet.count")
    aorte.run<Greet>(ext, { g => greet(g) })
}
```

## What aorte adds

| Layer | Module | What it does |
|---|---|---|
| Model | `aorte/model.blood` | parses `cli.help(spec, .All)` into `CommandDoc` (options, arguments, subcommands) |
| Extension | `aorte/ext.blood` | `aorte.Ext`: examples, config binds, deprecations, providers, directives |
| Entry | `aorte/parse.blood` | `aorte.parse`, `parse_bytes`, `run`, hidden `--aorte-*` directives |
| Explain | `aorte/explain.blood` | `--aorte-explain` trace, `--aorte-diagram` text + mermaid |
| Diagnostics | `aorte/diag.blood` | edit-distance suggestions, control-char sanitization |
| Docs | `aorte/man.blood`, `aorte/markdown.blood` | roff man page + markdown tree from the same model |
| Completion | `aorte/shells.blood` | powershell / elvish / nushell scripts + `__complete` protocol |
| Sources | `aorte/source.blood` | Cli > Env > File > Default layering with provenance and redaction |
| Multicall | `aorte/multicall.blood` | argv0 dispatch, `--aorte-as`, busybox first-arg mode |
| Testing | `aorte/golden.blood`, `aorte/transcript.blood` | `argv-golden-v1` records, trycmd-style transcripts |

## Build and test

```sh
export PATH="$HOME/.blood/bin:$PATH"   # blood 0.0.23
blood check && blood lint && blood test
```

## Performance

Prepare a command once, then parse or render from it:

```blood
let cmd = aorte.prepare<Greet>(ext())      // spec + model built once
let g   = aorte.parse_prepared<Greet>(cmd, argv)?
let man = aorte.man_prepared(cmd)
```

Measured (release, arm64): `parse_prepared` 470 ns/call vs `parse` 532 ns;
`man_prepared` 0.67 µs vs `man_page` 2.86 µs (4.3×).

When that is not enough, aorte has its own matcher:

```blood
let table = aorte.fast_table(aorte.spec_for<Greet>(ext), ext)  // built once, 24 µs
let s = aorte.Scratch.new()
let _ = aorte.scan(table, argv, mut s)?                        // 57 ns, 0 allocs
let count = s.uint(table, argv, "count", 1)
let names = s.rest(argv)                                       // positionals
let cmd   = s.sub(table)                                       // chosen subcommand
```

Then either read the accessors or let `aorte.parse_fast<T>(table, argv)` decode
your struct through the glue `tools/aorte-gen/gen.py` emits. The scanner covers
subcommands (with Ext aliases), `--no-<flag>` negation, declared
`require`/`conflict` relations and delimiters. It is opt-in: `aorte.parse`
remains the drop-in path. See `bench/CLAIMS.md`.

## Dogfood

`clot` ships a `pkg/clot.aorte` package that renders its man page, markdown and
completion candidates straight from `clot.cli.help_text()` — no second command
table. `examples/orm` shows the same command surface driven by enum subcommands.

## Design

Read [ARCHITECTURE.md](ARCHITECTURE.md) (ground truth, design, ADRs) and
[ROADMAP.md](ROADMAP.md) (milestones and gates). `STATUS.md` is the handoff log.

## Honest claims

`bench/CLAIMS.md` holds the only claims we make, each backed by a ledger record.
Today: one measured row — `aorte.parse<Ping>` allocates 10 heap blocks (the spec
rebuild and std's `Matches` copies), against a 0-alloc target that needs a frozen
spec. Everything else is pending.
