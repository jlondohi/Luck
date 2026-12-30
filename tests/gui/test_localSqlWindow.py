# SPDX-License-Identifier: GPL-3.0-or-later
"""A query over the results of the tabs runs locally and opens its rows in an independent window.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC); the
results are loaded in the result table of the script tab and of a copy window.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QMessageBox

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

dogs = pl.DataFrame({'id': [1, 2, 3], 'name': ['Luck', 'Canela', 'Nieve']})
ages = pl.DataFrame({'id': [2, 3], 'age': [5, 7]})


def showResults(window, df, fetched=False):
    window.tabWidget.setCurrentIndex(1)
    tabData = window.tabInfo[window.tabWidget.currentWidget().objectName()]
    tabData['fetched'] = fetched
    result = tabData['result']
    result.loadData(df, 'result', drop_bkp=True)
    return result


def writeQuery(window, text, select=False):
    editor = window.current_etlEditor
    editor.setPlainText(text)
    cursor = editor.textCursor()
    if select:
        cursor.select(QTextCursor.SelectionType.Document)
    else:
        cursor.setPosition(0)
    editor.setTextCursor(cursor)


@pytest.fixture
def messages(monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', box)
    return box


def testTheMenuOffersTheLocalQuery(mainWindow):
    assert mainWindow.actionQueryResults in mainWindow.menuSQL.actions()
    assert mainWindow.actionQueryResults.text() == mainWindow.i18nNes('sql', 'query-results')


def testATabAndACopyAreJoinedInAWindow(mainWindow):
    showResults(mainWindow, dogs)
    copyWindow = mainWindow.copyResultsToWindow()
    copyName = window_methods.localTables([(copyWindow.windowTitle(), None)]).popitem()[0]
    tabName = window_methods.localTables([(mainWindow.tabWidget.tabText(1).strip(), None)]).popitem()[0]
    showResults(mainWindow, ages)
    writeQuery(mainWindow, f'SELECT c.name, t.age FROM {tabName} t JOIN {copyName} c ON t.id = c.id ORDER BY t.id;')

    mainWindow.actionQueryResults.trigger()

    localWindow = mainWindow.resultCopyWindows[-1]
    assert isinstance(localWindow, ResultCopyWindow) and localWindow.isVisible()
    assert localWindow.result.model.ResultDF.rows() == [('Canela', 5), ('Nieve', 7)]
    assert mainWindow.i18nNes('tab-result', 'local-sql', 'title') in localWindow.windowTitle()
    assert tabName in localWindow.windowTitle() and copyName in localWindow.windowTitle()
    localWindow.close()
    copyWindow.close()


def testTheSelectionIsRunInsteadOfTheQueryOfTheCursor(mainWindow):
    showResults(mainWindow, dogs)
    tabName = window_methods.localTables([(mainWindow.tabWidget.tabText(1).strip(), None)]).popitem()[0]
    writeQuery(mainWindow, f'SELECT count(*) AS n\nFROM {tabName}', select=True)

    localWindow = mainWindow.queryResultsLocally()

    assert localWindow.result.model.ResultDF.rows() == [(3,)]
    localWindow.close()


def testAPartialResultIsNamedInTheTitle(mainWindow):
    showResults(mainWindow, dogs, fetched=True)
    tabName = window_methods.localTables([(mainWindow.tabWidget.tabText(1).strip(), None)]).popitem()[0]
    writeQuery(mainWindow, f'SELECT * FROM {tabName}')

    localWindow = mainWindow.queryResultsLocally()

    assert mainWindow.i18nNes('tab-result', 'local-sql', 'partial') in localWindow.windowTitle()
    localWindow.close()


def testWithoutResultsTheUserIsTold(mainWindow, messages):
    writeQuery(mainWindow, 'SELECT 1 AS one')

    assert mainWindow.queryResultsLocally() is None

    messages.return_value.setText.assert_called_once_with(mainWindow.i18nNes('tab-result', 'local-sql', 'no-results'))


@pytest.mark.parametrize('query, reason', [
    ('DELETE FROM x', 'not-reading'),
    ('SELECT * FROM no_such_table', 'failed'),
])
def testARefusedQueryIsExplainedWithTheTableNames(mainWindow, messages, query, reason):
    showResults(mainWindow, dogs)
    tabName = window_methods.localTables([(mainWindow.tabWidget.tabText(1).strip(), None)]).popitem()[0]
    writeQuery(mainWindow, query)
    windows = len(mainWindow.resultCopyWindows)

    assert mainWindow.queryResultsLocally() is None

    text = messages.return_value.setText.call_args.args[0]
    expected = mainWindow.i18nNes('tab-result', 'local-sql', 'error', reason).split('{}')[0]
    assert text.startswith(expected) and tabName in text
    messages.return_value.setIcon.assert_called_with(QMessageBox.Icon.Warning)
    assert len(mainWindow.resultCopyWindows) == windows
