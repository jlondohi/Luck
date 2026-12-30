# SPDX-License-Identifier: GPL-3.0-or-later
"""Parenthesis matching of AsyncEditor and its application to the editor.

AsyncEditor runs in a second thread. It must only compute plain results; the
QTextDocument belongs to the interface thread, where paintParentheses applies them.
"""
import threading
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QPlainTextEdit

from MyPackages.AsyncEditor import AsyncEditor, ParenthesisBlockData, ParenthesisInfo
from MyPackages.utils import plain_text_edit_methods as ptem
from helpers.fakes import makeFakeMain

#Line 0: two nested pairs; line 1: an extra ')'; line 2: a '(' never closed
sampleText = 'SELECT (a, (b))\n)\n('
expectedResults = {
    0: {('(', 7, 0), ('(', 11, 1), (')', 13, 1), (')', 14, 0)},
    1: {(')', 0, 999)},
    2: {('(', 0, 999)},
}


def summary(results: dict) -> dict:
    """{line: {(char, col, color)}} for comparisons that ignore the list order."""
    return {line: {(p.char, p.col, p.color) for p in parens} for line, parens in results.items()}


def runProcessor(text: str) -> tuple:
    """Run processTextEditor in the current thread and return (editor, results) as emitted."""
    processor = AsyncEditor(None)
    emitted = []
    processor.finished.connect(lambda editor, results: emitted.append((editor, results)))
    editor = MagicMock(name='MyPlainTextEdit')
    processor.processTextEditor(editor, text)
    assert len(emitted) == 1
    return editor, emitted[0][1], processor


def testResultsAreComputedWithoutTouchingTheDocument():
    editor, results, processor = runProcessor(sampleText)

    assert summary(results) == expectedResults
    assert all(isinstance(p, ParenthesisInfo) for parens in results.values() for p in parens)
    assert editor.method_calls == []  #neither document() nor anything else
    assert processor.working is False


def testUnbalancedParenthesesAreFlagged():
    _, results, _ = runProcessor(sampleText)

    assert [p.unmatched_close for p in results[1]] == [True]
    assert [p.unmatched_open for p in results[2]] == [True]


class RecordingTextEdit(QPlainTextEdit):
    """Plain text editor that records the threads asking for its document."""
    def __init__(self):
        super().__init__()
        self.documentThreads = []
        self.parenthesisBlocks = []

    def document(self):
        self.documentThreads.append(threading.get_ident())
        return super().document()


@pytest.fixture
def editor(qtbot, monkeypatch):
    """A real plain text editor standing in for MyPlainTextEdit, with a mocked highlighter."""
    monkeypatch.setattr(ptem, 'MyPlainTextEdit', QPlainTextEdit)
    widget = RecordingTextEdit()
    qtbot.addWidget(widget)
    widget.highlighter = MagicMock(name='MySyntaxHighlighter')
    widget.setPlainText(sampleText)
    return widget


def blockParens(editor, line: int):
    data = editor.document().findBlockByNumber(line).userData()
    return None if data is None else data.parens


def testPaintParenthesesStoresTheResultsInTheBlocks(editor):
    _, results, _ = runProcessor(sampleText)

    ptem.paintParentheses(makeFakeMain(), editor, results)

    for line in expectedResults:
        assert isinstance(editor.document().findBlockByNumber(line).userData(), ParenthesisBlockData)
        assert summary({line: blockParens(editor, line)}) == {line: expectedResults[line]}
    editor.highlighter.rehighlightBlock.assert_called()


def testPaintParenthesesReusesTheExistingBlockData(editor):
    _, results, _ = runProcessor(sampleText)
    ptem.paintParentheses(makeFakeMain(), editor, results)
    firstData = editor.document().findBlockByNumber(0).userData()

    ptem.paintParentheses(makeFakeMain(), editor, {0: [ParenthesisInfo(char='(', col=7, color=0)]})

    assert editor.document().findBlockByNumber(0).userData() is firstData
    assert summary({0: blockParens(editor, 0)}) == {0: {('(', 7, 0)}}


def testResultsForLinesThatNoLongerExistAreIgnored(editor):
    ptem.paintParentheses(makeFakeMain(), editor, {50: [ParenthesisInfo(char='(', col=0)]})

    assert blockParens(editor, 0) is None


class Sender(QObject):
    """Stands in for MainWindow.sendTextEditor."""
    sendTextEditor = pyqtSignal(object, str)


class RecordingEditor(AsyncEditor):
    """AsyncEditor that records the thread where it processes the text."""
    def __init__(self):
        super().__init__(None)
        self.threads = []

    def processTextEditor(self, textEditor, text: str, *args):
        self.threads.append(threading.get_ident())
        super().processTextEditor(textEditor, text)


class Window(QObject):
    """Stands in for MainWindow: lives in the interface thread and owns paintParentheses."""
    def __init__(self):
        super().__init__()
        self.threads = []

    def paintParentheses(self, textEditor, results=None, *args):
        self.threads.append(threading.get_ident())
        ptem.paintParentheses(makeFakeMain(), textEditor, results)


def testDocumentIsOnlyChangedOnTheInterfaceThread(qtbot, editor):
    """Same wiring as MainWindow: the processor lives in a QThread; the slot runs here."""
    mainThread = threading.get_ident()
    thread = QThread()
    processor = RecordingEditor()
    processor.moveToThread(thread)
    sender, window = Sender(), Window()
    sender.sendTextEditor.connect(processor.processTextEditor)
    processor.finished.connect(window.paintParentheses)
    editor.documentThreads.clear()
    thread.start()
    try:
        sender.sendTextEditor.emit(editor, editor.toPlainText())
        qtbot.waitUntil(lambda: bool(window.threads), timeout=5000)
    finally:
        thread.quit()
        thread.wait(5000)

    assert processor.threads and processor.threads[0] != mainThread
    assert window.threads == [mainThread]
    assert editor.documentThreads and set(editor.documentThreads) == {mainThread}
    assert summary({0: blockParens(editor, 0)}) == {0: expectedResults[0]}


#------------------------------------------------------------------
# Lines whose parentheses were deleted
#------------------------------------------------------------------
def rehighlightedLines(editor) -> set:
    return {call.args[0].blockNumber() for call in editor.highlighter.rehighlightBlock.call_args_list}


def testDeletedParenthesesAreCleared(editor):
    _, results, _ = runProcessor(sampleText)
    ptem.paintParentheses(makeFakeMain(), editor, results)

    #Line 0 keeps its parentheses; those of lines 1 and 2 were deleted
    ptem.paintParentheses(makeFakeMain(), editor, {0: results[0]})

    assert summary({0: blockParens(editor, 0)}) == {0: expectedResults[0]}
    assert blockParens(editor, 1) == []
    assert blockParens(editor, 2) == []


def testEmptyResultsClearEveryLine(editor):
    _, results, _ = runProcessor(sampleText)
    ptem.paintParentheses(makeFakeMain(), editor, results)

    ptem.paintParentheses(makeFakeMain(), editor, {})

    assert [blockParens(editor, line) for line in range(3)] == [[], [], []]


def testRealProcessingAfterDeletingParentheses(editor):
    _, results, _ = runProcessor(sampleText)
    ptem.paintParentheses(makeFakeMain(), editor, results)
    #Typed over the same lines, so the blocks (and their data) are kept
    for line, newText in ((1, 'x'), (2, 'y')):
        cursor = QTextCursor(editor.document().findBlockByNumber(line))
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText(newText)
    assert editor.toPlainText() == 'SELECT (a, (b))\nx\ny'

    _, newResults, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, newResults)

    assert summary({0: blockParens(editor, 0)}) == {0: expectedResults[0]}
    assert not blockParens(editor, 1)
    assert not blockParens(editor, 2)


def testAnInsertedLineAboveKeepsTheDataOfTheMovedLines(editor):
    editor.setPlainText('SELECT 1\n(x)\n(y)')
    _, results, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, results)
    QTextCursor(editor.document().firstBlock()).insertText('z\n')
    #The parentheses of the old line 2 were deleted after the insertion
    cursor = QTextCursor(editor.document().findBlockByNumber(3))
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
    cursor.insertText('y')

    _, newResults, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, newResults)

    assert editor.toPlainText() == 'z\nSELECT 1\n(x)\ny'
    assert [bool(blockParens(editor, line)) for line in range(4)] == [False, False, True, False]


def testADeletedLineWithParenthesesRaisesNoError(editor):
    editor.setPlainText('(a)\n(b)\n(c)')
    _, results, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, results)
    cursor = QTextCursor(editor.document().findBlockByNumber(1))
    cursor.movePosition(QTextCursor.MoveOperation.NextBlock, QTextCursor.MoveMode.KeepAnchor)
    cursor.removeSelectedText()
    assert editor.toPlainText() == '(a)\n(c)'

    _, newResults, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, newResults)

    assert [bool(blockParens(editor, line)) for line in range(2)] == [True, True]


def testMissingResultsKeepTheData(editor):
    _, results, _ = runProcessor(sampleText)
    ptem.paintParentheses(makeFakeMain(), editor, results)

    ptem.paintParentheses(makeFakeMain(), editor, None)

    assert summary({line: blockParens(editor, line) for line in range(3)}) == expectedResults


def testClearedLinesOutsideTheViewAreRehighlighted(editor):
    editor.resize(300, 100)
    editor.setPlainText('\n'.join(['SELECT 1'] * 200 + ['(x)']))
    _, results, _ = runProcessor(editor.toPlainText())
    ptem.paintParentheses(makeFakeMain(), editor, results)
    editor.highlighter.rehighlightBlock.reset_mock()

    ptem.paintParentheses(makeFakeMain(), editor, {})

    assert blockParens(editor, 200) == []
    assert 200 in rehighlightedLines(editor)
    assert len(rehighlightedLines(editor)) < 200  #not the whole document
