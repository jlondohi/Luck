# SPDX-License-Identifier: GPL-3.0-or-later
"""The export button copies the results of the tab to an independent window.

The copy shows the results as they are shown in the tab (filters and order), keeps
them when the tab runs other queries, and has a one-line note that is also the window
title. A status table or a tab without results opens nothing and warns the user. The
copies are destroyed when they close and close with LUCK. The real MainWindow of
test_MainWindow is used (temporary user folder, mocked ODBC); the results are loaded
in the result table of the script tab.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6 import sip
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QFont, QMouseEvent
from PyQt6.QtWidgets import QApplication, QMessageBox

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def messageBox(monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', box)
    return box


def showResults(window, df):
    window.tabWidget.setCurrentIndex(1)
    result = window.tabInfo[window.tabWidget.currentWidget().objectName()]['result']
    result.loadData(df, 'result', drop_bkp=True)
    return result


def destroyClosedWindows():
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QApplication.processEvents()


def testTheExportButtonIsShownAndOpensTheCopy(mainWindow):
    button = mainWindow.fm_title.bt_export
    showResults(mainWindow, pl.DataFrame({'id': [1, 2]}))

    assert not button.isHidden()
    button.click()

    assert len(mainWindow.resultCopyWindows) == 1
    copyWindow = mainWindow.resultCopyWindows[0]
    assert isinstance(copyWindow, ResultCopyWindow) and copyWindow.isVisible()
    assert copyWindow.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert copyWindow.result.model.ResultDF.equals(pl.DataFrame({'id': [1, 2]}))


def testTheCopyShowsWhatTheTabShowsAndKeepsItAfterANewQuery(mainWindow):
    result = showResults(mainWindow, pl.DataFrame({'id': [3, 1, 2], 'name': ['c', 'a', 'b']}))
    #The tab shows the results filtered
    result.model.setDataFrame(result.model.ResultDF.filter(pl.col('id') > 1))

    copyWindow = mainWindow.copyResultsToWindow()
    showResults(mainWindow, pl.DataFrame({'other': ['new query']}))

    assert copyWindow.result.model.ResultDF.equals(pl.DataFrame({'id': [3, 2], 'name': ['c', 'b']}))
    assert copyWindow.result.rType == 'result'


def testTheNoteIsTheWindowTitle(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    baseTitle = copyWindow.windowTitle()

    assert mainWindow.i18nNes('tab-result', 'copy-window', 'title') in baseTitle
    assert copyWindow.qle_note.placeholderText() == mainWindow.i18nNes('tab-result', 'copy-window', 'note')
    copyWindow.qle_note.setText('  Sales of May  ')
    assert copyWindow.windowTitle() == 'Sales of May'
    copyWindow.qle_note.clear()
    assert copyWindow.windowTitle() == baseTitle


def testAStatusTableOrAnEmptyTabOpensNothing(mainWindow, messageBox):
    result = showResults(mainWindow, pl.DataFrame())
    assert mainWindow.copyResultsToWindow() is None

    result.rType = 'status'
    result.model.setDataFrame(pl.DataFrame({'status': ['ok']}))
    assert mainWindow.copyResultsToWindow() is None

    #The ecosystem tab has no results
    mainWindow.tabWidget.setCurrentIndex(0)
    assert mainWindow.copyResultsToWindow() is None

    assert mainWindow.resultCopyWindows == []
    assert messageBox.return_value.exec.call_count == 3
    messageBox.return_value.setText.assert_called_with(mainWindow.i18nNes('tab-result', 'copy-window', 'no-results'))


def testAClosedCopyIsDestroyed(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()

    copyWindow.close()
    destroyClosedWindows()

    assert sip.isdeleted(copyWindow)
    assert mainWindow.resultCopyWindows == []


def testClosingTheCopyDoesNotChangeTheSavedGeometry(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    geometry = list(mainWindow.cfg_session.index.get('prede_geo'))
    copyWindow.resize(copyWindow.width() + 50, copyWindow.height() + 50)

    point = QPointF(10, 10)
    copyWindow.mouseReleaseEvent(QMouseEvent(QEvent.Type.MouseButtonRelease, point, point,
                                             Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton,
                                             Qt.KeyboardModifier.NoModifier))
    copyWindow.close()

    assert mainWindow.cfg_session.index.get('prede_geo') == geometry


def testClosingLuckClosesTheCopies(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copies = [mainWindow.copyResultsToWindow() for _ in range(2)]

    assert mainWindow.close()
    destroyClosedWindows()

    assert all(sip.isdeleted(copyWindow) for copyWindow in copies)
    assert mainWindow.resultCopyWindows == []


def testThePinButtonKeepsTheCopyAboveLuckOnly(mainWindow):
    """The main window owns a pinned copy: above LUCK, not above other applications.

    The first version changed the transient parent of the shown window, which Windows
    does not apply until the window is shown again: the button did nothing. Now the copy
    becomes a window child of the main window, created again with it as owner.
    """
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    copyWindow.setGeometry(150, 120, 640, 480)
    geometry = copyWindow.geometry()
    button = copyWindow.bt_pin

    #In the title bar, before the window buttons
    titleLayout = copyWindow.fm_title.layout
    assert button.parentWidget() is copyWindow.fm_title
    assert titleLayout.indexOf(button) < titleLayout.indexOf(copyWindow.fm_title.bt_minimize)
    assert button.isCheckable() and not button.isChecked()
    assert copyWindow.parentWidget() is None
    assert button.toolTip() == mainWindow.i18nNes('tab-result', 'copy-window', 'pin')

    button.click()
    assert button.isChecked()
    assert copyWindow.parentWidget() is mainWindow and copyWindow.isWindow() and copyWindow.isVisible()
    assert copyWindow.windowHandle().transientParent() is mainWindow.windowHandle()
    assert copyWindow.windowFlags() & Qt.WindowType.FramelessWindowHint
    #Not above every application
    assert not copyWindow.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    assert copyWindow.geometry() == geometry
    assert button.toolTip() == mainWindow.i18nNes('tab-result', 'copy-window', 'unpin')

    button.click()
    assert not button.isChecked()
    assert copyWindow.parentWidget() is None and copyWindow.isVisible()
    assert copyWindow.windowHandle().transientParent() is None
    assert copyWindow.geometry() == geometry
    assert button.toolTip() == mainWindow.i18nNes('tab-result', 'copy-window', 'pin')
    #The copy still has its results
    assert copyWindow.result.model.ResultDF.equals(pl.DataFrame({'id': [1]}))

def testAPinnedCopyStillClosesWithLuck(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    copyWindow.bt_pin.click()

    assert mainWindow.close()
    destroyClosedWindows()

    assert sip.isdeleted(copyWindow)


def testWithTheResultsUnlinkedAPinnedCopyStaysAboveTheResults(mainWindow):
    """Unlinked, the user compares values in the window of the results."""
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    pinnedBefore = mainWindow.copyResultsToWindow()
    pinnedBefore.bt_pin.click()
    unpinned = mainWindow.copyResultsToWindow()

    resultsWindow = mainWindow.unlinkResults()
    destroyClosedWindows()
    #A copy pinned before unlinking moves to the window of the results
    assert pinnedBefore.parentWidget() is resultsWindow and pinnedBefore.isVisible()
    assert pinnedBefore.windowHandle().transientParent() is resultsWindow.windowHandle()
    assert unpinned.parentWidget() is None
    #A copy pinned while unlinked goes there too
    unpinned.bt_pin.click()
    assert unpinned.parentWidget() is resultsWindow

    #Linked again with the close button: the copies go back to the main window, alive
    resultsWindow.fm_title.bt_close.click()
    destroyClosedWindows()
    for copyWindow in (pinnedBefore, unpinned):
        assert not sip.isdeleted(copyWindow) and copyWindow.isVisible()
        assert copyWindow.bt_pin.isChecked()
        assert copyWindow.parentWidget() is mainWindow
        assert copyWindow.windowHandle().transientParent() is mainWindow.windowHandle()
        assert copyWindow.result.model.ResultDF.equals(pl.DataFrame({'id': [1]}))
    assert sip.isdeleted(resultsWindow)


def testClosingLuckWhileUnlinkedClosesThePinnedCopies(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    copyWindow.bt_pin.click()
    mainWindow.unlinkResults()

    assert mainWindow.close()
    destroyClosedWindows()

    assert sip.isdeleted(copyWindow)
    assert mainWindow.resultCopyWindows == []


def testTheCopiesFollowTheChangesOfFontProfileAndLight(mainWindow):
    """Pinned or not, linked or unlinked, the copies follow the main window."""
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    free = mainWindow.copyResultsToWindow()
    pinned = mainWindow.copyResultsToWindow()
    pinned.bt_pin.click()

    for unlinked in (False, True):
        if unlinked:
            mainWindow.unlinkResults()
        tables = mainWindow.resultTables()
        assert free.result in tables and pinned.result in tables, unlinked
        assert len(tables) == len(set(map(id, tables))), unlinked

        #Font of the results
        newFont = QFont(free.result.font())
        newFont.setPointSize(newFont.pointSize() + 3 + int(unlinked))
        mainWindow.applyFontSize(newFont, 'result')
        assert free.result.font().pointSize() == pinned.result.font().pointSize() == newFont.pointSize()

        #Light and dark
        mainWindow.fm_title.bt_light.click()
        assert free.result.delegate.rType == pinned.result.delegate.rType == 'base'
        mainWindow.fm_title.bt_dark.click()
        assert free.result.delegate.rType == pinned.result.delegate.rType == 'result'


def testAClosedCopyIsNoLongerReached(mainWindow):
    showResults(mainWindow, pl.DataFrame({'id': [1]}))
    copyWindow = mainWindow.copyResultsToWindow()
    copyWindow.close()
    destroyClosedWindows()

    assert all(not sip.isdeleted(table) for table in mainWindow.resultTables())
    mainWindow.fm_title.bt_light.click()


#The copy fits small results
#--------------------------------------
def initialSize(window):
    """Two thirds of the window, at most the free area of its screen."""
    geometry = window.geometry()
    area = window.screen().availableGeometry()
    return (min(area.width(), max(600, geometry.width() * 2 // 3)),
            min(area.height(), max(400, geometry.height() * 2 // 3)))


def scrollBarsShown(copyWindow):
    QApplication.processEvents()
    table = copyWindow.result
    return table.horizontalScrollBar().maximum() > 0, table.verticalScrollBar().maximum() > 0


def testSmallResultsMakeTheCopySmallerAndAllVisible(mainWindow):
    mainWindow.resize(1400, 900)
    showResults(mainWindow, pl.DataFrame({'id': [1, 2, 3], 'name': ['a', 'b', 'c']}))
    width, height = initialSize(mainWindow)

    copyWindow = mainWindow.copyResultsToWindow()

    assert copyWindow.width() < width and copyWindow.height() < height
    assert scrollBarsShown(copyWindow) == (False, False)
    #Not smaller than the title bar needs
    assert copyWindow.width() >= copyWindow.minimumSizeHint().width()


def testLargeResultsKeepTheInitialSize(mainWindow):
    mainWindow.resize(1400, 900)
    showResults(mainWindow, pl.DataFrame({f'column {n}': list(range(500)) for n in range(40)}))

    copyWindow = mainWindow.copyResultsToWindow()

    assert (copyWindow.width(), copyWindow.height()) == initialSize(mainWindow)


def testEachDimensionFitsOnItsOwn(mainWindow):
    mainWindow.resize(1400, 900)
    width, height = initialSize(mainWindow)

    #Few columns and many rows: narrower, same height, no horizontal scroll bar
    showResults(mainWindow, pl.DataFrame({'id': list(range(500))}))
    tall = mainWindow.copyResultsToWindow()
    assert tall.width() < width and tall.height() == height
    assert scrollBarsShown(tall) == (False, True)

    #Many columns and few rows: lower, same width, no vertical scroll bar
    showResults(mainWindow, pl.DataFrame({f'column {n}': [n] for n in range(40)}))
    wide = mainWindow.copyResultsToWindow()
    assert wide.width() == width and wide.height() < height
    assert scrollBarsShown(wide) == (True, False)
