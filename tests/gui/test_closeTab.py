# SPDX-License-Identifier: GPL-3.0-or-later
"""Which tabs can be closed, and which are saved in the session.

Only script tabs (the tabs with data in ``tabInfo``) are closed and saved; the Ecosystem
tab is neither. The title of a tab plays no part, so a script such as 'Logistics.sql'
behaves as any other. The real MainWindow of test_MainWindow is used (temporary user
folder, mocked ODBC).
"""
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

from MyPackages.SessionHandler import SessionHandler


def tabIndex(window, name):
    return next(i for i in range(window.tabWidget.count())
                if window.tabWidget.widget(i).objectName() == name)


def testAScriptTitledLogisticsIsSavedRestoredAndClosed(mainWindow):
    mainWindow.newScriptTab()
    name = mainWindow.current_tabName
    mainWindow.current_etlEditor.setPlainText('')        #nothing to save: closed without asking
    mainWindow.tabWidget.setTabText(tabIndex(mainWindow, name), 'Logistics.sql')
    mainWindow.current_etlEditor.setPlainText('SELECT 1')

    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    saved = SessionHandler(mainWindow).session
    assert 'SELECT 1' in [tab['text_editor'] for key, tab in saved.items() if key != 'version']

    mainWindow.current_etlEditor.setPlainText('')
    count = mainWindow.tabWidget.count()
    mainWindow.closeTab(tabIndex(mainWindow, name))

    assert mainWindow.tabWidget.count() == count - 1
    assert name not in mainWindow.tabInfo


def testTheEcosystemTabIsNotClosedNorSaved(mainWindow):
    ecosystem = tabIndex(mainWindow, 'ecosystemTab')
    count = mainWindow.tabWidget.count()

    mainWindow.closeTab(ecosystem)

    assert mainWindow.tabWidget.count() == count
    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    saved = SessionHandler(mainWindow).session
    assert len([key for key in saved if key != 'version']) == len(mainWindow.tabInfo)


# --- Closed tabs are freed ------------------------------------------------------------

import polars as pl
from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QApplication

from MyPackages.MyResultTable import MyResultTable


def deleteClosedWidgets():
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QApplication.processEvents()


def closeCurrent(window):
    window.current_etlEditor.setPlainText('')
    window.closeTab(window.tabWidget.currentIndex())


def testClosedTabsWithResultsAreFreed(mainWindow):
    """removeTab does not delete the page: the editor, the results and their frames stayed
    in memory until LUCK closed."""
    opened = []
    for number in range(5):
        mainWindow.newScriptTab()
        mainWindow.current_result.loadData(pl.DataFrame({'n': list(range(1000))}), 'result')
        opened.append((mainWindow.current_result, mainWindow.current_etlEditor))
    for _ in range(5):
        closeCurrent(mainWindow)
    deleteClosedWidgets()

    tables = mainWindow.findChildren(MyResultTable)
    assert all(sip.isdeleted(result) and sip.isdeleted(editor) for result, editor in opened)
    assert not any(table in tables for table, _ in opened if not sip.isdeleted(table))


def testTheModelAndDelegateOfAClosedTabAreFreed(mainWindow):
    """The model and the delegate of a results table had the main window as QObject parent,
    so they and the frames of the model outlived the closed table."""
    mainWindow.newScriptTab()
    result = mainWindow.current_result
    result.loadData(pl.DataFrame({'n': list(range(1000))}), 'result')
    model, delegate = result.model, result.delegate
    assert QObject.parent(model) is result and QObject.parent(delegate) is result

    closeCurrent(mainWindow)
    deleteClosedWidgets()

    assert sip.isdeleted(model) and sip.isdeleted(delegate)


def testClosingATabWithUnlinkedResultsFreesItsTable(mainWindow):
    window = mainWindow.unlinkResults()
    mainWindow.newScriptTab()
    closed = mainWindow.current_result

    closeCurrent(mainWindow)
    deleteClosedWidgets()

    assert sip.isdeleted(closed)
    assert window.tabBar.count() == mainWindow.tabWidget.count()
    assert all(not sip.isdeleted(result) for result, _ in mainWindow.unlinkedResults.values())
    mainWindow.syncUnlinkedWindow()                     #no deleted table is touched later
    mainWindow.relinkResults()                          #the splits of the tabs move again


def testTheSplitsOfTheWindowNoLongerReachAClosedTab(mainWindow):
    mainWindow.newScriptTab()
    closeCurrent(mainWindow)
    deleteClosedWidgets()

    mainWindow.syncSplitterH(200)
    mainWindow.syncSplitterV(100)


def testClosingATabWhoseParenthesesWaitRaisesNoError(mainWindow):
    mainWindow.newScriptTab()
    editor = mainWindow.current_etlEditor
    mainWindow.pendingParentheses[editor] = 'SELECT (1)'

    closeCurrent(mainWindow)
    deleteClosedWidgets()
    from MyPackages.utils.plain_text_edit_methods import sendPendingParenthesisText
    sendPendingParenthesisText(mainWindow)

    assert editor not in mainWindow.pendingParentheses


def testClosingATabForgetsItsSearchWindow(mainWindow):
    mainWindow.newScriptTab()
    editor = mainWindow.current_etlEditor
    name = editor.objectName()
    mainWindow.searchText()
    assert name in mainWindow.dict_MySearchWidget

    closeCurrent(mainWindow)
    deleteClosedWidgets()

    assert name not in mainWindow.dict_MySearchWidget
    mainWindow.moveMySearchWidget(mainWindow.current_etlEditor)  #no deleted window is moved


def testACopyOfTheResultsOutlivesItsTab(mainWindow):
    mainWindow.newScriptTab()
    mainWindow.current_result.loadData(pl.DataFrame({'n': [1, 2]}), 'result')
    copyWindow = mainWindow.copyResultsToWindow()

    closeCurrent(mainWindow)
    deleteClosedWidgets()

    assert not sip.isdeleted(copyWindow)
    assert copyWindow.result.model.ResultDF['n'].to_list() == [1, 2]
    copyWindow.close()


def testClosingTheBoundTabFromTheEcosystemBindsAnotherScript(mainWindow):
    mainWindow.newScriptTab()
    kept = mainWindow.current_tabName
    mainWindow.newScriptTab()
    closing = mainWindow.current_tabName
    mainWindow.tabWidget.setCurrentIndex(tabIndex(mainWindow, 'ecosystemTab'))
    assert mainWindow.current_tabName == closing        #the Ecosystem tab changes no binding

    mainWindow.tabInfo[closing]['text_editor'].setPlainText('')
    mainWindow.closeTab(tabIndex(mainWindow, closing))
    deleteClosedWidgets()

    assert mainWindow.current_tabName != closing
    assert mainWindow.current_tabName in mainWindow.tabInfo
    assert not sip.isdeleted(mainWindow.current_etlEditor)
    assert kept in mainWindow.tabInfo
    mainWindow.tabChanged()                              #the status bar reads the bound result


def testClosingTheLastScriptOpensAnEmptyOne(mainWindow):
    for name in list(mainWindow.tabInfo):
        mainWindow.tabInfo[name]['text_editor'].setPlainText('')
        mainWindow.closeTab(tabIndex(mainWindow, name))
    deleteClosedWidgets()

    assert len(mainWindow.tabInfo) == 1
    assert mainWindow.current_tabName in mainWindow.tabInfo
    assert not sip.isdeleted(mainWindow.current_etlEditor)
    assert mainWindow.current_etlEditor.toPlainText() == ''


# --- Scripts saved with a UTF-8 byte order mark -------------------------------------------

def testAScriptWithABomOpensWithoutItAndIsUnchanged(mainWindow, tmp_path):
    import codecs
    script = tmp_path / 'bom.sql'
    script.write_bytes(codecs.BOM_UTF8 + b'SELECT 1')

    mainWindow.newScriptTab(script.as_posix())

    assert mainWindow.current_etlEditor.toPlainText() == 'SELECT 1'
    assert mainWindow.unsavedChanges(mainWindow.current_tabName) is False


def testTheMenuClosesTheTabShown(mainWindow):
    mainWindow.newScriptTab()
    name = mainWindow.current_tabName
    assert mainWindow.actionCloseTab in mainWindow.menuFile.actions()

    mainWindow.actionCloseTab.trigger()

    assert name not in mainWindow.tabInfo


def testTheMenuKeepsATabWhenTheUserCancels(mainWindow, monkeypatch):
    mainWindow.newScriptTab()
    name = mainWindow.current_tabName
    mainWindow.current_etlEditor.setPlainText('SELECT 1')
    monkeypatch.setattr(mainWindow, 'showDialogSavingChanges', lambda: QMessageBox.StandardButton.Cancel)

    mainWindow.actionCloseTab.trigger()

    assert name in mainWindow.tabInfo


def testTheMenuDoesNotCloseTheEcosystemTab(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(tabIndex(mainWindow, 'ecosystemTab'))
    count = mainWindow.tabWidget.count()

    mainWindow.actionCloseTab.trigger()

    assert mainWindow.tabWidget.count() == count


def testTheMenuClosesASettingsTab(mainWindow):
    mainWindow.openSettingsFile('config_templates.yaml')

    mainWindow.actionCloseTab.trigger()

    assert mainWindow.settingsTabs == {}


def testTheUnlinkedResultsFollowATabClosedFromTheMenu(mainWindow):
    mainWindow.newScriptTab()
    window = mainWindow.unlinkResults()

    mainWindow.actionCloseTab.trigger()

    assert window.tabBar.count() == mainWindow.tabWidget.count()
    mainWindow.relinkResults()
