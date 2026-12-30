# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Replace all" action is a single undo step.

``replaceAll`` is called with a fake window and a real QPlainTextEdit; the search
widget only provides the two texts.
"""
from unittest.mock import MagicMock

import pytest
from PyQt6.QtWidgets import QPlainTextEdit

from MyPackages.utils import plain_text_edit_methods
from helpers.fakes import makeFakeMain

originalText = 'select a, b from t where a = 1 and b = a'


@pytest.fixture
def editor(qtbot):
    textEditor = QPlainTextEdit()
    qtbot.addWidget(textEditor)
    textEditor.setPlainText(originalText)
    return textEditor


def replaceAll(editor, textF, textR):
    searchWidget = MagicMock(name='MySearchWidget')
    searchWidget.qle_textSearch.text.return_value = textF
    searchWidget.qle_textReplace.text.return_value = textR
    window = makeFakeMain(dict_MySearchWidget={editor.objectName(): searchWidget})
    plain_text_edit_methods.replaceAll(window, editor)


def testEveryOccurrenceIsReplaced(editor):
    replaceAll(editor, 'a', 'x')

    assert editor.toPlainText() == originalText.replace('a', 'x')


def testOneUndoRestoresTheOriginalText(editor):
    replaceAll(editor, 'a', 'xy')

    editor.undo()

    assert editor.toPlainText() == originalText
    assert not editor.document().isUndoAvailable()


def testOneRedoReappliesEveryReplacement(editor):
    replaceAll(editor, 'a', 'x')
    editor.undo()

    editor.redo()

    assert editor.toPlainText() == originalText.replace('a', 'x')


def testTheCursorIsKeptAndTextWithoutMatchesIsUnchanged(editor):
    cursor = editor.textCursor()
    cursor.setPosition(5)
    editor.setTextCursor(cursor)

    replaceAll(editor, 'zzz', 'x')

    assert editor.toPlainText() == originalText
    assert editor.textCursor().position() == 5
    assert not editor.document().isUndoAvailable()
