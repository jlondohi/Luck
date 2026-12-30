# SPDX-License-Identifier: GPL-3.0-or-later
"""The actions of the editor with emojis in the text.

Qt counts an emoji as two characters and Python as one, so a position of the cursor is not the one of
the text. Each test does the same on a text with emojis and on one with two letters in the place of
each of them, whose positions are the same for Qt: the results have to be the same.
"""
import pytest
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QMessageBox

from MyPackages.core.sqlText import (indexFromUtf16, splitSqlStatements, sqlSeparatorPositions, utf16Length,
                                     utf16Positions)
from MyPackages.utils.plain_text_edit_methods import applyParentheses, findQuerySeparator
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

wolf = '\U0001F43A'
texts = [f"SELECT '{letter * 12}' AS a; -- {letter * 5}\nSELECT * FROM sales.orders o WHERE '{letter * 3}' = ';' "
         f"AND o.;\n/* {letter} */ SELECT ((1) + 2) FROM sales.dogs; {letter} SELECT 4" for letter in (wolf, 'zz')]


def both(action):
    """What `action` gives with emojis and with letters, with the emojis written as the letters."""
    results = [action(text) for text in texts]
    plain = lambda value: value.replace(wolf, 'zz') if isinstance(value, str) else \
        type(value)(map(plain, value)) if isinstance(value, (list, tuple)) else value
    return plain(results[0]), results[1]


@pytest.fixture
def editorWith(mainWindow):
    """The editor of the window with a text and the cursor after the first `place` of it."""
    def prepare(text, place=None):
        editor = mainWindow.current_etlEditor
        editor.setPlainText(text)
        cursor = editor.document().find(place) if place else editor.textCursor()
        cursor.setPosition(cursor.selectionEnd())
        editor.setTextCursor(cursor)
        return editor
    return prepare


def selectionOf(editor) -> tuple:
    cursor = editor.textCursor()
    return cursor.selectionStart(), cursor.selectionEnd(), cursor.selectedText()


def testThePositionsAreConvertedInBothWays():
    text = f'a{wolf}b{wolf}'

    assert utf16Length(text) == 6
    assert utf16Positions(text, [4, 0, 2, 1, 3]) == [6, 0, 3, 1, 4]
    assert [indexFromUtf16(text, position) for position in (0, 1, 3, 4, 6)] == [0, 1, 2, 3, 4]
    assert utf16Positions('a\u00f1b', (0, 2)) == [0, 2]


@pytest.mark.parametrize('forward', [True, False])
def testTheJumpsBetweenQueriesSelectTheirSeparator(editorWith, forward):
    def jump(text):
        editor, places = editorWith(text, 'orders'), []
        for _ in range(3):
            findQuerySeparator(editor, forward)
            places.append(selectionOf(editor))
        return places

    emojis, letters = both(jump)

    assert emojis == letters and emojis[0][2] == ';'


@pytest.mark.parametrize('action', ['selectUpToPreviousQuery', 'selectUpToNextQuery'])
def testTheSelectionUpToAQueryIsTheSame(mainWindow, editorWith, action):
    def select(text):
        editor = editorWith(text, 'orders')
        getattr(mainWindow, action)()
        return selectionOf(editor)

    emojis, letters = both(select)

    assert emojis == letters and emojis[0] < emojis[1]


@pytest.mark.parametrize('place', ['sales.or', 'sales.d', 'sales.dogs', 'SELECT 4'])
def testTheAssistantsTakeTheTableOfTheCursor(mainWindow, editorWith, place):
    def table(text):
        editorWith(text, place)
        return mainWindow.identifyTable()

    emojis, letters = both(table)

    assert emojis == letters == {'sales.or': 'sales.orders', 'SELECT 4': '4'}.get(place, 'sales.dogs')


def testTheNextOccurrenceIsAddedWhole(mainWindow, editorWith):
    def add(text):
        editor = editorWith(text)
        cursor = editor.document().find("'", editor.document().find('WHERE').selectionEnd())
        cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor,
                            3 if wolf in text else 6)
        chosen = editor.textCursor()
        chosen.setPosition(editor.document().find('SELECT').selectionStart())
        chosen.setPosition(editor.document().find('SELECT').selectionEnd(), QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(chosen)
        mainWindow.addNextOccurrence()
        mainWindow.addNextOccurrence()
        places = [(cursor.selectionStart(), cursor.selectedText()) for cursor in editor.multiCursorList]
        editor.stopMultiCursor()
        return places

    emojis, letters = both(add)

    assert emojis == letters and {text for _, text in emojis} == {'SELECT'} and len(emojis) == 3


def testAnOccurrenceWithEmojisIsSelectedWhole(mainWindow, editorWith):
    editor = editorWith(f'{wolf}a{wolf}b {wolf} {wolf}a{wolf}b;')
    cursor = editor.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(6, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)

    mainWindow.addNextOccurrence()

    assert [cursor.selectedText() for cursor in editor.multiCursorList] == [f'{wolf}a{wolf}b'] * 2
    editor.stopMultiCursor()


def testTheNameBeforeADotIsRead(editorWith):
    emojis, letters = both(lambda text: editorWith(text, 'AND o.').qualifiedPrefix())

    assert emojis == letters == (('o',), '')


@pytest.mark.parametrize('scope', ['query', 'selection', 'script'])
def testTheAnchorsAreAtTheStartOfEachQuery(mainWindow, editorWith, scope):
    """For "Go to query", of the queries that run now and of the scheduled ones."""
    def anchors(text):
        editor = editorWith(text, 'sales.dogs')
        if scope == 'selection':
            cursor = editor.textCursor()
            cursor.setPosition(editor.document().find('SELECT *').selectionStart())
            cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            editor.setTextCursor(cursor)
        queries, origin = mainWindow.scheduledQueries(scope)
        keys = mainWindow.anchorQueries(origin, splitSqlStatements(queries))
        return [mainWindow.queryAnchor(key).position() for key in keys]

    emojis, letters = both(anchors)

    assert emojis == letters and len(emojis) == {'query': 1, 'selection': 3, 'script': 4}[scope]


@pytest.mark.parametrize('run', ['runShortTask', 'runLongTaskBelow'])
def testTheRunsGiveThePlaceOfTheirText(mainWindow, editorWith, monkeypatch, run):
    monkeypatch.setattr(QMessageBox, 'exec', lambda box: QMessageBox.StandardButton.Yes)
    origins = []
    monkeypatch.setattr(mainWindow, 'runQueries', lambda queries, **options: origins.append(options['origin']))

    def offset(text):
        editorWith(text, 'sales.dogs')
        getattr(mainWindow, run)()
        return origins[-1][2]

    emojis, letters = both(offset)

    assert emojis == letters > 0


def testTheColorsAreOnTheirCharacters(mainWindow, editorWith):
    """The comments between /* and */ and the parentheses, which are found in the text."""
    def formats(text):
        editor = editorWith(text)
        results = mainWindow.asyncEditor.findParentheses(text)
        applyParentheses(mainWindow, editor, results)
        editor.highlighter.rehighlight()
        block = editor.document().findBlockByNumber(2)
        return [(item.start, item.length, item.format.foreground().color().name()) for item in block.layout().formats()]

    emojis, letters = both(formats)

    assert emojis == letters


def testTheListOfSeparatorsIsNotChanged():
    """The positions of the text stay as they were: only the cursor uses the converted ones."""
    assert [texts[0][index] for index in sqlSeparatorPositions(texts[0])] == [';', ';', ';']
