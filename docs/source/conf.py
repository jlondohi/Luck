# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

import atexit
import inspect
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
import sphinx_rtd_theme

#Paths from this file, so the build works from any folder and on any system.
##The modules are documented with the names the code imports them with: 'Luck' and
##'MyPackages.*', from the src folder. Only src is on the path, so every module is
##imported once and the type hints link to the documented objects (LUCK-129)
docsSourceDir = Path(__file__).resolve().parent
repoDir = docsSourceDir.parents[1]
srcDir = repoDir / 'src'
sys.path.insert(0, str(srcDir))

#Importing Luck.py creates the folders of LUCK in the user folder: during the build,
##the user folder is a temporary one, deleted at the end, so the build never touches
##the developer's own LUCK folder (LUCK-129)
buildUserDir = tempfile.mkdtemp(prefix='luck-docs-')
atexit.register(shutil.rmtree, buildUserDir, ignore_errors=True)
for userDirVariable in ('LOCALAPPDATA', 'XDG_DATA_HOME'):
    os.environ[userDirVariable] = buildUserDir

#The Qt widgets are only imported, never shown: no display is needed
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

#The version is read from the application's own version file, found through AppPaths (LUCK-098)
from MyPackages.AppPaths import AppPaths

with open(AppPaths(srcDir).settingsDir / 'version.yaml', encoding='utf-8') as versionFile:
    appVersion = yaml.safe_load(versionFile)['version']

project = 'Luck'
copyright = '2025, Julian D. Londono H.'
author = 'Julian D. Londono H.'
version = str(appVersion)
release = f'v{appVersion}'

# -- General configuration ---------------------------------------------------

# Useful extensions for Python and PyQt6
extensions = [
    'sphinx.ext.autodoc',            # Documents classes, methods, attributes
    'sphinx.ext.napoleon',           # Allow Google or NumPy style docstrings
    'sphinx.ext.viewcode',           # Add links to source code
    'sphinx_autodoc_typehints',      # Displays parameter types and returns
]

#The class docstrings list their methods in a 'Methods:' section, which napoleon
##turns into method descriptions that autodoc already writes: shown as a plain
##list instead, so every method is described once (LUCK-008)
napoleon_custom_sections = [('Methods', 'params_style')]
#Same for the 'Attributes:' sections, which also described the class attributes twice
napoleon_use_ivar = True

templates_path = ['_templates']
exclude_patterns = []

# -- Options for HTML output -------------------------------------------------

# Visual theme (you can change it to 'alabaster' if you want)
html_theme = 'sphinx_rtd_theme'

#No static files yet: the '_static' folder does not exist
html_static_path = []

# -- Autodoc configuration ---------------------------------------------------

# Sort members in the same order as in the code
autodoc_member_order = 'bysource'

# Show private members if desired (optional)
# autodoc_default_options = {'private-members': True}

# Include class attribute docstrings
autodoc_default_options = {
    'members': True,
    'undoc-members': True,
    'show-inheritance': True,
}

# -- Docstring cleanup (LUCK-090) ----------------------------------------------

#'*args' and '**kwargs' written as text (the 'Methods:' sections of the classes) start
##an emphasis in reStructuredText that never ends: their asterisks are escaped. The ones
##napoleon already escaped (the 'Args:' sections) are left as they are. Any other
##'*name' after ', ' is a parameter of a signature too (for example '*keys'); other
##asterisks are left, so an intended emphasis is kept
starArguments = re.compile(r'(?<![\\*\w])(\*{1,2})(args|kwargs)\b|(?<=, )(\*{1,2})([A-Za-z_]\w*)')

def escapeStarArguments(match):
    """Return the matched '*name' or '**name' with every asterisk escaped."""
    stars = match.group(1) or match.group(3)
    return '\\*' * len(stars) + (match.group(2) or match.group(4))

def removePyQtDocstring(app, what, name, obj, options, lines):
    """
    autodoc-process-docstring handler (LUCK-090). The objects of PyQt6 have the
    docstrings of PyQt6, which are not valid reStructuredText: the signals of the classes
    inherit the docstring of pyqtSignal, and the modules that import pyqtSlot or
    pyqtSignal list them as their own members. Those docstrings are removed, so the
    object is listed without a description.
    """
    if (getattr(obj, '__module__', None) or '').startswith('PyQt6'):
        lines.clear()

def escapeDocstringStars(app, what, name, obj, options, lines):
    """
    autodoc-process-docstring handler (LUCK-090): escapes the '*args', '**kwargs' and
    other '*name' parameters written as text.
    """
    lines[:] = [starArguments.sub(escapeStarArguments, line) for line in lines]

def skipBoundFunctions(app, what, name, obj, skip, options):
    """
    autodoc-skip-member handler (LUCK-130). The functions of the modules of
    MyPackages.utils are bound to MainWindow as methods: they are documented once, in
    their own module, and not again as members of the class. A function written at
    module level has no class in its qualified name, unlike a method written in a class.
    """
    if what == 'class' and inspect.isfunction(obj) and obj.__qualname__ == obj.__name__:
        return True
    return None

def setup(app):
    app.connect('autodoc-skip-member', skipBoundFunctions)
    #Before napoleon and sphinx_autodoc_typehints (priority 500): the type hints extension
    ##parses the docstring, so a PyQt6 docstring must be gone by then
    app.connect('autodoc-process-docstring', removePyQtDocstring, priority=400)
    #After napoleon, which converts the 'Methods:' sections first
    app.connect('autodoc-process-docstring', escapeDocstringStars, priority=600)