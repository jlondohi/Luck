"""The autocompletion list follows the word being typed (LUCK-140).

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
