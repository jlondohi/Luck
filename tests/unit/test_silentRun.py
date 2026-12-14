"""Silent mode: run a .sql file without the window.

``MyPackages.SilentRun.runSilent`` runs the statements of the file on a connection
opened by the function it receives, here a fake one, so no database is needed. The
command line of ``Luck.py`` is checked with ``parseArguments``.
"""
import sys

import polars as pl
import pyodbc
import pytest

import Luck
from MyPackages import SilentRun
from MyPackages.AppPaths import AppPaths
from helpers.fakes import FakeConnection, FakeCursor

script = '''-- Monthly load
CREATE TABLE t (n INT);
INSERT INTO t VALUES ({year});
SELECT n, 'a;b' AS label FROM t;
'''


class ScriptCursor(FakeCursor):
    """Cursor that returns rows only for SELECT and fails for queries that contain FAIL."""

    def __init__(self, interruptAt=None):
        super().__init__(columns=['n', 'label'], rows=[(2026, 'a;b'), (2025, 'c')])
        self.selectDescription = self.description
        self.interruptAt = interruptAt

    def execute(self, query, *params):
        self.executed.append(query)
        if self.interruptAt and self.interruptAt in query:
            raise KeyboardInterrupt
        if 'FAIL' in query:
            raise pyodbc.ProgrammingError('42000', '[42000] Table not found: missing')
        self.description = self.selectDescription if query.lstrip().upper().startswith('SELECT') else None
        return self


@pytest.fixture
def sqlFile(tmp_path):
    path = tmp_path / 'monthly load.sql'
    path.write_text(script, encoding='utf-8')
    return path


@pytest.fixture
def database():
    """A fake connection and the DSN strings it was opened with."""
    cursor = ScriptCursor()
    conn = FakeConnection(cursor)
    calls = []

    def connect(text, autocommit=False):
        calls.append((text, autocommit))
        return conn
    return conn, cursor, calls, connect


def run(sqlFile, connect, params='{"year": 2026}', **options):
    return SilentRun.runSilent(sqlFile, 'LUCK_TEST', params, connect=connect, **options)


# --- Parameters ---------------------------------------------------------------------------

@pytest.mark.parametrize('text, expected', [
    (None, {}),
    ('{}', {}),
    ('{"year": 2026, "name": "x"}', {'{year}': '2026', '{name}': 'x'}),
    ('{"{year}": 2026}', {'{year}': '2026'}),
    ('{"empty": null}', {'{empty}': ''}),
])
def testTheParametersAreWrittenAsInTheQueries(text, expected):
    assert SilentRun.parseParams(text) == expected


@pytest.mark.parametrize('text', ['{year: 2026}', '[1, 2]', '"text"'])
def testInvalidParametersAreAnError(text):
    with pytest.raises(SilentRun.SilentRunError):
        SilentRun.parseParams(text)


def testTheParametersWithoutAValueAreListed():
    statements = ['SELECT {a} FROM t WHERE y = {b}', 'SELECT {a}']

    assert SilentRun.missingParams(statements, {'{a}': '1'}) == ['{b}']


def testEmptyParametersCountAsWithoutAValue():
    """The window does not run a query whose parameter field is empty."""
    statements = ['SELECT {a}, {b}, {c}']

    assert SilentRun.missingParams(statements, SilentRun.parseParams('{"a": "", "b": null, "c": 0}')) == ['{a}', '{b}']


# --- Running ------------------------------------------------------------------------------

def testTheStatementsRunInOrderWithTheirParameters(sqlFile, database, capsys):
    conn, cursor, calls, connect = database

    assert run(sqlFile, connect) == SilentRun.exitOk

    assert calls == [('DSN=LUCK_TEST', True)]
    assert cursor.executed == ['CREATE TABLE t (n INT)', 'INSERT INTO t VALUES (2026)',
                               "SELECT n, 'a;b' AS label FROM t"]
    assert conn.closed and cursor.closed
    output = capsys.readouterr().out
    assert '[1/3] Executed' in output and '[3/3] Executed' in output


def testTheFirstFailureStopsTheRun(sqlFile, database, capsys):
    conn, cursor, _, connect = database
    sqlFile.write_text('SELECT 1;\nSELECT FAIL;\nSELECT 3;', encoding='utf-8')

    assert run(sqlFile, connect) == SilentRun.exitSqlError

    assert cursor.executed == ['SELECT 1', 'SELECT FAIL']
    error = capsys.readouterr().err
    assert '[2/3] Failed' in error and 'Table not found: missing' in error
    assert 'The 1 following statements did not run.' in error
    assert conn.closed


def testAConnectionThatFailsIsReported(sqlFile, capsys):
    def connect(text, autocommit=False):
        raise pyodbc.InterfaceError('IM002', '[IM002] Data source name not found')

    assert run(sqlFile, connect) == SilentRun.exitNoConnection

    assert 'Data source name not found' in capsys.readouterr().err


@pytest.mark.parametrize('params, content', [
    ('{year: 2026}', script),
    ('{"year": 2026}', '-- only a comment\n'),
])
def testInvalidParametersOrAnEmptyFileDoNotConnect(sqlFile, database, params, content):
    _, _, calls, connect = database
    sqlFile.write_text(content, encoding='utf-8')

    assert run(sqlFile, connect, params) == SilentRun.exitInvalid
    assert calls == []


@pytest.mark.parametrize('params', [None, '{"year": ""}', '{"other": 1}'])
def testAParameterWithoutAValueRunsNothing(sqlFile, database, capsys, params):
    """The silent mode ran the statements with {year} left as written, while the window
    refuses to run them: the same script gave different results."""
    _, cursor, calls, connect = database

    assert run(sqlFile, connect, params=params) == SilentRun.exitInvalid

    assert calls == [] and cursor.executed == []
    assert 'Parameters without a value: {year}; nothing was run' in capsys.readouterr().err


def testAStopByTheUserCancelsTheQuery(sqlFile):
    cursor = ScriptCursor(interruptAt='INSERT')
    conn = FakeConnection(cursor)

    assert run(sqlFile, lambda text, autocommit: conn) == SilentRun.exitInterrupted

    assert cursor.cancelled and conn.closed


def testWithoutAConsoleNothingFails(sqlFile, database, monkeypatch):
    #The Windows build has no console
    monkeypatch.setattr(sys, 'stdout', None)
    monkeypatch.setattr(sys, 'stderr', None)

    assert run(sqlFile, database[3]) == SilentRun.exitOk


# --- Results and log ----------------------------------------------------------------------

def testTheRowsAreSavedOnlyWithAnOutputFolder(sqlFile, database, tmp_path, monkeypatch):
    monkeypatch.setattr(SilentRun, 'defaultCsvSeparator', lambda: ',')
    output = tmp_path / 'out' / 'month'

    assert run(sqlFile, database[3], outputDir=output) == SilentRun.exitOk

    assert [path.name for path in output.iterdir()] == ['monthly load-03.csv']
    saved = pl.read_csv(output / 'monthly load-03.csv')
    assert saved.to_dicts() == [{'n': 2026, 'label': 'a;b'}, {'n': 2025, 'label': 'c'}]


def testWithoutAnOutputFolderTheRowsAreDiscarded(sqlFile, database, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert run(sqlFile, database[3]) == SilentRun.exitOk

    assert list(tmp_path.glob('*.csv')) == []


def testTheLogFileGetsOneEntryPerStatementInTheUserLanguage(sqlFile, database, tmp_path, srcPath):
    settings = tmp_path / 'Settings'
    settings.mkdir()
    (settings / 'config_session.yaml').write_text('language: es-CO\n', encoding='utf-8')
    logPath = tmp_path / 'run.log'
    logPath.write_text('previous run\n', encoding='utf-8')
    sqlFile.write_text('SELECT {year};\nSELECT FAIL;', encoding='utf-8')

    run(sqlFile, database[3], logPath=logPath, settingsDir=settings, i18nDir=AppPaths(srcPath).i18nDir)

    text = logPath.read_text(encoding='utf-8')
    labels = SilentRun.readLabels(settings, AppPaths(srcPath).i18nDir)
    assert labels['kind'] == 'Modo silencioso'
    assert text.startswith('previous run\n')
    assert text.count(f"[{labels['query'].upper()}]") == 2
    assert f"[{labels['type'].upper()}]: Modo silencioso" in text
    assert f"[{labels['status'].upper()}]: {labels['executed']}" in text
    assert f"[{labels['status'].upper()}]: {labels['failed']}" in text
    assert 'Table not found: missing' in text
    #The query with its parameters, as the log of the window records it
    assert '    SELECT 2026' in text and '{year}' not in text


def testWithoutTheUserSettingsTheLogIsInEnglish(tmp_path):
    labels = SilentRun.readLabels(tmp_path / 'missing', tmp_path)

    assert labels == SilentRun.defaultLabels


def testAnOutputFolderThatCannotBeCreatedIsAnError(sqlFile, database, tmp_path):
    blocker = tmp_path / 'file.txt'
    blocker.write_text('x', encoding='utf-8')

    assert run(sqlFile, database[3], outputDir=blocker / 'out') == SilentRun.exitInvalid


# --- Typed parameters ---------------------------------------------------------------------

def testATypedParameterTakesTheValueOfItsName(sqlFile, database):
    conn, cursor, calls, connect = database
    sqlFile.write_text("SELECT * FROM t WHERE r = {region:str} AND d >= {d:date=2026-01-01} "
                       "AND n IN ({ids:numlist});", encoding='utf-8')

    assert run(sqlFile, connect, params='{"region": "O\'Brien", "ids": "1,2"}') == SilentRun.exitOk

    assert cursor.executed == ["SELECT * FROM t WHERE r = 'O''Brien' AND d >= '2026-01-01' AND n IN (1, 2)"]


def testAValueGivenForTheTypedParameterAsWrittenIsUsed(sqlFile, database):
    conn, cursor, calls, connect = database
    sqlFile.write_text('SELECT {n:num=1};', encoding='utf-8')

    assert run(sqlFile, connect, params='{"{n:num=1}": 5}') == SilentRun.exitOk
    assert cursor.executed == ['SELECT 5']


def testATypedParameterWithoutValueNorDefaultRunsNothing(sqlFile, database, capsys):
    conn, cursor, calls, connect = database
    sqlFile.write_text('SELECT {region:str};', encoding='utf-8')

    assert run(sqlFile, connect, params=None) == SilentRun.exitInvalid
    assert calls == [] and '{region:str}' in capsys.readouterr().err


def testAValueThatDoesNotFitItsTypeRunsNothing(sqlFile, database, capsys):
    conn, cursor, calls, connect = database
    sqlFile.write_text('SELECT {n:num};', encoding='utf-8')

    assert run(sqlFile, connect, params='{"n": "ten"}') == SilentRun.exitInvalid
    assert calls == []
    assert "{n:num}: 'ten' is not a number" in capsys.readouterr().err


def testTheTypedParametersOfTheStatementsAreBound():
    statements = ['SELECT {a:str}, {b:date=today}, {c}', 'SELECT {a:str}, {12:30}']

    assert SilentRun.bindParams(statements, {'{a}': 'x', '{12:30}': 'y'}) == {
        '{a:str}': 'x', '{b:date=today}': 'today', '{c}': '', '{12:30}': 'y'}
    assert SilentRun.missingParams(statements, {'{a}': 'x'}) == ['{12:30}', '{c}']


# --- Assertions (--#assert) ---------------------------------------------------------------

class ConsumingScriptCursor(ScriptCursor):
    """A ScriptCursor whose rows are consumed by fetchmany, as a database cursor."""

    def execute(self, query, *params):
        self.left = list(self.rows)
        return super().execute(query, *params)

    def fetchmany(self, size=1):
        taken, self.left = self.left[:size], self.left[size:]
        return taken


@pytest.fixture
def countingDatabase():
    cursor = ConsumingScriptCursor()
    return cursor, lambda text, autocommit=False: FakeConnection(cursor)


@pytest.mark.parametrize('output', [False, True])
def testAssertionsThatHoldLetTheRunContinue(sqlFile, countingDatabase, tmp_path, output):
    cursor, connect = countingDatabase
    sqlFile.write_text('--#assert rows = 2\nSELECT n FROM t;\n--#assert not empty\nSELECT 2;', encoding='utf-8')

    code = run(sqlFile, connect, outputDir=tmp_path / 'out' if output else None)

    assert code == SilentRun.exitOk
    assert cursor.executed == ['SELECT n FROM t', 'SELECT 2']


@pytest.mark.parametrize('output', [False, True])
def testAnAssertionNotMetEndsWithCode4(sqlFile, countingDatabase, tmp_path, capsys, output):
    cursor, connect = countingDatabase
    sqlFile.write_text('SELECT 1;\n--#assert empty\nSELECT n FROM errors;\nSELECT 3;', encoding='utf-8')
    folder = tmp_path / 'out'

    code = run(sqlFile, connect, outputDir=folder if output else None)

    assert code == SilentRun.exitAssertion == 4
    assert cursor.executed == ['SELECT 1', 'SELECT n FROM errors']
    error = capsys.readouterr().err
    assert '[2/3] Failed' in error and 'Assertion not met: empty (2 rows)' in error
    assert 'The 1 following statements did not run.' in error
    if output:
        #The rows that do not meet the assertion are not saved
        assert [path.name for path in folder.iterdir()] == ['monthly load-01.csv']


def testAnAssertionOnAStatementWithoutRowsFails(sqlFile, countingDatabase, capsys):
    cursor, connect = countingDatabase
    sqlFile.write_text('--#assert not empty\nCREATE TABLE t (n INT);', encoding='utf-8')

    assert run(sqlFile, connect) == SilentRun.exitAssertion
    assert 'needs a statement that returns rows: not empty' in capsys.readouterr().err


def testAnInvalidAssertionRunsNothing(sqlFile, database, capsys):
    conn, cursor, calls, connect = database
    sqlFile.write_text('--#assert rows about 3\nSELECT 1;', encoding='utf-8')

    assert run(sqlFile, connect) == SilentRun.exitInvalid
    assert calls == [] and cursor.executed == []
    assert 'invalid assertion' in capsys.readouterr().err


def testTheAssertionsAreReadWithTheStatements(sqlFile):
    sqlFile.write_text('SELECT 1;\n--#assert rows >= 1\nSELECT 2;', encoding='utf-8')

    statements, assertions = SilentRun.readScriptStatements(sqlFile)

    assert statements == ['SELECT 1', 'SELECT 2']
    assert [[condition.text for condition in conditions] for conditions in assertions] == [[], ['rows >= 1']]
    assert SilentRun.readStatements(sqlFile) == statements


# --- Command line -------------------------------------------------------------------------

def parse(monkeypatch, *arguments):
    monkeypatch.setattr(Luck.sys, 'argv', ['Luck.py', *arguments])
    return Luck.parseArguments()


def testTheSilentModeTakesItsOptions(monkeypatch, sqlFile, tmp_path):
    args = parse(monkeypatch, '--silent', '--path', str(sqlFile), '--dsn', 'LUCK_TEST',
                 '--params', '{"year": 2026}', '--output', str(tmp_path / 'out'), '--log', str(tmp_path / 'r.log'))

    assert (args.silent, args.dsn, args.params) == (True, 'LUCK_TEST', '{"year": 2026}')
    assert args.output == str(tmp_path / 'out') and args.log == str(tmp_path / 'r.log')


@pytest.mark.parametrize('arguments', [
    ['--silent', '--path', '{sql}'],                                   #no --dsn
    ['--silent', '--dsn', 'X'],                                        #no --path
    ['--silent', '--path', '{sql}', '--dsn', ' '],
    ['--silent', '--path', 'missing.sql', '--dsn', 'X'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--params', '{year: 1}'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--params', '[1]'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', '{sql}'],  #a file, not a folder
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--log', '{folder}'],  #a folder, not a file
    ['--dsn', 'X'],                                                    #without --silent
    ['--output', 'out'],
    ['--log', 'run.log'],
])
def testInvalidSilentArgumentsEndWithCode2(monkeypatch, sqlFile, arguments):
    arguments = [argument.replace('{sql}', str(sqlFile)).replace('{folder}', str(sqlFile.parent))
                 for argument in arguments]

    with pytest.raises(SystemExit) as ended:
        parse(monkeypatch, *arguments)

    assert ended.value.code == 2


def testMainEndsWithTheExitCodeOfTheRun(monkeypatch, sqlFile):
    received = {}

    def fakeRun(args):
        received['args'] = args
        return SilentRun.exitSqlError
    monkeypatch.setattr(Luck, 'runSilent', fakeRun)
    monkeypatch.setattr(Luck.sys, 'argv', ['Luck.py', '--silent', '--path', str(sqlFile), '--dsn', 'X'])

    with pytest.raises(SystemExit) as ended:
        Luck.main()

    assert ended.value.code == SilentRun.exitSqlError
    assert received['args'].dsn == 'X'
