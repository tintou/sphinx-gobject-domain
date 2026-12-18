Test
====

.. gobject:class:: Gtk.Button
   :parent: Gtk.Widget
   :c-name: GtkButton
   :implements: Gtk.Actionable

   A button.

   .. gobject:constructor:: Gtk.Button *new(const char *label)

   .. gobject:method:: void set_label(const char *label)
      :c-name: gtk_button_set_label

      :param label: the new label
      :param Gtk.Button self: the button
      :returns: nothing

   .. gobject:function:: const char *get_default_style()

   .. gobject:virtualmethod:: void clicked()

   .. gobject:signal:: void activate(gpointer user_data)
      :flags: action

   .. gobject:property:: label
      :type: str
      :flags: readable, writable
      :default: NULL

.. gobject:function:: gboolean Gtk.init()

Refs: :gobject:class:`Gtk.Button`, :gobject:meth:`Gtk.Button.set_label`,
:gobject:signal:`Gtk.Button.activate`, :gobject:prop:`Gtk.Button.label`,
:gobject:vfunc:`Gtk.Button.clicked`, :gobject:func:`Gtk.Button.get_default_style`,
:gobject:func:`Gtk.init`, :gobject:meth:`Gtk.Missing.nothing`.

.. gobject:class:: Other

   See :gobject:meth:`Gtk.Button.set_label`.

   .. gobject:method:: run()

   Local ref :gobject:meth:`run` and :any:`Gtk.Button`.

C refs: :gobject:meth:`gtk_button_set_label`, :gobject:class:`GtkButton`.
