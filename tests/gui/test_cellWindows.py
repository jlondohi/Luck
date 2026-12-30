# SPDX-License-Identifier: GPL-3.0-or-later
"""The windows with the content of a cell do not stay in memory.

Every failed query opens a window with its error (``MyResultTable.showCellInfo``), and
a double click on a cell opens one with its content. The window has the tab widget as
parent and was only hidden when it closed, so each one stayed in memory until LUCK
ended (about 1.4 MB each, seen after 50 abandoned queries). Now a closed window is
destroyed and the previous window is closed when a new one opens, unless the user
pinned it. The real MainWindow of test_MainWindow is used (temporary user folder,
mocked ODBC); the failed queries are status tables loaded in the result table.
"""
import polars as pl
from PyQt6 import sip
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication

from MyPackages.MyTooltip import MyTooltip
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def failedStatus(window, error):
    row = {'status': window.i18nNes('execution', 'status', 'failed'), 'query': 'select 1', 'params': '{}',
           'shape': '', 'time': '', 'resources': '', 'error': error, 'cls': 'console', 'saveAs': False}
    return pl.DataFrame([row])


def destroyClosedWindows():
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QApplication.processEvents()


def liveWindows(window):
    return [tooltip for tooltip in window.findChildren(MyTooltip) if not sip.isdeleted(tooltip)]


def testManyFailedQueriesLeaveOneWindow(mainWindow):
    result = mainWindow.current_result

    for number in range(20):
        result.loadData(failedStatus(mainWindow, f'error {number}'), 'status')
        destroyClosedWindows()

    windows = liveWindows(mainWindow)
    assert len(windows) == 1
    assert windows[0].textContent.toPlainText() == 'error 19'


def testAClosedWindowIsDestroyed(mainWindow):
    result = mainWindow.current_result
    result.loadData(failedStatus(mainWindow, 'error'), 'status')
    tooltip = result.tooltip

    tooltip.close()
    destroyClosedWindows()

    assert sip.isdeleted(tooltip)
    assert liveWindows(mainWindow) == []
    #A new window still opens after the previous one was destroyed
    result.loadData(failedStatus(mainWindow, 'second error'), 'status')
    assert len(liveWindows(mainWindow)) == 1


def testAPinnedWindowStaysWhenAnotherOpens(mainWindow):
    result = mainWindow.current_result
    result.loadData(failedStatus(mainWindow, 'pinned error'), 'status')
    pinned = result.tooltip
    pinned.toFix()

    result.loadData(failedStatus(mainWindow, 'new error'), 'status')
    destroyClosedWindows()

    assert not sip.isdeleted(pinned) and pinned.isVisible()
    assert len(liveWindows(mainWindow)) == 2
    #Its second click closes and destroys it
    pinned.toFix()
    destroyClosedWindows()
    assert sip.isdeleted(pinned)


def testClosingStopsTheTimers(mainWindow):
    result = mainWindow.current_result
    result.loadData(failedStatus(mainWindow, 'error'), 'status')
    tooltip = result.tooltip
    showTimer, blinkTimer = tooltip.showTimer, tooltip.blinkTimer
    assert blinkTimer.isActive()

    tooltip.close()

    assert not showTimer.isActive() and not blinkTimer.isActive()
