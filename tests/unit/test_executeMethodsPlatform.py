"""Platform-specific imports of MyPackages.utils.execute_methods (LUCK-043).

``ctypes.wintypes`` is only needed by ``getFullUsername`` on Windows, so the
module must load where it cannot be imported, as on Linux.
"""
import importlib.util
import sys
import types

import pytest

from MyPackages.utils import execute_methods


def loadModuleCopy():
    """Execute execute_methods.py as a separate module, leaving the shared one untouched."""
    spec = importlib.util.spec_from_file_location('executeMethodsCopy', execute_methods.__file__)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def testModuleLoadsWithoutWintypes(monkeypatch):
    """Simulate Linux: no ctypes.wintypes, and pwd available."""
    fakePwd = types.ModuleType('pwd')
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setitem(sys.modules, 'pwd', fakePwd)
    monkeypatch.setitem(sys.modules, 'ctypes.wintypes', None)

    module = loadModuleCopy()

    assert module.pwd is fakePwd
    assert callable(module.getFullUsername)


def testWintypesIsMissingInTheSimulation(monkeypatch):
    """Sanity check of the technique used above."""
    monkeypatch.setitem(sys.modules, 'ctypes.wintypes', None)

    with pytest.raises(ImportError):
        import ctypes.wintypes  # noqa: F401


@pytest.mark.windows_only
def testWindowsBranchStillHasWintypes():
    """On Windows the module still imports ctypes.wintypes for getFullUsername."""
    assert execute_methods.pwd is None
    assert hasattr(execute_methods.ctypes.wintypes, 'DWORD')


@pytest.mark.windows_only
def testGetFullUsernameRunsOnWindows():
    """It returns the display name, or None for local accounts without one (error 1332)."""
    name = execute_methods.getFullUsername(None)

    assert name is None or isinstance(name, str)
