"""Shared pytest configuration for the LUCK test suite.

This module isolates every test from the developer's machine:

- Qt runs on the ``offscreen`` platform, so no display is required.
- User data folders (LOCALAPPDATA, XDG_DATA_HOME, HOME, ...) point to a
  temporary directory, so the real settings, sessions and logs are never read
  or written.
- Real database connections (``pyodbc.connect``, ``pyodbc.dataSources``),
  network requests and ``os.startfile`` are blocked. A test that needs them
  must replace them with a mock explicitly.
"""
import os
import sys
from pathlib import Path

import pytest

# Must be set before the QApplication is created (pytest-qt creates it lazily).
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

testsDir = Path(__file__).resolve().parent
repoDir = testsDir.parent
srcDir = repoDir / 'src'

# Test folders whose name becomes a marker for every test they contain.
folderMarkers = ('unit', 'sql', 'export', 'gui', 'integration')


def pytest_collection_modifyitems(config, items):
    """Assign markers from the test folder and skip Windows-only tests elsewhere."""
    skipWindowsOnly = pytest.mark.skip(reason='Requires Windows-only modules.')
    for item in items:
        relativeParts = Path(str(item.path)).resolve().relative_to(testsDir).parts
        if relativeParts and relativeParts[0] in folderMarkers:
            item.add_marker(getattr(pytest.mark, relativeParts[0]))
        if sys.platform != 'win32' and 'windows_only' in item.keywords:
            item.add_marker(skipWindowsOnly)


def blockedCall(name: str):
    """Build a replacement that fails loudly when a blocked resource is used."""
    def blocked(*args, **kwargs):
        raise RuntimeError(f'{name} is blocked in tests: replace it with a mock explicitly.')
    return blocked


@pytest.fixture
def srcPath() -> Path:
    """Absolute path of the application's src folder (read-only resources)."""
    return srcDir


@pytest.fixture(autouse=True)
def isolatedUserDirs(tmp_path_factory, monkeypatch) -> Path:
    """Redirect every user data location to a temporary folder."""
    userRoot = tmp_path_factory.mktemp('userHome')
    for name in ('LOCALAPPDATA', 'APPDATA', 'XDG_DATA_HOME', 'XDG_CONFIG_HOME'):
        folder = userRoot / name
        folder.mkdir()
        monkeypatch.setenv(name, str(folder))
    # Path.home() reads USERPROFILE on Windows and HOME on Linux.
    monkeypatch.setenv('HOME', str(userRoot))
    monkeypatch.setenv('USERPROFILE', str(userRoot))
    return userRoot


@pytest.fixture(autouse=True)
def blockExternalResources(monkeypatch):
    """Prevent real database connections, network access and file launches."""
    try:
        import pyodbc
    except ImportError:
        # Without the ODBC driver manager nothing can connect anyway.
        pyodbc = None
    if pyodbc is not None:
        monkeypatch.setattr(pyodbc, 'connect', blockedCall('pyodbc.connect'))
        monkeypatch.setattr(pyodbc, 'dataSources', blockedCall('pyodbc.dataSources'))

    try:
        import requests
    except ImportError:
        requests = None
    if requests is not None:
        monkeypatch.setattr(requests.sessions.Session, 'request',
                            blockedCall('Network access (requests)'))

    if hasattr(os, 'startfile'):
        monkeypatch.setattr(os, 'startfile', blockedCall('os.startfile'))
