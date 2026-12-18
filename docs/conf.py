project = "sphinx-gobject-domain"
author = "Corentin Noël"
extensions = ["sphinx_gobject_domain"]
exclude_patterns = ["_build"]
html_theme = "alabaster"
nitpicky = True
# Types used by the examples live in the fictional "Demo" namespace.
nitpick_ignore_regex = [(r"gobject:type", r"(const |unsigned )?(char|int|bool|str|object)")]
