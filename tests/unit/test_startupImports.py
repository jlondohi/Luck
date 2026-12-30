# SPDX-License-Identifier: GPL-3.0-or-later
"""Import order of the application entry point src/Luck.py.

On Windows, pyarrow crashed with an access violation when it was first loaded inside the
running application, when pandas wrote a result to Excel; Luck.py loaded pyarrow and
pandas before PyQt6 to avoid it. The Excel files are now written with xlsxwriter itself,
so neither is loaded, which also shortens the start. PyQt6 itself is loaded only when
the window starts. Luck.py runs the application when
executed, so it is read with ``ast`` instead of being imported.
"""
import ast


def topLevelImports(source: str) -> list[str]:
    """Names of the modules imported at module level, in order."""
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def testTheEntryPointLoadsNeitherPyarrowNorPandas(srcPath):
    imports = topLevelImports((srcPath / 'Luck.py').read_text(encoding='utf-8'))

    #The interface is loaded when the window starts (loadInterface), not by the silent mode
    assert not any(name.startswith('PyQt6') for name in imports)
    assert 'pyarrow' not in imports
    assert 'pandas' not in imports
