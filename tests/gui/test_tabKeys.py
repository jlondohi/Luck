# SPDX-License-Identifier: GPL-3.0-or-later
"""Every tab has an explicit, stable key.

``tabInfo`` and ``dict_MySearchWidget`` used ``widget.objectName`` (the bound method,
not called) as the key: it worked by accident, because a bound method identifies its
widget. Each script tab and its editor now have an object name of their own
(``scriptTab<n>``, ``scriptEditor<n>``), never reused, and ``objectName()`` is the key.
The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
from unittest.mock import MagicMock

from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def tabKeys(window):
    return [window.tabWidget.widget(index).objectName() for index in range(window.tabWidget.count())]


def scriptKeys(window):
    return [key for key in tabKeys(window) if key.startswith('scriptTab')]


def testEveryTabHasAnExplicitKey(mainWindow):
    mainWindow.newScriptTab()
    mainWindow.newScriptTab()

    keys = tabKeys(mainWindow)
    assert 'ecosystemTab' in keys
    assert len(set(keys)) == len(keys)
    assert set(scriptKeys(mainWindow)) == set(mainWindow.tabInfo)
    for key in mainWindow.tabInfo:
        assert isinstance(key, str)
    assert mainWindow.current_tabName == mainWindow.tabWidget.currentWidget().objectName()


def testATabIsFoundByItsKey(mainWindow):
    mainWindow.newScriptTab()
    key = mainWindow.tabWidget.currentWidget().objectName()
    editor = mainWindow.tabInfo[key]['text_editor']

    assert editor.objectName() == key.replace('scriptTab', 'scriptEditor')
    assert mainWindow.current_etlEditor is editor


def testAClosedTabKeyIsNotReused(mainWindow):
    mainWindow.newScriptTab()
    closed = mainWindow.tabWidget.currentWidget().objectName()
    #The new tab has no changes, so it closes without a question
    mainWindow.onTabCloseClicked(closed)

    assert closed not in mainWindow.tabInfo
    assert closed not in tabKeys(mainWindow)

    mainWindow.newScriptTab()
    assert mainWindow.tabWidget.currentWidget().objectName() != closed
    assert closed not in mainWindow.tabInfo


def testTheCloseWithUnsavedChangesUsesTheKeyOfItsTab(mainWindow, monkeypatch):
    mainWindow.newScriptTab()
    key = mainWindow.tabWidget.currentWidget().objectName()
    mainWindow.tabInfo[key]['text_editor'].setPlainText('select 1')
    asked = MagicMock(return_value=QMessageBox.StandardButton.Cancel)
    monkeypatch.setattr(mainWindow, 'showDialogSavingChanges', asked)

    mainWindow.onTabCloseClicked(key)

    asked.assert_called_once()
    assert key in mainWindow.tabInfo                #cancelled: the tab stays
    assert key in tabKeys(mainWindow)


def testEachEditorHasItsOwnSearchWidget(mainWindow):
    mainWindow.newScriptTab()
    firstEditor = mainWindow.current_etlEditor
    mainWindow.searchText()
    mainWindow.newScriptTab()
    secondEditor = mainWindow.current_etlEditor
    mainWindow.searchText()

    first = mainWindow.dict_MySearchWidget[firstEditor.objectName()]
    second = mainWindow.dict_MySearchWidget[secondEditor.objectName()]
    assert first is not second

    mainWindow.closeMySearchWidget(firstEditor)
    assert firstEditor.objectName() not in mainWindow.dict_MySearchWidget
    assert mainWindow.dict_MySearchWidget[secondEditor.objectName()] is second
