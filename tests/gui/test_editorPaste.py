# SPDX-License-Identifier: GPL-3.0-or-later
"""Ctrl+V in the editor.

The real editor of the window: with no text in the clipboard (empty, or an image or a
file copied) Ctrl+V does nothing, with one cursor or several, instead of raising an
error; a text is pasted without its final line feed.
"""
import sys

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def editor(mainWindow, monkeypatch):
    """The editor of a script tab, with the uncaught errors kept in `editor.errors`."""
    for index in range(mainWindow.tabWidget.count()):
        if mainWindow.tabWidget.widget(index).objectName().startswith('scriptTab'):
            mainWindow.tabWidget.setCurrentIndex(index)
            break
    else:
        mainWindow.newScriptTab()
    textEditor = mainWindow.current_etlEditor
    textEditor.setPlainText('select 1\nselect 2')
    cursor = textEditor.textCursor()
    cursor.setPosition(0)
    textEditor.setTextCursor(cursor)
    textEditor.setFocus()
    #An error in a Qt event goes to sys.excepthook, which LUCK shows to the user
    textEditor.errors = []
    monkeypatch.setattr(sys, 'excepthook', lambda *error: textEditor.errors.append(error[1]))
    yield textEditor
    QApplication.clipboard().clear()


def paste(editor):
    QTest.keyClick(editor, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)


def setClipboardImage():
    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.red)
    QApplication.clipboard().setImage(image)


@pytest.mark.parametrize('fill', [lambda: QApplication.clipboard().clear(), setClipboardImage],
                         ids=['empty', 'image'])
def testPastingWithNoTextDoesNothing(editor, fill):
    fill()

    paste(editor)

    assert editor.errors == []
    assert editor.toPlainText() == 'select 1\nselect 2'


def testPastingWithNoTextAndSeveralCursorsDoesNothing(editor, mainWindow):
    mainWindow.addCursorToAboveBelow(False, False)
    assert editor.multiCursorEnabled
    QApplication.clipboard().clear()

    paste(editor)

    assert editor.errors == []
    assert editor.toPlainText() == 'select 1\nselect 2'


def testATextIsPastedWithoutItsFinalLineFeed(editor):
    QApplication.clipboard().setText('-- copied\n')
    editor.moveCursor(QTextCursor.MoveOperation.End)

    paste(editor)

    assert editor.errors == []
    assert editor.toPlainText() == 'select 1\nselect 2-- copied'



def testUndoAfterAPasteLeavesTheTextTypedBefore(editor):
    editor.moveCursor(QTextCursor.MoveOperation.End)
    QTest.keyClicks(editor, ' abc')
    QApplication.clipboard().setText('XYZ')

    paste(editor)
    assert editor.toPlainText() == 'select 1\nselect 2 abcXYZ'
    editor.undo()

    assert editor.toPlainText() == 'select 1\nselect 2 abc'


def testUndoAfterAPasteWithSeveralCursorsRemovesItAtEveryCursor(editor, mainWindow):
    mainWindow.addCursorToAboveBelow(False, False)
    assert editor.multiCursorEnabled
    QApplication.clipboard().setText('X')

    paste(editor)
    pasted = editor.toPlainText()
    editor.undo()

    assert pasted.count('X') == 2
    assert editor.toPlainText() == 'select 1\nselect 2'
