"""Kinds of members added to the types by other extensions.

An extension defines a domain (a ``GObjectDomain`` subclass) with its directives
and registers the kind of the directives that the type pages must group::

    register_member_kind(app, "gstreamer:padtemplate", _("Pad Templates"))

A type then gets a "Pad Templates" section if it contains such directives.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config

DEFAULT_BEFORE = "Constants"


@dataclass(frozen=True)
class MemberKind:
    key: str  # "<domain>:<objtype>"
    section: str  # heading shown above the members of this kind
    after: str = ""  # section it follows, by default the kind goes before the constants


def member_key(domain: str, objtype: str) -> str:
    """The key of a kind: the object type alone for the gobject domain."""
    return objtype if domain == "gobject" else f"{domain}:{objtype}"


def register_member_kind(
    app: Sphinx, key: str, section: str, *, after: str = ""
) -> MemberKind:
    """Group the directives ``key`` (``domain:objtype``) of a type under ``section``.

    ``after`` names the section it follows (it is a section of the domain, in English);
    several kinds may share a section.
    """
    domain, _sep, objtype = key.partition(":")
    if not domain or not objtype:
        raise ValueError(f"member kind {key!r} must be '<domain>:<objtype>'")
    kind = MemberKind(member_key(domain, objtype), str(section), after)
    app.config.gobject_member_kinds[kind.key] = (kind.section, kind.after)
    return kind


def registered_kinds(config: Config) -> dict[str, MemberKind]:
    """The kinds registered by the extensions, in registration order."""
    return {
        key: MemberKind(key, section, after)
        for key, (section, after) in config.gobject_member_kinds.items()
    }


def member_sections(
    base: Mapping[str, tuple[str, ...]], kinds: Mapping[str, MemberKind]
) -> dict[str, tuple[str, ...]]:
    """The ordered sections: the ones of the domain, then the registered kinds."""
    titles = [str(title) for title in base]
    keys = [list(objtypes) for objtypes in base.values()]
    for kind in kinds.values():
        if kind.section in titles:
            keys[titles.index(kind.section)].append(kind.key)
            continue
        if kind.after in titles:
            index = titles.index(kind.after) + 1
        else:
            index = titles.index(DEFAULT_BEFORE)
        titles.insert(index, kind.section)
        keys.insert(index, [kind.key])
    return {title: tuple(k) for title, k in zip(titles, keys)}
