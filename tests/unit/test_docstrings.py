# SPDX-License-Identifier: GPL-3.0-or-later
"""Docstrings of the code of LUCK.

The code reference (docs/source) is built from the docstrings. Every module has one,
so its page says what it holds. The classes and functions without one are counted:
their number may only go down. The missing ones were added in rounds, lowering
`undocumentedLimit` each time; it is 0 now, so every new class or function needs one.
"""
import ast
from pathlib import Path

import pytest

srcDir = Path(__file__).resolve().parents[2] / 'src'
#Classes and functions of src without a docstring (2026-12-10: 260 of 576; 244 since
##UploadDBWidget was removed; 203 after the first round of docstrings, 172 after the second, 138 after the third,
##0 after the last one)
undocumentedLimit = 0


def sourceFiles():
    return sorted(path for path in srcDir.rglob('*.py') if '__pycache__' not in path.parts)


def parse(path):
    return ast.parse(path.read_text(encoding='utf-8'), filename=str(path))


def undocumentedObjects():
    """'file:line name' of every class and function of src without a docstring."""
    objects = []
    for path in sourceFiles():
        for node in ast.walk(parse(path)):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and not ast.get_docstring(node):
                objects.append(f'{path.relative_to(srcDir).as_posix()}:{node.lineno} {node.name}')
    return objects


@pytest.mark.parametrize('path', sourceFiles(), ids=lambda path: path.relative_to(srcDir).as_posix())
def testEveryModuleHasADocstring(path):
    assert ast.get_docstring(parse(path)), 'Add a docstring that says what the module holds'


def testUndocumentedClassesAndFunctionsDoNotGrow():
    objects = undocumentedObjects()
    assert len(objects) <= undocumentedLimit, (
        f'{len(objects)} classes and functions without a docstring, more than {undocumentedLimit}: '
        'write a docstring for the new ones')
    assert len(objects) == undocumentedLimit, (
        f'Only {len(objects)} classes and functions without a docstring now: '
        f'lower undocumentedLimit from {undocumentedLimit} to {len(objects)}')
