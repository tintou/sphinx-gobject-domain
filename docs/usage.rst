.. _gobject-domain:

The GObject Domain
==================

The GObject domain (name **gobject**) provides directives and roles to document
APIs built on GObject. Its naming conventions follow `gtk-doc`, its signatures
follow the C domain and its annotations follow GObject-Introspection.

.. contents::
   :local:
   :depth: 2

Basic Concepts
--------------

Namespaces
^^^^^^^^^^

GObject namespaces are *flat*: a namespace such as ``Gtk`` contains types, and types
contain members. There are no nested namespaces. Every object is identified by a
dotted *full name*: ``Gtk.Button`` for a type, ``Gtk.Button.set_label`` for a method,
``Gtk.Button.clicked`` for a signal.

Names and separators
^^^^^^^^^^^^^^^^^^^^

When declaring or referencing an object, the owner and the member are separated like
in gtk-doc. The separator is accepted wherever a name is, and is normalised to the
full name:

==========  ===================  ===========================================
Kind        Separator            Example
==========  ===================  ===========================================
signal                                        ``::``               ``Gtk.Button::clicked``
property                                      ``:``                ``Gtk.Button:label``
others      ``.`` (or ``::``)    ``Gtk.Button.set_label``
==========  ===================  ===========================================

Each kind has its own identity, so a method, a virtual method, a signal and a
property can share the same name without clashing (``Gtk.Widget.show`` and
``Gtk.Widget::show``).

Scopes and out-of-line declarations
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

As in the C++ domain, a declared name is relative to the *current scope*. The scope is
the enclosing container directive, or the namespace set with
:rst:dir:`gobject:namespace`. Consequently members need not be written inside the
body of their type: they can be declared anywhere (another section, another file) by
qualifying them with their owner.

.. code-block:: rst

   .. gobject:namespace:: Demo

   .. gobject:class:: Window

   Somewhere else:

   .. gobject:method:: Window.present()
   .. gobject:signal:: Window::closed()
   .. gobject:property:: Window:title
      :type: gchar *

   .. gobject:namespace:: NULL

Cross-references are resolved relative to the current scope first, then by their full
name, then by C name (see :ref:`gobject-c-names`).

.. _gobject-signatures:

Signatures
^^^^^^^^^^

Signatures use the C domain syntax, ``[return type] name(parameters)``. Parameters are
written as in C (``type name``, ``type *name``, ``void`` or ``...``)::

   const char *get_label(DemoButton *self)
   void set_label(DemoButton *self, const char *label)

Parameter types that name a documented type are cross-referenced. Data-like objects
(properties, fields, constants) take their type from the ``:type:``
option, which is rendered before the name.

Directives
----------

Containers
^^^^^^^^^^

Containers declare a type and open a new scope for the members in their body.

.. rst:directive:: .. gobject:class:: name
                   .. gobject:interface:: name
                   .. gobject:struct:: name
                   .. gobject:boxed:: name
                   .. gobject:enum:: name
                   .. gobject:flags:: name
                   .. gobject:error:: name

   Describe a GObject class, interface, plain struct, boxed type, enumeration, flags
   type or GLib error domain. ``name`` is the full name of the type, relative to the current namespace.

   .. rst:directive:option:: parent: type
      :type: text

      The parent class, displayed after the name and in the field list.

   .. rst:directive:option:: quark: function
      :type: text

      The ``GQuark`` function of an error domain. By default it is deduced from the
      type, ``GFileError`` giving ``g_file_error_quark``.

   .. rst:directive:option:: domain: string
      :type: text

      The error domain string of an error domain. By default it is the quark function
      with dashes, ``g-file-error-quark``. The error codes are declared with
      ``gobject:member`` in the body, like the members of an enumeration.

   .. rst:directive:option:: final

      Mark a class as final, that is not derivable (``G_DECLARE_FINAL_TYPE``). A
      "Final" field is then shown.

   .. rst:directive:option:: implements: types
      :type: text

      The interfaces implemented by a class.

Members
^^^^^^^

.. rst:directive:: .. gobject:constructor:: [return type] name(parameters)

   Describe a constructor (``new``-like function creating an instance).

.. rst:directive:: .. gobject:method:: [return type] name(parameters)

   Describe an instance method.

.. rst:directive:: .. gobject:classmethod:: [return type] name(parameters)

   Describe a class method (a function operating on the class structure rather than on
   an instance).

.. rst:directive:: .. gobject:virtualmethod:: [return type] name(parameters)

   Describe a virtual method, i.e. a slot of the class structure that subclasses can
   override.

.. rst:directive:: .. gobject:function:: [return type] name(parameters)

   Describe a function that does not belong to a type.

.. rst:directive:: .. gobject:callback:: [return type] Name(parameters)

   Describe a callback type, i.e. a typedef of a function pointer such as
   ``GtkTickCallback``. Its C name is deduced like the one of a type, and it is shown as
   ``typedef <return type> (*GtkTickCallback) (parameters)``. It has no members, so it
   does not open a scope; the info fields of a function apply to it.

.. rst:directive:: .. gobject:signal:: Type::name(parameters)

   Describe a signal. Parameters are those of the signal handler without the instance
   and user data.

.. rst:directive:: .. gobject:property:: Type:name

   Describe a property. Use ``:type:``, ``:flags:`` and
   ``:default:`` to describe it, and ``:getter:`` and ``:setter:`` to name the methods
   that read and write it (cross-referenced).

.. rst:directive:: .. gobject:field:: name
                   .. gobject:member:: name
                   .. gobject:constant:: name

   Describe a struct field, an enumeration or flags member, or a constant.

   A field is shown as ``name (type)`` and a member as ``NAME = value``, followed
   by its description, like the member lists of gtk-doc pages. The type of a field is
   cross-referenced when it names a documented type (by name or C name).
   Like ``:parent:`` and ``:implements:``, a type that is not documented here is
   resolved through intersphinx when another project documents it (a C name such as
   ``GtkWidget`` works too), and is shown as plain text otherwise.

   A member or a constant may have a value, ``.. gobject:member:: EXIST = 3`` or
   ``.. gobject:member:: FLAG_C = 1 << 2``, shown after the name in parentheses, ``DEMO_FLAG_C (1 << 2)``.

   A field may be a function pointer, ``void (*commited)(GESTimeline *timeline)``,
   and a constant with arguments is shown as a macro: ``GES_LAYER_PRIORITY(obj)``
   renders as ``#define GES_LAYER_PRIORITY(obj)``.

Namespace
^^^^^^^^^

.. rst:directive:: .. gobject:namespace:: name

   Set the namespace used to resolve the names of the following directives, and the
   scope of roles. Use ``NULL`` to reset it. The namespace is flat; there is no
   ``push``/``pop`` as in the C++ domain.

Options
^^^^^^^

These options are accepted by every directive of the domain that describes an object.

``:type: type``
   Type of a property, field or constant.

``:c-name: identifier``, ``:no-c-name:``, ``:c-symbol-prefix: prefix``
   Set or disable the C identifier of the object, or the symbol prefix of a type. By
   default it is deduced from GObject conventions, see :ref:`gobject-c-names`.

``:annotations: annotations``
   A list of GObject-Introspection annotations applying to the object itself. See
   :ref:`gobject-annotations`.

``:flags: flags``
   Flags of a property (``readable, writable``) or of a signal (``run-last``).

``:default: value``
   Default value of a property.

``:since: version``
   Version in which the object was introduced.

``:deprecated: [version][: note]``
   Mark the object as deprecated. The optional version and note are rendered like
   the ``deprecated`` directive of Sphinx, for example
   ``:deprecated: 1.18: Use gtk_foo() instead.``

``:class-struct: name``, ``:instance-struct: name``
   Link a class or interface to its class structure (``GESTimelineClass``), or a
   structure to its instance type. Names are resolved like in the roles.

``:no-index:``, ``:no-index-entry:``, ``:no-contents-entry:``
   The standard Sphinx options: do not index the object, do not add an index entry,
   do not add the object to the table of contents.

Layout of a type
----------------

By default a type is rendered like the pages of gtk-doc and hotdoc: the type, its
metadata (parent, interfaces), its documentation, then its members grouped
under a heading per kind: *Members* (fields and enumeration members), *Constructors*,
*Class methods*, *Methods*, *Functions*, *Callbacks*, *Virtual methods*, *Properties*, *Signals*
and *Constants*. Members keep their order within a heading. Text written before the
first member is the documentation; text written after it stays after the members.
Set ``gobject_group_members = False`` to keep the members where they are written.

The "Since" field and the deprecation note come last: after the parameters and the
return value of a callable, and in the header block of a type (above its members).

When the C prototype is shown, the title of a symbol is only its C name,
``demo_button_set_label`` or ``DemoButton`` (the name for virtual methods and signals),
and the signature is in the prototype below; otherwise the title is the full signature.

Every object is also added to the table of contents of its page, nested under its
type (members are shown by their short name, callables with a trailing ``()``).
Set ``toc_object_entries = False`` to disable it, or give ``:no-contents-entry:`` to
an object to leave it out.

C prototype
-----------

Functions, constructors, methods, class methods and virtual methods are followed by
their C prototype, in the layout of gtk-doc::

   GESLayer *
   ges_timeline_append (GESTimeline * self,
                        const gchar * name,
                        gint size)

The function name is the :ref:`deduced or explicit C name <gobject-c-names>`. A
method, a virtual method and a signal get the instance as their first parameter, named
``self``, typed after the enclosing type (unless the signature already starts with the
instance); a class method gets the class structure
(``<Type>Class *klass``). A function takes no implicit parameter. A virtual method and a signal are shown as a function
pointer, and their title is only their name. The prototype is left out when the C name or the enclosing type is unknown.
A property is shown like in hotdoc: its title is the property name, and a snippet
gives the quoted name followed by its ``:type:``, ``“label”  gchar *``; the type is cross-referenced like the type of a field.
Set ``gobject_c_prototypes = False`` to disable it.

CSS classes
-----------

The HTML output carries semantic classes, so that a theme does not need structural
selectors such as ``:has()``:

``gobject-callable``
   On the ``dl`` of an object shown with a prototype block (callables, callbacks,
   virtual methods and signals). Its ``dt`` is then only the C name.

``gobject-prototype``
   On the ``div`` (with ``highlight``, where ``sphinx-copybutton`` looks) around the
   ``pre`` of a prototype.

``gobject-field-inline``
   On the ``dt`` of the fields whose body is a single paragraph.

``gobject-param``
   On the ``strong`` naming a parameter or a return value in the info fields.

Info fields
-----------

The body of a directive accepts the same info fields as the C domain.

.. list-table::
   :header-rows: 1

   * - Field
     - Description
   * - ``:param name:``, ``:param type name:``
     - Describe a parameter, optionally with its type.
   * - ``:type name:``
     - Type of the parameter ``name``, cross-referenced.
   * - ``:retval value:``
     - Describe a specific return value.
   * - ``:returns:``
     - Describe the return value.
   * - ``:rtype:``
     - Type of the return value.

As in gtk-doc, the beginning of a ``:param:``, ``:retval:`` or ``:returns:`` field may
hold annotations, optionally followed by a colon.

.. code-block:: rst

   .. gobject:method:: GList *get_children(int *n_children)

      :param n_children: (out) (optional): number of children
      :returns: (element-type Gtk.Widget) (transfer container): the children

.. _gobject-annotations:

Annotations
-----------

Annotations are the ``(name arguments)`` tags of GObject-Introspection, as defined in
the `annotations reference
<https://gi.readthedocs.io/en/latest/annotations/giannotations.html>`_. They are written
in two places:

* at the beginning of the description of ``:param:``, ``:retval:`` and ``:returns:``
  fields, as in gtk-doc comments;
* in the ``:annotations:`` option for the annotations of the object
  itself.

.. code-block:: rst

   .. gobject:method:: void set_label(DemoButton *self, const char *label)
      :annotations: (set-property label)

      :param label: (nullable) (transfer none): the new label

Annotations are checked: an unknown annotation, a missing argument, an invalid
``transfer`` mode, ``scope`` or ``out`` mode, or a deprecated annotation such as
``(allow-none)`` produce a warning. Each annotation is rendered with a tooltip
explaining it. The argument of annotations that designate a symbol (``virtual``,
``setter``, ``getter``, ``emitter``,
``sync-func``, ``async-func``, ``finish-func``, ``ref-func``, ``unref-func``,
``copy-func``, ``free-func``, ...) is cross-referenced.

``set-property`` and ``get-property`` are accepted and checked but not displayed.

The types given to ``element-type`` and ``type`` are cross-referenced when documented
(or found through intersphinx), and left as plain text otherwise.

Supported annotations: ``skip``, ``rename-to``, ``transfer``, ``constructor``,
``method``, ``virtual``, ``set-property``, ``get-property``, ``setter``, ``getter``,
``emitter``, ``default-value``, ``destroy``, ``closure``, ``ref-func``,
``unref-func``, ``get-value-func``, ``set-value-func``, ``copy-func``, ``free-func``,
``nullable``, ``not nullable``, ``optional``, ``not optional``, ``in``, ``out``,
``inout``, ``type``, ``array``, ``element-type``, ``foreign``, ``sync-func``,
``async-func``, ``finish-func``, ``scope``, ``value``, ``attributes``, ``default`` and
``error-domains``.

Extending the domain
--------------------

Another extension can add kinds of members to the types, for instance the *Pad Templates*
of the types derived from ``GstElement``. It defines a domain, a subclass of
``GObjectDomain``, with a directive that subclasses ``GObjectObject``, and registers the
kind. A type then has a section for the kind when it contains such directives; there is
no inheritance involved.

.. code-block:: python

   from docutils import nodes
   from sphinx.domains import ObjType
   from sphinx.locale import _
   from sphinx_gobject_domain import GObjectDomain, GObjectObject, register_member_kind
   from sphinx_gobject_domain.domain import GObjectXRefRole

   class PadTemplate(GObjectObject):
       def kind_fields(self):
           return [(_("Presence"), [nodes.Text(self.options.get("presence", ""))])]

   class GStreamerDomain(GObjectDomain):
       name = "gstreamer"
       label = "GStreamer"
       object_types = {"padtemplate": ObjType(_("pad template"), "padtemplate", "obj")}
       directives = {"padtemplate": PadTemplate}
       roles = {"padtemplate": GObjectXRefRole()}

   def setup(app):
       app.setup_extension("sphinx_gobject_domain")
       app.add_domain(GStreamerDomain)
       register_member_kind(app, "gstreamer:padtemplate", _("Pad Templates"), after="Signals")

.. code-block:: rst

   .. gobject:class:: Bin

      .. gstreamer:padtemplate:: src_%u
         :presence: sometimes

``register_member_kind(app, "domain:objtype", section, after="")`` places the section
after the one named by ``after`` (before *Constants* by default); kinds with the same
section share it. The domain stores its objects, C names and inventory entries like the
``gobject`` domain does, and resolves its roles in the scope of the enclosing type.

A subclass of ``GObjectObject`` may override these hooks, and ``c_name`` to give the object
a C name:

``kind_prototype()``
   A node shown under the title, such as the prototype of a function, or ``None``.

``kind_heading()``
   The title when there is such a node, the C name by default.

``kind_fields()``
   The ``(label, body nodes)`` pairs shown as fields, for the options of the directive.

Options are added in ``option_spec``, and the info fields in ``doc_field_types``. Names
may contain ``%``, as the ``src_%u`` of request pads do. A change of such an extension is
not noticed by an incremental build: rebuild with ``-E``.

.. _gobject-c-names:

C names
-------

Every object has a C identifier. It is shown in the description, indexed, exported to
the inventory and accepted as the target of every role of the domain. Unless the
:ref:`option <gobject-c-name-options>` ``:c-name:`` is given, it is deduced from the
GObject naming conventions, using the (flat) namespace and the owning type:

============================================================  ===============================
Object                                                        Deduced C name of ``Gtk.Button``
============================================================  ===============================
class, interface, struct, boxed, enum, flags, error           ``GtkButton``
constructor, method, class method                             ``gtk_button_set_label``
function (``Gtk.init``)                                       ``gtk_init``
virtual method                                                ``GtkButtonClass.clicked``
signal                                                        ``GtkButton::clicked``
property                                                      ``GtkButton:label``
enumeration, flags or error code member                       ``GTK_ORIENTATION_HORIZONTAL``
constant                                                      ``GTK_PRIORITY_THEME``
============================================================  ===============================

Type names are camel case, symbol prefixes are their snake case
(``TextView`` → ``text_view``, ``HTMLView`` → ``html_view``). Names that do not follow
the rule are fixed with the :ref:`options <gobject-c-name-options>` below or the
:ref:`configuration values <gobject-config>`. A type must be declared before its
members for its own ``:c-name:`` and ``:c-symbol-prefix:`` to be used for them.

.. _gobject-c-name-options:

.. code-block:: rst

   .. gobject:namespace:: Gtk

   .. gobject:class:: HBox
      :c-symbol-prefix: gtk_hbox

      .. gobject:method:: void pack_start(GtkHBox *self, GtkWidget *child)

   See :gobject:meth:`gtk_hbox_pack_start()` and :gobject:class:`GtkHBox`.

``:c-name: identifier``
   Set the C identifier explicitly.

``:no-c-name:``
   The object has no C identifier (nothing is deduced).

``:c-symbol-prefix: prefix``
   For containers only: the prefix of the symbols of the type (default:
   ``<namespace>_<snake_case_name>``).

.. _gobject-config:

Configuration values
^^^^^^^^^^^^^^^^^^^^

.. confval:: gobject_derive_c_names
   :type: ``bool``
   :default: ``True``

   Deduce C names from the GObject conventions when ``:c-name:`` is not given.

.. confval:: gobject_c_identifier_prefixes
   :type: ``dict[str, str]``
   :default: ``{"GLib": "G", "GObject": "G", "Gio": "G"}``

   Map a namespace to the prefix of its type names, when it differs from the
   namespace: by default ``GLib.Variant`` becomes ``GVariant`` and ``Gio.File``
   becomes ``GFile``. Setting the value
   replaces the default, so keep the default entries you still need.

.. confval:: gobject_c_symbol_prefixes
   :type: ``dict[str, str]``
   :default: ``{"GLib": "g", "GObject": "g", "Gio": "g"}``

   Map a namespace to the prefix of its functions and symbols, when it differs from
   the snake case of the namespace: by default ``GLib.free`` becomes ``g_free`` and
   ``Gio.File.read`` becomes ``g_file_read``.
   Setting the value replaces the default, so keep the default entries you
   still need.

Roles
-----

Roles accept gtk-doc spellings: a leading ``#`` or ``%`` and a trailing ``()`` are
ignored, ``::`` and ``:`` are accepted as separators, and the ``~`` prefix displays
only the last component. A role looks the target up in the current scope first, then
by its full name, then by its C name.

.. rst:role:: gobject:class
              gobject:iface
              gobject:struct
              gobject:boxed
              gobject:enum
              gobject:flags
              gobject:error

   Reference a type of the given kind.

.. rst:role:: gobject:callback

   Reference a callback type.

.. rst:role:: gobject:type

   Reference any type (class, interface, struct, boxed, enum, flags, error domain or
   callback).

.. rst:role:: gobject:ctor
              gobject:meth
              gobject:cmeth
              gobject:vfunc
              gobject:func

   Reference a constructor, method, class method, virtual method or function.

.. rst:role:: gobject:callable

   Reference any of the above callables.

.. rst:role:: gobject:signal

   Reference a signal, e.g. ``Gtk.Button::clicked``.

.. rst:role:: gobject:prop

   Reference a property, e.g. ``Gtk.Button:label``.

.. rst:role:: gobject:field
              gobject:member
              gobject:const

   Reference a field, an enumeration member or a constant.

.. rst:role:: gobject:obj

   Reference any object of the domain, whatever its kind. The standard ``:any:`` role
   finds objects of this domain too.

Example
-------

The following is rendered by the domain itself.

.. code-block:: rst

   .. gobject:namespace:: Demo

   .. gobject:class:: Button
      :parent: Demo.Widget
      :implements: Demo.Actionable

      A push button.

      .. gobject:field:: GtkWidget parent_instance

         the parent instance

      .. gobject:field:: DemoButtonPrivate *priv

         the private data

      .. gobject:field:: gboolean pressed

         whether the button is pressed

      .. gobject:constructor:: DemoButton *new(const char *label)

      .. gobject:method:: void set_label(DemoButton *self, const char *label)
         :annotations: (set-property label)

         :param self: the button
         :param label: (nullable) (transfer none): the new label

      .. gobject:method:: const char *get_label(DemoButton *self)

         :returns: (transfer none): the label

      .. gobject:function:: const char *get_default_style()

      .. gobject:virtualmethod:: void clicked(DemoButton *self)

      .. gobject:signal:: void activate(gpointer user_data)
         :flags: action

      .. gobject:property:: label
         :type: gchar *
         :flags: readable, writable
         :default: NULL
         :getter: get_label
         :setter: set_label

   .. gobject:struct:: AllocationParams

      Parameters to control the allocation of memory.

      .. gobject:field:: DemoMemoryFlags flags

         flags to control allocation

      .. gobject:field:: gsize align

         the desired alignment of the memory

      .. gobject:field:: gsize prefix

         the desired prefix

      .. gobject:field:: gsize padding

         the desired padding

   .. gobject:enum:: MemoryFlags

      .. gobject:member:: READONLY = 2

         memory is read-only

      .. gobject:member:: ZERO_PADDED = 1 << 7

         the padding is zeroed

   .. gobject:callback:: gboolean TickCallback(DemoButton *button, gpointer user_data)

      Called on every tick.

      :param button: the button
      :param user_data: (closure): user data
      :returns: whether to keep calling the callback

.. gobject:namespace:: Demo

.. gobject:class:: Button
   :parent: Demo.Widget
   :implements: Demo.Actionable

   A push button.

   .. gobject:field:: GtkWidget parent_instance

      the parent instance

   .. gobject:field:: DemoButtonPrivate *priv

      the private data

   .. gobject:field:: gboolean pressed

      whether the button is pressed

   .. gobject:constructor:: DemoButton *new(const char *label)

   .. gobject:method:: void set_label(DemoButton *self, const char *label)
      :annotations: (set-property label)

      :param self: the button
      :param label: (nullable) (transfer none): the new label

   .. gobject:method:: const char *get_label(DemoButton *self)

      :returns: (transfer none): the label

   .. gobject:function:: const char *get_default_style()

   .. gobject:virtualmethod:: void clicked(DemoButton *self)

   .. gobject:signal:: void activate(gpointer user_data)
      :flags: action

   .. gobject:property:: label
      :type: gchar *
      :flags: readable, writable
      :default: NULL
      :getter: get_label
      :setter: set_label

.. gobject:struct:: AllocationParams

   Parameters to control the allocation of memory.

   .. gobject:field:: DemoMemoryFlags flags

      flags to control allocation

   .. gobject:field:: gsize align

      the desired alignment of the memory

   .. gobject:field:: gsize prefix

      the desired prefix

   .. gobject:field:: gsize padding

      the desired padding

.. gobject:enum:: MemoryFlags

   .. gobject:member:: READONLY = 2

      memory is read-only

   .. gobject:member:: ZERO_PADDED = 1 << 7

      the padding is zeroed

.. gobject:callback:: gboolean TickCallback(DemoButton *button, gpointer user_data)

   Called on every tick.

   :param button: the button
   :param user_data: (closure): user data
   :returns: whether to keep calling the callback

.. gobject:namespace:: NULL

References: :gobject:class:`Demo.Button`, :gobject:meth:`Demo.Button.set_label`,
:gobject:signal:`Demo.Button::activate`, :gobject:prop:`Demo.Button:label`,
:gobject:vfunc:`Demo.Button.clicked` and, by C name,
:gobject:meth:`demo_button_get_label()`.
