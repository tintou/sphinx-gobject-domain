from pathlib import Path

import pytest
from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx

ROOT = Path(__file__).parent / "roots" / "test-basic"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    warnings = (out / "warn.txt").open("w")
    app = Sphinx(
        str(ROOT), str(ROOT), str(out / "html"), str(out / "doctrees"),
        "html", status=None, warning=warnings, freshenv=True,
    )
    app.build()
    warnings.close()
    return app, (out / "warn.txt").read_text(), (out / "html" / "index.html").read_text()


def test_objects_registered(built):
    app, _warn, _html = built
    objs = app.env.get_domain("gobject").objects
    for key in [
        ("class", "Gtk.Button"),
        ("constructor", "Gtk.Button.new"),
        ("method", "Gtk.Button.set_label"),
        ("function", "Gtk.Button.get_default_style"),
        ("virtualmethod", "Gtk.Button.clicked"),
        ("signal", "Gtk.Button.activate"),
        ("property", "Gtk.Button.label"),
        ("function", "Gtk.init"),
        ("method", "Other.run"),
    ]:
        assert key in objs


def test_symbols_in_toc(built):
    app, _warn, _html = built
    toc = app.env.tocs["index"].astext()
    for entry in ("Button", "set_label()", "get_default_style()", "activate"):
        assert entry in toc


def test_same_name_distinct_kinds(built):
    app, _w, _h = built
    objs = app.env.get_domain("gobject").objects
    assert ("method", "Gtk.Button.clicked") not in objs
    assert ("virtualmethod", "Gtk.Button.clicked") in objs


def test_only_missing_ref_warns(built):
    _app, warn, _html = built
    assert "Gtk.Missing.nothing" in warn
    assert warn.count("WARNING") == 1


def test_scoped_and_any_refs(built):
    _app, _warn, html = built
    assert 'href="#gobject-method-Other.run"' in html
    assert 'href="#gobject-signal-Gtk.Button.activate"' in html


def test_c_names(built):
    app, _warn, html = built
    cn = app.env.get_domain("gobject").cnames
    assert cn[("method", "gtk_button_set_label")][0] == "Gtk.Button.set_label"
    assert cn[("class", "GtkButton")][0] == "Gtk.Button"
    assert 'href="#gobject-method-Gtk.Button.set_label"' in html
    assert "<code" in html and "gtk_button_set_label" in html


def test_c_style_signature_and_fields(built):
    _app, _warn, html = built
    assert "Parameters" in html and "Returns" in html
    # a function is a signature named after its C symbol, the prototype is in the body
    assert '<dt class="sig sig-object gobject" id="gobject-method-Gtk.Button.set_label">' in html
    # semantic classes for the themes
    assert '<dl class="gobject method gobject-callable">' in html
    assert "gobject-field-inline" in html and '<strong class="gobject-param">' in html


def test_out_of_line_members_and_namespaces(tmp_path):
    root = ROOT.parent / "test-scopes"
    warn = (tmp_path / "w.txt").open("w")
    app = Sphinx(str(root), str(root), str(tmp_path / "o"), str(tmp_path / "d"),
                 "html", status=None, warning=warn, freshenv=True)
    app.build()
    warn.close()
    objs = app.env.get_domain("gobject").objects
    for key in [
        ("class", "Gtk.Button"),
        ("method", "Gtk.Button.set_label"),
        ("signal", "Gtk.Button.clicked"),
        ("property", "Gtk.Button.label"),
        ("function", "Global.init"),
        ("method", "Gtk.Button.refresh"),
    ]:
        assert key in objs, key
    # Building a second app in-process re-registers nodes; ignore that noise.
    lines = [ln for ln in (tmp_path / "w.txt").read_text().splitlines()
             if "WARNING" in ln and "while setting up extension" not in ln]
    assert lines == []


def test_parse_annotations():
    from sphinx_gobject_domain.annotations import Annotation, parse_annotations

    anns, rest, problems = parse_annotations(
        "(element-type GSList(Obj)) (not nullable) (out caller-allocates): the text"
    )
    assert anns == [
        Annotation("element-type", "GSList(Obj)"),
        Annotation("not nullable"),
        Annotation("out", "caller-allocates"),
    ]
    assert rest == "the text" and problems == []
    _a, _r, problems = parse_annotations("(transfer bogus) (nope) (allow-none)")
    assert len(problems) == 3


def test_annotations_build(tmp_path):
    root = ROOT.parent / "test-annotations"
    warn = (tmp_path / "w.txt").open("w")
    app = Sphinx(str(root), str(root), str(tmp_path / "o"), str(tmp_path / "d"),
                 "html", status=None, warning=warn, freshenv=True)
    app.build()
    warn.close()
    html = (tmp_path / "o" / "index.html").read_text()
    warnings = [ln for ln in (tmp_path / "w.txt").read_text().splitlines()
                if "WARNING" in ln and "while setting up extension" not in ln]
    assert len(warnings) == 2
    assert any("unknown annotation 'frobnicate'" in w for w in warnings)
    assert any("invalid transfer mode 'sideways'" in w for w in warnings)
    assert '(transfer none)' in html and "(nullable)" in html
    assert 'title="NULL is a valid value."' in html
    # symbol arguments are cross-referenced
    assert 'href="#gobject-method-Gtk.Button.set_label"' in html
    # types of element-type are resolved
    assert 'href="#gobject-class-Gtk.Widget"' in html
    # the property has getter and setter fields
    assert "Getter" in html and "Setter" in html
    assert 'href="#gobject-method-Gtk.Button.get_children"' in html


def test_derive_c_names():
    from sphinx_gobject_domain.cnames import derive_c_name, to_snake

    kw = dict(idents={}, symbols={}, type_prefixes={}, type_cnames={}, type_kinds={})
    d = lambda t, n, **o: derive_c_name(t, n, **{**kw, **o})  # noqa: E731
    assert to_snake("HTMLView") == "html_view" and to_snake("TextView") == "text_view"
    assert d("class", "Gtk.Button") == "GtkButton"
    assert d("method", "Gtk.Button.set_label") == "gtk_button_set_label"
    assert d("constructor", "Gtk.TextView.new") == "gtk_text_view_new"
    assert d("function", "Gtk.init") == "gtk_init"
    assert d("function", "Gtk.Button.get_default_style") == "gtk_button_get_default_style"
    assert d("function", "Button.f", type_cnames={"Button": "Button"}) == "button_f"
    assert d("signal", "Gtk.Button.clicked") == "GtkButton::clicked"
    assert d("property", "Gtk.Button.label") == "GtkButton:label"
    assert d("virtualmethod", "Gtk.Button.clicked") == "GtkButtonClass.clicked"
    assert d("member", "Gtk.Orientation.horizontal") == "GTK_ORIENTATION_HORIZONTAL"
    assert d("constant", "Gtk.PRIORITY") == "GTK_PRIORITY"
    assert d("method", "Gtk.HBox.pack", type_prefixes={"Gtk.HBox": "gtk_hbox"}) == "gtk_hbox_pack"
    assert d("class", "GLib.Variant", idents={"GLib": "G"}) == "GVariant"
    assert d("function", "GLib.free", symbols={"GLib": "g"}) == "g_free"
    assert d("class", "GObject.Object") == "GObjectObject"  # no prefix given here
    assert d("field", "Gtk.Button.x") is None


def test_derived_c_names_registered_and_resolved(tmp_path):
    root = ROOT.parent / "test-annotations"
    warn = (tmp_path / "w.txt").open("w")
    app = Sphinx(str(root), str(root), str(tmp_path / "o"), str(tmp_path / "d"),
                 "html", status=None, warning=warn, freshenv=True)
    app.build()
    cn = app.env.get_domain("gobject").cnames
    assert cn[("class", "GtkButton")][0] == "Gtk.Button"
    assert cn[("method", "gtk_button_get_children")][0] == "Gtk.Button.get_children"
    assert cn[("property", "GtkButton.label")][0] == "Gtk.Button.label"
    # explicit :c-name: wins over the deduced one
    assert cn[("method", "gtk_button_set_label")][0] == "Gtk.Button.set_label"
    assert ("method", "gtk_button_bad") not in cn  # opted out with :no-c-name:


def test_declarations(tmp_path):
    root = ROOT.parent / "test-decls"
    warn = tmp_path / "w.txt"
    app = Sphinx(str(root), str(root), str(tmp_path / "o"), str(tmp_path / "d"),
                 "html", status=None, warning=warn.open("w"), freshenv=True)
    app.build()
    objs = app.env.get_domain("gobject").objects
    # function pointer fields are named after the pointer, not the return type
    assert ("field", "GES.Timeline.commited") in objs
    assert ("constant", "GES.Timeline.GES_TIMELINE_LAYER") in objs
    assert ("method", "GES.Timeline.get_cb") in objs  # returns a function pointer
    html = (tmp_path / "o" / "index.html").read_text()
    assert "(*" in html and "#define" in html
    assert "Deprecated since version 1.18" in html
    assert "Class structure" in html and "Instance structure" in html
    assert 'href="#gobject-struct-GES.TimelineClass"' in html
    assert "Final" in html
    assert ("error", "GES.TimelineError") in objs
    assert "ges_timeline_error_quark" in html and "ges-timeline-error-quark" in html
    assert ("member", "GES_TIMELINE_ERROR_INVALID_FRAME") in app.env.get_domain("gobject").cnames
    assert ("member", "GES.TimelineError.INVALID_FRAME") in objs  # the value is not part of the name
    assert '<span class="m"><span class="pre">3</span></span>' in html
    blocks = [b.astext() for b in app.env.get_doctree("index").findall(nodes.literal_block)]
    assert "GESLayer *\nges_timeline_append (GESTimeline * self,\n" in blocks[0]
    assert "const gchar * name,\n" in blocks[0] and blocks[0].endswith("gint size)")
    # the C name is never shown as a field
    labels = {
        d[0]["fullname"]: [f.astext() for f in d.findall(nodes.field_name)]
        for d in app.env.get_doctree("index").findall(addnodes.desc)
    }
    assert "C name" not in labels["GES.Timeline.append"]
    assert "C name" not in labels["GES.Timeline.commit"]
    # documentation first, then the members grouped by kind
    timeline = next(iter(app.env.get_doctree("index").findall(addnodes.desc_content)))
    kinds = [
        n.astext() if isinstance(n, nodes.rubric) else n.__class__.__name__
        for n in timeline.children
        if isinstance(n, (nodes.rubric, nodes.paragraph))
    ]
    assert kinds[0] == "paragraph"
    assert [k for k in kinds if k != "paragraph"] == [
        "Members", "Methods", "Virtual methods", "Constants",
    ]
    assert blocks[1].startswith("void\n(* commit) (GESTimeline * other)")
    # member types are linked when they name a documented type
    field = html.split('id="gobject-field-GES.TimelineClass.timeline"')[1].split("</dt>")[0]
    assert 'href="#gobject-class-GES.Timeline"' in field
    # the type of a property snippet is linked too
    snippet = html.split("“owner”")[1].split("</code>")[0]
    assert 'href="#gobject-class-GES.Timeline"' in snippet and snippet.endswith("*</span>")
    # names starting with the namespace are absolute; the owner need not be documented
    assert ("class", "Gst.Bin") in objs and ("method", "Gst.Element.link") in objs
    assert any(b.startswith("void\ngst_element_link (GstElement * self,") for b in blocks)
    # the types of a prototype are linked too
    proto = html.split('<div class="gobject-prototype highlight notranslate docutils container">')[1].split("</pre>")[0]
    assert 'href="#gobject-class-GES.Timeline"' in proto
    # a callback is a typedef of a function pointer named like a type
    assert ("callback", "Gst.TimelineFunc") in objs
    # declared in a type, a callback is still named after the namespace; it has its section
    assert app.env.get_domain("gobject").cnames[("callback", "GESClipFunc")][0] == "GES.Clip.ClipFunc"
    # a callback is a type: prototypes link it
    assert html.count('href="#gobject-callback-Gst.TimelineFunc"') >= 2
    assert ">Callbacks</h" in html or ">Callbacks</p>" in html
    assert 'typedef <a class="reference internal" href="#gobject-class-GES.Timeline"' in html
    assert any(b.startswith("typedef GESTimeline *\n(* GstTimelineFunc) (GESTimeline * timeline,") for b in blocks)
    assert "Gst.Bin" in html  # unknown parents stay plain text, without warning
    assert [l for l in warn.read_text().splitlines() if "WARNING" in l and "setting up" not in l] == []


def test_soft_references_resolve_through_intersphinx(tmp_path):
    def build(name, conf, source):
        src = tmp_path / name
        src.mkdir()
        (src / "conf.py").write_text(conf)
        (src / "index.rst").write_text(source)
        warn = (tmp_path / f"{name}.txt").open("w")
        app = Sphinx(str(src), str(src), str(src / "out"), str(src / "doctrees"),
                     "html", status=None, warning=warn, freshenv=True)
        app.build()
        warn.close()
        return src / "out", [
            ln for ln in (tmp_path / f"{name}.txt").read_text().splitlines()
            if "WARNING" in ln and "setting up" not in ln
        ]

    other, _ = build("other", 'extensions = ["sphinx_gobject_domain"]\n',
                     "O\n=\n\n.. gobject:class:: Gtk.Widget\n")
    conf = (
        'extensions = ["sphinx_gobject_domain", "sphinx.ext.intersphinx"]\n'
        f'intersphinx_mapping = {{"gtk": ("https://gtk.example/", {str(other / "objects.inv")!r})}}\n'
        "nitpicky = True\n"
    )
    out, warnings = build(
        "mine", conf,
        "M\n=\n\n.. gobject:struct:: Demo.Button\n   :parent: GtkWidget\n\n"
        "   .. gobject:field:: GtkWidget parent_instance\n"
        "   .. gobject:field:: GtkUnknown other\n",
    )
    html = (out / "index.html").read_text()
    assert html.count('href="https://gtk.example/index.html#gobject-class-Gtk.Widget"') == 2
    assert "GtkUnknown" in html and warnings == []


def test_member_kinds_of_other_extensions(tmp_path):
    root = ROOT.parent / "test-kinds"
    warn = tmp_path / "w.txt"
    app = Sphinx(str(root), str(root), str(tmp_path / "o"), str(tmp_path / "d"),
                 "html", status=None, warning=warn.open("w"), freshenv=True)
    app.build()
    html = (tmp_path / "o" / "index.html").read_text()
    gst = app.env.get_domain("gst")
    assert ("padtemplate", "Gst.Bin.src_%u") in gst.objects
    assert ("padtemplate", "GST_BIN_SRC") in gst.cnames
    assert ("padtemplate", "Gst.Bin.src_%u") not in app.env.get_domain("gobject").objects
    # the section follows the signals, once, and only on the type having pad templates
    assert html.count("Pad Templates") == 1
    toc = app.env.tocs["index"].astext()
    assert toc.index("Pad Templates") < toc.index("src_%u")
    assert html.index("Signals") < html.index("Pad Templates")
    assert "Direction" in html and "sometimes" in html
    # the role of the extension resolves
    assert html.count('href="#gst-padtemplate-Gst.Bin.src_-u"') == 2
    assert [l for l in warn.read_text().splitlines() if "WARNING" in l and "setting up" not in l] == []
