# SPDX-License-Identifier: GPL-3.0-or-later
"""The option that offers LUCK in "Open with" for the .sql files, with a registry in memory.

The registry of the user is never read nor written: ``winreg`` is replaced in every test.
"""
import sys

import pytest
from PyQt6.QtWidgets import QMessageBox

from MyPackages.utils import open_with_methods as openWith
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

listKey = r'Software\Classes\.sql\OpenWithProgids'


class FakeKey(str):
    """The path of an open key."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeRegistry:
    """The functions of ``winreg`` that LUCK uses, over a dictionary of keys."""
    HKEY_CURRENT_USER, KEY_SET_VALUE, REG_SZ = 'user', 2, 1

    def __init__(self):
        #Another program is already offered for the .sql files
        self.keys = {r'Software\Classes\.sql': {}, listKey: {'Other.sql': ''}}
        self.denied = False

    def OpenKey(self, root, path, reserved=0, access=0):
        assert root == self.HKEY_CURRENT_USER
        if path not in self.keys and not any(key.startswith(path + '\\') for key in self.keys):
            raise FileNotFoundError(path)
        return FakeKey(path)

    def CreateKeyEx(self, root, path, reserved=0, access=0):
        assert root == self.HKEY_CURRENT_USER
        if self.denied:
            raise PermissionError(path)
        parts = path.split('\\')
        for size in range(3, len(parts) + 1):
            self.keys.setdefault('\\'.join(parts[:size]), {})
        return FakeKey(path)

    def SetValueEx(self, key, name, reserved, kind, value):
        self.keys[str(key)][name] = value

    def QueryValueEx(self, key, name):
        if name not in self.keys.get(str(key), {}):
            raise FileNotFoundError(name)
        return self.keys[str(key)][name], self.REG_SZ

    def DeleteValue(self, key, name):
        if self.keys[str(key)].pop(name, None) is None:
            raise FileNotFoundError(name)

    def DeleteKey(self, root, path):
        if path not in self.keys:
            raise FileNotFoundError(path)
        assert not any(key.startswith(path + '\\') for key in self.keys), 'Windows keeps a key with others inside'
        del self.keys[path]


@pytest.fixture
def registry(monkeypatch):
    fake = FakeRegistry()
    monkeypatch.setitem(sys.modules, 'winreg', fake)
    monkeypatch.setattr(openWith, 'tellExplorer', lambda: None)
    return fake


@pytest.fixture
def build(tmp_path, monkeypatch):
    """The executable of a build outside the Store, that the option takes as the running one."""
    executable = tmp_path / 'my LUCK' / 'Luck.exe'
    executable.parent.mkdir()
    executable.write_bytes(b'')
    monkeypatch.setattr(openWith, 'windowsExecutable', lambda: executable)
    return executable


def testTheOptionAppliesOnlyToABuildOfWindowsOutsideTheStore(tmp_path, monkeypatch):
    for name in ('Luck.exe', 'Luck-cli.exe'):
        (tmp_path / name).write_bytes(b'')
    store = tmp_path / 'WindowsApps' / 'Luck'
    store.mkdir(parents=True)
    (store / 'Luck.exe').write_bytes(b'')
    monkeypatch.setattr(openWith, 'isStorePackage', lambda: False)
    monkeypatch.setattr(sys, 'platform', 'win32')
    monkeypatch.setattr(sys, 'executable', str(tmp_path / 'Luck-cli.exe'))
    assert openWith.windowsExecutable() is None

    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    assert openWith.windowsExecutable() == (tmp_path / 'Luck.exe').resolve()
    monkeypatch.setattr(sys, 'executable', str(store / 'Luck.exe'))
    assert openWith.windowsExecutable() is None
    monkeypatch.setattr(sys, 'executable', str(tmp_path / 'Luck.exe'))
    monkeypatch.setattr(openWith, 'isStorePackage', lambda: True)
    assert openWith.windowsExecutable() is None
    monkeypatch.setattr(openWith, 'isStorePackage', lambda: False)
    monkeypatch.setattr(sys, 'platform', 'linux')
    assert openWith.windowsExecutable() is None


def testTheOptionIsWrittenAndRemovedWithoutTouchingOtherPrograms(mainWindow, registry, build):
    before = {key: dict(values) for key, values in registry.keys.items()}
    mainWindow.showOpenWithState()
    action = mainWindow.actionOpenWith
    assert action.isVisible() and not action.isChecked()

    action.trigger()
    assert registry.keys[openWith.commandKey][''] == f'"{build}" "%1"'
    assert registry.keys[listKey] == {'Other.sql': '', 'Luck.sql': ''}
    mainWindow.showOpenWithState()
    assert action.isChecked()

    action.trigger()
    assert registry.keys == before
    mainWindow.showOpenWithState()
    assert not action.isChecked()


def testTheSourceCodeDoesNotShowTheOption(mainWindow):
    assert not mainWindow.actionOpenWith.isVisible()


def testAMovedLuckCorrectsItsPathButNotTheOneOfAnotherCopy(mainWindow, registry, build, tmp_path):
    other = tmp_path / 'other' / 'Luck.exe'
    openWith.offer(registry, other)

    mainWindow.showOpenWithState()
    assert openWith.offeredExecutable(registry) == build and mainWindow.actionOpenWith.isChecked()

    other.parent.mkdir()
    other.write_bytes(b'')
    openWith.offer(registry, other)
    mainWindow.showOpenWithState()
    assert openWith.offeredExecutable(registry) == other and not mainWindow.actionOpenWith.isChecked()


def testARefusalOfWindowsIsTold(mainWindow, registry, build, monkeypatch):
    told = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: told.append(args[-1]))
    mainWindow.showOpenWithState()
    registry.denied = True

    mainWindow.actionOpenWith.trigger()

    assert len(told) == 1 and not mainWindow.actionOpenWith.isChecked()
