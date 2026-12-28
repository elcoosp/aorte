# greet

`greet` prints each name once, or `-n N` times.

```console
$ greet -n 2 ana
hello, ana
hello, ana
```

Multiple names are repeated in order.

```console
$ greet ana bob
hello, ana
hello, bob
```

Declining help exits zero.

```console
$ greet --help
[..]
```

An unknown flag is refused with exit status 2.

```console
$ greet --nope
? [..]
[exit: 2]
```
