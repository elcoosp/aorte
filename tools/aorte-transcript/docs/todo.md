# todo

`todo` prefixes every title with an open box by default.

```console
$ todo write docs
[ ] write
[ ] docs
```

`--done` marks the tasks complete.

```console
$ todo --done write docs
[x] write
[x] docs
```

Help exits zero.

```console
$ todo --help
[..]
```

An unknown flag is refused with exit status 2.

```console
$ todo --nope
? [..]
[exit: 2]
```
