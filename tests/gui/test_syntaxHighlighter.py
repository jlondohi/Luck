# SPDX-License-Identifier: GPL-3.0-or-later
"""Defects of the SQL syntax highlighting.

The highlighter runs on a real ``QTextDocument`` with the bundled "classic" profile and
syntax list, built from an ``AppContext`` without the main window. The colors of the text are read from the formats the highlighter leaves
in each line.
"""
import copy
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from PyQt6.QtCore import QRegularExpression
from PyQt6.QtGui import QFont, QTextCursor, QTextDocument
from PyQt6.QtWidgets import QPlainTextDocumentLayout

from MyPackages.AppContext import AppContext
from MyPackages.MySyntaxHighlighter import MySyntaxHighlighter

resourcesDir = Path(__file__).resolve().parents[2] / 'src' / 'resources'


def loadYaml(path: Path):
    with open(path, encoding='utf-8') as file:
        return yaml.safe_load(file)


@pytest.fixture
def profile() -> dict:
    return loadYaml(resourcesDir / 'styles' / 'profiles' / 'classic.yaml')


@pytest.fixture
def syntaxIndex() -> dict:
    return loadYaml(resourcesDir / 'settings' / 'config_syntax_list.yaml')


def makeHighlighter(qapp, profile: dict, syntaxIndex: dict, text: str = ''):
    context = AppContext(i18nNes=None, paths=None, cfg_shortcut=None, version=None,
                         cfg_session=SimpleNamespace(index={'internal_profile': 'Test'}),
                         cfg_app=SimpleNamespace(index={}),
                         dict_profiles={'Test': profile}, list_assist=None, dict_styledSheets={})
    document = QTextDocument()
    #As in the editor; without a layout the document does not report its changes
    document.setDocumentLayout(QPlainTextDocumentLayout(document))
    highlighter = MySyntaxHighlighter(document, SimpleNamespace(index=syntaxIndex), context)
    document.setPlainText(text)
    #Qt colors a new document on its next event loop pass; the test does it at once
    highlighter.rehighlight()
    #The document must live as long as the highlighter that colors it
    highlighter.testDocument = document
    return highlighter


def colorAt(highlighter, line: int, column: int):
    """Return the text color the highlighter left at a position, or None."""
    block = highlighter.testDocument.findBlockByNumber(line)
    for formatRange in block.layout().formats():
        if formatRange.start <= column < formatRange.start + formatRange.length:
            return formatRange.format.foreground().color().name().lower()
    return None


def lineColors(highlighter, line: int) -> list:
    text = highlighter.testDocument.findBlockByNumber(line).text()
    return [colorAt(highlighter, line, column) for column in range(len(text))]


def colorOf(profile: dict, element: str) -> str:
    return profile['other_colors'][element][0].lower()


#Parentheses: their own bold setting
#------------------------------------
def testParenthesesFollowTheirOwnBoldSetting(qapp, profile, syntaxIndex):
    assert profile['other_colors']['parenthesis'][1] is False
    highlighter = makeHighlighter(qapp, profile, syntaxIndex)
    assert highlighter.getParenFormat(0).fontWeight() == QFont.Weight.Normal

    boldProfile = copy.deepcopy(profile)
    boldProfile['other_colors']['parenthesis'][1] = True
    highlighter = makeHighlighter(qapp, boldProfile, syntaxIndex)
    assert highlighter.getParenFormat(0).fontWeight() == QFont.Weight.Bold


def testUnbalancedParenthesesUseTheErrorStyle(qapp, profile, syntaxIndex):
    profile['other_colors']['error'][1] = False
    highlighter = makeHighlighter(qapp, profile, syntaxIndex)
    errorFormat = highlighter.getParenFormat(999)
    assert errorFormat.foreground().color().name().lower() == colorOf(profile, 'error')
    assert errorFormat.fontWeight() == QFont.Weight.Normal
    #A balanced parenthesis is not painted with the error color
    assert highlighter.getParenFormat(0).foreground().color().name().lower() != colorOf(profile, 'error')


#Words of the syntax lists
#-------------------------
def testAWordWithSpecialCharactersIsMatchedAsWritten(qapp, profile):
    syntaxIndex = {'command_format': ['SELECT', 'A+B', 'C.*'], 'operator_format': ['(']}
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, 'SELECT A+B, AAB, C.*, CXY')
    for key, (regex, charFormat) in highlighter.rules.items():
        assert regex is None or regex.isValid(), key
    command = colorOf(profile, 'command_format')
    colors = lineColors(highlighter, 0)
    text = 'SELECT A+B, AAB, C.*, CXY'
    assert colors[text.index('A+B')] == command
    assert colors[text.index('AAB')] != command
    assert colors[text.index('C.*') + 2] == command
    assert colors[text.index('CXY')] != command


def testAWordIsNotColoredInsideALongerWord(qapp, profile, syntaxIndex):
    text = 'SELECT SUM(x), SUMMARY FROM t'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    operator = colorOf(profile, 'operator_format')
    colors = lineColors(highlighter, 0)
    assert colors[text.index('SUM(')] == operator
    assert colors[text.index('SUMMARY')] != operator


def testRowNumberIsColoredWithOrWithoutItsArguments(qapp, profile, syntaxIndex):
    text = 'ROW_NUMBER() OVER (x), ROW_NUMBER ()'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    operator = colorOf(profile, 'operator_format')
    colors = lineColors(highlighter, 0)
    assert colors[0] == operator
    assert colors[text.rindex('ROW_NUMBER')] == operator
    #The parentheses keep their own color
    assert colors[text.index('(')] != operator


def testTheBundledListBuildsValidPatterns(qapp, profile, syntaxIndex):
    highlighter = makeHighlighter(qapp, profile, syntaxIndex)
    for key, (regex, charFormat) in highlighter.rules.items():
        assert regex is None or regex.isValid(), key


def testWordPatternEscapesAndKeepsBoundaries():
    assert MySyntaxHighlighter.wordPattern('SUM') == r'\bSUM\b'
    assert MySyntaxHighlighter.wordPattern('A+B') == r'\bA\+B\b'
    assert MySyntaxHighlighter.wordPattern('F()') == r'\bF\(\)'
    assert MySyntaxHighlighter.wordPattern('<=') == QRegularExpression.escape('<=')


#Block headings: --# and a number
#--------------------------------
def blockColor(highlighter, number: int) -> str:
    return highlighter.myFormatB(number).foreground().color().name().lower()


def testEachNumberedHeadingTakesTheColorOfItsNumber(qapp, profile, syntaxIndex):
    text = '--#0 first\n--#1 second\n--#3 fourth'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    for line, number in enumerate((0, 1, 3)):
        colors = lineColors(highlighter, line)
        assert colors == [blockColor(highlighter, number)] * len(colors)


def testAHeadingWithoutAColorOfItsOwnTakesTheLastColor(qapp, profile, syntaxIndex):
    #Numbers past the colored blocks, and numbers with leading zeros
    text = '--#99 far\n--#01 zero'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    last = blockColor(highlighter, highlighter._blocks - 1)
    for line in (0, 1):
        colors = lineColors(highlighter, line)
        assert colors == [last] * len(colors)


def testAHeadingColorsTheLineFromWhereItStarts(qapp, profile, syntaxIndex):
    #The lowest number with a color of its own wins from its position to the end
    text = 'SELECT 1 --#99 a --#2 b'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    colors = lineColors(highlighter, 0)
    assert colors[0] == colorOf(profile, 'command_format')
    assert set(colors[text.index('--#99'):text.index('--#2')]) == {blockColor(highlighter, highlighter._blocks - 1)}
    assert set(colors[text.index('--#2'):]) == {blockColor(highlighter, 2)}


def testAHeadingAfterTextWithWideCharactersKeepsItsPosition(qapp, profile, syntaxIndex):
    #Qt counts positions in UTF-16 units: the emoji takes two
    text = '\U0001F43A --#1 wolf'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    start = len(text.encode('utf-16-le')) // 2 - len('--#1 wolf')
    assert colorAt(highlighter, 0, start - 1) != blockColor(highlighter, 1)
    assert all(colorAt(highlighter, 0, column) == blockColor(highlighter, 1)
               for column in range(start, start + len('--#1 wolf')))


#Multi-line /* */ comments
#-------------------------
def testAMultiLineCommentIsColoredOnEveryLine(qapp, profile, syntaxIndex):
    text = 'SELECT 1 /* first\nSELECT inside\nend */ FROM t'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    comment = colorOf(profile, 'comment_format')
    assert lineColors(highlighter, 0)[len('SELECT 1 '):] == [comment] * len('/* first')
    assert lineColors(highlighter, 0)[0] == colorOf(profile, 'command_format')
    assert lineColors(highlighter, 1) == [comment] * len('SELECT inside')
    assert lineColors(highlighter, 2)[:len('end */')] == [comment] * len('end */')
    assert colorAt(highlighter, 2, len('end */ ')) == colorOf(profile, 'command_format')


def testCodeAfterACommentClosedOnTheSameLineIsNotAComment(qapp, profile, syntaxIndex):
    text = 'SELECT /* a */ 1 FROM t\nSELECT 2'
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    comment = colorOf(profile, 'comment_format')
    assert colorAt(highlighter, 0, text.index('/*')) == comment
    assert colorAt(highlighter, 0, text.index('FROM')) == colorOf(profile, 'command_format')
    assert colorAt(highlighter, 1, 0) == colorOf(profile, 'command_format')


def testClosingOrOpeningACommentRecolorsTheNextLines(qapp, profile, syntaxIndex):
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, 'SELECT 1\nSELECT 2\nSELECT 3')
    comment = colorOf(profile, 'comment_format')
    command = colorOf(profile, 'command_format')
    document = highlighter.testDocument
    cursor = QTextCursor(document.findBlockByNumber(0))
    cursor.insertText('/* ')
    assert colorAt(highlighter, 1, 0) == comment
    assert colorAt(highlighter, 2, 0) == comment

    cursor = QTextCursor(document.findBlockByNumber(1))
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
    cursor.insertText(' */')
    assert colorAt(highlighter, 1, 0) == comment
    assert colorAt(highlighter, 2, 0) == command


def testACommentMarkInsideQuotesOrALineCommentOpensNothing(qapp, profile, syntaxIndex):
    text = "SELECT '/*' -- x /* y\nSELECT 2"
    highlighter = makeHighlighter(qapp, profile, syntaxIndex, text)
    assert colorAt(highlighter, 0, text.index("'/*'") + 1) == colorOf(profile, 'strings')
    assert colorAt(highlighter, 1, 0) == colorOf(profile, 'command_format')


@pytest.mark.parametrize('text, inComment, expected', [
    ('a /* b */ c', False, ([(2, 7)], False)),
    ('a /* b', False, ([(2, 4)], True)),
    ('b */ c /* d', True, ([(0, 4), (7, 4)], True)),
    ('all inside', True, ([(0, 10)], True)),
    ('', True, ([], True)),
    ("'it''s /*' x", False, ([], False)),
    ('x -- /* y', False, ([], False)),
    ('/**/x', False, ([(0, 4)], False)),
])
def testBlockCommentRanges(text, inComment, expected):
    assert MySyntaxHighlighter.blockCommentRanges(text, inComment) == expected
