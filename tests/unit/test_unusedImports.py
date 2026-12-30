# SPDX-License-Identifier: GPL-3.0-or-later
"""No unused imports in the application code.

Every ``.py`` file of src is read with ``ast``. A name that a module imports must be used in
it; a name imported only so that others import it from there hides where it really is.
"""
import ast


def unusedImports(source: str) -> list[str]:
    tree = ast.parse(source)
    imported = {(alias.asname or alias.name).split('.')[0]: node.lineno
                for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names}
    used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return [f'{line}: {name}' for name, line in imported.items() if name not in used]


def testTheCheckFindsAnUnusedImport():
    source = 'import os, sys\nfrom pathlib import Path as FilePath\nprint(os.path.sep)\n'

    assert unusedImports(source) == ['1: sys', '2: FilePath']


def testTheApplicationHasNoUnusedImports(srcPath):
    found = [f'{file.relative_to(srcPath).as_posix()}:{entry}' for file in sorted(srcPath.rglob('*.py'))
             for entry in unusedImports(file.read_text(encoding='utf-8'))]

    assert found == []
