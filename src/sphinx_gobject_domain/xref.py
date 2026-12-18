"""Helpers to build cross-references to GObject objects."""

from __future__ import annotations

from docutils import nodes
from sphinx.addnodes import pending_xref

from .cnames import normalize

SCOPE_KEY = "gobject:scope"


def normalize_target(target: str) -> str:
    """Accept gtk-doc spellings: ``#GtkButton``, ``GtkButton::clicked``,
    ``GtkButton:label`` and ``gtk_button_set_label()``."""
    target = target.strip().lstrip("~#%.")
    if target.endswith("()"):
        target = target[:-2]
    return normalize(target)


def make_xref(
    target: str,
    role: str,
    scope: str,
    *,
    text: str = "",
    soft: bool = False,
) -> pending_xref:
    """A literal cross-reference resolved by the domain relative to ``scope``.

    ``text`` is the displayed text, the target by default.

    A *soft* reference falls back to plain text when the target is unknown.
    """
    ref = pending_xref(
        "",
        nodes.literal(text or target, text or target, classes=["xref"]),
        refdomain="gobject",
        reftype=role,
        reftarget=normalize_target(target),
        refexplicit=False,
        refspecific=True,
    )
    ref[SCOPE_KEY] = scope
    if soft:
        ref["gobject:soft"] = True
    return ref
