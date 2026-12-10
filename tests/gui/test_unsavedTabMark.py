"""A text change marks as unsaved the tab that owns the editor (LUCK-061).

``MyPlainTextEdit.onTextChanged`` marked the active tab, so a change in a background
editor (for example ``setPlainText`` during the session restore) marked the visible
tab instead of its own. The method is tested with a fake editor and a fake window.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from MyPackages.MyPlainTextEdit import MyPlainTextEdit


def makeTab(saved=True):
    widget = MagicMock(name='tabWidget')
    editor = SimpleNamespace(suppressTextChanged=False, typingTimer=MagicMock())
    return widget, editor, {'text_editor': editor, 'saved': saved}


@pytest.fixture
def window():
    """Two script tabs; the second one is the active tab."""
    firstWidget, firstEditor, firstData = makeTab()
    secondWidget, secondEditor, secondData = makeTab()
    parent = MagicMock(name='MainWindow')
    parent.tabInfo = {firstWidget.objectName(): firstData, secondWidget.objectName(): secondData}
    parent.tabWidget.currentWidget.return_value = secondWidget
    for editor in (firstEditor, secondEditor):
        editor.parent = parent
    return SimpleNamespace(parent=parent, first=(firstEditor, firstData), second=(secondEditor, secondData))


def testChangeInABackgroundEditorMarksOnlyItsOwnTab(window):
    editor, data = window.first

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is False
    assert window.second[1]['saved'] is True
    window.parent.updateTabIcons.assert_called_once_with()
    window.parent.updateTabTooltips.assert_called_once_with()


def testChangeInTheActiveEditorMarksTheActiveTab(window):
    editor, data = window.second

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is False
    assert window.first[1]['saved'] is True


def testTheIconsAreOnlyUpdatedWhenTheStateChanges(window):
    editor, data = window.first
    data['saved'] = False

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is False
    window.parent.updateTabIcons.assert_not_called()


def testAnEditorWithoutTabMarksNothing(window):
    """While a tab is being built its editor is not in tabInfo yet."""
    editor = SimpleNamespace(suppressTextChanged=False, typingTimer=MagicMock(), parent=window.parent)

    MyPlainTextEdit.onTextChanged(editor)

    assert window.first[1]['saved'] is True
    assert window.second[1]['saved'] is True
    window.parent.updateTabIcons.assert_not_called()


def testSuppressedChangesMarkNothing(window):
    editor, data = window.first
    editor.suppressTextChanged = True

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is True
    editor.typingTimer.start.assert_not_called()
