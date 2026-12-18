"""Deduce C identifiers from GObject naming conventions.

======================  ==========================================  ===========================
Object                  Convention                                  ``Gtk.Button`` example
======================  ==========================================  ===========================
class, interface, ...   ``<IdentPrefix><Name>``                     ``GtkButton``
constructor, method,    ``<symbol_prefix>_<type>_<name>``           ``gtk_button_set_label``
classmethod
function                ``<symbol_prefix>_<name>``                  ``gtk_init``
callback                ``<IdentPrefix><Name>``                     ``GtkTickCallback``
virtualmethod           ``<CType>Class.<name>``                     ``GtkButtonClass.clicked``
signal                  ``<CType>::<name>``                         ``GtkButton::clicked``
property                ``<CType>:<name>``                          ``GtkButton:label``
enum / flags member     ``<SYMBOL_PREFIX>_<TYPE>_<NAME>``          ``GTK_ORIENTATION_HORIZONTAL``
constant                ``<SYMBOL_PREFIX>_<NAME>``                  ``GTK_PRIORITY_THEME``
======================  ==========================================  ===========================
"""

from __future__ import annotations

import re
from typing import Mapping

CONTAINER_TYPES = ("class", "interface", "struct", "boxed", "enum", "flags", "error")
# Named like a type, ``<IdentPrefix><Name>``, but without members.
TYPE_NAMED = (*CONTAINER_TYPES, "callback")


def to_snake(name: str) -> str:
    """``TextView`` -> ``text_view``, ``HTMLView`` -> ``html_view``."""
    step = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", step).replace("-", "_").lower()


def normalize(c_name: str) -> str:
    """Key under which a C name is registered (``::`` and ``:`` become ``.``)."""
    return c_name.replace("::", ".").replace(":", ".")


def split_name(objtype: str, fullname: str) -> tuple[str, str, str]:
    """Split a full name into (namespace, type, member).

    The namespace is flat and always the first component when there is more
    than one; without one the name is used as is.
    """
    parts = fullname.split(".")
    if objtype == "callback":  # also when declared in a type
        return (parts[0], parts[-1], "") if len(parts) >= 2 else ("", parts[0], "")
    if objtype in TYPE_NAMED:
        return (parts[0], parts[1], "") if len(parts) >= 2 else ("", parts[0], "")
    if objtype == "function":
        return (parts[0], "", ".".join(parts[1:])) if len(parts) >= 2 else ("", "", parts[0])
    if objtype == "constant" and len(parts) == 2:
        return parts[0], "", parts[1]
    if len(parts) >= 3:
        return parts[0], parts[1], ".".join(parts[2:])
    if len(parts) == 2:
        return "", parts[0], parts[1]
    return "", "", parts[0]


def namespace_ident_prefix(namespace: str, idents: Mapping[str, str]) -> str:
    return idents.get(namespace, namespace)


def namespace_symbol_prefix(namespace: str, symbols: Mapping[str, str]) -> str:
    return symbols.get(namespace, to_snake(namespace))


def type_symbol_prefix(
    namespace: str, type_name: str, symbols: Mapping[str, str], override: str = ""
) -> str:
    """Symbol prefix of a type, e.g. ``gtk_button``."""
    if override:
        return override
    ns = namespace_symbol_prefix(namespace, symbols) if namespace else ""
    return "_".join(p for p in (ns, to_snake(type_name)) if p)


def derive_quark(
    fullname: str,
    *,
    symbols: Mapping[str, str],
    type_prefixes: Mapping[str, str],
) -> str:
    """Conventional quark function of an error domain: ``GFileError`` -> ``g_file_error_quark``."""
    namespace, type_name, _member = split_name("error", fullname)
    prefix = type_symbol_prefix(
        namespace, type_name, symbols, type_prefixes.get(fullname, "")
    )
    return f"{prefix}_quark"


def derive_c_name(
    objtype: str,
    fullname: str,
    *,
    idents: Mapping[str, str],
    symbols: Mapping[str, str],
    type_prefixes: Mapping[str, str],
    type_cnames: Mapping[str, str],
    type_kinds: Mapping[str, str] | None = None,
) -> str | None:
    """Return the conventional C name of an object, or None if there is none.

    ``type_prefixes``, ``type_cnames`` and ``type_kinds`` map full type names to
    an explicit symbol prefix, an explicit C type name and the kind of type.
    """
    # A function declared in a type is a static function of that type.
    owner = fullname.rpartition(".")[0]
    if objtype == "function" and owner and (fullname.count(".") >= 2 or owner in type_cnames):
        objtype = "method"
    namespace, type_name, member = split_name(objtype, fullname)
    type_full = ".".join(p for p in (namespace, type_name) if p)
    ctype = type_cnames.get(type_full) or (
        namespace_ident_prefix(namespace, idents) + type_name if type_name else ""
    )

    if objtype in TYPE_NAMED:
        return ctype

    if objtype == "function":
        prefix = namespace_symbol_prefix(namespace, symbols) if namespace else ""
        return "_".join(p for p in (prefix, member) if p) or None

    if objtype == "constant" and not type_name:
        ns = namespace_symbol_prefix(namespace, symbols) if namespace else ""
        return "_".join(p for p in (ns, member) if p).upper()
    if not type_name:
        return None
    prefix = type_symbol_prefix(
        namespace, type_name, symbols, type_prefixes.get(type_full, "")
    )

    if objtype in ("constructor", "method", "classmethod"):
        return f"{prefix}_{member}"
    if objtype == "virtualmethod":
        kind = (type_kinds or {}).get(type_full, "class")
        suffix = "Interface" if kind == "interface" else "Class"
        return f"{ctype}{suffix}.{member}"
    if objtype == "signal":
        return f"{ctype}::{member}"
    if objtype == "property":
        return f"{ctype}:{member}"
    if objtype in ("member", "constant"):
        return f"{prefix}_{member}".upper()
    return None
