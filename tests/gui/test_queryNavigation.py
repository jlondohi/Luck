# SPDX-License-Identifier: GPL-3.0-or-later
"""Previous/next query navigation follows the separators of the execution.

``specialFind`` and the "select up to" functions are called with a fake window whose
current editor is a real QPlainTextEdit.
"""
import pytest
from PyQt6.QtGui import QTextCursor, QTextDocument
from PyQt6.QtWidgets import QPlainTextEdit

from MyPackages.utils import plain_text_edit_methods
from helpers.fakes import makeFakeMain


@pytest.fixture
def window(qtbot):
    editor = QPlainTextEdit()
    qtbot.addWidget(editor)
    fake = makeFakeMain(tabWidget=object(), current_etlEditor=editor)
    fake.specialFind = lambda character=';', forward=True: plain_text_edit_methods.specialFind(fake, character, forward)
    return fake


def setText(editor, text, position, anchor=None):
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.setPosition(position if anchor is None else anchor)
    cursor.setPosition(position, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)


def selection(editor):
    cursor = editor.textCursor()
    return cursor.anchor(), cursor.position()


def oldSpecialFind(editor, character, forward):
    """The search used before quotes and comments were skipped, kept as the reference for plain texts."""
    flag = QTextDocument.FindFlag(0) if forward else QTextDocument.FindFlag.FindBackward
    if not editor.find(character, flag):
        editor.moveCursor(QTextCursor.MoveOperation.Start)
        editor.find(character, flag)


@pytest.mark.parametrize('forward', [True, False])
@pytest.mark.parametrize('text', ['select 1; select 2;\nselect 3', 'select 1', ';;', 'a;\n\nb ;c;'])
def testWithoutQuotesTheCursorMovesAsBefore(window, text, forward):
    editor = window.current_etlEditor
    reference = QPlainTextEdit()
    for position in range(len(text) + 1):
        #Twice, so the second search starts from the selected ';'
        setText(editor, text, position)
        setText(reference, text, position)
        for _ in range(2):
            plain_text_edit_methods.specialFind(window, ';', forward)
            oldSpecialFind(reference, ';', forward)
            assert selection(editor) == selection(reference), (text, position)


@pytest.mark.parametrize('text', [
    "select 'a;b' as x; select 2",
    'select "a;b" as x; select 2',
    'select 1 -- a ; comment\n as x; select 2',
    'select 1 /* a ; comment */ as x; select 2',
])
def testNextSkipsTheSeparatorsInQuotesAndComments(window, text):
    editor = window.current_etlEditor
    setText(editor, text, 0)

    plain_text_edit_methods.specialFind(window, ';', True)

    separator = text.index('x;') + 1
    assert selection(editor) == (separator, separator + 1)


def testPreviousSkipsTheSeparatorsInQuotes(window):
    text = "select 1; select 'a;b' as x"
    editor = window.current_etlEditor
    setText(editor, text, len(text))

    plain_text_edit_methods.specialFind(window, ';', False)

    assert selection(editor) == (8, 9)


def testNextWrapsToTheFirstSeparator(window):
    text = 'select 1; select 2'
    editor = window.current_etlEditor
    setText(editor, text, len(text))

    plain_text_edit_methods.specialFind(window, ';', True)

    assert selection(editor) == (8, 9)


def testBlockMarkersStillUseTheTextSearch(window):
    text = 'select 1;\n--#- block\nselect 2'
    editor = window.current_etlEditor
    setText(editor, text, 0)

    plain_text_edit_methods.specialFind(window, '--#-', True)

    start = text.index('--#-')
    assert selection(editor) == (start, start + 4)


blockText = '--#- block 1\nselect 1;\n--#- block 2\nselect 2'


def testPreviousBlockSelectsTheHeadingBeforeTheCursor(window):
    editor = window.current_etlEditor
    setText(editor, blockText, len(blockText))

    plain_text_edit_methods.specialFind(window, '--#-', False)

    start = blockText.rindex('--#-')
    assert selection(editor) == (start, start + 4)


def testPreviousBlockWrapsToTheLastHeading(window):
    #No heading before the cursor: the search starts again from the end
    editor = window.current_etlEditor
    setText(editor, blockText, 0)

    plain_text_edit_methods.specialFind(window, '--#-', False)

    start = blockText.rindex('--#-')
    assert selection(editor) == (start, start + 4)

def testSelectUpToNextQueryStopsBeforeTheRealSeparator(window):
    text = "select 'a;b' as x; select 2"
    editor = window.current_etlEditor
    setText(editor, text, 0)

    plain_text_edit_methods.selectUpToNextQuery(window)

    assert editor.textCursor().selectedText() == "select 'a;b' as x"


def testSelectUpToPreviousQueryStopsAfterTheRealSeparator(window):
    text = "select 1; select 'a;b' as x"
    editor = window.current_etlEditor
    setText(editor, text, len(text) - 1)

    plain_text_edit_methods.selectUpToPreviousQuery(window)

    assert editor.textCursor().selectedText() == " select 'a;b' as x"
