Declarations
============

.. gobject:namespace:: GES

.. gobject:class:: Timeline
   :class-struct: TimelineClass
   :final:
   :parent: Gst.Bin
   :implements: TimelineClass, Gio.ListModel
   :deprecated: 1.18: Use ``other`` instead.

   The documentation of the timeline.

   .. gobject:method:: GESLayer *append(const gchar *name, gint size)

   .. gobject:field:: void (*commited)(GESTimeline *timeline, gint n)

   .. gobject:method:: void (*get_cb(GESTimeline *self, gint n))(gpointer data)

   .. gobject:virtualmethod:: void commit(GESTimeline *other)

   .. gobject:constant:: GES_TIMELINE_LAYER(obj, n)

.. gobject:error:: TimelineError

   .. gobject:member:: INVALID_FRAME = 3

.. gobject:struct:: TimelineClass
   :instance-struct: Timeline
   :deprecated:

   .. gobject:field:: GstBinClass parent_class
   .. gobject:field:: const GESTimeline *timeline
   .. gobject:property:: owner
      :type: GESTimeline *

.. gobject:class:: GES.Clip

   .. gobject:callback:: void ClipFunc(GESClip *clip)

.. gobject:namespace:: Gst

.. gobject:class:: Gst.Bin

.. gobject:method:: Gst.Element.link(Gst.Element *dest)

.. gobject:callback:: GESTimeline * TimelineFunc(GESTimeline *timeline, gchar **out)

.. gobject:function:: void set_timeline_func(GstTimelineFunc func)
