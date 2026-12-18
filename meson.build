project(
  'sphinx-gobject-domain',
  version: '0.1.0',
  license: 'MIT',
  meson_version: '>= 0.64.0',
)

python = import('python').find_installation('python3', required: false)

package_dir = meson.current_source_dir() / 'src'

package_sources = files(
  'src/sphinx_gobject_domain/__init__.py',
  'src/sphinx_gobject_domain/annotations.py',
  'src/sphinx_gobject_domain/cnames.py',
  'src/sphinx_gobject_domain/domain.py',
  'src/sphinx_gobject_domain/kinds.py',
  'src/sphinx_gobject_domain/prototype.py',
  'src/sphinx_gobject_domain/signature.py',
  'src/sphinx_gobject_domain/toc.py',
  'src/sphinx_gobject_domain/xref.py',
)
package_static = files('src/sphinx_gobject_domain/static/gobject.css')

# Only install the extension when it is the main project; as a subproject it is
# used in place through the PYTHONPATH below.
if python.found() and not meson.is_subproject()
  python.install_sources(package_sources, subdir: 'sphinx_gobject_domain')
  python.install_sources(package_static, subdir: 'sphinx_gobject_domain/static')
endif

# Use ``sphinx_gobject_domain_path`` as PYTHONPATH of a sphinx-build command, or add
# the extension in conf.py with ``sys.path.insert(0, path)``.
sphinx_gobject_domain_dep = declare_dependency(
  sources: package_sources,
  variables: {'path': package_dir},
)
meson.override_dependency('sphinx-gobject-domain', sphinx_gobject_domain_dep)

sphinx_env = environment()
sphinx_env.prepend('PYTHONPATH', package_dir)

pytest = find_program('pytest', 'py.test', required: get_option('tests'))
if pytest.found()
  test(
    'pytest',
    pytest,
    args: ['-q', meson.current_source_dir() / 'tests'],
    env: sphinx_env,
    workdir: meson.current_source_dir(),
  )
endif

sphinx_build = find_program('sphinx-build', required: get_option('docs'))
if sphinx_build.found()
  docs = custom_target(
    'docs',
    command: [sphinx_build, '-W', '--keep-going', '-q', '-b', 'html',
              meson.current_source_dir() / 'docs', '@OUTPUT@'],
    env: sphinx_env,
    output: 'html',
    depend_files: [package_sources, package_static],
    build_by_default: false,
    install: not meson.is_subproject(),
    install_dir: get_option('datadir') / 'doc' / meson.project_name(),
  )
endif
