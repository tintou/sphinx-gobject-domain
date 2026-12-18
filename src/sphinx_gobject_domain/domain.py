"""The ``gobject`` Sphinx domain."""

from __future__ import annotations

from typing import Any, ClassVar, Iterator

from docutils import nodes
from docutils.nodes import Element
from docutils.parsers.rst import directives
from sphinx import addnodes
from .cnames import CONTAINER_TYPES, derive_c_name, derive_quark, normalize as normalize_c_name
from .signature import (
    Signature, parse_signature, split_arguments, split_deprecation, split_parameter,
)
from .prototype import format_prototype
from .xref import SCOPE_KEY, make_xref, normalize_target
from .annotations import parse_annotations, render_annotations
from .kinds import member_key, member_sections, registered_kinds
from sphinx.addnodes import pending_xref
from sphinx.builders import Builder
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, ObjType
from sphinx.domains.changeset import versionlabels
from sphinx.environment import BuildEnvironment
from sphinx.locale import _
from sphinx.roles import XRefRole
from sphinx.util import logging
from sphinx.util.docfields import Field, GroupedField, TypedField
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import make_id, make_refnode

# Headings under which the members of a type are grouped, in display order;
# other extensions add kinds with ``register_member_kind``.
MEMBER_SECTIONS: dict[str, tuple[str, ...]] = {
    _("Members"): ("field", "member"),
    _("Constructors"): ("constructor",),
    _("Class methods"): ("classmethod",),
    _("Methods"): ("method",),
    _("Functions"): ("function",),
    _("Callbacks"): ("callback",),
    _("Virtual methods"): ("virtualmethod",),
    _("Properties"): ("property",),
    _("Signals"): ("signal",),
    _("Constants"): ("constant",),
}

C_QUALIFIERS = {"const", "volatile", "struct", "enum", "unsigned", "signed"}

# Objects rendered as a heading followed by their documentation.
HEADING_TYPES = (*CONTAINER_TYPES, "callback", "constructor", "method", "classmethod",
                 "virtualmethod", "function", "signal", "property")
LISTED_TYPES = ("field", "member")

# Callables: they get a C prototype block and a "()" suffix in the table of contents.
CALLABLE_TYPES = ("constructor", "method", "classmethod", "virtualmethod", "function")
PROTOTYPE_TYPES = (*CALLABLE_TYPES, "callback", "signal", "property")
# Shown as a function pointer named after the member, not after a C symbol.
POINTER_TYPES = ("virtualmethod", "signal")
# Shown by name only in the heading.
NAME_HEADING_TYPES = (*POINTER_TYPES, "property")

# Object types that may have a value: ``NAME = value``.
VALUED_TYPES = ("member", "constant")

# Separators follow gtk-doc: "Type::signal", "Type:property", "Type.member".
SEPARATORS = {"signal": "::", "property": ":"}


def build_parameter(arg: str) -> addnodes.desc_parameter:
    """Render a C parameter: ``type name``, ``type *name``, ``type`` or ``...``."""
    param = addnodes.desc_parameter(arg, "")
    type_, name = split_parameter(arg)
    if arg == "...":
        param += addnodes.desc_sig_punctuation(arg, arg)
    elif name:
        param += addnodes.desc_sig_keyword_type(type_, type_)
        if not type_.endswith("*"):
            param += addnodes.desc_sig_space()
        param += addnodes.desc_sig_name(name, name)
    else:
        param += addnodes.desc_sig_keyword_type(arg, arg)
    return param


def build_parameter_list(args: str, *, macro: bool = False) -> addnodes.desc_parameterlist:
    """Render a comma separated argument list; macro arguments are bare names."""
    paramlist = addnodes.desc_parameterlist()
    for arg in split_arguments(args):
        if macro:
            param = addnodes.desc_parameter(arg, "")
            param += addnodes.desc_sig_name(arg, arg)
            paramlist += param
        else:
            paramlist += build_parameter(arg)
    return paramlist


# Types that can contain members; they open a new naming scope.
logger = logging.getLogger(__name__)

# info fields whose body may start with gtk-doc style annotations
ANNOTATED_FIELDS = {
    "param", "parameter", "arg", "argument", "retval", "retvals", "returns", "return",
}


class GObjectObject(ObjectDescription[str]):
    """Base directive for every GObject entity."""

    # Whether the signature always shows a parenthesised argument list.
    has_arguments: ClassVar[bool] = False
    # Annotation shown before the name (e.g. "virtual", "signal").
    prefix_text: ClassVar[str] = ""
    _derived_c_name: str = ""
    _owner: str = ""
    _boxed: bool = False  # the object has a prototype block
    _parsed: Signature | None = None

    option_spec: ClassVar = {
        **ObjectDescription.option_spec,
        "parent": directives.unchanged,
        "class-struct": directives.unchanged,
        "instance-struct": directives.unchanged,
        "implements": directives.unchanged,
        "type": directives.unchanged,
        "c-name": directives.unchanged,
        "no-c-name": directives.flag,
        "c-symbol-prefix": directives.unchanged,
        "annotations": directives.unchanged,
        "final": directives.flag,
        "quark": directives.unchanged,
        "domain": directives.unchanged,
        "flags": directives.unchanged,
        "default": directives.unchanged,
        "getter": directives.unchanged,
        "setter": directives.unchanged,
        "since": directives.unchanged,
        "deprecated": directives.unchanged,
    }

    def _scope(self) -> list[str]:
        return self.env.ref_context.setdefault(SCOPE_KEY, [])

    def _object_hierarchy_parts(self, sig_node: addnodes.desc_signature) -> tuple[str, ...]:
        fullname = sig_node.get("fullname", "")
        return tuple(fullname.split(".")) if fullname else ()

    def _toc_entry_name(self, sig_node: addnodes.desc_signature) -> str:
        parts = self._object_hierarchy_parts(sig_node)
        if not parts:
            return ""
        name = parts[-1]
        return f"{name}()" if self.objtype in CALLABLE_TYPES else name

    def _current_prefix(self) -> str:
        scope = self._scope()
        return scope[-1] if scope else ""

    doc_field_types: ClassVar = [
        TypedField(
            "parameter",
            label=_("Parameters"),
            names=("param", "parameter", "arg", "argument"),
            typerolename="type",
            typenames=("type",),
        ),
        GroupedField(
            "retval",
            label=_("Return values"),
            names=("retval", "retvals"),
            can_collapse=True,
        ),
        Field("returnvalue", label=_("Returns"), has_arg=False, names=("returns", "return")),
        Field("returntype", label=_("Return type"), has_arg=False, names=("rtype",)),
    ]

    def handle_signature(self, sig: str, signode: addnodes.desc_signature) -> str:
        sig, _eq, value = sig.partition("=") if self.objtype in VALUED_TYPES else (sig, "", "")
        value = value.strip()
        try:
            parsed = parse_signature(sig)
        except ValueError:
            signode += addnodes.desc_name(sig, sig)
            return sig

        self._parsed = parsed
        c_ret, prefix, name, args, fptr, fptr_args = parsed
        macro = self.objtype == "constant" and args is not None
        # Names are relative to the current scope (enclosing container or
        # namespace); a name already in the scope's namespace still resolves
        # because roles fall back to absolute lookups.
        scope = self._current_prefix()
        dotted = f"{prefix}.{name}" if prefix else name
        # A name that already starts with the scope is absolute.
        if scope and dotted.startswith(f"{scope}."):
            fullprefix = prefix
        else:
            fullprefix = ".".join(p for p in (scope, prefix) if p)
        self._owner = fullprefix
        fullname = f"{fullprefix}.{name}" if fullprefix else name

        signode["class"] = fullprefix
        signode["fullname"] = fullname

        keyword = self.prefix_text or (
            self.objtype if self.objtype in CONTAINER_TYPES else ""
        )
        if macro:
            keyword = "#define"
        elif "final" in self.options:
            keyword = f"final {keyword}"
        if keyword:
            signode += addnodes.desc_sig_keyword(keyword, keyword)
            signode += addnodes.desc_sig_space()

        # C style: the type (return type, or declared type for data) comes first.
        type_ = c_ret or self.options.get("type", "")
        # Fields read "name (type)", like the member lists of gtk-doc pages.
        listed = self.objtype in LISTED_TYPES and not (fptr or macro)
        if type_ and self.objtype not in CONTAINER_TYPES and not listed:
            signode += addnodes.desc_sig_keyword_type(type_, type_)
            if not type_.endswith("*"):
                signode += addnodes.desc_sig_space()

        if prefix:
            sep = SEPARATORS.get(self.objtype, ".")
            shown = prefix + sep
            signode += addnodes.desc_addname(shown, shown)
        if fptr:
            signode += addnodes.desc_sig_punctuation("(*", "(*")
        signode += addnodes.desc_name(name, name)
        if fptr and fptr_args is None:
            signode += addnodes.desc_sig_punctuation(")", ")")

        if self.has_arguments or args is not None:
            signode += build_parameter_list(args or "", macro=macro)
        if fptr_args is not None:
            signode += addnodes.desc_sig_punctuation(")", ")")
            signode += build_parameter_list(fptr_args)

        if listed and type_:
            signode += addnodes.desc_sig_space()
            signode += addnodes.desc_sig_punctuation("(", "(")
            signode += self._type_node(type_)
            signode += addnodes.desc_sig_punctuation(")", ")")

        if value and self.objtype == "member":
            signode += addnodes.desc_sig_space()
            signode += addnodes.desc_sig_punctuation("(", "(")
            signode += addnodes.desc_sig_literal_number(value, value)
            signode += addnodes.desc_sig_punctuation(")", ")")
        elif value:
            signode += addnodes.desc_sig_space()
            signode += addnodes.desc_sig_operator("=", "=")
            signode += addnodes.desc_sig_space()
            signode += addnodes.desc_sig_literal_number(value, value)

        parent = self.options.get("parent")
        if parent and self.objtype in CONTAINER_TYPES:
            signode += addnodes.desc_annotation(f" : {parent}", f" : {parent}")
        return fullname

    def add_target_and_index(
        self, name: str, sig: str, signode: addnodes.desc_signature
    ) -> None:
        node_id = make_id(
            self.env, self.state.document, f"{self.domain}-{self.objtype}", name
        )
        signode["ids"].append(node_id)
        self.state.document.note_explicit_target(signode)

        # Objects of another domain (see ``register_member_kind``) are its own.
        domain = self.env.get_domain(self.domain)
        assert isinstance(domain, GObjectDomain)
        domain.objects[(self.objtype, name)] = (self.env.docname, node_id)
        c_name = self.c_name(name, self.env.get_domain("gobject"))
        self._derived_c_name = c_name
        if self.objtype in CONTAINER_TYPES:
            domain.type_info[name] = (
                self.env.docname,
                self.options.get("c-symbol-prefix", "").strip(),
                c_name or "",
                self.objtype,
            )
        if (heading := self._heading_name()) is not None:
            if self.objtype == "member":
                # keep the value of the signature
                signode.next_node(addnodes.desc_name).replace_self(
                    addnodes.desc_name(heading, heading)
                )
            else:
                signode.clear()
                signode += addnodes.desc_name(heading, heading)
        if c_name:
            domain.cnames[(self.objtype, normalize_c_name(c_name))] = (
                name,
                self.env.docname,
                node_id,
            )
            self.indexnode["entries"].append(
                ("single", f"{c_name} (C {self.object_label()})", node_id, "", None)
            )

        if "no-index-entry" in self.options or "noindexentry" in self.options:
            return
        label = self.object_label()
        parent, _sep, short = name.rpartition(".")
        if parent and self.objtype not in CONTAINER_TYPES:
            text = f"{short} ({parent} {label})"
        else:
            text = f"{name} ({label})"
        self.indexnode["entries"].append(("single", text, node_id, "", None))

    def _heading_name(self) -> str | None:
        """The text of the heading when the signature is shown elsewhere, else None.

        The heading of a type is its C name, the one of a function is the C
        function, as the prototype below gives the rest of the signature.
        """
        if self.objtype in CONTAINER_TYPES:
            return self._explicit_or_derived_c_name() or self._parsed.name
        if self.objtype == "member" and self._derived_c_name:
            return self._derived_c_name
        if self._prototype_node() is None:
            return None
        if self.objtype not in PROTOTYPE_TYPES:
            return self.kind_heading()
        if self.objtype in NAME_HEADING_TYPES:
            return self._parsed.name
        return self._explicit_or_derived_c_name()

    def c_name(self, name: str, domain: "GObjectDomain") -> str:
        """The explicit ``:c-name:`` or the one deduced from GObject conventions."""
        explicit = self.options.get("c-name", "").strip()
        if explicit or "no-c-name" in self.options:
            return explicit
        config = self.env.config
        return derive_c_name(
            self.objtype,
            name,
            idents=config.gobject_c_identifier_prefixes,
            symbols=config.gobject_c_symbol_prefixes,
            type_prefixes={k: v[1] for k, v in domain.type_info.items()},
            type_cnames={k: v[2] for k, v in domain.type_info.items()},
            type_kinds={k: v[3] for k, v in domain.type_info.items()},
        ) if config.gobject_derive_c_names else ""

    def object_label(self) -> str:
        return str(self.env.get_domain(self.domain).object_types[self.objtype].lname)

    def before_content(self) -> None:
        pushed = self.objtype in CONTAINER_TYPES and bool(self.names)
        if pushed:
            self._scope().append(self.names[-1])
        self.env.ref_context.setdefault("gobject:pushed", []).append(pushed)

    def after_content(self) -> None:
        if self.env.ref_context["gobject:pushed"].pop():
            self._scope().pop()

    def _parse_annotations(self, text: str) -> tuple[list, str]:
        annotations, rest, problems = parse_annotations(text)
        for problem in problems:
            logger.warning(
                problem, location=self.get_location(), type="gobject", subtype="annotation"
            )
        return annotations, rest

    def _annotate_info_fields(self, content_node: addnodes.desc_content) -> None:
        """Turn leading ``(annotation)`` groups of :param:/:returns: bodies into nodes."""
        for field_list in content_node.children:
            if not isinstance(field_list, nodes.field_list):
                continue
            for field in field_list.children:
                name = field[0].astext().split(None, 1)[0] if field[0].astext() else ""
                body = field[1]
                if name not in ANNOTATED_FIELDS or not body.children:
                    continue
                para = body[0]
                if not isinstance(para, nodes.paragraph) or not para.children:
                    continue
                first = para[0]
                if not isinstance(first, nodes.Text) or not first.astext().lstrip().startswith("("):
                    continue
                annotations, rest = self._parse_annotations(first.astext())
                if not annotations:
                    continue
                new = render_annotations(annotations, self._current_prefix())
                if rest:
                    new.append(nodes.Text(" " + rest))
                para.replace(first, new)

    def _check_struct_options(self) -> None:
        supported = {
            "class-struct": ("class", "interface"),
            "instance-struct": ("struct",),
            "final": ("class",),
            "getter": ("property",),
            "setter": ("property",),
        }
        for option, kinds in supported.items():
            if option in self.options and self.objtype not in kinds:
                logger.warning(
                    f":{option}: is not supported by gobject:{self.objtype}",
                    location=self.get_location(),
                    type="gobject",
                )

    def _quark(self) -> str:
        """The ``:quark:`` function of an error domain, deduced when not given."""
        explicit = self.options.get("quark", "").strip()
        if explicit or not self.env.config.gobject_derive_c_names:
            return explicit
        domain = self.env.get_domain("gobject")
        return derive_quark(
            self.names[-1],
            symbols=self.env.config.gobject_c_symbol_prefixes,
            type_prefixes={k: v[1] for k, v in domain.type_info.items()},
        )

    # Hooks of the directives of other extensions, see ``register_member_kind``.

    def kind_prototype(self) -> nodes.Element | None:
        """The prototype or snippet shown under the title; none by default."""
        return None

    def kind_fields(self) -> list[tuple[str, list[nodes.Node]]]:
        """The ``(label, body)`` pairs of the options added by the extension."""
        return []

    def kind_heading(self) -> str:
        """The title when ``kind_prototype`` gives a block: the C name by default."""
        return self._explicit_or_derived_c_name() or self._parsed.name

    def _metadata_fields(self) -> list[tuple[str, list[nodes.Node]]]:
        """The ``(label, body)`` pairs describing the options of the object."""
        options = self.options
        scope = self._current_prefix()
        fields: list[tuple[str, list[nodes.Node]]] = []

        def add(label: str, body: list[nodes.Node]) -> None:
            fields.append((label, body))

        if self.objtype in CONTAINER_TYPES:
            if options.get("parent"):
                add(_("Parent"), self._type_refs(options["parent"]))
            if options.get("implements"):
                add(_("Implements"), self._type_refs(options["implements"]))
        if "final" in options and self.objtype == "class":
            add(_("Final"), [nodes.Text(_("yes"))])
        if options.get("class-struct"):
            target = options["class-struct"].strip()
            add(_("Class structure"), [make_xref(target, "struct", scope)])
        if options.get("instance-struct"):
            target = options["instance-struct"].strip()
            add(_("Instance structure"), [make_xref(target, "type", scope)])
        if self.objtype == "error":
            quark = self._quark()
            if quark:
                add(_("Quark"), [nodes.literal("", quark)])
                domain = options.get("domain", "").strip() or quark.replace("_", "-")
                add(_("Domain"), [nodes.literal("", domain)])
        if options.get("annotations"):
            annotations, rest = self._parse_annotations(options["annotations"])
            if rest:
                logger.warning(
                    f"unexpected text after annotations: {rest!r}",
                    location=self.get_location(),
                    type="gobject",
                    subtype="annotation",
                )
            if rendered := render_annotations(annotations, scope):
                add(_("Annotations"), rendered)
        fields.extend(self.kind_fields())
        if options.get("flags"):
            add(_("Flags"), [nodes.Text(options["flags"])])
        if options.get("default"):
            add(_("Default"), [nodes.literal("", options["default"])])
        for option, label in (("getter", _("Getter")), ("setter", _("Setter"))):
            if target := options.get(option, "").strip():
                add(label, [make_xref(target, "callable", scope, soft=True)])
        return fields

    def _closing_nodes(self) -> list[nodes.Node]:
        """The "Since" field, followed by the deprecation note."""
        out: list[nodes.Node] = []
        if self.options.get("since"):
            out.append(_field_list([(_("Since"), [nodes.Text(self.options["since"])])]))
        if (deprecation := self._deprecation_node()) is not None:
            out.append(deprecation)
        return out

    def _explicit_or_derived_c_name(self) -> str:
        return self.options.get("c-name", "").strip() or self._derived_c_name

    def _prototype_node(self) -> nodes.Element | None:
        """The C prototype of a callable, in the layout of gtk-doc."""
        parsed = self._parsed
        if parsed is not None and self.objtype not in PROTOTYPE_TYPES + CONTAINER_TYPES:
            return self.kind_prototype()
        if (
            parsed is None
            or parsed.fptr
            or self.objtype not in PROTOTYPE_TYPES
            or not self.env.config.gobject_c_prototypes
        ):
            return None
        if self.objtype == "property":
            # Like hotdoc: the quoted name of the property, then its type.
            content: list[nodes.Node] = [nodes.Text(f"“{parsed.name}”")]
            if type_ := parsed.ret or self.options.get("type", "").strip():
                content += [nodes.Text("  "), *self._linked_type(type_)]
            return nodes.paragraph("", "", nodes.literal("", "", *content))
        args = split_arguments(parsed.args or "")
        if self.objtype in ("method", "virtualmethod", "classmethod", "signal"):
            ctype = self._owner_ctype()
            if not ctype:
                return None
            ctype += "Class" if self.objtype == "classmethod" else ""
            # The instance may already be spelled out in the signature.
            first = split_parameter(args[0])[0] if args else ""
            if first.replace("const", "").replace("*", "").strip() != ctype:
                name = "klass" if self.objtype == "classmethod" else "self"
                args.insert(0, f"{ctype} *{name}")
        is_vfunc = self.objtype in POINTER_TYPES or self.objtype == "callback"
        # Virtual methods and callbacks are function pointers.
        name = parsed.name if self.objtype in POINTER_TYPES else self._explicit_or_derived_c_name()
        if not name:
            return None

        children = self._prototype_children(
            parsed.ret, name, args, is_vfunc, typedef=self.objtype == "callback"
        )
        text = "".join(child.astext() for child in children)
        # Sphinx only highlights a block whose text is its source; a different
        # source keeps the cross-references as they are.
        block = nodes.literal_block(f"{text}\n", "", *children)
        # The wrapper of highlighted code, where sphinx-copybutton looks for blocks.
        return nodes.container(
            "", block, classes=["gobject-prototype", "highlight", "notranslate"]
        )

    def _prototype_children(
        self, ret: str, name: str, args: list[str], pointer: bool, typedef: bool = False
    ) -> list[nodes.Node]:
        """Like ``format_prototype``, with the documented types cross-referenced."""
        head = f"(* {name})" if pointer else name
        indent = " " * (len(head) + 2)
        out: list[nodes.Node] = [nodes.Text("typedef ")] if typedef else []
        out += [*self._linked_type(ret or "void"), nodes.Text(f"\n{head} (")]
        for i, arg in enumerate(args or ["void"]):
            if i:
                out.append(nodes.Text(f",\n{indent}"))
            type_, arg_name = split_parameter(arg)
            out += self._linked_type(type_)
            if arg_name:
                out.append(nodes.Text(f" {arg_name}"))
        out.append(nodes.Text(")"))
        return out

    def _owner_ctype(self) -> str:
        """The C type of the type declaring this symbol, even if documented elsewhere."""
        domain = self.env.get_domain("gobject")
        info = domain.type_info.get(self._owner)
        if info is not None and info[2]:
            return info[2]
        config = self.env.config
        return (
            derive_c_name(
                "class",
                self._owner,
                idents=config.gobject_c_identifier_prefixes,
                symbols=config.gobject_c_symbol_prefixes,
                type_prefixes={},
                type_cnames={},
            )
            or ""
        ) if self._owner and config.gobject_derive_c_names else ""

    def _group_members(self, content_node: addnodes.desc_content) -> None:
        """Put the documentation first, then the members under one heading per kind.

        Like the pages of gtk-doc and hotdoc: the type, its documentation, then
        its members, methods, virtual methods, properties and signals.
        """
        kinds = registered_kinds(self.env.config)
        documentation: list[nodes.Node] = []
        trailing: list[nodes.Node] = []
        members: dict[str, list[nodes.Node]] = {}
        pending: list[nodes.Node] = []  # index entries belong to the next object
        for child in content_node.children:
            if isinstance(child, addnodes.index):
                pending.append(child)
                continue
            unit = [*pending, child]
            pending = []
            key = member_key(child.get("domain", ""), child.get("objtype", ""))
            if isinstance(child, addnodes.desc) and (
                child.get("domain") == "gobject" or key in kinds
            ):
                members.setdefault(key, []).extend(unit)
            else:
                (trailing if members else documentation).extend(unit)
        trailing.extend(pending)
        if not members:
            return

        grouped: list[nodes.Node] = []
        for title, objtypes in member_sections(MEMBER_SECTIONS, kinds).items():
            section = [n for t in objtypes for n in members.pop(t, [])]
            if section:
                label = nodes.rubric("", title, classes=["gobject-section"])
                label["ids"].append(make_id(self.env, self.state.document, "gobject-section", f"{self.names[-1]}-{title}"))
                grouped.append(label)
                grouped.extend(section)
        for leftover in members.values():  # kinds without a heading
            grouped.extend(leftover)
        content_node[:] = [*documentation, *grouped, *trailing]

    def transform_content(self, content_node: addnodes.desc_content) -> None:
        """Render the prototype, metadata options and deprecation note above the body."""
        self._annotate_info_fields(content_node)
        self._check_struct_options()
        if self.objtype in CONTAINER_TYPES and self.env.config.gobject_group_members:
            self._group_members(content_node)
        new_nodes: list[nodes.Node] = []
        prototype = self._prototype_node()
        self._boxed = prototype is not None and self.objtype != "property"
        if prototype is not None:
            new_nodes.append(prototype)
        if fields := self._metadata_fields():
            new_nodes.append(_field_list(fields))
        # Types have their members below: keep "Since" in the header block.
        if self.objtype in CONTAINER_TYPES:
            new_nodes.extend(self._closing_nodes())
        content_node[:0] = new_nodes

    def run(self) -> list[nodes.Node]:
        result = super().run()
        for desc in result:
            if not isinstance(desc, addnodes.desc):
                continue
            self._add_classes(desc)
            content = desc.children[-1] if desc.children else None
            if self.objtype not in CONTAINER_TYPES and isinstance(content, addnodes.desc_content):
                # After the parameters and return value added by the info fields.
                content.extend(self._closing_nodes())
        return result

    def _add_classes(self, desc: addnodes.desc) -> None:
        """Semantic classes for the themes, instead of structural selectors."""
        if self._boxed:
            desc["classes"].append("gobject-callable")
        for field in desc.findall(nodes.field):
            body = field[1]
            if len(body) == 1 and isinstance(body[0], nodes.paragraph):
                field[0]["classes"].append("gobject-field-inline")
        for name in desc.findall(addnodes.literal_strong):
            name["classes"].append("gobject-param")

    def _linked_type(self, type_: str) -> list[nodes.Node]:
        """A C type as text where the name of a documented type is a cross-reference."""
        out: list[nodes.Node] = []
        previous = ""
        for word in type_.replace("*", " * ").split():
            if out and not (word == "*" and previous == "*"):
                out.append(nodes.Text(" "))
            previous = word
            if word == "*" or word in C_QUALIFIERS:
                out.append(nodes.Text(word))
                continue
            ref = make_xref(word, "type", self._current_prefix(), soft=True)
            ref[:] = [nodes.Text(word)]
            out.append(ref)
        return out

    def _type_node(self, type_: str) -> nodes.Node:
        """A C type, cross-referenced when it names a single documented type."""
        node = addnodes.desc_sig_keyword_type(type_, type_)
        words = [w for w in type_.replace("*", " ").split() if w not in C_QUALIFIERS]
        if len(words) != 1:
            return node
        ref = make_xref(words[0], "type", self._current_prefix(), soft=True)
        ref[:] = [node]
        return ref

    def _type_refs(self, value: str) -> list[nodes.Node]:
        """Comma separated type names as cross-references (plain text if unknown)."""
        out: list[nodes.Node] = []
        for name in (n.strip() for n in value.split(",") if n.strip()):
            if out:
                out.append(nodes.Text(", "))
            out.append(make_xref(name, "type", self._current_prefix(), soft=True))
        return out

    def _deprecation_node(self) -> addnodes.versionmodified | None:
        """``:deprecated: [version][: note]`` rendered like ``.. deprecated::``."""
        if "deprecated" not in self.options:
            return None
        version, note = split_deprecation(self.options["deprecated"])
        label = versionlabels["deprecated"] % version if version else _("Deprecated")
        inodes, _msgs = self.parse_inline(note, lineno=self.lineno) if note else ([], [])
        if inodes:
            inodes = [nodes.inline(note, "", *inodes, translatable=True)]
        node = addnodes.versionmodified()
        node["type"] = "deprecated"
        node["version"] = version
        node.document = self.state.document
        self.set_source_info(node)
        intro = nodes.inline("", f"{label}: " if note else f"{label}.",
                             classes=["versionmodified", "deprecated"])
        node += nodes.paragraph("", "", intro, *inodes)
        if version:
            self.env.domains.changeset_domain.note_changeset(node)
        return node


def _field_list(fields: list[tuple[str, list[nodes.Node]]]) -> nodes.field_list:
    field_list = nodes.field_list()
    for label, body in fields:
        paragraph = nodes.paragraph("", "", *body)
        field_list += nodes.field("", nodes.field_name("", label), nodes.field_body("", paragraph))
    return field_list


class GObjectNamespace(SphinxDirective):
    """Set the current namespace (flat, like a GIR namespace such as ``Gtk``)."""

    has_content = False
    required_arguments = 1
    final_argument_whitespace = True

    def run(self) -> list[nodes.Node]:
        name = self.arguments[0].strip()
        stack = self.env.ref_context.setdefault(SCOPE_KEY, [])
        stack[:] = [] if name in ("NULL", "0") else [name]
        return []


def _directive(
    objtype: str, *, args: bool = False, prefix: str = ""
) -> type[GObjectObject]:
    return type(
        f"GObject{objtype.title()}",
        (GObjectObject,),
        {"has_arguments": args, "prefix_text": prefix},
    )


class GObjectXRefRole(XRefRole):
    def process_link(
        self,
        env: BuildEnvironment,
        refnode: Element,
        has_explicit_title: bool,
        title: str,
        target: str,
    ) -> tuple[str, str]:
        scope = env.ref_context.get(SCOPE_KEY, [])
        refnode["gobject:scope"] = scope[-1] if scope else ""
        if not has_explicit_title:
            title = title.lstrip("#%.")
            if title.startswith("~"):
                title = normalize_c_name(title[1:]).rpartition(".")[-1]
        return title, normalize_target(target)


# role name -> object types it may resolve to
ROLES: dict[str, tuple[str, ...]] = {
    "class": ("class",),
    "iface": ("interface",),
    "struct": ("struct",),
    "boxed": ("boxed",),
    "enum": ("enum",),
    "flags": ("flags",),
    "error": ("error",),
    "type": (*CONTAINER_TYPES, "callback"),
    "callback": ("callback",),
    "ctor": ("constructor",),
    "meth": ("method",),
    "cmeth": ("classmethod",),
    "vfunc": ("virtualmethod",),
    "func": ("function",),
    "callable": ("constructor", "method", "classmethod", "virtualmethod", "function"),
    "signal": ("signal",),
    "prop": ("property",),
    "field": ("field",),
    "member": ("member",),
    "const": ("constant",),
}


class GObjectDomain(Domain):
    name = "gobject"
    label = "GObject"

    object_types: ClassVar = {
        "class": ObjType(_("class"), "class", "type", "obj"),
        "interface": ObjType(_("interface"), "iface", "type", "obj"),
        "struct": ObjType(_("struct"), "struct", "type", "obj"),
        "boxed": ObjType(_("boxed"), "boxed", "type", "obj"),
        "enum": ObjType(_("enum"), "enum", "type", "obj"),
        "flags": ObjType(_("flags"), "flags", "type", "obj"),
        "error": ObjType(_("error domain"), "error", "type", "obj"),
        "callback": ObjType(_("callback"), "callback", "type", "obj"),
        "constructor": ObjType(_("constructor"), "ctor", "callable", "obj"),
        "method": ObjType(_("method"), "meth", "callable", "obj"),
        "classmethod": ObjType(_("class method"), "cmeth", "callable", "obj"),
        "virtualmethod": ObjType(_("virtual method"), "vfunc", "callable", "obj"),
        "function": ObjType(_("function"), "func", "callable", "obj"),
        "signal": ObjType(_("signal"), "signal", "obj"),
        "property": ObjType(_("property"), "prop", "obj"),
        "field": ObjType(_("field"), "field", "obj"),
        "member": ObjType(_("member"), "member", "obj"),
        "constant": ObjType(_("constant"), "const", "obj"),
    }

    directives: ClassVar = {
        "class": _directive("class"),
        "interface": _directive("interface"),
        "struct": _directive("struct"),
        "boxed": _directive("boxed"),
        "enum": _directive("enum"),
        "flags": _directive("flags"),
        "error": _directive("error"),
        "callback": _directive("callback", args=True),
        "constructor": _directive("constructor", args=True),
        "method": _directive("method", args=True),
        "classmethod": _directive("classmethod", args=True),
        "virtualmethod": _directive("virtualmethod", args=True),
        "function": _directive("function", args=True),
        "signal": _directive("signal", args=True),
        "property": _directive("property"),
        "field": _directive("field"),
        "member": _directive("member"),
        "constant": _directive("constant"),
        "namespace": GObjectNamespace,
    }

    roles: ClassVar = {
        **{role: GObjectXRefRole() for role in ROLES},
        "obj": GObjectXRefRole(),
    }

    initial_data: ClassVar = {"objects": {}, "cnames": {}, "type_info": {}}
    data_version = 3

    @property
    def objects(self) -> dict[tuple[str, str], tuple[str, str]]:
        """(objtype, fullname) -> (docname, node_id)"""
        return self.data.setdefault("objects", {})

    @property
    def cnames(self) -> dict[tuple[str, str], tuple[str, str, str]]:
        """(objtype, C identifier) -> (fullname, docname, node_id)"""
        return self.data.setdefault("cnames", {})

    @property
    def type_info(self) -> dict[str, tuple[str, str, str, str]]:
        """type full name -> (docname, symbol prefix, C type name, kind)"""
        return self.data.setdefault("type_info", {})

    def clear_doc(self, docname: str) -> None:
        for key in [k for k, v in self.type_info.items() if v[0] == docname]:
            del self.type_info[key]
        for key in [k for k, v in self.objects.items() if v[0] == docname]:
            del self.objects[key]
        for key in [k for k, v in self.cnames.items() if v[1] == docname]:
            del self.cnames[key]

    def merge_domaindata(self, docnames: set[str], otherdata: dict[str, Any]) -> None:
        for key, (docname, node_id) in otherdata["objects"].items():
            if docname in docnames:
                self.objects[key] = (docname, node_id)
        for key, info in otherdata.get("type_info", {}).items():
            if info[0] in docnames:
                self.type_info[key] = info
        for key, (name, docname, node_id) in otherdata.get("cnames", {}).items():
            if docname in docnames:
                self.cnames[key] = (name, docname, node_id)

    def _find(
        self, types: tuple[str, ...], target: str, scope: str
    ) -> list[tuple[str, str, tuple[str, str]]]:
        """Return (objtype, fullname, location) matches; innermost scope wins."""
        candidates = []
        parts = scope.split(".") if scope else []
        while parts:
            candidates.append(".".join(parts) + "." + target)
            parts.pop()
        candidates.append(target)
        for cand in candidates:
            found = [
                (t, cand, self.objects[(t, cand)])
                for t in types
                if (t, cand) in self.objects
            ]
            if found:
                return found
        # Fall back to C identifiers (e.g. ``gtk_button_set_label``, ``GtkButton``).
        return [
            (t, self.cnames[(t, target)][0], self.cnames[(t, target)][1:])
            for t in types
            if (t, target) in self.cnames
        ]

    def role_types(self, role: str) -> tuple[str, ...]:
        """The object types a role may resolve to; all of the domain by default."""
        return (ROLES.get(role) if self.name == "gobject" else None) or tuple(self.object_types)

    def resolve_xref(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        typ: str,
        target: str,
        node: pending_xref,
        contnode: Element,
    ) -> Element | None:
        types = self.role_types(typ)
        scope = node.get("gobject:scope", "")
        found = self._find(types, target, scope)
        if not found:
            # Soft references (parents, field types...) may point to types of
            # another project, left to intersphinx; see ``soft_fallback``.
            return None
        _t, name, (docname, node_id) = found[0]
        return make_refnode(builder, fromdocname, docname, node_id, contnode, name)

    def resolve_any_xref(
        self,
        env: BuildEnvironment,
        fromdocname: str,
        builder: Builder,
        target: str,
        node: pending_xref,
        contnode: Element,
    ) -> list[tuple[str, Element]]:
        scope = node.get("gobject:scope", "")
        found = self._find(tuple(self.object_types), target, scope)
        return [
            (
                f"gobject:{self.role_for_objtype(t)}",
                make_refnode(builder, fromdocname, docname, node_id, contnode, name),
            )
            for t, name, (docname, node_id) in found
        ]

    def get_objects(self) -> Iterator[tuple[str, str, str, str, str, int]]:
        for (objtype, name), (docname, node_id) in self.objects.items():
            yield name, name, objtype, docname, node_id, 1
        for (objtype, c_name), (_n, docname, node_id) in self.cnames.items():
            yield c_name, c_name, objtype, docname, node_id, 1

    def get_full_qualified_name(self, node: Element) -> str | None:
        return node.get("fullname") or None
