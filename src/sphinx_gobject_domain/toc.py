"""Table of contents entries for the member group labels of the types."""

from __future__ import annotations

from typing import Any

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx


def _entries(toc: nodes.Node) -> dict[str, nodes.list_item]:
    found: dict[str, nodes.list_item] = {}
    for item in toc.findall(nodes.list_item):
        ref = next(item[0].findall(nodes.reference), None) if item.children else None
        if ref is not None and ref.get("anchorname"):
            found[ref["anchorname"][1:]] = item
    return found


def _sig_id(desc: nodes.Element) -> str:
    sig = next((c for c in desc if isinstance(c, addnodes.desc_signature)), None)
    return sig["ids"][0] if sig is not None and sig["ids"] else ""


def add_group_entries(app: Sphinx, doctree: nodes.document) -> None:
    """Nest the symbols of a type under one entry per group label (Methods, Signals...)."""
    docname = app.env.docname
    toc = app.env.tocs.get(docname)
    if toc is None:
        return
    entries = _entries(toc)
    for rubric in list(doctree.findall(nodes.rubric)):
        if "gobject-section" not in rubric["classes"] or not rubric["ids"]:
            continue
        content = rubric.parent
        owner = content.parent if content is not None else None
        owner_item = entries.get(_sig_id(owner)) if owner is not None else None
        if owner_item is None:
            continue
        start = content.index(rubric)
        items = []
        for sibling in content.children[start + 1:]:
            if isinstance(sibling, nodes.rubric):
                break
            if isinstance(sibling, addnodes.desc):
                item = entries.get(_sig_id(sibling))
                if item is not None:
                    items.append(item)
        if not items:
            continue
        sublist = owner_item[-1]
        for item in items:
            if item.parent is sublist:
                sublist.remove(item)
        ref = nodes.reference(
            "", "", nodes.Text(rubric.astext()),
            internal=True, refuri=docname, anchorname="#" + rubric["ids"][0],
        )
        para = addnodes.compact_paragraph("", "", ref)
        group = nodes.list_item("", para, nodes.bullet_list("", *items))
        if isinstance(sublist, nodes.bullet_list):
            sublist.append(group)
        else:
            owner_item.append(nodes.bullet_list("", group))
