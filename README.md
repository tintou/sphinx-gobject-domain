# sphinx-gobject-domain

A Sphinx domain (`gobject`) for documenting GObject APIs.

```python
# conf.py
extensions = ["sphinx_gobject_domain"]
```

## Directives

Containers (open a naming scope): `class`, `interface`, `struct`, `boxed`, `enum`, `flags`, `error`.
Callback types (typedefs of function pointers): `callback`.
Members: `constructor`, `method`, `classmethod`, `virtualmethod`, `function`, `signal`,
`property`, `field`, `member`, `constant`.

```rst
.. gobject:class:: Gtk.Button
   :parent: Gtk.Widget
   :implements: Gtk.Actionable

   .. gobject:constructor:: GtkButton *new(const char *label)
   .. gobject:method:: void set_label(GtkButton *self, const char *label)
   .. gobject:function:: const char *get_default_style()
   .. gobject:virtualmethod:: void clicked(GtkButton *self)
   .. gobject:signal:: void activate(gpointer user_data)
      :flags: action
   .. gobject:property:: label
      :type: gchar *
      :flags: readable, writable
      :default: NULL
```

Members nested inside a container are named `Container.member`. Options:
`:parent:`, `:implements:`, `:type:`, `:flags:`, `:default:`, `:since:`,
`:deprecated:`, plus the standard `:no-index:`, `:no-index-entry:`,
`:no-contents-entry:`.

## gtk-doc style names and scopes

Separators follow gtk-doc: `Type::signal`, `Type:property`, `Type.method`. GObject
namespaces are flat, so `gobject:namespace:: Gtk` sets one namespace (`NULL` resets it).
Names are relative to the current scope (the namespace, or the enclosing container), so
members can be declared anywhere by qualifying them with their owner:

```rst
.. gobject:namespace:: Gtk

.. gobject:class:: Button

.. gobject:method:: Button.set_label(const char *label)
.. gobject:signal:: Button::clicked()
.. gobject:property:: Button:label
   :type: gchar *
```

Roles accept gtk-doc spellings and resolve relative to the current scope first:
`` :gobject:signal:`Gtk.Button::clicked` ``, `` :gobject:prop:`Gtk.Button:label` ``,
`` :gobject:class:`#GtkButton` `` and `` :gobject:meth:`gtk_button_set_label()` `` (a
`#`/`%` prefix and trailing `()` are ignored).

## Annotations

GObject-Introspection annotations go at the start of `:param:`/`:retval:`/`:returns:`
bodies, or in the `:annotations:` option for the object itself; they are validated and
rendered with tooltips:

```rst
.. gobject:method:: void set_label(DemoButton *self, const char *label)
   :annotations: (set-property label)

   :param label: (nullable) (transfer none): the new label
```

See the full documentation in `docs/` (build it with `python -m sphinx docs docs/_build/html`).

## C-style signatures and fields

Signatures follow the C domain: `[return type] name(type name, ...)`, e.g.
`const char *get_label(GtkButton *button)`. Descriptions support the C domain's info fields: `:param name:`,
`:param Type name:`, `:type name:`, `:retval:`, `:returns:` and `:rtype:`. For properties
and fields, `:type:` is rendered before the name.

## C namespace

If `:c-name:` is not given, the C name is deduced from GObject conventions:
`Gtk.Button` → `GtkButton`, `Gtk.Button.set_label` → `gtk_button_set_label`,
`Gtk.init` → `gtk_init`, signals `GtkButton::clicked`, properties `GtkButton:label`.
`gobject_c_identifier_prefixes` defaults to `G` for `GLib`, `GObject` and `Gio`, and
`gobject_c_symbol_prefixes` to `g` (`GLib.Variant` → `GVariant`,
`GLib.free` → `g_free`). Use `:c-name:`, `:no-c-name:` or `:c-symbol-prefix:` to override, or the config values
`gobject_derive_c_names`, `gobject_c_identifier_prefixes` and `gobject_c_symbol_prefixes`.


Every directive accepts `:c-name:` with the C identifier (`GtkButton`,
`gtk_button_set_label`, ...). It is indexed, listed in the
inventory, and resolvable from any gobject role:

```rst
.. gobject:method:: void set_label(GtkButton *self, const char *label)
   :c-name: gtk_button_set_label

See :gobject:meth:`gtk_button_set_label` or :gobject:class:`GtkButton`.
```

## Extending

Other extensions can add kinds of members, such as pad templates, with
`register_member_kind(app, "domain:objtype", section)`; see the documentation.

## Roles

`:gobject:class:`, `iface`, `struct`, `boxed`, `enum`, `flags`, `error`, `callback`, `type`, `ctor`, `meth`,
`cmeth`, `vfunc`, `func`, `callable`, `signal`, `prop`, `field`, `member`, `const`, `obj`.
Targets resolve relative to the enclosing class first, then absolutely; `:any:` works too.
Methods, virtual methods, signals and properties of the same name don't collide.

## Meson

The extension can be used as a Meson subproject (`subprojects/sphinx-gobject-domain.wrap`
or a copy of the sources):

```meson
gobject_domain = dependency(
  'sphinx-gobject-domain',
  fallback: ['sphinx-gobject-domain', 'sphinx_gobject_domain_dep'],
)

sphinx_env = environment()
sphinx_env.prepend('PYTHONPATH', gobject_domain.get_variable('path'))

custom_target(
  'docs',
  command: [find_program('sphinx-build'), '-b', 'html', meson.current_source_dir() / 'docs', '@OUTPUT@'],
  env: sphinx_env,
  output: 'html',
  build_by_default: false,
)
```

Then add `sphinx_gobject_domain` to `extensions` in `conf.py`. As a subproject the package
is not installed; as the main project `meson install` installs it for the Python found
by Meson. The `tests` and `docs` feature options run pytest (`meson test`) and build
this documentation (`ninja html`).

## Tests

`python3 -m pytest`
