# SPDX-License-Identifier: GPL-3.0-or-later
"""A new script tab becomes the current tab once it is registered.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
``runQueries`` is replaced on the window, so no query is executed.
"""
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def currentTabData(window):
    return window.tabInfo[window.tabWidget.currentWidget().objectName()]


def testNewTabIsBoundAsTheCurrentTab(mainWindow):
    previousEditor = mainWindow.current_etlEditor

    mainWindow.newScriptTab()

    tabData = currentTabData(mainWindow)
    assert mainWindow.current_etlEditor is tabData['text_editor']
    assert mainWindow.current_etlEditor is not previousEditor
    assert mainWindow.current_result is tabData['result']
    assert mainWindow.current_pManager is tabData['params_manager']
    assert mainWindow.current_tabName == mainWindow.tabWidget.currentWidget().objectName()


def testQueryOfANewTabRunsItsOwnText(mainWindow):
    mainWindow.current_etlEditor.setPlainText('select 1 as previousTab')
    sent = []
    mainWindow.runQueries = lambda queries, *args, **kwargs: sent.append(queries)

    mainWindow.newScriptTab()
    #Typed in the editor of the new tab, as the user does
    currentTabData(mainWindow)['text_editor'].setPlainText('select 2 as newTab')
    mainWindow.runShortTask()

    assert len(sent) == 1 and 'newTab' in sent[0] and 'previousTab' not in sent[0]


def testEmptyNewTabRunsNothing(mainWindow):
    mainWindow.current_etlEditor.setPlainText('select 1 as previousTab')
    sent = []
    mainWindow.runQueries = lambda queries, *args, **kwargs: sent.append(queries)

    mainWindow.newScriptTab()
    mainWindow.runShortTask()

    assert sent == []


def testOpenedFileShowsTheParametersOfItsCompanionFile(mainWindow, tmp_path):
    script = tmp_path / 'query.sql'
    script.write_text("select '{p1}' as value", encoding='utf-8')
    (tmp_path / 'query.sqlp').write_text("'{p1}': abc\n", encoding='utf-8')

    mainWindow.newScriptTab(str(script))

    paramsManager = currentTabData(mainWindow)['params_manager']
    assert dict(paramsManager.parameterBag) == {'{p1}': 'abc'}
    assert paramsManager.layout().count() > 0
