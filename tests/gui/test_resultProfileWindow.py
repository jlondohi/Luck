"""The profile of the results of a tab opens in an independent window.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC); the
results are loaded in the result table of the script tab, as in test_resultCopyWindow.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtWidgets import QMessageBox

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def showResults(window, df, fetched=False):
    window.tabWidget.setCurrentIndex(1)
    tabData = window.tabInfo[window.tabWidget.currentWidget().objectName()]
    tabData['fetched'] = fetched
    result = tabData['result']
    result.loadData(df, 'result', drop_bkp=True)
    return result


def testTheProfileOfTheShownResultsOpensInAWindow(mainWindow):
    result = showResults(mainWindow, pl.DataFrame({'id': [3, 1, None], 'name': ['c', 'a', 'a']}))
    #The tab shows the results filtered: the profile describes what is shown
    result.model.setDataFrame(result.model.ResultDF.filter(pl.col('name') == 'a'))

    result.profileAction.trigger()

    [profileWindow] = mainWindow.resultCopyWindows
    assert isinstance(profileWindow, ResultCopyWindow) and profileWindow.isVisible()
    title = mainWindow.i18nNes('tab-result', 'profile', 'title')
    assert profileWindow.windowTitle().startswith(title)
    profile = profileWindow.result.model.ResultDF
    header = lambda key: mainWindow.i18nNes('tab-result', 'profile', 'header', key)
    assert profile.columns[0] == header('column')
    assert profile[header('column')].to_list() == ['id', 'name']
    assert profile[header('rows')].to_list() == ['2', '2']
    assert profile[header('nulls')].to_list() == ['1', '0']
    profileWindow.close()


def testAPartialResultIsNamedInTheTitle(mainWindow):
    result = showResults(mainWindow, pl.DataFrame({'n': list(range(25))}), fetched=True)

    profileWindow = mainWindow.profileResults(result)

    partial = mainWindow.i18nNes('tab-result', 'profile', 'partial').format(25)
    assert partial in profileWindow.windowTitle()
    profileWindow.close()


def testAFullResultIsNotNamedPartial(mainWindow):
    result = showResults(mainWindow, pl.DataFrame({'n': [1]}), fetched=False)

    profileWindow = mainWindow.profileResults(result)

    assert '25' not in profileWindow.windowTitle()
    assert mainWindow.i18nNes('tab-result', 'profile', 'partial').format(1) not in profileWindow.windowTitle()
    profileWindow.close()


def testAStatusTableHasNothingToProfile(mainWindow, monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', box)
    mainWindow.tabWidget.setCurrentIndex(1)
    result = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]['result']
    result.rType = 'status'
    result.model.setDataFrame(pl.DataFrame({'status': ['ok']}))

    assert mainWindow.profileResults(result) is None
    box.return_value.setText.assert_called_once_with(mainWindow.i18nNes('tab-result', 'profile', 'no-results'))
    assert mainWindow.resultCopyWindows == []
