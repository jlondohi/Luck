# SPDX-License-Identifier: GPL-3.0-or-later
"""Each MainWindow keeps its own mutable state, and each tab its own values.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
Two windows are built one after the other in the same process, as the tests do.
"""
import pytest

from MyPackages.MainWindow import MainWindow
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

instanceDictionaries = ['tabInfo', 'current_paramsEtl', 'current_result', 'dict_MySearchWidget',
                        'dict_languages', 'dict_profiles', 'dict_themeSheets', 'dict_styleSheets',
                        'dict_styledSheets']


def buildWindow(qtbot, srcPath, userDataDir, connectCalls):
    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    return window


@pytest.mark.parametrize('name', instanceDictionaries)
def testTheMutableDictionariesAreInstanceAttributes(name):
    """A dictionary defined on the class is shared by every window of the process."""
    assert name not in vars(MainWindow)


def testTwoWindowsDoNotShareTheirState(qtbot, srcPath, userDataDir, connectCalls):
    first = buildWindow(qtbot, srcPath, userDataDir, connectCalls)
    #The tab keys are names that each window counts on its own: the same
    ##key may exist in both windows, but not the same tab data
    firstTabs = list(first.tabInfo.values())
    first.close()

    second = buildWindow(qtbot, srcPath, userDataDir, connectCalls)

    for name in instanceDictionaries:
        assert getattr(first, name) is not getattr(second, name), name
    #The tabs of the first window are not in the second one
    assert not any(data is tabData for data in second.tabInfo.values() for tabData in firstTabs)
    second.close()


def testTwoNewTabsDoNotShareTheValuesOfTheTemplate(mainWindow):
    mainWindow.newScriptTab()
    first = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]
    mainWindow.newScriptTab()
    second = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]

    assert first is not second
    for key, value in MainWindow.tabInfoTemplate.items():
        if isinstance(value, (dict, list)):
            assert first[key] is not second[key], key
            assert first[key] is not value and second[key] is not value, key


def testTheTemplateIsNotChangedByANewTab(mainWindow):
    before = {key: (value.copy() if isinstance(value, dict) else value)
              for key, value in MainWindow.tabInfoTemplate.items()}

    mainWindow.newScriptTab()
    tabData = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]
    tabData['result_data']['changed'] = True
    tabData['dict_paramsEtl']['{p}'] = 'x'

    assert MainWindow.tabInfoTemplate == before
