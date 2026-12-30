# SPDX-License-Identifier: GPL-3.0-or-later
"""The autocompletion list follows the word being typed.

The real editor of the window: the list is updated after the key is applied, so it
appears at the third letter, filtered by the letters typed up to that key.
"""
import pytest
from PyQt6.QtCore import Qt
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
    textEditor.setPlainText('')
    textEditor.setFocus()
    yield textEditor
    textEditor.completer.popup().hide()


def popupShown(editor):
    return editor.completer.popup().isVisible()


def testTheListAppearsAtTheThirdLetterWithThatPrefix(editor):
    QTest.keyClicks(editor, 'se')
    assert not popupShown(editor)

    QTest.keyClicks(editor, 'l')

    assert popupShown(editor)
    assert editor.completer.completionPrefix() == 'sel'


def testTheFilterFollowsEachLetter(editor):
    QTest.keyClicks(editor, 'sele')

    assert popupShown(editor)
    assert editor.completer.completionPrefix() == 'sele'


def testTheListIsHiddenWhenThereIsNoWordBeforeTheCursor(editor):
    QTest.keyClicks(editor, 'sel')
    assert popupShown(editor)

    QTest.keyClick(editor, Qt.Key.Key_Space)

    assert not popupShown(editor)


def testAShortcutLeftToTheWindowDoesNotUpdateTheList(editor, monkeypatch):
    QTest.keyClicks(editor, 'sel')
    calls = []
    monkeypatch.setattr(editor, 'manageAutocomplete', lambda event: calls.append(event.key()))

    #Ctrl+Shift+F is not kept by the editor: it is ignored, so the window gets it
    QTest.keyClick(editor, Qt.Key.Key_F,
                   Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClicks(editor, 'e')

    #QTest also presses the modifier keys themselves: only the keys of the test are checked
    assert Qt.Key.Key_F not in calls
    assert Qt.Key.Key_E in calls


#The keys of the open list: while the list is open the keys reach it first, and
##the completer gives them to the editor; Tab and Enter insert the selected word
def openList(editor):
    QTest.keyClicks(editor, 'sele')
    popup = editor.completer.popup()
    assert popup.isVisible()
    selected = editor.completer.completionModel().data(popup.currentIndex())
    assert selected and selected.lower().startswith('sele')
    return popup, selected


@pytest.mark.parametrize('key', [Qt.Key.Key_Tab, Qt.Key.Key_Return, Qt.Key.Key_Enter],
                         ids=['tab', 'return', 'enter'])
def testTabAndEnterInsertTheSelectedWord(editor, key):
    popup, selected = openList(editor)

    QTest.keyClick(popup, key)

    assert editor.toPlainText() == 'sele' + selected[len('sele'):]
    assert not popup.isVisible()


def testEscapeClosesTheListWithoutInsertingAnything(editor):
    popup, selected = openList(editor)

    QTest.keyClick(popup, Qt.Key.Key_Escape)

    assert editor.toPlainText() == 'sele'
    assert not popup.isVisible()


@pytest.mark.parametrize('key, text', [(Qt.Key.Key_Tab, 'se    '), (Qt.Key.Key_Return, 'se\n')],
                         ids=['tab', 'return'])
def testWithoutTheListTabIndentsAndEnterMakesANewLine(editor, key, text):
    QTest.keyClicks(editor, 'se')
    assert not editor.completer.popup().isVisible()

    QTest.keyClick(editor, key)

    assert editor.toPlainText() == text
