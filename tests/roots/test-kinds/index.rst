Pad templates
=============

.. gobject:namespace:: Gst

.. gobject:class:: Bin

   .. gobject:method:: void add(GstElement *element)

   .. gobject:signal:: void element_added(GstElement *element)

   .. gst:padtemplate:: src_%u
      :c-name: GST_BIN_SRC
      :direction: src
      :presence: sometimes

      Pads of the bin.

.. gobject:class:: Plain

   .. gobject:method:: void run()

See :gst:padtemplate:`Gst.Bin.src_%u`.
