# SPDX-License-Identifier: GPL-3.0-or-later
"""A text change marks as unsaved the tab that owns the editor.

``MyPlainTextEdit.onTextChanged`` marked the active tab, so a change in a background
editor (for example ``setPlainText`` during the session restore) marked the visible
tab instead of its own. The editor emits ``textModified`` and the window marks the tab
(``markEditorUnsaved``); both are tested with a fake editor, whose signal is connected as
``newScriptTab`` does, and a fake window.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from MyPackages.MyPlainTextEdit import MyPlainTextEdit
from MyPackages.utils import plain_text_edit_methods


def makeEditor(mainWindow=None):
    """A fake editor whose textModified reaches the window, as newScriptTab connects it."""
    editor = SimpleNamespace(suppressTextChanged=False, typingTimer=MagicMock(), textModified=MagicMock())
    if mainWindow is not None:
        connectToWindow(editor, mainWindow)
    return editor


def connectToWindow(editor, mainWindow):
    editor.textModified.emit.side_effect = lambda source: plain_text_edit_methods.markEditorUnsaved(mainWindow, source)


def makeTab(saved=True):
    widget = MagicMock(name='tabWidget')
    editor = makeEditor()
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
        connectToWindow(editor, parent)
    return SimpleNamespace(mainWindow=parent, first=(firstEditor, firstData), second=(secondEditor, secondData))


def testChangeInABackgroundEditorMarksOnlyItsOwnTab(window):
    editor, data = window.first

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is False
    assert window.second[1]['saved'] is True
    window.mainWindow.updateTabIcons.assert_called_once_with()
    window.mainWindow.updateTabTooltips.assert_called_once_with()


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
    window.mainWindow.updateTabIcons.assert_not_called()


def testAnEditorWithoutTabMarksNothing(window):
    """While a tab is being built its editor is not in tabInfo yet."""
    editor = makeEditor(window.mainWindow)

    MyPlainTextEdit.onTextChanged(editor)

    assert window.first[1]['saved'] is True
    assert window.second[1]['saved'] is True
    window.mainWindow.updateTabIcons.assert_not_called()


def testSuppressedChangesMarkNothing(window):
    editor, data = window.first
    editor.suppressTextChanged = True

    MyPlainTextEdit.onTextChanged(editor)

    assert data['saved'] is True
    editor.typingTimer.start.assert_not_called()
    editor.textModified.emit.assert_not_called()
