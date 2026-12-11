LUCK code reference
===================

LUCK is a desktop client for databases, written in Python with PyQt6. It connects to
ODBC data sources, runs SQL queries and scripts, shows and filters the results, and
exports them to CSV and Excel. It works on Windows and Linux. Its name is a tribute to
a beloved Siberian wolf-dog.

This site is the reference of the code: one page for each module of ``src``, built
from its docstrings, with links to its source code. The modules are grouped by area,
as in the architecture page of the wiki.

Other documentation
-------------------

The guides are not repeated here. They are kept in the wiki and in the repository:

- `User guide and developer guide <https://github.com/jlondohi/Luck/wiki>`_ (wiki, in
  English and Spanish): installation, ODBC data sources, the editor, results, settings,
  silent mode, architecture, development setup and contributing.
- `README <https://github.com/jlondohi/Luck/blob/main/README.md>`_: what LUCK is and
  how to install it.
- `Development guide <https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md>`_:
  environment, dependencies, running LUCK, tests, this reference and the packages.
- `ODBC requirements <https://github.com/jlondohi/Luck/blob/main/docs/ODBC_REQUIREMENTS.md>`_:
  drivers and data sources on Windows and Linux.
- `Tests <https://github.com/jlondohi/Luck/blob/main/tests/README.md>`_: the groups
  of the suite and the rules for writing tests.

.. toctree::
   :maxdepth: 2
   :caption: Code reference

   reference/index
