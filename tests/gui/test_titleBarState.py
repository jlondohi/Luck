# SPDX-License-Identifier: GPL-3.0-or-later
"""The maximize and restore buttons of the title bar follow the state of their window.

The title bar shows the maximize button while its window is not maximized and the restore
button while it is, also when the window is maximized or restored without the bar: by the
system (Windows + Up, the snap of Windows) or by the window manager. The main window, the
window of the unlinked results and a copy window are checked. The real MainWindow of
test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import polars as pl
import pytest
from PyQt6.QtWidgets import QApplication

from MyPackages.ResultCopyWindow import ResultCopyWindow
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def shownButton(titleBar):
    """The button of the bar that is shown: 'maximize' or 'restore'."""
    maximizeShown = not titleBar.bt_maximize.isHidden()
    restoreShown = not titleBar.bt_normalize.isHidden()
    assert maximizeShown != restoreShown
    return 'maximize' if maximizeShown else 'restore'


def windowOf(kind, mainWindow):
    """The window of the given kind, shown."""
    if kind == 'main':
        window = mainWindow
    elif kind == 'unlinked':
        window = mainWindow.unlinkResults()
    else:
        window = ResultCopyWindow(mainWindow, pl.DataFrame({'a': [1, 2]}), 'select', 'Script 1')
    window.show()
    QApplication.processEvents()
    return window


@pytest.mark.parametrize('kind', ['main', 'unlinked', 'copy'])
def testTheButtonsFollowTheWindowMaximizedWithoutTheBar(mainWindow, kind):
    window = windowOf(kind, mainWindow)
    titleBar = window.fm_title
    assert shownButton(titleBar) == 'maximize'
    #Maximized and restored on the window, as the system does
    window.showMaximized()
    QApplication.processEvents()
    assert window.isMaximized()
    assert shownButton(titleBar) == 'restore'
    window.showNormal()
    QApplication.processEvents()
    assert not window.isMaximized()
    assert shownButton(titleBar) == 'maximize'
    if window is not mainWindow:
        window.close()


def testTheButtonsOfTheBarStillWork(mainWindow):
    window = windowOf('main', mainWindow)
    window.fm_title.maximizeWindow()
    assert shownButton(window.fm_title) == 'restore'
    window.fm_title.restoreWindow()
    assert shownButton(window.fm_title) == 'maximize'
