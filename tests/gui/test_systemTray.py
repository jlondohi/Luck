# SPDX-License-Identifier: GPL-3.0-or-later
"""The tray icon is only shown on desktops that have a system tray.

On desktops without a tray (GNOME without an extension, WSLg), showing the icon only
produced a D-Bus error. The real MainWindow of test_MainWindow is used (temporary user
folder, mocked ODBC); the availability of the tray is patched.
"""
import logging

import pytest

from MyPackages import MainWindow as mainWindowModule
from MyPackages.MainWindow import MainWindow
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def buildWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch):
    windows = []

    def build(trayAvailable: bool):
        monkeypatch.setattr(mainWindowModule.QSystemTrayIcon, 'isSystemTrayAvailable',
                            staticmethod(lambda: trayAvailable))
        window = MainWindow(srcPath, userDataDir)
        qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
        windows.append(window)
        return window
    yield build
    for window in windows:
        window.close()


def testWithATrayTheIconAndItsMenuAreShown(buildWindow):
    window = buildWindow(trayAvailable=True)
    assert window.trayIcon.isVisible()
    #Stop, abandon (disabled without a running query) and close
    actions = window.trayIcon.contextMenu().actions()
    assert len(actions) == 3
    assert actions[1] is window.trayAbandonAction and not actions[1].isEnabled()


def testWithoutATrayTheIconIsNotShownAndThatIsLogged(buildWindow, caplog):
    with caplog.at_level(logging.INFO):
        window = buildWindow(trayAvailable=False)
    assert not window.trayIcon.isVisible()
    assert 'The desktop has no system tray' in caplog.text


def testWithoutATrayTheExecutionStatusStillUpdatesTheIcons(buildWindow):
    window = buildWindow(trayAvailable=False)
    window_methods.updateTrayIcon(window, window.i18nNes('execution', 'status', 'running'))
    assert window.windowIcon().cacheKey() == window.icon2.cacheKey()
    assert not window.trayIcon.isVisible()
