# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

import os
import sys
from pathlib import Path

import yaml
import sphinx_rtd_theme

#Paths from this file, so the build works from any folder and on any system.
##The .rst files import 'src.MyPackages.*' (repository root) and the modules
##import each other as 'MyPackages.*' (src folder), so both are needed (LUCK-008)
docsSourceDir = Path(__file__).resolve().parent
repoDir = docsSourceDir.parents[1]
srcDir = repoDir / 'src'
sys.path.insert(0, str(srcDir))
sys.path.insert(0, str(repoDir))

#The Qt widgets are only imported, never shown: no display is needed
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

#The version is read from the application's own version file
with open(srcDir / 'Settings' / 'version.yaml', encoding='utf-8') as versionFile:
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