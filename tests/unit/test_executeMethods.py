# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for the SQL preparation functions of MyPackages.utils.execute_methods.

The ``*_methods`` functions are bound to MainWindow at runtime and receive it as
``self``; here they are called with a fake object instead.
"""
from types import MethodType
from unittest.mock import MagicMock

import pytest
from PyQt6.QtWidgets import QMessageBox, QPlainTextEdit

from MyPackages.utils import execute_methods
from MyPackages.core.sqlText import iterSqlSegments, splitSqlStatements, sqlSeparatorPositions
from helpers.fakes import makeFakeMain
from MyPackages.MainWindow import MainWindow

reParameters = MainWindow.re_parameters
backslash = chr(92)
paragraphSeparator = chr(0x2029)  # Line break returned by QTextCursor.selectedText()


def cleanQ(sql: str) -> str:
    return execute_methods.cleanQ(makeFakeMain(), sql)


# --- cleanQ: comments ---------------------------------------------------------------

def testCleanQRemovesLineCommentsAndKeepsLineBreaks():
    assert cleanQ('SELECT a -- comment\nFROM t') == 'SELECT a \nFROM t'


def testCleanQReplacesBlockCommentsWithASpace():
    assert cleanQ('SELECT a/*x*/FROM t') == 'SELECT a FROM t'
    assert cleanQ('SELECT /* multi\nline */ a FROM t') == 'SELECT   a FROM t'


def testCleanQLeavesAnUnclosedBlockCommentForTheDatabase():
    """An unclosed /* stays in the SQL so the database reports the syntax error."""
    assert cleanQ('SELECT 1 /* open comment\nSELECT 2') == 'SELECT 1 /* open comment\nSELECT 2'


def testUnclosedBlockCommentDoesNotHideLaterQuotesOrComments():
    """Text reported by the developer on 2026-12-03 ("Run all" closed LUCK)."""
    sql = "/*\n\nselect 1 as a, 2 as b, '--c' as b; --This is a test\nselect 2 as b;\nselect 3 as c;\n"

    cleaned = cleanQ(sql)

    assert cleaned == "/*\n\nselect 1 as a, 2 as b, '--c' as b; \nselect 2 as b;\nselect 3 as c;"
    assert splitSqlStatements(cleaned) == ["/*\n\nselect 1 as a, 2 as b, '--c' as b",
                                           'select 2 as b', 'select 3 as c']


def testCleanQReturnsEmptyTextForCommentsOnly():
    assert cleanQ('  -- only a comment\n/* and a block */  ') == ''


# --- cleanQ: optimizer hints ----------------------------------------------------------

@pytest.mark.parametrize('hint', ['/*+ BROADCAST(t) */', '/* +SHUFFLE */', '/*\t+SHUFFLE */',
                                  '/*+SHUFFLE*/'])
def testCleanQKeepsBlockCommentHints(hint):
    """Impala, Hive and Spark read optimizer hints from comments: they reach the database."""
    sql = f'SELECT {hint} a FROM t JOIN u ON t.id = u.id /* a note */'

    assert cleanQ(sql) == f'SELECT {hint} a FROM t JOIN u ON t.id = u.id'


@pytest.mark.parametrize('hint', ['--+NOSHUFFLE', '-- +NOSHUFFLE', '--  +SHUFFLE'])
def testCleanQKeepsLineCommentHints(hint):
    sql = f'INSERT INTO t {hint}\nSELECT a FROM u -- ordinary comment\nWHERE a > 1'

    assert cleanQ(sql) == f'INSERT INTO t {hint}\nSELECT a FROM u \nWHERE a > 1'


@pytest.mark.parametrize('comment', ['/* note + text */', '-- a + b', '/** +x */', '-- -+x'])
def testCleanQStillRemovesOrdinaryComments(comment):
    assert '+' not in cleanQ(f'SELECT 1 {comment}\n')


def testAHintWithASemicolonDoesNotSplitTheStatement():
    cleaned = cleanQ('SELECT /* +x; y */ 1; SELECT 2')

    assert splitSqlStatements(cleaned) == ['SELECT /* +x; y */ 1', 'SELECT 2']


def testStatementStartsCountAHintAloneAsAStatement():
    """The anchors of the status table follow the statements of cleanQ, one by one."""
    text = '-- +NOSHUFFLE\n;\n-- only a comment\n;SELECT 1'

    assert len(execute_methods.statementStarts(text)) == len(splitSqlStatements(cleanQ(text)))
    assert execute_methods.statementStarts(text) == [0, text.index('SELECT')]


# --- cleanQ: user spacing is preserved --------------------------------------------------

def testCleanQPreservesSpacingAndLineBreaks():
    sql = 'SELECT  a,\n\tb\nFROM   t'

    assert cleanQ(f'  {sql}\n\n') == sql


def testCleanQNormalizesLineBreaks():
    assert cleanQ('SELECT a\r\nFROM t\rWHERE 1 = 1') == 'SELECT a\nFROM t\nWHERE 1 = 1'


def testCleanQHandlesSelectionLineBreaks():
    """A '--' comment in a selection used to delete the rest of the selection."""
    sql = f'SELECT a -- comment{paragraphSeparator}FROM t{paragraphSeparator}WHERE x = 1'

    assert cleanQ(sql) == 'SELECT a \nFROM t\nWHERE x = 1'


def testCleanQHandlesRealEditorSelection(qtbot):
    editor = QPlainTextEdit()
    qtbot.addWidget(editor)
    editor.setPlainText('SELECT a -- comment\nFROM t;\nSELECT 2')
    editor.selectAll()

    assert cleanQ(editor.textCursor().selectedText()) == 'SELECT a \nFROM t;\nSELECT 2'


# --- cleanQ: quoted text is never altered ------------------------------------------------

@pytest.mark.parametrize('sql', [
    "SELECT 'a  b' AS x",                      # double spaces inside quotes
    "SELECT '--not a comment' AS x",           # line comment marker inside quotes
    "SELECT '/* not a comment */' AS x",       # block comment markers inside quotes
    "SELECT 'a;b' AS x",                       # separator inside quotes
    'SELECT "--x;  y" AS x',                   # double quotes
    'SELECT `col--x;  y` FROM t',              # backtick identifiers
    "SELECT 'it''s -- here' AS x",             # doubled single quote
    'SELECT `a``b--c` FROM t',                 # doubled backtick
    f"SELECT 'it{backslash}'s -- here' AS x",  # backslash-escaped quote
    "SELECT 'line one\n  -- line two' AS x",   # multi-line literal
])
def testCleanQPreservesQuotedText(sql):
    assert cleanQ(sql) == sql


def testCleanQRemovesCommentsAroundQuotedText():
    assert cleanQ("SELECT 'it''s' -- real comment\nFROM t /* 'x' */") == "SELECT 'it''s' \nFROM t"


def testCleanQKeepsAnUnterminatedQuoteUntouched():
    assert cleanQ("SELECT 'open -- text") == "SELECT 'open -- text"


# --- SQL scanning helpers ------------------------------------------------------------------

def testSegmentsCoverTheWholeText():
    sql = "SELECT 'a' -- c\nFROM /* b */ t"

    segments = list(iterSqlSegments(sql))

    assert ''.join(chunk for _, chunk in segments) == sql
    assert segments == [('code', 'SELECT '), ('quoted', "'a'"), ('code', ' '),
                        ('lineComment', '-- c'), ('code', '\nFROM '),
                        ('blockComment', '/* b */'), ('code', ' t')]


def testSeparatorsIgnoreQuotesAndComments():
    sql = "SELECT ';' -- ;\n; SELECT `;` /* ; */;"

    assert sqlSeparatorPositions(sql) == [sql.index('\n;') + 1, len(sql) - 1]


@pytest.mark.parametrize(('sql', 'expected'), [
    ('SELECT 1; SELECT 2;', ['SELECT 1', 'SELECT 2']),
    ("SELECT 'a;b' AS x; SELECT 2", ["SELECT 'a;b' AS x", 'SELECT 2']),
    ('SELECT `c;d` FROM t', ['SELECT `c;d` FROM t']),
    ('SELECT 1 -- a; b\n; SELECT 2', ['SELECT 1 -- a; b', 'SELECT 2']),
    (';;  ;\n', []),
    ("SELECT 'open; text", ["SELECT 'open; text"]),
])
def testSplitSqlStatements(sql, expected):
    assert splitSqlStatements(sql) == expected


# --- runQueries ---------------------------------------------------------------------------

def testRunQueriesKeepsSeparatorsInsideQuotes():
    fake = MagicMock(name='MainWindow')
    fake.cursorIsWorking = False
    fake.verifyConn.return_value = True
    fake.current_paramsEtl = {}
    fake.re_parameters = reParameters
    fake.verifyFilterParams = MethodType(execute_methods.verifyFilterParams, fake)
    #The executor is started by startAsyncExecute
    fake.startAsyncExecute = MethodType(execute_methods.startAsyncExecute, fake)

    execute_methods.runQueries(fake, "SELECT 'a;b' AS x;\nSELECT  2;")

    [tasks] = fake.asyncExecute.prepareTask.call_args.args
    assert tasks['query'].to_list() == ["SELECT 'a;b' AS x", 'SELECT  2']
    fake.asyncExecute.start.assert_called_once()


def runQueriesFrom(text, monkeypatch):
    """Run `text` as if sent from an editor; return the fake window and the message box."""
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = MagicMock(name='MainWindow')
    fake.cursorIsWorking = False
    fake.verifyConn.return_value = True
    fake.re_parameters = reParameters
    fake.verifyFilterParams = MethodType(execute_methods.verifyFilterParams, fake)
    fake.startAsyncExecute = MethodType(execute_methods.startAsyncExecute, fake)
    fake.anchorQueries.side_effect = lambda origin, statements: [''] * len(statements)
    execute_methods.runQueries(fake, execute_methods.cleanSql(text), origin=(None, text, 0))
    return fake, messageBox


def testRunQueriesKeepsTheAssertionsOfEachQuery(monkeypatch):
    text = '--#assert empty\nSELECT 1;\nSELECT 2;\n--#assert rows >= 1\n--#assert rows < 9\nSELECT 3;'

    fake, messageBox = runQueriesFrom(text, monkeypatch)

    [tasks] = fake.asyncExecute.prepareTask.call_args.args
    assert tasks['assert'].to_list() == ['empty', '', 'rows >= 1\nrows < 9']
    messageBox.assert_not_called()


def testRunQueriesWithAnInvalidAssertionRunsNothing(monkeypatch):
    fake, messageBox = runQueriesFrom('--#assert rows about 3\nSELECT 1;', monkeypatch)

    fake.asyncExecute.prepareTask.assert_not_called()
    messageBox.return_value.exec.assert_called_once()


def testQueriesWithoutTheirEditorTextHaveNoAssertions():
    assert execute_methods.queryAssertions(None, ['SELECT 1', 'SELECT 2']) == ['', '']
    #The text does not match the statements: nothing is guessed
    assert execute_methods.queryAssertions((None, '--#assert empty\nSELECT 1;', 0), ['SELECT 1', 'SELECT 2']) == ['', '']


@pytest.mark.parametrize('text', ['', '  \n', ';', ' ; ;\n'])
def testRunQueriesWithNothingToExecuteDoesNotStartTheExecutor(text):
    """Starting AsyncExecute with no tasks closed the application."""
    fake = MagicMock(name='MainWindow')
    fake.cursorIsWorking = False

    assert execute_methods.runQueries(fake, text) is None

    fake.verifyConn.assert_not_called()
    fake.asyncExecute.prepareTask.assert_not_called()
    fake.asyncExecute.start.assert_not_called()


@pytest.mark.parametrize('text', ['', '-- only a comment', '/* only a block */'])
def testRunAllWithNothingToExecuteAsksNothing(qtbot, monkeypatch, text):
    """The "Run all" action must stop before the confirmation when there is no query."""
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    editor = QPlainTextEdit()
    qtbot.addWidget(editor)
    editor.setPlainText(text)
    fake = MagicMock(name='MainWindow')
    fake.current_etlEditor = editor
    fake.cleanQ = MethodType(execute_methods.cleanQ, fake)

    assert execute_methods.runLongTask(fake) is None

    messageBox.assert_not_called()
    fake.runQueries.assert_not_called()


# --- identifyQuery (query under the cursor) -----------------------------------------------

def makeEditorSelf(qtbot, text: str, cursorPosition: int):
    editor = QPlainTextEdit()
    qtbot.addWidget(editor)
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.setPosition(cursorPosition)
    editor.setTextCursor(cursor)
    return makeFakeMain(tabWidget=object(), current_etlEditor=editor)


def testIdentifyQueryIgnoresSeparatorsInsideQuotes(qtbot):
    text = "SELECT 1; SELECT 'a;b' AS x; SELECT 3"
    fake = makeEditorSelf(qtbot, text, text.index('AS x'))

    query, left, right = execute_methods.identifyQuery(fake)

    assert query == " SELECT 'a;b' AS x"
    assert (text[left - 1], text[right]) == (';', ';')


def testIdentifyQueryAtTheEdgesOfTheText(qtbot):
    text = 'SELECT 1; SELECT 2'

    assert execute_methods.identifyQuery(makeEditorSelf(qtbot, text, 0))[0] == 'SELECT 1'
    assert execute_methods.identifyQuery(makeEditorSelf(qtbot, text, len(text)))[0] == ' SELECT 2'


# --- runLongTaskBelow ("Run below") ---------------------------------------------------------

@pytest.mark.parametrize(('text', 'cursorPosition', 'expected'), [
    # Text not ending in ';': the last character used to be dropped (SELECT 30 -> SELECT 3)
    ('SELECT 1; SELECT 2; SELECT 30', 3, 'SELECT 1;; SELECT 2; SELECT 30'),
    ('SELECT 1;\nSELECT 2;', 3, 'SELECT 1;;\nSELECT 2;'),
    ('SELECT 1; SELECT 30', 15, 'SELECT 30;'),
])
def testRunBelowSendsTheTextUpToTheEnd(qtbot, monkeypatch, text, cursorPosition, expected):
    """The "Run below" action must not drop the last character of the editor."""
    messageBox = MagicMock(name='QMessageBox')
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.return_value.exec.return_value = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = MagicMock(name='MainWindow')
    editorSelf = makeEditorSelf(qtbot, text, cursorPosition)
    fake.tabWidget = editorSelf.tabWidget
    fake.current_etlEditor = editorSelf.current_etlEditor
    fake.identifyQuery = MethodType(execute_methods.identifyQuery, fake)
    fake.cleanQ = MethodType(execute_methods.cleanQ, fake)

    execute_methods.runLongTaskBelow(fake)

    fake.runQueries.assert_called_once()
    assert fake.runQueries.call_args.args[0] == expected


def testTheRunsFromTheCursorChooseItsQueryAfterCharactersOfTwoUnits(qtbot, monkeypatch):
    """Qt counts an emoji as two: the ones before the cursor moved it to another query."""
    text = f"SELECT '{chr(0x1F43A) * 30}';\nSELECT 2;\nSELECT 3;"
    editorSelf = makeEditorSelf(qtbot, text, 0)
    editor = editorSelf.current_etlEditor
    editor.setTextCursor(editor.document().find('SELECT 2'))
    messageBox = MagicMock(name='QMessageBox')
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.return_value.exec.return_value = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = MagicMock(name='MainWindow', tabWidget=editorSelf.tabWidget, current_etlEditor=editor)
    fake.identifyQuery = MethodType(execute_methods.identifyQuery, fake)
    fake.cleanQ = MethodType(execute_methods.cleanQ, fake)

    for run in (execute_methods.runShortTask, execute_methods.runLongTaskAbove, execute_methods.runLongTaskBelow):
        run(fake)

    chosen, above, below = (call.args[0].rstrip(';') for call in fake.runQueries.call_args_list)
    assert chosen == 'SELECT 2' and 'SELECT 2' not in above
    assert below.startswith('SELECT 2') and 'SELECT 3' in below


# --- verifyFilterParams -----------------------------------------------------------------

def makeParamsSelf(params: dict):
    return makeFakeMain(tabWidget=object(), current_paramsEtl=params, re_parameters=reParameters)


def testVerifyFilterParamsKeepsOnlyParametersUsedByTheQuery():
    fake = makeParamsSelf({'{year}': '2026', '{month}': '12', '{unused}': 'x'})

    state, params = execute_methods.verifyFilterParams(fake, 'SELECT * FROM t WHERE y={year} AND m={month}')

    assert state is True
    assert params == {'{year}': '2026', '{month}': '12'}


def testVerifyFilterParamsReportsEmptyParameters(monkeypatch):
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = makeParamsSelf({'{year}': ''})

    state, missing = execute_methods.verifyFilterParams(fake, 'SELECT {year}')

    assert state is False
    assert missing == ['{year}']
    messageBox.return_value.exec.assert_called_once()


def testVerifyFilterParamsGivesTheDefaultOfAnEmptyTypedParameter(monkeypatch):
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = makeParamsSelf({'{d:date=today-1}': '', '{r:str=}': '', '{n:num=5}': '7'})

    state, params = execute_methods.verifyFilterParams(fake, 'SELECT {d:date=today-1}, {r:str=}, {n:num=5}')

    assert state is True
    assert params == {'{d:date=today-1}': 'today-1', '{r:str=}': '', '{n:num=5}': '7'}
    messageBox.assert_not_called()


def testVerifyFilterParamsReportsATypedParameterWithoutDefault(monkeypatch):
    monkeypatch.setattr(execute_methods, 'QMessageBox', MagicMock(name='QMessageBox'))
    fake = makeParamsSelf({'{r:str}': ''})

    assert execute_methods.verifyFilterParams(fake, 'SELECT {r:str}') == (False, ['{r:str}'])


def testVerifyFilterParamsReportsAValueThatDoesNotFitItsType(monkeypatch):
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = makeParamsSelf({'{n:num}': 'ten', '{d:date}': 'today'})

    state, invalid = execute_methods.verifyFilterParams(fake, 'SELECT {n:num}, {d:date}')

    assert state is False
    assert invalid == ["{n:num}: 'ten' is not a number"]
    messageBox.return_value.setText.assert_called_once_with("{n:num}: 'ten' is not a number")
    messageBox.return_value.exec.assert_called_once()


def testVerifyFilterParamsWithoutTabsReturnsNone():
    fake = makeFakeMain(tabWidget=None)

    assert execute_methods.verifyFilterParams(fake, 'SELECT 1') is None


# --- splitSqlStatements: documented limits ---------------------------------------------
#The splitter follows the rules of Impala, Hive and MySQL. These tests pin how it treats
#the syntax of other databases, which the wiki describes as limits.

def testABackslashBeforeAQuoteKeepsTheStringOpen():
    """In SQL Server, Oracle or PostgreSQL 'C:\\' is a closed string; here the backslash
    escapes the quote, so the rest of the text is one statement."""
    text = f"SELECT 'C:{backslash}' AS p; SELECT 2"
    assert splitSqlStatements(text) == [text]


def testADollarQuotedBodyIsSplitAtItsSeparators():
    text = 'CREATE FUNCTION f() RETURNS int AS $$ SELECT 1; $$ LANGUAGE sql; SELECT 2'
    assert splitSqlStatements(text) == ['CREATE FUNCTION f() RETURNS int AS $$ SELECT 1',
                                        '$$ LANGUAGE sql', 'SELECT 2']


def testANestedBlockCommentEndsAtTheFirstClosingMark():
    assert splitSqlStatements('SELECT 1 /* a /* b */ ; c */; SELECT 2') == [
        'SELECT 1 /* a /* b */', 'c */', 'SELECT 2']


def testAHashCommentIsNotAComment():
    assert splitSqlStatements('SELECT 1 # note; x\nSELECT 2') == ['SELECT 1 # note', 'x\nSELECT 2']


def testAGoLineDoesNotSeparateStatements():
    text = 'SELECT 1\nGO\nSELECT 2'
    assert splitSqlStatements(text) == [text]


@pytest.mark.parametrize('text, expected', [
    ("SELECT 'it''s; ok'; SELECT 2", ["SELECT 'it''s; ok'", 'SELECT 2']),
    ('SELECT "a;b"; SELECT 2', ['SELECT "a;b"', 'SELECT 2']),
    ('SELECT `a;b`; SELECT 2', ['SELECT `a;b`', 'SELECT 2']),
])
def testSeparatorsInsideQuotesAreKept(text, expected):
    assert splitSqlStatements(text) == expected
