# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the language files against the keys used in the code.

Every ``i18nNes(...)`` call whose arguments are all literal strings is read from the
source with ``ast``; calls with a variable key cannot be checked this way.
"""
import ast
from pathlib import Path

import pytest
import yaml

from MyPackages.AppPaths import AppPaths

languages = ('en-US', 'es-CO')


def loadLanguage(srcPath: Path, language: str) -> dict:
    with open(AppPaths(srcPath).i18nDir / f'{language}.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)


def keyPaths(node, prefix=()) -> set[tuple]:
    """All the key paths of a nested dictionary, leaves and branches."""
    paths = set()
    if isinstance(node, dict):
        for key, value in node.items():
            path = prefix + (key,)
            paths.add(path)
            paths |= keyPaths(value, path)
    return paths


def usedKeys(srcPath: Path) -> dict[tuple, str]:
    """Literal key paths passed to i18nNes, with the first place where each is used."""
    used = {}
    for file in sorted((srcPath / 'MyPackages').rglob('*.py')):
        tree = ast.parse(file.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, 'id', None)
            if name != 'i18nNes' or not node.args:
                continue
            if all(isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args):
                path = tuple(arg.value for arg in node.args)
                used.setdefault(path, f'{file.relative_to(srcPath)}:{node.lineno}')
    return used


def testTheCodeUsesKeysThatCanBeFound(srcPath):
    assert len(usedKeys(srcPath)) > 100


@pytest.mark.parametrize('language', languages)
def testEveryKeyUsedInTheCodeExists(srcPath, language):
    paths = keyPaths(loadLanguage(srcPath, language))

    missing = {path: place for path, place in usedKeys(srcPath).items() if path not in paths}

    assert missing == {}


def testBothLanguagesHaveTheSameKeys(srcPath):
    english, spanish = (keyPaths(loadLanguage(srcPath, language)) for language in languages)

    assert english - spanish == set()
    assert spanish - english == set()
