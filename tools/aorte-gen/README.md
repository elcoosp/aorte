# aorte-gen

`gen.py <file.blood> <TypeName>` emits the `impl aorte.FromFound for T` block
that lets `aorte.parse_fast<T>(table, argv)` decode your struct or enum on the
zero-alloc fast path.

It reads the source (tokens, not regexes): the same `@cli.Command(...)` attributes
and field initializers the derive reads, so the generated glue cannot disagree
with the declaration. Output goes to stdout.

```sh
python3 tools/aorte-gen/gen.py examples/greet/main.blood Greet > examples/greet/fast.blood
python3 tools/aorte-gen/gen.py examples/greet/main.blood Greet --check --output examples/greet/fast.blood
```

Mapping (`table`/`argv` are the `FromFound` arguments; no clones):

| Field shape | Generated |
|---|---|
| `u8` / `u16` / `u32` / `u64` | `s.uint(table, argv, "f", default)` cast to the field width |
| `i8`..`i64` | `std.num.parse_i64(s.text(...) ?? "default") ?? default` |
| `f64` | `std.num.parse_f64(s.text(...) ?? "default") ?? default` |
| `bool` (`= false`) | `s.flag(table, "f")` |
| `bool` (`= true`) | `(s.count(table, "f") == 0 || s.flag(table, "f"))` |
| `str` | `s.text(table, argv, "f") ?? "escaped default"` |
| `Option<str>` | `s.text(table, argv, "f")` |
| `Option<T>` | `.Some(parse)` when present, `.None` otherwise |
| `Vec<str>` option | `s.words(table, argv, "f")` (delimiter-aware) |
| `Vec<T>` option | `s.words(...)` then parsed into `Vec<T>` |
| `Vec<str>` positional | `s.rest(argv)` |
| `(str, str)` | `s.text` + `s.extras` for arity > 1 |
| `@cli.Command(count: true)` | `s.count(table, "f")` |
| enum variant | `s.sub(table)` dispatch with kebab-case subcommand names |
| nested command type | `T.from_found(s, table, argv)` |

String defaults are decoded and re-emitted with escaping. `count: true` maps to
`s.count`, not `s.flag`. Unknown field types fail loudly instead of guessing an
accessor.

Drift gate: `tools/aorte-gen/golden/` holds the committed glue for the example
commands and the type-map fixture. `aorte/gen_drift_tests.blood` regenerates
those from the source and fails on any byte difference. Regenerate the goldens
with the command above whenever the generator or the declarations change.
