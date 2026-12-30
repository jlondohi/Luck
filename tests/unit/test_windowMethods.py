# SPDX-License-Identifier: GPL-3.0-or-later
"""Import tests for MyPackages.utils.window_methods.

``winreg`` only exists on Windows. The module must load without it, so that
MainWindow can be imported on Linux.
"""
import importlib.util
import sys

import pytest

from MyPackages.utils import window_methods


def testModuleDoesNotUseWinreg():
    assert not hasattr(window_methods, 'winreg')


def testModuleLoadsWithoutWinreg(monkeypatch):
    """Simulate Linux: ``import winreg`` raises ImportError when the entry is None."""
    monkeypatch.setitem(sys.modules, 'winreg', None)
    spec = importlib.util.spec_from_file_location('windowMethodsWithoutWinreg', window_methods.__file__)
    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    assert callable(module.createCustomCloseButton)


def testWinregIsMissingInTheSimulation(monkeypatch):
    """Sanity check of the technique used above."""
    monkeypatch.setitem(sys.modules, 'winreg', None)

    with pytest.raises(ImportError):
        import winreg  # noqa: F401
