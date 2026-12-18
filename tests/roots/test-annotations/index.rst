Annotations
===========

.. gobject:class:: Gtk.Widget

.. gobject:class:: Gtk.Button

   .. gobject:method:: set_label(const char *label)
      :c-name: gtk_button_set_label
      :annotations: (set-property label) (skip)

      :param label: (nullable) (transfer none): the label

   .. gobject:method:: GList *get_children(int *n_children)

      :param n_children: (out) (optional): number of children
      :returns: (element-type Gtk.Widget) (transfer container): the children

   .. gobject:property:: label
      :type: str
      :annotations: (setter set_label) (default-value NULL)
      :getter: get_children
      :setter: set_label

   .. gobject:method:: void bad()
      :no-c-name:
      :annotations: (frobnicate) (transfer sideways)
