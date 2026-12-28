#!/usr/bin/env python3
"""aorte-gen: emit `impl aorte.FromFound for T` from a `@derive(cli.Command)` type.

Usage: gen.py <file.blood> <TypeName> [--namespace ns] [--check]

Reads the source, not the compiler: it relies on the same `@cli.Command(...)`
attributes the derive reads, so the generated glue cannot disagree with the
declaration. Output goes to stdout; `--check` compares against the file named
by `--output` (or the committed file if the source is an example).
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple


# --- tokens ---------------------------------------------------------------

@dataclass
class Token:
    kind: str
    value: object
    raw: str
    start: int
    end: int


SYMBOLS = set("{}()[]<>,:=;@.+-*/&?!|%^~#")
IDENT_START = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
IDENT_CONT = IDENT_START | set("0123456789")


def unescape_blood(raw: str) -> str:
    out: List[str] = []
    i = 1
    while i < len(raw) - 1:
        c = raw[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(raw) - 1:
            out.append("\\")
            break
        e = raw[i]
        i += 1
        simple = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'"}
        if e in simple:
            out.append(simple[e])
        elif e == "u" and i < len(raw) - 1 and raw[i] == "{":
            close = raw.find("}", i)
            if close > i:
                try:
                    out.append(chr(int(raw[i + 1:close], 16)))
                except ValueError:
                    out.append("\\u{" + raw[i + 1:close] + "}")
                i = close + 1
            else:
                out.append("\\u")
        elif e == "x" and i + 2 <= len(raw) - 1:
            try:
                out.append(chr(int(raw[i:i + 2], 16)))
                i += 2
            except ValueError:
                out.append("\\x")
        else:
            out.append("\\" + e)
    return "".join(out)


def blood_string(value: str) -> str:
    out: List[str] = ['"']
    for ch in value:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\0":
            out.append("\\0")
        elif ord(ch) < 0x20:
            out.append("\\u{%x}" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    n = len(source)
    while i < n:
        c = source[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and source[i + 1] == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue
        if c == '"':
            start = i
            i += 1
            while i < n:
                if source[i] == "\\":
                    i += 2
                    continue
                if source[i] == '"':
                    i += 1
                    break
                i += 1
            raw = source[start:i]
            tokens.append(Token("STRING", unescape_blood(raw), raw, start, i))
            continue
        if c in IDENT_START:
            start = i
            i += 1
            while i < n and source[i] in IDENT_CONT:
                i += 1
            raw = source[start:i]
            tokens.append(Token("IDENT", raw, raw, start, i))
            continue
        if c.isdigit():
            start = i
            i += 1
            while i < n and (source[i].isalnum() or source[i] in "_."):
                i += 1
            raw = source[start:i]
            tokens.append(Token("NUMBER", raw, raw, start, i))
            continue
        if c in SYMBOLS:
            tokens.append(Token("SYMBOL", c, c, i, i + 1))
            i += 1
            continue
        i += 1
    return tokens


# --- type and field model -------------------------------------------------

@dataclass
class TypeRef:
    name: str
    args: List["TypeRef"] = field(default_factory=list)
    tuple_items: List["TypeRef"] = field(default_factory=list)

    def __str__(self) -> str:
        if self.name == "tuple":
            return "(" + ", ".join(str(x) for x in self.tuple_items) + ")"
        if self.args:
            return self.name + "<" + ", ".join(str(x) for x in self.args) + ">"
        return self.name


@dataclass
class Expr:
    kind: str
    value: object
    raw: str


@dataclass
class FieldDecl:
    name: str
    ty: TypeRef
    default: Optional[Expr]
    attrs: dict


@dataclass
class VariantDecl:
    name: str
    fields: List[FieldDecl]
    is_braced: bool


class Parser:
    def __init__(self, source: str, tokens: List[Token]):
        self.source = source
        self.tokens = tokens
        self.i = 0

    def peek(self, offset: int = 0) -> Optional[Token]:
        j = self.i + offset
        if j < len(self.tokens):
            return self.tokens[j]
        return None

    def next(self) -> Token:
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def is_sym(self, value: str, offset: int = 0) -> bool:
        tok = self.peek(offset)
        return tok is not None and tok.kind == "SYMBOL" and tok.value == value

    def is_ident(self, value: Optional[str] = None, offset: int = 0) -> bool:
        tok = self.peek(offset)
        if tok is None or tok.kind != "IDENT":
            return False
        return value is None or tok.value == value

    def consume_sym(self, value: str) -> bool:
        if self.is_sym(value):
            self.i += 1
            return True
        return False

    def parse_type(self) -> TypeRef:
        tok = self.next()
        if tok.kind == "SYMBOL" and tok.value == "(":
            items: List[TypeRef] = []
            while not self.is_sym(")"):
                items.append(self.parse_type())
                self.consume_sym(",")
            self.consume_sym(")")
            return TypeRef("tuple", tuple_items=items)
        if tok.kind != "IDENT":
            raise ValueError("expected a type name near token %r" % (tok.raw,))
        name = str(tok.value)
        args: List[TypeRef] = []
        if self.consume_sym("<"):
            while not self.is_sym(">"):
                args.append(self.parse_type())
                self.consume_sym(",")
            self.consume_sym(">")
        return TypeRef(name, args=args)

    def parse_attr_value(self) -> object:
        tokens: List[Token] = []
        depth = 0
        while self.peek() is not None:
            tok = self.peek()
            if tok.kind == "SYMBOL" and tok.value in "([{<":
                depth += 1
            if tok.kind == "SYMBOL" and tok.value in ")]}>":
                if depth == 0:
                    break
                depth -= 1
            if tok.kind == "SYMBOL" and tok.value == "," and depth == 0:
                break
            tokens.append(self.next())
        if len(tokens) == 1:
            tok = tokens[0]
            if tok.kind == "STRING":
                return tok.value
            if tok.kind == "IDENT" and tok.value in ("true", "false"):
                return tok.value == "true"
            if tok.kind == "NUMBER":
                return tok.raw
        raw = self.source[tokens[0].start: tokens[-1].end].strip() if tokens else ""
        return raw

    def parse_attrs(self) -> dict:
        attrs: dict = {}
        while self.is_sym("@"):
            self.next()
            parts: List[str] = []
            if self.is_ident():
                parts.append(str(self.next().value))
            while self.consume_sym("."):
                if self.is_ident():
                    parts.append(str(self.next().value))
            name = ".".join(parts)
            args: dict = {}
            if self.consume_sym("("):
                while not self.is_sym(")"):
                    if self.is_ident():
                        key = str(self.next().value)
                        if self.consume_sym(":"):
                            args[key] = self.parse_attr_value()
                        else:
                            args[key] = True
                    else:
                        self.next()
                    self.consume_sym(",")
                self.consume_sym(")")
            attrs[name] = args
        return attrs

    def command_attr(self, attrs: dict) -> dict:
        for name, value in attrs.items():
            if name == "cli.Command" or name.endswith(".Command"):
                if isinstance(value, dict):
                    return value
        return {}

    def parse_default(self) -> Expr:
        start = self.i
        depth = 0
        tokens: List[Token] = []
        while self.peek() is not None:
            tok = self.peek()
            if tok.kind == "SYMBOL" and tok.value in "([{<":
                depth += 1
            elif tok.kind == "SYMBOL" and tok.value in ")]}>":
                if depth == 0:
                    break
                depth -= 1
            elif tok.kind == "SYMBOL" and tok.value == "," and depth == 0:
                break
            tokens.append(self.next())
        raw = self.source[tokens[0].start: tokens[-1].end].strip() if tokens else ""
        if len(tokens) == 1:
            tok = tokens[0]
            if tok.kind == "STRING":
                return Expr("str", tok.value, raw)
            if tok.kind == "IDENT" and tok.value in ("true", "false"):
                return Expr("bool", tok.value == "true", raw)
            if tok.kind == "IDENT" and tok.value in ("None",):
                return Expr("none", None, raw)
        if tokens and all(t.kind in ("SYMBOL", "NUMBER", "IDENT") for t in tokens):
            joined = "".join(t.raw for t in tokens)
            if re.fullmatch(r"[+-]?\d[\d_]*(?:\.[\d_]+)?(?:[eE][+-]?\d+)?(?:[a-z]\w*)?", joined):
                return Expr("number", joined, raw)
        if raw in (".None", "None"):
            return Expr("none", None, raw)
        if raw.startswith(".Some(") and raw.endswith(")"):
            return Expr("some", parse_default_text(raw[6:-1]), raw)
        if raw.startswith("Some(") and raw.endswith(")"):
            return Expr("some", parse_default_text(raw[5:-1]), raw)
        return Expr("raw", raw, raw)

    def parse_fields(self) -> List[FieldDecl]:
        fields: List[FieldDecl] = []
        while not self.is_sym("}"):
            if self.consume_sym(",") or self.consume_sym(";"):
                continue
            attrs = self.parse_attrs()
            if self.is_ident("pub"):
                self.next()
            if not self.is_ident():
                self.next()
                continue
            name = str(self.next().value)
            if not self.consume_sym(":"):
                while not self.is_sym(",") and not self.is_sym("}"):
                    self.next()
                continue
            ty = self.parse_type()
            default = None
            if self.consume_sym("="):
                default = self.parse_default()
            fields.append(FieldDecl(name, ty, default, self.command_attr(attrs)))
            self.consume_sym(",")
            self.consume_sym(";")
        return fields

    def parse_struct(self) -> List[FieldDecl]:
        if not self.consume_sym("{"):
            raise ValueError("expected struct body")
        fields = self.parse_fields()
        self.consume_sym("}")
        return fields

    def parse_enum(self) -> List[VariantDecl]:
        if not self.consume_sym("{"):
            raise ValueError("expected enum body")
        variants: List[VariantDecl] = []
        while not self.is_sym("}"):
            if self.consume_sym(","):
                continue
            self.parse_attrs()
            if self.is_ident("pub"):
                self.next()
            if not self.is_ident():
                self.next()
                continue
            name = str(self.next().value)
            fields: List[FieldDecl] = []
            braced = False
            if self.consume_sym("{"):
                braced = True
                fields = self.parse_fields()
                self.consume_sym("}")
            elif self.consume_sym("("):
                braced = True
                while not self.is_sym(")"):
                    ty = self.parse_type()
                    fname = "f%d" % len(fields)
                    if self.is_ident():
                        fname = str(self.next().value)
                    fields.append(FieldDecl(fname, ty, None, {}))
                    self.consume_sym(",")
                self.consume_sym(")")
            if self.consume_sym("="):
                while not self.is_sym(",") and not self.is_sym("}"):
                    self.next()
            variants.append(VariantDecl(name, fields, braced))
            self.consume_sym(",")
        self.consume_sym("}")
        return variants


def parse_default_text(text: str) -> Expr:
    toks = tokenize(text)
    p = Parser(text, toks)
    return p.parse_default()


def find_type(source: str, name: str) -> Tuple[str, object]:
    tokens = tokenize(source)
    p = Parser(source, tokens)
    depth = 0
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.kind == "SYMBOL" and tok.value == "{":
            depth += 1
        elif tok.kind == "SYMBOL" and tok.value == "}":
            depth -= 1
        if depth == 0 and tok.kind == "IDENT" and tok.value in ("struct", "enum"):
            nxt = tokens[i + 1] if i + 1 < len(tokens) else None
            if nxt is not None and nxt.kind == "IDENT" and nxt.value == name:
                p.i = i + 2
                if p.is_sym("<"):
                    self_skip_generics(p)
                if tok.value == "struct":
                    return "struct", p.parse_struct()
                return "enum", p.parse_enum()
        i += 1
    raise ValueError("type %s not found" % name)


def self_skip_generics(p: Parser) -> None:
    if not p.consume_sym("<"):
        return
    depth = 1
    while p.peek() is not None and depth > 0:
        tok = p.next()
        if tok.kind == "SYMBOL" and tok.value == "<":
            depth += 1
        elif tok.kind == "SYMBOL" and tok.value == ">":
            depth -= 1


def find_namespace(source: str) -> str:
    m = re.search(r"(?m)^\s*namespace\s+([\w.]+)", source)
    if m:
        return m.group(1)
    return "app"


# --- rendering ------------------------------------------------------------

UNSIGNED = {"u8", "u16", "u32", "u64"}
SIGNED = {"i8", "i16", "i32", "i64"}
PRIMS = UNSIGNED | SIGNED | {"f64", "bool", "str"}


@dataclass
class Render:
    prelude: List[str]
    values: dict
    table_used: bool = False
    argv_used: bool = False


class Renderer:
    def __init__(self, fields: List[FieldDecl], prelude_indent: str):
        self.fields = fields
        self.prelude_indent = prelude_indent
        self.prelude: List[str] = []
        self.temps: set = set()

    def temp(self, field_name: str, suffix: str) -> str:
        base = "__aorte_%s_%s" % (field_name, suffix)
        name = base
        n = 1
        while name in self.temps:
            name = "%s_%d" % (base, n)
            n += 1
        self.temps.add(name)
        return name

    def add(self, line: str) -> None:
        self.prelude.append(self.prelude_indent + line)

    def str_default(self, default: Optional[Expr], fallback: str = "") -> str:
        if default is None:
            return fallback
        if default.kind == "str":
            return str(default.value)
        if default.kind == "raw":
            # A non-literal default is kept verbatim as an expression.
            return str(default.value)
        if default.kind == "none":
            return fallback
        return fallback

    def num_default(self, default: Optional[Expr], ty: str) -> str:
        if default is None:
            return "0.0" if ty == "f64" else "0"
        if default.kind == "number":
            raw = str(default.value)
            raw = re.sub(r"(?i)(?:u|i|f)(?:8|16|32|64)$", "", raw)
            if ty == "f64" and not any(ch in raw for ch in ".eE"):
                raw = raw + ".0"
            return raw
        if default.kind == "bool":
            return "1" if default.value else "0"
        if default.kind == "raw":
            return str(default.value)
        return "0.0" if ty == "f64" else "0"

    def bool_default(self, default: Optional[Expr]) -> bool:
        if default is None:
            return False
        if default.kind == "bool":
            return bool(default.value)
        if default.kind == "number":
            return str(default.value) != "0"
        if default.kind == "raw":
            return str(default.value).strip() == "true"
        return False

    def is_count(self, f: FieldDecl) -> bool:
        return bool(f.attrs.get("count", False))

    def is_flag(self, f: FieldDecl) -> bool:
        return bool(f.attrs.get("flag", False))

    def is_positional(self, f: FieldDecl) -> bool:
        return bool(f.attrs.get("positional", False))

    def cast(self, expr: str, ty: str) -> str:
        if ty == "u64" or ty == "i64" or ty == "f64":
            return expr
        if ty in ("u8", "u16", "u32"):
            return "(%s).to_%s()" % (expr, ty)
        if ty in ("i8", "i16", "i32"):
            return "(%s).to_%s()" % (expr, ty)
        return expr

    def parse_text(self, text_expr: str, ty: str, fallback: str) -> str:
        if ty in UNSIGNED:
            parsed = "std.num.parse_u64(%s) ?? %s" % (text_expr, fallback)
            return self.cast("(%s)" % parsed, ty)
        if ty in SIGNED:
            parsed = "std.num.parse_i64(%s) ?? %s" % (text_expr, fallback)
            return self.cast("(%s)" % parsed, ty)
        if ty == "f64":
            return "std.num.parse_f64(%s) ?? %s" % (text_expr, fallback)
        if ty == "bool":
            return "((%s) == \"true\")" % text_expr
        return text_expr

    def render_value(self, f: FieldDecl, text_expr: Optional[str] = None,
                     default_text_expr: Optional[str] = None) -> str:
        """Render one field value.

        `text_expr` is used for positional fields (an expression yielding the
        field's raw text), otherwise the option accessors are used.
        """
        ty = f.ty
        name = f.name
        positional = self.is_positional(f)
        count = self.is_count(f)
        flag = self.is_flag(f)

        if ty.name == "tuple":
            return self.render_tuple(f)
        if ty.name == "Option":
            if len(ty.args) != 1:
                raise ValueError("Option needs one type argument for %s" % name)
            inner = ty.args[0]
            if inner.name == "str":
                if f.default is not None and f.default.kind == "some":
                    v = self.temp(name, "opt")
                    inner_default = self.str_default(f.default.value)
                    return "(if s.text(table, argv, \"%s\") is .Some(%s) { .Some(%s) } else { .Some(%s) })" % (
                        name, v, v, blood_string(self.str_default(f.default.value)))
                return "s.text(table, argv, \"%s\")" % name
            v = self.temp(name, "v")
            if inner.name in PRIMS:
                fallback = self.zero_default(inner.name, f.default.value if f.default and f.default.kind == "some" else f.default)
                text = v
                parsed = self.parse_text(text, inner.name, fallback)
            elif inner.name == "Vec":
                raise ValueError("Option<Vec<...>> is not supported for %s" % name)
            else:
                parsed = "%s.from_found(s, table, argv)" % inner.name
            default_branch = ".None"
            if f.default is not None and f.default.kind == "some":
                default_branch = ".Some(%s)" % self.render_literal(inner, f.default.value)
            if positional and text_expr is not None:
                cond = "(if __aorte_pos is .Some(%s) { .Some(%s) } else { %s })" % (v, parsed, default_branch)
                return cond
            return "(if s.text(table, argv, \"%s\") is .Some(%s) { .Some(%s) } else { %s })" % (
                name, v, parsed, default_branch)
        if ty.name == "Vec":
            if len(ty.args) != 1:
                raise ValueError("Vec needs one type argument for %s" % name)
            inner = ty.args[0]
            if positional:
                if text_expr is not None:
                    # text_expr is a name bound to the positional Vec<str> slice.
                    if inner.name == "str":
                        return text_expr
                    return self.parse_words(text_expr, inner, name)
                return "s.rest(argv)"
            words = self.temp(name, "words")
            self.add("let %s = s.words(table, argv, \"%s\")" % (words, name))
            if inner.name == "str":
                return words
            return self.parse_words(words, inner, name)
        if ty.name == "str":
            if positional and text_expr is not None:
                return text_expr
            return "s.text(table, argv, \"%s\") ?? %s" % (name, blood_string(self.str_default(f.default)))
        if ty.name == "bool":
            if count:
                expr = self.count_expr(f)
                return "(%s > 0)" % expr
            default = self.bool_default(f.default)
            if default:
                return "(s.count(table, \"%s\") == 0 || s.flag(table, \"%s\"))" % (name, name)
            if flag or True:
                return "s.flag(table, \"%s\")" % name
        if ty.name in UNSIGNED:
            if count:
                expr = self.count_expr(f)
                return self.cast(expr, ty.name)
            fallback = self.num_default(f.default, ty.name)
            if positional and text_expr is not None:
                return self.parse_text(text_expr, ty.name, fallback)
            if ty.name == "u64":
                return "s.uint(table, argv, \"%s\", %s)" % (name, fallback)
            return self.cast("s.uint(table, argv, \"%s\", %s)" % (name, fallback), ty.name)
        if ty.name in SIGNED or ty.name == "f64":
            fallback = self.num_default(f.default, ty.name)
            if positional and text_expr is not None:
                return self.parse_text(text_expr, ty.name, fallback)
            return self.parse_text("s.text(table, argv, \"%s\") ?? %s" % (
                name, blood_string(fallback)), ty.name, fallback)
        if ty.name not in PRIMS:
            # A nested command type (enum or struct with its own FromFound).
            return "%s.from_found(s, table, argv)" % ty.name
        raise ValueError("unsupported field type %s for %s" % (ty, name))

    def zero_default(self, ty: str, default: Optional[Expr]) -> str:
        if ty in SIGNED or ty in UNSIGNED:
            return self.num_default(default, ty)
        if ty == "f64":
            return self.num_default(default, "f64")
        return "0"

    def render_literal(self, ty: TypeRef, expr: Expr) -> str:
        if ty.name in SIGNED or ty.name in UNSIGNED or ty.name == "f64":
            return self.num_default(expr, ty.name)
        if ty.name == "bool":
            return "true" if self.bool_default(expr) else "false"
        if ty.name == "str":
            return blood_string(self.str_default(expr))
        if ty.name == "Option":
            if expr.kind == "some":
                return ".Some(%s)" % self.render_literal(ty.args[0], expr.value)
            return ".None"
        raise ValueError("unsupported literal default for %s" % ty)

    def count_expr(self, f: FieldDecl) -> str:
        default = self.num_default(f.default, "u64")
        if default == "0":
            return "s.count(table, \"%s\")" % f.name
        tmp = self.temp(f.name, "count")
        self.add("let %s = s.count(table, \"%s\")" % (tmp, f.name))
        return "(if %s == 0 { %s } else { %s })" % (tmp, default, tmp)

    def parse_words(self, words_var: str, inner: TypeRef, name: str) -> str:
        if inner.name == "str":
            return words_var
        vals = self.temp(name, "vals")
        i = self.temp(name, "i")
        self.add("let %s: Vec<%s> = []" % (vals, inner.name))
        self.add("let %s: u64 = 0" % i)
        self.add("while %s < %s.len() {" % (i, words_var))
        parsed = self.parse_text("%s[%s].clone()" % (words_var, i), inner.name, self.zero_default(inner.name, None))
        self.add("    %s.push(%s)" % (vals, parsed))
        self.add("    %s += 1" % i)
        self.add("}")
        return vals

    def render_tuple(self, f: FieldDecl) -> str:
        items = f.ty.tuple_items
        if not items:
            return "()"
        first = self.temp(f.name, "t0")
        self.add("let %s = s.text(table, argv, \"%s\") ?? \"\"" % (first, f.name))
        extra = self.temp(f.name, "extra")
        self.add("let %s = s.extras(table, argv, \"%s\")" % (extra, f.name))
        parts = [first]
        for i in range(1, len(items)):
            part = self.temp(f.name, "t%d" % i)
            self.add("let %s = if %s.len() > %d { %s[%d].clone() } else { \"\" }" % (
                part, extra, i - 1, extra, i - 1))
            parts.append(part)
        return "(" + ", ".join(parts) + ")"

    def render_fields(self) -> dict:
        positional = [f for f in self.fields if self.is_positional(f)]
        pos_index = {f.name: i for i, f in enumerate(positional)}
        needs_rest = len(positional) > 0
        simple_rest = (len(positional) == 1 and positional[0].ty.name == "Vec" and
                       positional[0].ty.args and positional[0].ty.args[0].name == "str" and
                       len(positional[0].ty.args) == 1)
        if simple_rest:
            needs_rest = False
        rest_var = "__aorte_rest"
        if needs_rest:
            self.add("let %s = s.rest(argv)" % rest_var)
        values: dict = {}
        for f in self.fields:
            if self.is_positional(f):
                idx = pos_index[f.name]
                ty = f.ty
                if idx == 0 and simple_rest and len(self.fields) >= 1:
                    values[f.name] = "s.rest(argv)"
                    continue
                if ty.name == "Vec" and ty.args and ty.args[0].name == "str":
                    if idx == 0 and len(positional) == 1:
                        values[f.name] = rest_var
                    else:
                        tail = self.temp(f.name, "tail")
                        i = self.temp(f.name, "i")
                        self.add("let %s: Vec<str> = []" % tail)
                        self.add("let %s: u64 = %d" % (i, idx))
                        self.add("while %s < %s.len() {" % (i, rest_var))
                        self.add("    %s.push(%s[%s].clone())" % (tail, rest_var, i))
                        self.add("    %s += 1" % i)
                        self.add("}")
                        values[f.name] = tail
                    continue
                if ty.name == "Vec":
                    # text_expr is the rest slice, parse its elements.
                    tail = self.temp(f.name, "tail")
                    i = self.temp(f.name, "i")
                    self.add("let %s: Vec<str> = []" % tail)
                    self.add("let %s: u64 = %d" % (i, idx))
                    self.add("while %s < %s.len() {" % (i, rest_var))
                    self.add("    %s.push(%s[%s].clone())" % (tail, rest_var, i))
                    self.add("    %s += 1" % i)
                    self.add("}")
                    values[f.name] = self.render_value(f, text_expr=self.parse_words(tail, ty.args[0], f.name))
                    continue
                # Scalar positional: select rest[idx] or the field default.
                selected = "%s_pos" % self.temp(f.name, "sel")
                default_expr = self.zero_literal_for(ty, f.default)
                self.add("let %s = if %s.len() > %d { %s[%d].clone() } else { %s }" % (
                    selected, rest_var, idx, rest_var, idx, blood_string(default_expr)))
                text = self.render_value(f, text_expr=selected)
                values[f.name] = text
            else:
                values[f.name] = self.render_value(f)
        return values

    def zero_literal_for(self, ty: TypeRef, default: Optional[Expr]) -> str:
        if ty.name == "str":
            return self.str_default(default)
        if ty.name in UNSIGNED or ty.name in SIGNED:
            return self.num_default(default, ty.name)
        if ty.name == "f64":
            return self.num_default(default, "f64")
        if ty.name == "bool":
            return "true" if self.bool_default(default) else "false"
        if ty.name == "Option":
            return ""
        return ""


def render_struct(name: str, fields: List[FieldDecl], indent: str) -> List[str]:
    r = Renderer(fields, indent)
    values = r.render_fields()
    lines = list(r.prelude)
    lines.append(indent + "%s {" % name)
    for f in fields:
        lines.append("%s    %s: %s," % (indent, f.name, values[f.name]))
    lines.append(indent + "}")
    return lines


def kebab(name: str) -> str:
    out = []
    for i, ch in enumerate(name):
        if ch.isupper() and i > 0 and (name[i - 1].islower() or name[i - 1].isdigit()):
            out.append("-")
        if ch == "_":
            out.append("-")
        else:
            out.append(ch.lower())
    return "".join(out).replace("--", "-")


def render_enum(name: str, variants: List[VariantDecl]) -> List[str]:
    if not variants:
        raise ValueError("enum %s has no variants" % name)
    lines: List[str] = []
    sub_var = "__aorte_sub"
    lines.append("        let %s = s.sub(table)" % sub_var)
    if len(variants) == 1:
        v = variants[0]
        lines.append("        let _ = %s" % sub_var)
        lines.extend(render_variant(name, v, "        "))
        return lines
    for i, v in enumerate(variants):
        kw = "if" if i == 0 else "} else if"
        if i < len(variants) - 1:
            lines.append("        %s %s == %s {" % (kw, sub_var, blood_string(kebab(v.name))))
            lines.extend(render_variant(name, v, "            "))
        else:
            lines.append("        } else {")
            lines.extend(render_variant(name, v, "            "))
            lines.append("        }")
    return lines


def render_variant(enum_name: str, v: VariantDecl, indent: str) -> List[str]:
    if not v.is_braced:
        return [indent + "%s.%s" % (enum_name, v.name)]
    r = Renderer(v.fields, indent)
    values = r.render_fields()
    lines = list(r.prelude)
    lines.append(indent + "%s.%s {" % (enum_name, v.name))
    for f in v.fields:
        lines.append("%s    %s: %s," % (indent, f.name, values[f.name]))
    lines.append(indent + "}")
    return lines


def generate(path: str, name: str, namespace: Optional[str]) -> str:
    source = Path(path).read_text(encoding="utf-8")
    if namespace is None:
        namespace = find_namespace(source)
    kind, parsed = find_type(source, name)
    lines: List[str] = []
    lines.append("// generated by tools/aorte-gen/gen.py from %s (%s) — edit the source, not this file" % (path, name))
    lines.append("namespace %s" % namespace)
    lines.append("")
    lines.append("impl aorte.FromFound for %s {" % name)
    lines.append("    fn from_found(s: aorte.Scratch, table: aorte.FastTable, argv: Vec<str>) -> %s {" % name)
    if kind == "struct":
        lines.extend(render_struct(name, parsed, "        "))
    else:
        lines.extend(render_enum(name, parsed))
    lines.append("    }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main() -> int:
    args = [a for a in sys.argv[1:]]
    if len(args) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    path, name = args[0], args[1]
    namespace = None
    if "--namespace" in args:
        namespace = args[args.index("--namespace") + 1]
    try:
        output = generate(path, name, namespace)
    except Exception as exc:
        print("gen.py: %s" % exc, file=sys.stderr)
        return 1
    if "--check" in args:
        target = None
        if "--output" in args:
            target = args[args.index("--output") + 1]
        elif path.startswith("examples/"):
            target = path.rsplit("/", 1)[0] + "/fast.blood"
        if target is None:
            print("gen.py: --check needs --output", file=sys.stderr)
            return 2
        try:
            want = Path(target).read_text(encoding="utf-8")
        except OSError as exc:
            print("gen.py: %s" % exc, file=sys.stderr)
            return 1
        if want != output:
            print("gen.py: drift in %s (regenerated differs)" % target, file=sys.stderr)
            return 1
        return 0
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
