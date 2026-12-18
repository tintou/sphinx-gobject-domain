"""Parsing of GObject signatures, without regular expressions.

Supported forms (``Type::signal``, ``Type:property`` and ``Type.member`` are
the gtk-doc spellings of qualified names)::

    [ret] [Type.]name
    [ret] [Type.]name(args)
    ret (*[Type.]name)(args)               function pointer
    ret (*[Type.]name(args))(returned args)  function returning a function pointer
"""

from __future__ import annotations

from typing import NamedTuple

from .cnames import normalize

NAME_CHARS = set("_-.:%")  # "%" for the names of pad templates such as sink_%u


class Signature(NamedTuple):
    ret: str
    prefix: str
    name: str
    args: str | None
    # ``ret (*name)(args)`` or ``ret (*name(args))(returned_args)``
    fptr: bool = False
    returned_args: str | None = None


def find_closing(text: str, start: int) -> int:
    """Index of the parenthesis closing the one at ``start``, or -1."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def split_arguments(args: str) -> list[str]:
    """Split on top-level commas, ignoring those inside brackets."""
    out: list[str] = []
    depth = 0
    current = ""
    for char in args:
        if char in "([{<":
            depth += 1
        elif char in ")]}>":
            depth -= 1
        if char == "," and depth == 0:
            out.append(current.strip())
            current = ""
        else:
            current += char
    out.append(current.strip())
    return [arg for arg in out if arg]


def _is_name_char(char: str) -> bool:
    return char.isalnum() or char in NAME_CHARS


def split_qualified(qualified: str) -> tuple[str, str]:
    """``Gtk::Button.clicked`` -> (``Gtk.Button``, ``clicked``)."""
    prefix, _sep, name = normalize(qualified).rpartition(".")
    return prefix, name


def split_head(head: str) -> tuple[str, str, str]:
    """Split ``ret Type.name`` into (return type, prefix, name)."""
    head = head.strip()
    start = len(head)
    while start > 0 and _is_name_char(head[start - 1]):
        start -= 1
    qualified = head[start:].lstrip(".:")
    if not qualified or qualified[-1] in ".:":
        raise ValueError(head)
    prefix, name = split_qualified(qualified)
    return head[:start].strip(), prefix, name


def _function_pointer(sig: str, open_: int, close: int) -> Signature:
    """Parse ``ret (*name)(args)`` / ``ret (*name(args))(returned args)``."""
    inner = sig[open_ + 1 : close].strip()[1:].strip()
    rest = sig[close + 1 :].strip()
    ret = sig[:open_].strip()
    if not rest.startswith("("):
        raise ValueError(sig)
    rest_close = find_closing(rest, 0)
    if rest_close == -1:
        raise ValueError(sig)
    trailing = rest[1:rest_close]

    inner_open = inner.find("(")
    if inner_open == -1:
        # ret (*name)(args)
        _ret, prefix, name = split_head(inner)
        if _ret:
            raise ValueError(sig)
        return Signature(ret, prefix, name, trailing, fptr=True)

    # ret (*name(args))(returned args)
    inner_close = find_closing(inner, inner_open)
    if inner_close == -1:
        raise ValueError(sig)
    _ret, prefix, name = split_head(inner[:inner_open])
    if _ret:
        raise ValueError(sig)
    args = inner[inner_open + 1 : inner_close]
    return Signature(ret, prefix, name, args, fptr=True, returned_args=trailing)


def parse_signature(sig: str) -> Signature:
    """Parse a signature, raising ``ValueError`` when it is malformed."""
    sig = sig.strip()
    open_ = sig.find("(")
    if open_ == -1:
        ret, prefix, name = split_head(sig)
        return Signature(ret, prefix, name, None)

    close = find_closing(sig, open_)
    if close != -1 and sig[open_ + 1 : close].lstrip().startswith("*"):
        return _function_pointer(sig, open_, close)

    ret, prefix, name = split_head(sig[:open_])
    args = sig[open_ + 1 : close if close != -1 else len(sig)]
    return Signature(ret, prefix, name, args)


def split_parameter(arg: str) -> tuple[str, str]:
    """``const gchar *name`` -> (``const gchar *``, ``name``); ``type`` -> (``type``, ``""``)."""
    start = len(arg)
    while start > 0 and (arg[start - 1].isalnum() or arg[start - 1] == "_"):
        start -= 1
    type_, name = arg[:start], arg[start:]
    if name and type_ and (type_[-1].isspace() or type_[-1] == "*"):
        return type_.rstrip(), name
    return arg, ""


def split_deprecation(value: str) -> tuple[str, str]:
    """``1.18: note`` -> (``1.18``, ``note``); a note alone has no version."""
    value = value.strip()
    head, _sep, tail = value.partition(":")
    version = head.strip()
    if version[:1].isdigit() and all(c.isalnum() or c in "._" for c in version):
        return version, tail.strip()
    return "", value
