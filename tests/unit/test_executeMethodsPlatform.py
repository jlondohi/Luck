# SPDX-License-Identifier: GPL-3.0-or-later
"""Platform-specific code of MyPackages.utils.execute_methods.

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


@pytest.fixture
def linuxAccount(monkeypatch):
    """Simulate the Linux branch of getFullUsername; returns a setter for the GECOS field."""
    account = types.SimpleNamespace(pw_gecos='')
    fakePwd = types.SimpleNamespace(getpwuid=lambda uid: account)
    monkeypatch.setattr(execute_methods.platform, 'system', lambda: 'Linux')
    monkeypatch.setattr(execute_methods, 'pwd', fakePwd)
    monkeypatch.setattr(execute_methods.os, 'getuid', lambda: 1000, raising=False)

    def setGecos(gecos):
        account.pw_gecos = gecos
    return setGecos


def testFullNameWithoutTerminal(linuxAccount, monkeypatch):
    """os.getlogin() fails without a controlling terminal: it must not be used."""
    def noTerminal():
        raise OSError(-25, 'Unknown error -25')
    monkeypatch.setattr(execute_methods.os, 'getlogin', noTerminal)
    linuxAccount('Luck Tester,Room 1,,')

    assert execute_methods.getFullUsername(None) == 'Luck Tester'


@pytest.mark.parametrize('gecos', ['', ',,,', '  ,,,'])
def testEmptyFullNameReturnsNone(linuxAccount, gecos):
    """Ubuntu creates accounts with an empty GECOS field (',,,')."""
    linuxAccount(gecos)

    assert execute_methods.getFullUsername(None) is None


def testUnknownAccountReturnsNone(monkeypatch):
    def missing(uid):
        raise KeyError(uid)
    monkeypatch.setattr(execute_methods.platform, 'system', lambda: 'Linux')
    monkeypatch.setattr(execute_methods, 'pwd', types.SimpleNamespace(getpwuid=missing))
    monkeypatch.setattr(execute_methods.os, 'getuid', lambda: 4242, raising=False)

    assert execute_methods.getFullUsername(None) is None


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
