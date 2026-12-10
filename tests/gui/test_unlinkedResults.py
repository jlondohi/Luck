"""The unlink button shows the results of the tabs in a second window (LUCK-112).

While the results are unlinked, the main window shows only the code and the second
window shows the result table of the current tab; both windows show the same tabs and
choosing one in either window chooses it in both. The ecosystem tab shows a message in
the second window. The expand button of the main window, the collapse button and the
close button of the second window, and closing LUCK, link the results again. The real
MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import polars as pl
from PyQt6 import sip
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication, QSplitter

from MyPackages.MyResultTable import MyResultTable
from MyPackages.UnlinkedResultsWindow import UnlinkedResultsWindow
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def destroyClosedWindows():
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QApplication.processEvents()


def scriptResults(window):
    return [tabData['result'] for tabData in window.tabInfo.values()]


def isLinked(result):
    """A linked result is the second widget of the splitter of its tab, next to the code."""
    splitter = result.parentWidget()
    return isinstance(splitter, QSplitter) and splitter.indexOf(result) == 1


def testTheUnlinkButtonMovesTheResultsToASecondWindow(mainWindow):
    titleBar = mainWindow.fm_title
    mainWindow.tabWidget.setCurrentIndex(1)
    result = mainWindow.current_result

    assert not titleBar.bt_unlink.isHidden()
    titleBar.bt_unlink.click()

    window = mainWindow.unlinkedWindow
    assert isinstance(window, UnlinkedResultsWindow) and window.isVisible()
    assert window.isWindow() and not isLinked(result)
    assert window.stack.currentWidget() is result
    #The main window shows only the code, and the expand button links the results again
    assert titleBar.bt_unlink.isHidden() and titleBar.bt_panelize.isHidden()
    assert not titleBar.bt_expand.isHidden()
    #The functions that go through the results of the central widget still find them
    assert result in mainWindow.centralWidget().findChildren(MyResultTable)


def testBothWindowsShowTheSameTab(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(1)
    first = mainWindow.current_result
    window = mainWindow.unlinkResults()

    mainWindow.newScriptTab()
    second = mainWindow.current_result
    assert second is not first and not isLinked(second)
    assert window.tabBar.count() == mainWindow.tabWidget.count() == 3
    assert [window.tabBar.tabText(i) for i in range(3)] == [mainWindow.tabWidget.tabText(i) for i in range(3)]
    assert window.stack.currentWidget() is second

    #A tab chosen in the second window is chosen in the main window
    window.tabBar.setCurrentIndex(1)
    assert mainWindow.tabWidget.currentIndex() == 1
    assert window.stack.currentWidget() is first
    #And a tab chosen in the main window is chosen in the second window
    mainWindow.tabWidget.setCurrentIndex(2)
    assert window.tabBar.currentIndex() == 2
    assert window.stack.currentWidget() is second


def testTheEcosystemTabShowsAMessage(mainWindow):
    window = mainWindow.unlinkResults()

    mainWindow.tabWidget.setCurrentIndex(0)

    assert window.tabBar.currentIndex() == 0
    assert window.stack.currentWidget() is window.lbl_message
    assert window.lbl_message.text() == mainWindow.i18nNes('tab-result', 'unlinked', 'no-results')


def testQueriesStillShowTheirResultsAndTheRowsAndColumns(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(1)
    window = mainWindow.unlinkResults()

    mainWindow.current_result.loadData(pl.DataFrame({'id': [1, 2, 3]}), 'result')
    mainWindow.tabChanged()

    assert window.stack.currentWidget().model.ResultDF.height == 3
    assert window.lbl_rowsCols.text() == mainWindow.bt_rowsCols.text()
    assert '3' in window.lbl_rowsCols.text()


def testAClosedTabGivesItsResultBack(mainWindow):
    window = mainWindow.unlinkResults()
    mainWindow.newScriptTab()
    closed = mainWindow.current_result

    mainWindow.tabWidget.tabCloseRequested.emit(mainWindow.tabWidget.currentIndex())

    assert window.tabBar.count() == mainWindow.tabWidget.count() == 2
    assert isLinked(closed)
    assert closed not in [mainWindow.unlinkedResults[key][0] for key in mainWindow.unlinkedResults]


def testTheExpandButtonLinksTheResultsAgain(mainWindow):
    titleBar = mainWindow.fm_title
    mainWindow.newScriptTab()
    window = mainWindow.unlinkResults()

    titleBar.bt_expand.click()
    destroyClosedWindows()

    assert mainWindow.unlinkedWindow is None and sip.isdeleted(window)
    assert all(isLinked(result) for result in scriptResults(mainWindow))
    assert mainWindow.unlinkedResults == {}
    #The original presentation of LUCK
    assert not titleBar.bt_unlink.isHidden() and not titleBar.bt_expand.isHidden()
    assert titleBar.bt_panelize.isHidden()
    #The results can be unlinked again
    assert mainWindow.unlinkResults() is not None


def testTheCollapseAndCloseButtonsOfTheSecondWindowLinkTheResultsAgain(mainWindow):
    for buttonName in ('bt_collapse', 'bt_close'):
        window = mainWindow.unlinkResults()
        button = window.bt_collapse if buttonName == 'bt_collapse' else window.fm_title.bt_close

        button.click()
        destroyClosedWindows()

        assert mainWindow.unlinkedWindow is None and sip.isdeleted(window), buttonName
        assert all(isLinked(result) for result in scriptResults(mainWindow)), buttonName


def testLinkingAgainBringsBackTheSplitOfEveryTab(mainWindow):
    """The results came back hidden, with width 0, in the three ways (LUCK-116)."""
    mainWindow.resize(1200, 800)
    mainWindow.newScriptTab()
    mainWindow.newScriptTab()
    mainWindow.tabWidget.setCurrentIndex(1)
    destroyClosedWindows()

    for way in ('expand', 'collapse', 'close'):
        window = mainWindow.unlinkResults()
        destroyClosedWindows()
        {'expand': mainWindow.fm_title.bt_expand, 'collapse': window.bt_collapse,
         'close': window.fm_title.bt_close}[way].click()
        destroyClosedWindows()

        for index in range(1, mainWindow.tabWidget.count()):
            mainWindow.tabWidget.setCurrentIndex(index)
            destroyClosedWindows()
            result = mainWindow.current_result
            codeWidth, resultWidth = result.parentWidget().sizes()
            assert not result.isHidden(), (way, index)
            assert resultWidth > 0 and codeWidth > 0, (way, index)
            assert abs(codeWidth / (codeWidth + resultWidth) - 0.6) < 0.05, (way, index)


def testClosingLuckLinksTheResultsAndClosesTheSecondWindow(mainWindow, userDataDir):
    window = mainWindow.unlinkResults()
    results = scriptResults(mainWindow)

    assert mainWindow.close()
    destroyClosedWindows()

    assert sip.isdeleted(window)
    assert all(not sip.isdeleted(result) and isLinked(result) for result in results)
    assert (userDataDir / 'Sessions' / 'session.json').is_file()


#The buttons of the main window in the second window, without the menus (LUCK-117)
#----------------------------------------------------------------------------------
mainButtonNames = ('bt_downloads', 'bt_baseSetter', 'bt_light', 'bt_dark', 'bt_export',
                   'bt_panelize', 'bt_expand', 'bt_unlink')
menuButtonNames = ('bt_edit', 'bt_select', 'bt_view', 'bt_go', 'bt_sql', 'bt_ai', 'bt_help')


def testTheSecondWindowHasTheButtonsOfTheMainWindowWithoutItsMenus(mainWindow):
    window = mainWindow.unlinkResults()
    titleBar = window.fm_title

    for name in mainButtonNames:
        button = getattr(titleBar, name)
        assert button.receivers(button.clicked) >= 1, name
        assert button.shortcut() == getattr(mainWindow.fm_title, name).shortcut(), name
    for name in menuButtonNames:
        assert not hasattr(titleBar, name), name
    assert titleBar.bt_file.isHidden()
    #The same buttons are shown as in the main window, and the three that link again
    for name in ('bt_downloads', 'bt_baseSetter', 'bt_light', 'bt_export', 'bt_panelize', 'bt_expand', 'bt_unlink'):
        assert not getattr(titleBar, name).isHidden(), name
    assert titleBar.bt_dark.isHidden()


def testLightAndDarkChangeBothWindows(mainWindow):
    window = mainWindow.unlinkResults()

    window.fm_title.bt_light.click()
    for titleBar in (mainWindow.fm_title, window.fm_title):
        assert titleBar.bt_light.isHidden() and not titleBar.bt_dark.isHidden()
    assert all(result.delegate.rType == 'base' for result in scriptResults(mainWindow))

    #From the main window too
    mainWindow.fm_title.bt_dark.click()
    for titleBar in (mainWindow.fm_title, window.fm_title):
        assert not titleBar.bt_light.isHidden() and titleBar.bt_dark.isHidden()


def testTheBaseSetterChangesBothWindows(mainWindow):
    window = mainWindow.unlinkResults()

    window.fm_title.bt_baseSetter.click()

    assert mainWindow.cfg_session.index['baseSetter'] is True
    for titleBar in (mainWindow.fm_title, window.fm_title):
        assert titleBar.bt_baseSetter.property('baseSetter') is True
    assert window.fm_title.bt_baseSetter.toolTip() == mainWindow.fm_title.bt_baseSetter.toolTip()

    mainWindow.fm_title.bt_baseSetter.click()
    assert window.fm_title.bt_baseSetter.property('baseSetter') is False


def testTheDownloadsAndExportButtonsUseTheMainWindow(mainWindow, monkeypatch):
    calls = []
    monkeypatch.setattr(mainWindow, 'openDownloadsFolder', lambda *args: calls.append('downloads'))
    mainWindow.tabWidget.setCurrentIndex(1)
    mainWindow.current_result.loadData(pl.DataFrame({'id': [1]}), 'result')
    window = mainWindow.unlinkResults()

    window.fm_title.bt_downloads.click()
    window.fm_title.bt_export.click()

    assert calls == ['downloads']
    assert len(mainWindow.resultCopyWindows) == 1


def testTheExpandAndUnlinkButtonsOfTheSecondWindowLinkTheResultsAgain(mainWindow):
    for name in ('bt_expand', 'bt_unlink'):
        window = mainWindow.unlinkResults()

        getattr(window.fm_title, name).click()
        destroyClosedWindows()

        assert mainWindow.unlinkedWindow is None and sip.isdeleted(window), name
        assert all(isLinked(result) for result in scriptResults(mainWindow)), name
    #The buttons of the main window still work after the second window was destroyed
    mainWindow.fm_title.bt_light.click()
    assert mainWindow.fm_title.bt_light.isHidden()
