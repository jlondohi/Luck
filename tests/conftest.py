# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared pytest configuration for the LUCK test suite.

This module isolates every test from the developer's machine:

- Qt runs on the ``offscreen`` platform, so no display is required.
- User data folders (LOCALAPPDATA, XDG_DATA_HOME, HOME, ...) point to a
  temporary directory, so the real settings, sessions and logs are never read
  or written.
- Real database connections (``pyodbc.connect``, ``pyodbc.dataSources``),
  network requests and ``os.startfile`` are blocked. A test that needs them
  must replace them with a mock explicitly. Only the ``realdb`` tests keep
  pyodbc, to reach the test database named by ``LUCK_REALDB_DSN``.
"""
import faulthandler
import os
import sys
from pathlib import Path

import pytest

# The map of the tests (--test-map), read by tests/selectTests.py.
pytest_plugins = ['helpers.testMap']

# Must be set before the QApplication is created (pytest-qt creates it lazily).
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

testsDir = Path(__file__).resolve().parent
repoDir = testsDir.parent
srcDir = repoDir / 'src'

# Test folders whose name becomes a marker for every test they contain.
folderMarkers = ('unit', 'sql', 'export', 'gui', 'integration', 'realdb')

# The copy of the error output used by the hang protection.
hangStreamKey = pytest.StashKey()


def pytest_collection_modifyitems(config, items):
    """Assign markers from the test folder and skip Windows-only tests elsewhere."""
    skipWindowsOnly = pytest.mark.skip(reason='Requires Windows-only modules.')
    for item in items:
        relativeParts = Path(str(item.path)).resolve().relative_to(testsDir).parts
        if relativeParts and relativeParts[0] in folderMarkers:
            item.add_marker(getattr(pytest.mark, relativeParts[0]))
        if sys.platform != 'win32' and 'windows_only' in item.keywords:
            item.add_marker(skipWindowsOnly)


@pytest.fixture(autouse=True)
def releasedModifiers():
    """
    Release Ctrl, Alt or Shift after a test that simulated a click or a key with them. Qt keeps
    the modifiers of the last event, so the next test found the key still pressed.
    """
    yield
    widgets, gui = sys.modules.get('PyQt6.QtWidgets'), sys.modules.get('PyQt6.QtGui')
    if widgets is None or gui is None or not isinstance(widgets.QApplication.instance(), widgets.QApplication):
        return
    from PyQt6.QtCore import Qt
    if gui.QGuiApplication.keyboardModifiers() != Qt.KeyboardModifier.NoModifier:
        from PyQt6.QtTest import QTest
        QTest.mouseClick(widgets.QWidget(), Qt.MouseButton.LeftButton)


def pytest_addoption(parser):
    """Register the ``hang_timeout`` setting of pytest.ini."""
    parser.addini('hang_timeout', 'Seconds after which a running test is taken as hung '
                  '(0: no limit).', default='0')


def pytest_configure(config):
    """Keep a copy of the real error output, where the stacks of a hung test are written."""
    config.stash[hangStreamKey] = os.fdopen(os.dup(sys.__stderr__.fileno()), 'w')


def pytest_unconfigure(config):
    """Close the copy of the error output."""
    stream = config.stash.get(hangStreamKey, None)
    if stream is not None:
        stream.close()


@pytest.hookimpl(hookwrapper=True, trylast=True)
def pytest_runtest_protocol(item, nextitem):
    """Stop the run of a hung test, after printing the stacks of every thread.

    pytest's own ``faulthandler_timeout`` only prints the stacks and lets the test go on,
    so a test waiting for a stuck thread would still run until the CI job times out.
    """
    limit = float(item.config.getini('hang_timeout'))
    if limit > 0:
        stream = item.config.stash[hangStreamKey]
        faulthandler.dump_traceback_later(limit, exit=True, file=stream)
    try:
        yield
    finally:
        if limit > 0:
            faulthandler.cancel_dump_traceback_later()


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
def noSystemLanguage(monkeypatch):
    """The tests start in English, whatever the language of the computer that runs them."""
    monkeypatch.setattr('MyPackages.core.systemLanguage.systemLanguageCodes', lambda: [])


@pytest.fixture(autouse=True)
def blockExternalResources(request, monkeypatch):
    """Prevent real database connections, network access and file launches.

    The ``realdb`` tests keep pyodbc: they connect to the test database they are given.
    """
    try:
        import pyodbc
    except ImportError:
        # Without the ODBC driver manager nothing can connect anyway.
        pyodbc = None
    if request.node.get_closest_marker('realdb') is not None:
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


def runningThreadOf(window) -> bool:
    """Whether a thread that `window` keeps in its attributes (or as a child) still runs."""
    from PyQt6 import sip
    from PyQt6.QtCore import QThread
    threads = [value for value in vars(window).values() if isinstance(value, QThread)]
    threads += window.findChildren(QThread)
    return any(not sip.isdeleted(thread) and thread.isRunning() for thread in threads)


@pytest.fixture(autouse=True)
def deleteClosedMainWindows():
    """Delete the main windows closed by the test once it ends.

    A closed window stays in memory until the garbage collector frees it, later, in another
    test. Its timers go on meanwhile, and if one of them started a thread, the collector would
    destroy that thread while it runs, which aborts Python. A window whose threads still run is
    left as it is.
    """
    yield
    widgets = sys.modules.get('PyQt6.QtWidgets')
    if widgets is None or widgets.QApplication.instance() is None:
        return
    from PyQt6 import sip
    from PyQt6.QtCore import QCoreApplication, QEvent
    closed = [window for window in widgets.QApplication.topLevelWidgets()
              if type(window).__name__ == 'MainWindow' and not sip.isdeleted(window)
              and not window.isVisible() and not runningThreadOf(window)]
    for window in closed:
        window.deleteLater()
    if closed:
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
