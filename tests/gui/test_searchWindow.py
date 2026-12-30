# SPDX-License-Identifier: GPL-3.0-or-later
"""The search window opened from a tab belongs to that tab.

Each editor has its own search window in ``dict_MySearchWidget``. These tests use the real
window: Replace shows its field in the search window of the current tab, and a selection
of several lines is not put in the field of the text to find.
"""
from PyQt6.QtGui import QTextCursor

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def searchWindowOf(window, tabIndex):
    window.tabWidget.setCurrentIndex(tabIndex)
    return window.dict_MySearchWidget[window.current_etlEditor.objectName()]


def scriptTabIndexes(window, count):
    """Indexes of `count` script tabs (the Ecosystem tab has no editor), created if needed."""
    def indexes():
        return [index for index in range(window.tabWidget.count())
                if window.tabWidget.widget(index).objectName().startswith('scriptTab')]
    while len(indexes()) < count:
        window.newScriptTab()
    return indexes()[:count]


def testReplaceShowsItsFieldInTheSearchWindowOfTheCurrentTab(mainWindow):
    first, second = scriptTabIndexes(mainWindow, 2)
    for index in (first, second):
        mainWindow.tabWidget.setCurrentIndex(index)
        mainWindow.searchText()
    firstWindow, secondWindow = searchWindowOf(mainWindow, first), searchWindowOf(mainWindow, second)
    assert firstWindow is not secondWindow

    mainWindow.tabWidget.setCurrentIndex(first)
    mainWindow.replaceText()

    assert firstWindow.fm_replace.isVisible()
    assert not firstWindow.bt_showReplace.isEnabled()
    assert not secondWindow.fm_replace.isVisible()
    assert secondWindow.bt_showReplace.isEnabled()


def selectAllText(window, text):
    editor = window.current_etlEditor
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    editor.setTextCursor(cursor)


def testASelectionOfSeveralLinesIsNotTheTextToFind(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(scriptTabIndexes(mainWindow, 1)[0])
    selectAllText(mainWindow, 'select 1;\nselect 2;')
    #Qt separates the lines of a selection with U+2029, not with a line feed
    assert '\u2029' in mainWindow.current_etlEditor.textCursor().selectedText()

    mainWindow.searchText()

    assert searchWindowOf(mainWindow, mainWindow.tabWidget.currentIndex()).qle_textSearch.text() == ''


def testASelectionOfOneLineIsTheTextToFind(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(scriptTabIndexes(mainWindow, 1)[0])
    selectAllText(mainWindow, 'select 1;')

    mainWindow.searchText()

    assert searchWindowOf(mainWindow, mainWindow.tabWidget.currentIndex()).qle_textSearch.text() == 'select 1;'
