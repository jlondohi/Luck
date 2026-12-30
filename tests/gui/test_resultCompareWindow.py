# SPDX-License-Identifier: GPL-3.0-or-later
"""The results of a tab are compared with another result in an independent window.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC); the
results are loaded in the result table of the script tab and of a copy window, and the
choices of the user (the other result and the key columns) are mocked.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtWidgets import QMessageBox

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

before = pl.DataFrame({'id': [1, 2, 3], 'name': ['a', 'b', 'c'], 'old': [0, 0, 0]})
after = pl.DataFrame({'id': [2, 3, 4], 'name': ['b', 'C', 'd']})


def showResults(window, df, fetched=False):
    window.tabWidget.setCurrentIndex(1)
    tabData = window.tabInfo[window.tabWidget.currentWidget().objectName()]
    tabData['fetched'] = fetched
    result = tabData['result']
    result.loadData(df, 'result', drop_bkp=True)
    return result


def chooseInDialogs(monkeypatch, item=None, keys='id', accept=True):
    """Mock the two dialogs: the other result (the first one by default) and the keys."""
    dialog = MagicMock(name='QInputDialog')
    dialog.getItem.side_effect = lambda parent, title, label, items, *args: (item or items[0], accept)
    dialog.getText.side_effect = lambda parent, title, label, text='': (keys, accept)
    monkeypatch.setattr(window_methods, 'QInputDialog', dialog)
    return dialog


@pytest.fixture
def messages(monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', box)
    return box


def testTheDifferencesWithACopyOfResultsOpenInAWindow(mainWindow, monkeypatch):
    result = showResults(mainWindow, before)
    copyWindow = mainWindow.copyResultsToWindow()
    result.loadData(after, 'result', drop_bkp=True)
    dialog = chooseInDialogs(monkeypatch)

    result.compareAction.trigger()

    #The copy is offered as the earlier result, and the common columns are named with the first one proposed
    assert dialog.getItem.call_args.args[3] == [copyWindow.windowTitle()]
    assert dialog.getText.call_args.kwargs['text'] == 'id'
    compareWindow = mainWindow.resultCopyWindows[-1]
    assert isinstance(compareWindow, ResultCopyWindow) and compareWindow.isVisible()
    text = lambda *keys: mainWindow.i18nNes('tab-result', 'compare', *keys)
    assert text('summary').format(1, 1, 1, 1) in compareWindow.windowTitle()
    assert text('not-compared').format('old') in compareWindow.windowTitle()
    assert compareWindow.result.model.ResultDF.rows() == [
        (text('kind', 'removed'), '1', '', None, None),
        (text('kind', 'added'), '4', '', None, None),
        (text('kind', 'changed'), '3', 'name', 'c', 'C'),
    ]
    assert compareWindow.result.model.ResultDF.columns[0] == text('header', 'change')
    compareWindow.close()
    copyWindow.close()


def testAPartialResultIsNamedInTheTitle(mainWindow, monkeypatch):
    result = showResults(mainWindow, before)
    copyWindow = mainWindow.copyResultsToWindow()
    showResults(mainWindow, after, fetched=True)
    chooseInDialogs(monkeypatch)

    compareWindow = mainWindow.compareResults(result)

    assert mainWindow.i18nNes('tab-result', 'compare', 'partial') in compareWindow.windowTitle()
    compareWindow.close()
    copyWindow.close()


def testWithoutAnotherResultTheUserIsTold(mainWindow, monkeypatch, messages):
    result = showResults(mainWindow, before)
    dialog = chooseInDialogs(monkeypatch)

    assert mainWindow.compareResults(result) is None

    messages.return_value.setText.assert_called_once_with(
        mainWindow.i18nNes('tab-result', 'compare', 'no-other'))
    dialog.getItem.assert_not_called()


def testInvalidKeysAreReported(mainWindow, monkeypatch, messages):
    result = showResults(mainWindow, before)
    copyWindow = mainWindow.copyResultsToWindow()
    chooseInDialogs(monkeypatch, keys='missing')

    assert mainWindow.compareResults(result) is None

    [message] = messages.return_value.setText.call_args.args
    assert message.startswith(mainWindow.i18nNes('tab-result', 'compare', 'failed'))
    assert 'missing' in message
    assert mainWindow.resultCopyWindows == [copyWindow]
    copyWindow.close()


def testCancellingADialogComparesNothing(mainWindow, monkeypatch):
    result = showResults(mainWindow, before)
    copyWindow = mainWindow.copyResultsToWindow()
    chooseInDialogs(monkeypatch, accept=False)

    assert mainWindow.compareResults(result) is None
    assert mainWindow.resultCopyWindows == [copyWindow]
    copyWindow.close()


def testAStatusTableHasNothingToCompare(mainWindow, monkeypatch, messages):
    mainWindow.tabWidget.setCurrentIndex(1)
    result = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]['result']
    result.rType = 'status'
    result.model.setDataFrame(pl.DataFrame({'status': ['ok']}))

    assert mainWindow.compareResults(result) is None
    messages.return_value.setText.assert_called_once_with(
        mainWindow.i18nNes('tab-result', 'compare', 'no-results'))
