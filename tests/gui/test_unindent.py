# SPDX-License-Identifier: GPL-3.0-or-later
"""Shift+Tab removes the indentation of one tab.

The real editor of the window, with a tab of 4 spaces: on selected lines each line loses
one tab character or up to 4 leading spaces, in one undo step; one line without a
selection is unindented as before.
"""
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def editor(mainWindow):
    for index in range(mainWindow.tabWidget.count()):
        if mainWindow.tabWidget.widget(index).objectName().startswith('scriptTab'):
            mainWindow.tabWidget.setCurrentIndex(index)
            break
    else:
        mainWindow.newScriptTab()
    textEditor = mainWindow.current_etlEditor
    textEditor.tabSpaces = 4
    textEditor.setFocus()
    return textEditor


def unindentAll(editor, text):
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    editor.setTextCursor(cursor)
    QTest.keyClick(editor, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)
    return editor.toPlainText()


@pytest.mark.parametrize('line, expected', [
    ('        x', '    x'),     # 8 spaces: one tab less
    ('    x', 'x'),             # the spaces of one tab
    ('  x', 'x'),               # fewer spaces than a tab
    ('\tx', 'x'),               # a tab character
    ('\t    x', '    x'),       # a tab character, then spaces: only the tab
    ('x', 'x'),                 # no indentation
], ids=['8 spaces', '4 spaces', '2 spaces', 'tab', 'tab and spaces', 'none'])
def testEachSelectedLineLosesOneTab(editor, line, expected):
    assert unindentAll(editor, f'{line}\n{line}') == f'{expected}\n{expected}'


def testOneUndoRestoresTheLines(editor):
    original = '        a\n    b\n\tc'
    unindentAll(editor, original)

    editor.undo()

    assert editor.toPlainText() == original


def testOneLineWithoutSelectionIsUnindentedAsBefore(editor):
    editor.setPlainText('        x')
    editor.moveCursor(QTextCursor.MoveOperation.End)

    QTest.keyClick(editor, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier)

    assert editor.toPlainText() == '    x'
