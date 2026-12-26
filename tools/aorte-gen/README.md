# aorte-gen

`gen.py <file.blood> <TypeName>` emits the `impl aorte.FromFound for T` block
that lets `aorte.parse_fast<T>(table, argv)` decode your struct on the
zero-alloc fast path.

It reads the source, not the compiler: the same `@cli.Command(...)` attributes
and field initializers the derive reads, so the generated glue cannot disagree
with the declaration.

```sh
python3 tools/aorte-gen/gen.py examples/greet/main.blood Greet > examples/greet/fast.blood
```

Mapping:

| Field shape | Generated |
|---|---|
| `bool` | `s.flag(table, "f")` |
| integer / float | `s.uint(table, argv, "f", default)` |
| `str` | `s.text(table, argv, "f") ?? "default"` |
| `Vec<str>` option | `s.words(table, argv, "f")` |
| `Vec<str>` positional | `s.rest(argv)` |

Regenerate after changing the struct; the output is checked in, like a golden.
