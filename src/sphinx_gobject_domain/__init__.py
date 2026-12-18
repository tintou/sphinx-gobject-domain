"""Sphinx domain for documenting GObject-based APIs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sphinx.application import Sphinx

from .domain import GObjectDomain, GObjectObject
from .kinds import MemberKind, register_member_kind

__version__ = "0.1.0"
__all__ = ["GObjectDomain", "GObjectObject", "MemberKind", "register_member_kind", "setup"]


def _add_static(app: Sphinx) -> None:
    static = str(Path(__file__).parent / "static")
    if static not in app.config.html_static_path:
        app.config.html_static_path.append(static)
    app.add_css_file("gobject.css")


from .toc import add_group_entries


def soft_fallback(app: Sphinx, env: Any, node: Any, contnode: Any) -> Any:
    """Show unresolved soft references as plain text, after intersphinx had a go."""
    return contnode if node.get("gobject:soft") else None


def setup(app: Sphinx) -> dict[str, Any]:
    app.add_domain(GObjectDomain)
    # Namespace -> identifier prefix of type names (default: the namespace itself)
    app.add_config_value("gobject_c_identifier_prefixes", {"GLib": "G", "GObject": "G", "Gio": "G"}, "env", types=[dict])
    # Namespace -> prefix of function names (default: snake_case of the namespace)
    app.add_config_value("gobject_c_symbol_prefixes", {"GLib": "g", "GObject": "g", "Gio": "g"}, "env", types=[dict])
    # Show the C prototype of functions and methods in a code block
    # Kinds of members added by other extensions: key -> (section, preceding section)
    app.add_config_value("gobject_member_kinds", {}, "env", types=[dict])
    app.add_config_value("gobject_c_prototypes", True, "env", types=[bool])
    # Group the members of a type under headings, after its documentation
    app.add_config_value("gobject_group_members", True, "env", types=[bool])
    app.add_config_value("gobject_derive_c_names", True, "env", types=[bool])
    app.connect("builder-inited", _add_static)
    app.connect("doctree-read", add_group_entries, priority=900)
    app.connect("missing-reference", soft_fallback, priority=900)
    return {
        "version": __version__,
        "env_version": 1,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
