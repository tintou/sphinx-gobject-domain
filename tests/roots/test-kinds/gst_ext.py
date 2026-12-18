"""A tiny extension adding pad templates to the types, like an extension of GStreamer."""

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.domains import ObjType
from sphinx.locale import _

from sphinx_gobject_domain import GObjectDomain, GObjectObject, register_member_kind
from sphinx_gobject_domain.domain import GObjectXRefRole


class PadTemplate(GObjectObject):
    option_spec = {
        **GObjectObject.option_spec,
        "direction": directives.unchanged,
        "presence": directives.unchanged,
    }

    def kind_prototype(self):
        return nodes.paragraph("", "", nodes.literal("", f"“{self._parsed.name}”"))

    def kind_heading(self):
        return self._parsed.name

    def kind_fields(self):
        fields = []
        for option, label in (("direction", _("Direction")), ("presence", _("Presence"))):
            if self.options.get(option):
                fields.append((label, [nodes.Text(self.options[option])]))
        return fields


class GstDomain(GObjectDomain):
    name = "gst"
    label = "GStreamer"
    object_types = {"padtemplate": ObjType(_("pad template"), "padtemplate", "obj")}
    directives = {"padtemplate": PadTemplate}
    roles = {"padtemplate": GObjectXRefRole()}


def setup(app):
    app.setup_extension("sphinx_gobject_domain")
    app.add_domain(GstDomain)
    register_member_kind(app, "gst:padtemplate", _("Pad Templates"), after="Signals")
    return {"parallel_read_safe": True}
