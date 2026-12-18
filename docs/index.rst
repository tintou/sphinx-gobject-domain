sphinx-gobject-domain
=====================

A Sphinx domain (``gobject``) for documenting `GObject
<https://docs.gtk.org/gobject/>`_ based APIs: classes, interfaces, boxed types,
enumerations, constructors, methods, class methods, virtual methods, signals,
properties and fields, with `gtk-doc`-style names and `GObject-Introspection
<https://gi.readthedocs.io/en/latest/annotations/giannotations.html>`_ annotations.

Installation
------------

.. code-block:: console

   $ pip install sphinx-gobject-domain

Then enable the extension in ``conf.py``:

.. code-block:: python

   extensions = ["sphinx_gobject_domain"]

.. toctree::
   :maxdepth: 2

   usage
