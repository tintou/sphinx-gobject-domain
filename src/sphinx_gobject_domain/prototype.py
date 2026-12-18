"""C prototypes in the gtk-doc / hotdoc layout::

    GstMemory *
    gst_allocator_alloc (GstAllocator * allocator,
                         gsize size,
                         GstAllocationParams * params)
"""

from __future__ import annotations

from .signature import split_parameter


def format_argument(arg: str) -> str:
    """``const gchar *name`` -> ``const gchar * name``."""
    type_, name = split_parameter(arg)
    return f"{type_} {name}" if name else arg


def format_prototype(
    ret: str, name: str, args: list[str], *, pointer: bool = False
) -> str:
    """The prototype text; ``pointer`` gives a function pointer ``(* name) (...)``."""
    head = f"(* {name})" if pointer else name
    indent = " " * (len(head) + 2)
    formatted = [format_argument(arg) for arg in args] or ["void"]
    return f"{ret or 'void'}\n{head} (" + f",\n{indent}".join(formatted) + ")"

