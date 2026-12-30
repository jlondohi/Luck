# SPDX-License-Identifier: GPL-3.0-or-later
"""The texts sent to AsyncEditor while it works wait on the interface thread.

AsyncEditor processes one text at a time. ``findSpecialEntries`` keeps the latest
text of each editor while a text is being processed, and ``paintParentheses`` sends
the next one when the results arrive; results computed for an older text are not
applied over a newer one. The editors are real ``QPlainTextEdit`` widgets standing in
for ``MyPlainTextEdit``; the processing is run by hand with ``AsyncEditor``.
"""
from unittest.mock import MagicMock

import pytest
from PyQt6 import sip
from PyQt6.QtWidgets import QPlainTextEdit

from MyPackages.AsyncEditor import AsyncEditor
from MyPackages.utils import plain_text_edit_methods as ptem
from helpers.fakes import makeFakeMain


@pytest.fixture(autouse=True)
def plainEditors(monkeypatch):
    monkeypatch.setattr(ptem, 'MyPlainTextEdit', QPlainTextEdit)


@pytest.fixture
def main():
    return makeFakeMain(tabWidget=object(), paramSearcher=MagicMock(name='paramSearcher'),
                        sendTextEditor=MagicMock(name='sendTextEditor'))


def makeEditor(qtbot=None, text: str = '') -> QPlainTextEdit:
    editor = QPlainTextEdit()
    if qtbot is not None:
        qtbot.addWidget(editor)
    editor.highlighter = MagicMock(name='MySyntaxHighlighter')
    editor.parenthesisBlocks = []
    editor.setPlainText(text)
    return editor


def sentTexts(main) -> list:
    return [call.args for call in main.sendTextEditor.emit.call_args_list]


def results(text: str) -> dict:
    return AsyncEditor(None).findParentheses(text)


def finishProcessing(main):
    """Return the results of the text being processed, as AsyncEditor would."""
    textEditor, text = main.parenthesisInFlight
    ptem.paintParentheses(main, textEditor, results(text))


def lineParens(editor, line: int = 0):
    data = editor.document().findBlockByNumber(line).userData()
    return None if data is None else [(p.char, p.col) for p in data.parens]


def typeText(editor, text: str):
    """Replace the text keeping the first block, as typing does."""
    cursor = editor.textCursor()
    cursor.select(cursor.SelectionType.Document)
    cursor.insertText(text)


def testTextIsSentWhenNothingIsBeingProcessed(qtbot, main):
    editor = makeEditor(qtbot, 'SELECT (a)')

    ptem.findSpecialEntries(main, editor, 'SELECT (a)')

    assert sentTexts(main) == [(editor, 'SELECT (a)')]
    assert main.parenthesisInFlight == (editor, 'SELECT (a)')


def testTextTypedWhileProcessingIsSentWhenTheResultsArrive(qtbot, main):
    editor = makeEditor(qtbot, 'SELECT (a')
    ptem.findSpecialEntries(main, editor, 'SELECT (a')
    typeText(editor, 'SELECT (a)')

    ptem.findSpecialEntries(main, editor, 'SELECT (a)')
    assert sentTexts(main) == [(editor, 'SELECT (a')]
    finishProcessing(main)

    assert sentTexts(main) == [(editor, 'SELECT (a'), (editor, 'SELECT (a)')]
    finishProcessing(main)
    assert lineParens(editor) == [('(', 7), (')', 9)]
    assert main.parenthesisInFlight is None
    assert main.pendingParentheses == {}


def testResultsOfAnOlderTextAreNotApplied(qtbot, main):
    editor = makeEditor(qtbot, '((x')
    ptem.findSpecialEntries(main, editor, '((x')
    typeText(editor, 'x')

    finishProcessing(main)

    assert not lineParens(editor)
    editor.highlighter.rehighlightBlock.assert_not_called()


def testOnlyTheLatestTextOfAnEditorIsSent(qtbot, main):
    editor = makeEditor(qtbot, 'a')
    ptem.findSpecialEntries(main, editor, 'a')
    for text in ('a(', 'a(b', 'a(b)'):
        typeText(editor, text)
        ptem.findSpecialEntries(main, editor, text)

    finishProcessing(main)

    assert sentTexts(main) == [(editor, 'a'), (editor, 'a(b)')]


def testTextsOfSeveralEditorsAreAllProcessed(qtbot, main):
    """As when a session restores several tabs at once."""
    editors = [makeEditor(qtbot, f'SELECT f({number})') for number in range(3)]
    for editor in editors:
        ptem.findSpecialEntries(main, editor, editor.toPlainText())

    while main.parenthesisInFlight is not None:
        finishProcessing(main)

    assert [lineParens(editor) for editor in editors] == [[('(', 8), (')', 10)]] * 3
    assert [args[0] for args in sentTexts(main)] == editors


def testClosedEditorsAreSkipped(qtbot, main):
    first, closed, last = makeEditor(qtbot, '(a)'), makeEditor(text='(b)'), makeEditor(qtbot, '(c)')
    for editor in (first, closed, last):
        ptem.findSpecialEntries(main, editor, editor.toPlainText())
    sip.delete(closed)

    finishProcessing(main)

    assert [args[0] for args in sentTexts(main)] == [first, last]


def testResultsForAClosedEditorAreIgnored(qtbot, main):
    closed, waiting = makeEditor(text='(a)'), makeEditor(qtbot, '(b)')
    ptem.findSpecialEntries(main, closed, '(a)')
    ptem.findSpecialEntries(main, waiting, '(b)')
    sip.delete(closed)

    ptem.paintParentheses(main, closed, results('(a)'))

    assert main.parenthesisInFlight == (waiting, '(b)')


def testMissingResultsStillSendTheNextText(qtbot, main):
    first, waiting = makeEditor(qtbot, '(a)'), makeEditor(qtbot, '(b)')
    ptem.findSpecialEntries(main, first, '(a)')
    ptem.findSpecialEntries(main, waiting, '(b)')

    ptem.paintParentheses(main, first, None)

    assert main.parenthesisInFlight == (waiting, '(b)')


def testEmptyTextIsProcessedAndClearsTheColors(qtbot, main):
    editor = makeEditor(qtbot, '(a)')
    ptem.findSpecialEntries(main, editor, '(a)')
    finishProcessing(main)
    typeText(editor, '')

    ptem.findSpecialEntries(main, editor, '')
    finishProcessing(main)

    assert sentTexts(main)[-1] == (editor, '')
    assert lineParens(editor) == []


def testFailedProcessingStillEmitsFinished(monkeypatch):
    processor = AsyncEditor(None)
    emitted = []
    processor.finished.connect(lambda editor, found: emitted.append((editor, found)))
    monkeypatch.setattr(processor, 'findParentheses', MagicMock(side_effect=ValueError('broken')))
    editor = object()

    processor.processTextEditor(editor, '(a)')

    assert emitted == [(editor, None)]
    assert processor.working is False
