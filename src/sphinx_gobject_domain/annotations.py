"""GObject-Introspection annotations (``(transfer full)``, ``(nullable)``, ...).

See https://gi.readthedocs.io/en/latest/annotations/giannotations.html
"""

from __future__ import annotations

from dataclasses import dataclass

from docutils import nodes

from .xref import make_xref

# annotation name -> description (shown as a tooltip)
ANNOTATIONS: dict[str, str] = {
    "skip": "Omit the symbol (or parameter / return value) from the introspected output.",
    "rename-to": "Rename the symbol.",
    "transfer": "Ownership transfer mode.",
    "constructor": "Expose the function as a constructor rather than a static method.",
    "method": "This function is a method.",
    "virtual": "This function is the invoker for the given virtual method.",
    "set-property": "Setter method for the given GObject property.",
    "get-property": "Getter method for the given GObject property.",
    "setter": "The property is written through the given setter function.",
    "getter": "The property is read through the given getter function.",
    "emitter": "The signal is emitted by the given method.",
    "default-value": "Default value of the GObject property.",
    "destroy": "Parameter holding the destroy notify of this callback.",
    "closure": "Parameter holding the user data of this callback.",
    "ref-func": "Function used to ref the struct.",
    "unref-func": "Function used to unref the struct.",
    "get-value-func": "Function used to convert the struct from a GValue.",
    "set-value-func": "Function used to convert the struct to a GValue.",
    "copy-func": "Function used to copy the struct or union.",
    "free-func": "Function used to free the struct or union.",
    "nullable": "NULL is a valid value.",
    "not nullable": "NULL is not a valid value.",
    "optional": "The caller may pass NULL to ignore this output parameter.",
    "not optional": "The caller must not pass NULL for this output parameter.",
    "in": "In parameter.",
    "out": "Out parameter.",
    "inout": "In/out parameter.",
    "type": "Override the default type.",
    "array": "Array.",
    "element-type": "Type of the elements of a container.",
    "foreign": "Foreign struct, not available in a introspected library.",
    "sync-func": "Synchronous version of this asynchronous function.",
    "async-func": "Asynchronous version of this synchronous function.",
    "finish-func": "Function returning the result of this asynchronous function.",
    "scope": "Lifetime of a callback parameter.",
    "value": "Evaluated value of the constant.",
    "attributes": "Free-form key=value attributes.",
    "default": "Default value for a parameter.",
    "error-domains": "Error domains that can be thrown.",
}

DEPRECATED: dict[str, str] = {
    "null-ok": "(allow-none)",
    "allow-none": "(nullable) or (optional)",
    "in-out": "(inout)",
}

# annotations whose argument is a symbol: name -> role used to cross-reference it
SYMBOL_ROLES: dict[str, str] = {
    "virtual": "vfunc",
    "set-property": "prop",
    "get-property": "prop",
    "setter": "callable",
    "getter": "callable",
    "emitter": "callable",
    "ref-func": "callable",
    "unref-func": "callable",
    "get-value-func": "callable",
    "set-value-func": "callable",
    "copy-func": "callable",
    "free-func": "callable",
    "sync-func": "callable",
    "async-func": "callable",
    "finish-func": "callable",
}

# annotations whose arguments are types, resolved when documented
TYPE_ANNOTATIONS = {"element-type", "type"}

TRANSFER_MODES = {"none", "container", "full", "floating"}
SCOPES = {"call", "async", "notified", "forever"}
OUT_MODES = {"caller-allocates", "callee-allocates"}
ARRAY_KEYS = {"fixed-size", "length", "zero-terminated"}

# annotations that require an argument
NEEDS_ARGUMENT = {
    "rename-to", "transfer", "virtual", "set-property", "get-property", "setter",
    "getter", "emitter", "default-value", "destroy", "ref-func", "unref-func",
    "get-value-func", "set-value-func", "copy-func", "free-func", "type",
    "element-type", "sync-func", "async-func", "finish-func", "scope", "value",
    "attributes", "default", "error-domains",
}


@dataclass(frozen=True)
class Annotation:
    name: str
    args: str = ""

    def __str__(self) -> str:
        return f"({self.name} {self.args})" if self.args else f"({self.name})"


class AnnotationError(ValueError):
    pass


def _split_group(text: str, start: int) -> tuple[str, int]:
    """Return the content of the balanced ``(...)`` group at start, and its end."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
    raise AnnotationError(f"unbalanced parenthesis in {text[start:]!r}")


def parse_annotations(text: str) -> tuple[list[Annotation], str, list[str]]:
    """Parse leading ``(annotation args)`` groups.

    Returns the annotations, the remaining text (without the optional ``:``
    that gtk-doc puts after them) and a list of problems found.
    """
    annotations: list[Annotation] = []
    problems: list[str] = []
    pos = 0
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text) or text[pos] != "(":
            break
        try:
            inner, pos = _split_group(text, pos)
        except AnnotationError as exc:
            problems.append(str(exc))
            break
        words = inner.split(None, 1)
        if not words:
            problems.append("empty annotation '()'")
            continue
        name, args = words[0], (words[1].strip() if len(words) > 1 else "")
        if name == "not":
            parts = args.split(None, 1)
            if parts and parts[0] in ("nullable", "optional"):
                name = f"not {parts[0]}"
                args = parts[1] if len(parts) > 1 else ""
        annotation = Annotation(name, args)
        problems.extend(validate(annotation))
        annotations.append(annotation)
    rest = text[pos:].lstrip()
    if annotations and rest.startswith(":"):
        rest = rest[1:].lstrip()
    return annotations, rest, problems


def validate(ann: Annotation) -> list[str]:
    name, args = ann.name, ann.args
    if name in DEPRECATED:
        return [f"annotation '{name}' is deprecated, use {DEPRECATED[name]}"]
    if name not in ANNOTATIONS:
        return [f"unknown annotation '{name}'"]
    if name in NEEDS_ARGUMENT and not args:
        return [f"annotation '{name}' requires an argument"]
    if name == "transfer" and args not in TRANSFER_MODES:
        return [f"invalid transfer mode '{args}' (expected one of {sorted(TRANSFER_MODES)})"]
    if name == "scope" and args not in SCOPES:
        return [f"invalid scope '{args}' (expected one of {sorted(SCOPES)})"]
    if name == "out" and args and args not in OUT_MODES:
        return [f"invalid out mode '{args}' (expected one of {sorted(OUT_MODES)})"]
    if name == "array":
        bad = [
            a for a in args.split() if a.split("=", 1)[0] not in ARRAY_KEYS
        ]
        if bad:
            return [f"invalid array option '{bad[0]}' (expected {sorted(ARRAY_KEYS)}=...)"]
    return []


def render_annotation(ann: Annotation, scope: str = "") -> nodes.Node:
    """Render one annotation; symbol arguments become cross-references."""
    description = ANNOTATIONS.get(ann.name, "")
    role = SYMBOL_ROLES.get(ann.name)
    if ann.name in TYPE_ANNOTATIONS and ann.args:
        parts: list[nodes.Node] = [nodes.Text(f"({ann.name}")]
        for word in ann.args.split():
            parts.append(nodes.Text(" "))
            parts.append(make_xref(word, "type", scope, soft=True))
        parts.append(nodes.Text(")"))
        return nodes.inline("", "", *parts, classes=["gobject-annotation"])
    if role is None or not ann.args:
        return nodes.abbreviation(str(ann), str(ann), explanation=description,
                                  classes=["gobject-annotation"])
    ref = make_xref(ann.args.split()[0], role, scope, text=ann.args)
    return nodes.inline(
        "",
        "",
        nodes.Text(f"({ann.name} "),
        ref,
        nodes.Text(")"),
        classes=["gobject-annotation"],
    )


# Not shown: the property is already documented next to its accessors.
HIDDEN = {"set-property", "get-property"}


def render_annotations(annotations: list[Annotation], scope: str = "") -> list[nodes.Node]:
    out: list[nodes.Node] = []
    for ann in annotations:
        if ann.name in HIDDEN:
            continue
        if out:
            out.append(nodes.Text(" "))
        out.append(render_annotation(ann, scope))
    return out
