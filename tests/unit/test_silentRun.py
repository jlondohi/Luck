# SPDX-License-Identifier: GPL-3.0-or-later
"""Silent mode: run a .sql file without the window.

``MyPackages.SilentRun.runSilent`` runs the statements of the file on a connection
opened by the function it receives, here a fake one, so no database is needed. The
command line of ``Luck.py`` is checked with ``parseArguments``.
"""
import io
import sys

from pathlib import Path
from unittest.mock import MagicMock

import polars as pl
import pyodbc
import pytest

import Luck
from MyPackages import SilentRun
from MyPackages.AppPaths import AppPaths
from MyPackages.core.queryRunner import backslashProbe
from helpers.fakes import FakeConnection, FakeCursor, UnreadableNumberCursor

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


def testALogThatCannotBeWrittenDoesNotHideAStatementThatRan(database, capsys):
    """The summary says what ran, so that no program runs it again; the rest of the file runs."""
    conn, cursor, _, _ = database
    logFile = MagicMock()
    logFile.write.side_effect = OSError(28, 'No space left on device')
    records = []

    code = SilentRun.runStatements(conn, ['SELECT 1', 'SELECT 2'], {}, Path('a.sql'), None, logFile,
                                   SilentRun.defaultLabels, records=records)

    assert code == SilentRun.exitOk
    assert cursor.executed == ['SELECT 1', 'SELECT 2']
    assert [record['status'] for record in records] == ['executed', 'executed']
    assert logFile.write.call_count == 1
    assert 'the log file cannot be written' in capsys.readouterr().err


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

    #The fake Impala is asked first how it reads a backslash, because of the quote
    assert cursor.executed == [backslashProbe, "SELECT * FROM t WHERE r = 'O''Brien' AND d >= '2026-01-01' AND n IN (1, 2)"]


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


# --- Parameter file, formats and summary ------------------------------------------------

def testAParameterFileGivesTheValuesAndParamsReplacesThem(sqlFile, database, tmp_path):
    conn, cursor, calls, connect = database
    paramsFile = tmp_path / 'monthly load.sqlp'
    paramsFile.write_text("'{year}': '2024'\nregion: North\n'{empty}':\n", encoding='utf-8')
    sqlFile.write_text('SELECT {year}, {region:str};', encoding='utf-8')

    assert SilentRun.readParamsFile(paramsFile) == {'{year}': '2024', '{region}': 'North', '{empty}': ''}
    assert run(sqlFile, connect, params=None, paramsFile=paramsFile) == SilentRun.exitOk
    assert run(sqlFile, connect, params='{"year": 2026}', paramsFile=paramsFile) == SilentRun.exitOk
    assert cursor.executed == ["SELECT 2024, 'North'", "SELECT 2026, 'North'"]


@pytest.mark.parametrize('content', ['[1, 2]', "'{year}': [unclosed"])
def testAnInvalidParameterFileRunsNothing(sqlFile, database, tmp_path, content):
    conn, cursor, calls, connect = database
    paramsFile = tmp_path / 'bad.sqlp'
    paramsFile.write_text(content, encoding='utf-8')

    assert run(sqlFile, connect, params=None, paramsFile=paramsFile) == SilentRun.exitInvalid
    assert calls == []


@pytest.mark.parametrize('outputFormat, read', [
    ('parquet', pl.read_parquet),
    ('ndjson', pl.read_ndjson),
])
def testTheRowsAreSavedInTheChosenFormat(sqlFile, database, tmp_path, outputFormat, read):
    output = tmp_path / 'out'

    assert run(sqlFile, database[3], outputDir=output, outputFormat=outputFormat) == SilentRun.exitOk

    [saved] = output.iterdir()
    assert saved.name == f'monthly load-03.{outputFormat}'
    assert read(saved).to_dicts() == [{'n': 2026, 'label': 'a;b'}, {'n': 2025, 'label': 'c'}]


def testAnUnknownFormatIsAnError(sqlFile, database):
    assert run(sqlFile, database[3], outputFormat='xml') == SilentRun.exitInvalid


def readSummary(path):
    import json
    return json.loads(path.read_text(encoding='utf-8'))


def testTheSummaryGivesTheResultOfEachStatement(sqlFile, database, tmp_path, monkeypatch):
    monkeypatch.setattr(SilentRun, 'defaultCsvSeparator', lambda: ',')
    summaryPath = tmp_path / 'summary.json'
    output = tmp_path / 'out'

    assert run(sqlFile, database[3], outputDir=output, summaryPath=summaryPath) == SilentRun.exitOk

    summary = readSummary(summaryPath)
    assert summary['schemaVersion'] == SilentRun.summarySchemaVersion == 1
    assert (summary['file'], summary['dsn'], summary['exitCode']) == (str(sqlFile), 'LUCK_TEST', 0)
    assert summary['started'] <= summary['finished']
    statements = summary['statements']
    assert [(entry['number'], entry['line'], entry['status'], entry['rows'], entry['error'])
            for entry in statements] == [(1, 2, 'executed', None, None), (2, 3, 'executed', None, None),
                                         (3, 4, 'executed', 2, None)]
    assert statements[2]['output'] == str(output / 'monthly load-03.csv')
    assert statements[0]['output'] is None
    assert all(isinstance(entry['seconds'], (int, float)) for entry in statements)


def testTheSummaryNamesTheFailureAndTheStatementsNotRun(sqlFile, database, tmp_path):
    summaryPath = tmp_path / 'summary.json'
    sqlFile.write_text('SELECT 1;\nSELECT FAIL;\n\nSELECT 3;', encoding='utf-8')

    assert run(sqlFile, database[3], summaryPath=summaryPath) == SilentRun.exitSqlError

    summary = readSummary(summaryPath)
    assert summary['exitCode'] == SilentRun.exitSqlError
    assert [(entry['line'], entry['status']) for entry in summary['statements']] == [
        (1, 'executed'), (2, 'failed'), (4, 'not-run')]
    assert 'Table not found: missing' in summary['statements'][1]['error']
    assert summary['statements'][2]['seconds'] is None


def testTheSummaryNamesAnAssertionThatFailed(sqlFile, countingDatabase, tmp_path):
    cursor, connect = countingDatabase
    summaryPath = tmp_path / 'summary.json'
    sqlFile.write_text('--#assert empty\nSELECT n FROM errors;', encoding='utf-8')

    assert run(sqlFile, connect, summaryPath=summaryPath) == SilentRun.exitAssertion

    [entry] = readSummary(summaryPath)['statements']
    assert (entry['status'], entry['rows']) == ('assertion-failed', 2)


def testAnInvalidRunStillWritesItsSummary(sqlFile, database, tmp_path):
    summaryPath = tmp_path / 'summary.json'

    assert run(sqlFile, database[3], params=None, summaryPath=summaryPath) == SilentRun.exitInvalid

    summary = readSummary(summaryPath)
    assert (summary['exitCode'], summary['statements']) == (SilentRun.exitInvalid, [])


def testASummaryThatCannotBeWrittenKeepsTheExitCode(sqlFile, database, tmp_path, capsys):
    summaryPath = tmp_path / 'missing folder' / 'summary.json'

    assert run(sqlFile, database[3], summaryPath=summaryPath) == SilentRun.exitOk
    assert 'cannot be written' in capsys.readouterr().err


# --- Data sources -------------------------------------------------------------------------

def testTheDataSourcesAreListedWithTheirDrivers(capsys):
    code = SilentRun.listDataSources(lambda: {'zeta': 'Driver Z', 'Alpha': 'Driver A'})

    assert code == SilentRun.exitOk
    assert capsys.readouterr().out.splitlines() == ['Alpha\tDriver A', 'zeta\tDriver Z']


def testWithoutDataSourcesTheListSaysSo(capsys):
    assert SilentRun.listDataSources(lambda: {}) == SilentRun.exitOk
    assert 'No ODBC data source' in capsys.readouterr().out


def testAnOdbcManagerThatFailsIsReported(capsys):
    def failing():
        raise pyodbc.Error('IM001', '[IM001] no manager')

    assert SilentRun.listDataSources(failing) == SilentRun.exitNoConnection
    assert 'no manager' in capsys.readouterr().err


def testCheckingADataSourceConnectsAndCloses(database, capsys):
    conn, cursor, calls, connect = database

    assert SilentRun.checkDsn('LUCK_TEST', connect=connect) == SilentRun.exitOk

    assert calls == [('DSN=LUCK_TEST', True)] and conn.closed
    assert 'The DSN LUCK_TEST was connected' in capsys.readouterr().out


def testADataSourceThatFailsEndsWithCode3(capsys):
    def connect(text, autocommit=False):
        raise pyodbc.InterfaceError('IM002', '[IM002] Data source name not found')

    assert SilentRun.checkDsn('NOPE', connect=connect) == SilentRun.exitNoConnection
    assert 'Data source name not found' in capsys.readouterr().err


def testCheckingWithoutANameIsInvalid():
    assert SilentRun.checkDsn('  ') == SilentRun.exitInvalid


# --- Command line -------------------------------------------------------------------------

def parse(monkeypatch, *arguments):
    monkeypatch.setattr(Luck.sys, 'argv', ['Luck.py', *arguments])
    return Luck.parseArguments()


def testTheSilentModeTakesItsOptions(monkeypatch, sqlFile, tmp_path):
    args = parse(monkeypatch, '--silent', '--path', str(sqlFile), '--dsn', 'LUCK_TEST',
                 '--params', '{"year": 2026}', '--output', str(tmp_path / 'out'), '--log', str(tmp_path / 'r.log'))

    assert (args.silent, args.dsn, args.params) == (True, 'LUCK_TEST', '{"year": 2026}')
    assert args.output == str(tmp_path / 'out') and args.log == str(tmp_path / 'r.log')


def testTheSilentModeTakesItsNewOptions(monkeypatch, sqlFile, tmp_path):
    paramsFile = tmp_path / 'p.sqlp'
    paramsFile.write_text("'{year}': 1", encoding='utf-8')
    args = parse(monkeypatch, '--silent', '--path', str(sqlFile), '--dsn', 'X', '--params-file', str(paramsFile),
                 '--output', str(tmp_path / 'out'), '--format', 'parquet', '--summary', str(tmp_path / 's.json'))

    assert (args.params_file, args.format, args.summary) == (str(paramsFile), 'parquet', str(tmp_path / 's.json'))


@pytest.mark.parametrize('arguments, expected', [
    (['--list-dsn'], (True, None)),
    (['--check-dsn', 'MY_DSN'], (False, 'MY_DSN')),
])
def testTheDataSourceCommandsAreUsedAlone(monkeypatch, arguments, expected):
    args = parse(monkeypatch, *arguments)

    assert (args.list_dsn, args.check_dsn) == expected and not args.silent


@pytest.mark.parametrize('arguments', [
    ['--silent', '--path', '{sql}'],                                   #no --dsn
    ['--silent', '--dsn', 'X'],                                        #no --path
    ['--silent', '--path', '{sql}', '--dsn', ' '],
    ['--silent', '--path', 'missing.sql', '--dsn', 'X'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--params', '{year: 1}'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--params', '[1]'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', '{sql}'],  #a file, not a folder
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--log', '{folder}'],  #a folder, not a file
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--params-file', 'missing.sqlp'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--summary', '{folder}'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--format', 'parquet'],  #no --output
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--format', 'xml'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--limit', '5'],    #no --output
    ['--limit', '5'],
    ['--stop-on-stdin'],                                               #without --silent
    ['--list-dsn', '--stop-on-stdin'],
    ['--list-params'],
    ['--list-params', 'missing.sql'],
    ['--list-params', '{folder}'],
    ['--list-params', '{sql}', '--params-file', 'missing.sqlp'],
    ['--list-params', '{sql}', '--params', '{}'],
    ['--list-params', '{sql}', '--dsn', 'X'],
    ['--list-params', '{sql}', '--list-dsn'],
    ['--list-params', '{sql}', '--silent'],
    ['--list-params', '{sql}', '{sql}'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', '0'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', '-1'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', '1.5'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', 'ten'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', ''],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--output', 'out', '--limit', '99999999999'],
    ['--silent', '--path', '{sql}', '--dsn', 'X', '--list-dsn'],
    ['--list-dsn', '--check-dsn', 'X'],
    ['--check-dsn', 'X', '--output', 'out'],
    ['--check-pack'],
    ['--check-pack', 'missing'],
    ['--check-pack', '{sql}'],                                         #a file, not a folder
    ['--check-pack', '{folder}', '--list-dsn'],
    ['--check-pack', '{folder}', '--silent'],
    ['--check-policy', 'missing.yaml'],
    ['--check-policy', '{sql}', '--list-dsn'],
    ['--check-policy', '{sql}', '--check-pack', '{folder}'],
    ['--summary', 's.json'],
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


@pytest.mark.parametrize('arguments, missing', [
    (['--silent'], 'needs --path and --dsn'),
    (['--silent', '--path', '{sql}'], 'needs --dsn'),
    (['--silent', '--dsn', 'X'], 'needs --path'),
    (['--silent', '--path', '{sql}', '--dsn', ' '], 'needs --dsn'),
    (['--silent', '--dsn', 'X', '--path'], '--path: expected one argument'),
    (['-s', '--path', '{sql}', '--dsn'], '--dsn: expected one argument'),
])
def testAnIncompleteSilentCallWritesTheGuideOfTheMode(monkeypatch, sqlFile, capsys, arguments, missing):
    arguments = [argument.replace('{sql}', str(sqlFile)) for argument in arguments]

    with pytest.raises(SystemExit) as ended:
        parse(monkeypatch, *arguments)

    error = capsys.readouterr().err
    assert ended.value.code == 2
    assert missing in error
    assert 'Required arguments:' in error and 'Optional arguments:' in error
    for option in ('--path PATH', '--dsn DSN', '--params PARAMS', '--output OUTPUT', '--summary SUMMARY'):
        assert option in error
    assert 'Requires --silent' not in error.split('Required arguments:')[1]
    assert 'Luck.py --silent --path report.sql --dsn MY_DSN' in error


@pytest.mark.parametrize('arguments', [['--check-dsn'], ['--check-dsn', ' ']])
def testACheckWithoutDataSourceWritesItsGuide(monkeypatch, capsys, arguments):
    with pytest.raises(SystemExit) as ended:
        parse(monkeypatch, *arguments)

    error = capsys.readouterr().err
    assert ended.value.code == 2
    assert '--check-dsn DSN' in error and 'Luck.py --check-dsn MY_DSN' in error
    assert '--path' not in error.split('error:')[1]


@pytest.mark.parametrize('arguments', [
    ['--silent', '--path', 'missing.sql', '--dsn', 'X'],
    ['--dsn', 'X'],
    ['--list-dsn', '--check-dsn', 'X'],
])
def testOtherInvalidCallsKeepTheirShortError(monkeypatch, capsys, arguments):
    with pytest.raises(SystemExit) as ended:
        parse(monkeypatch, *arguments)

    assert ended.value.code == 2
    assert 'Required arguments:' not in capsys.readouterr().err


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


@pytest.mark.parametrize('arguments', [['--list-dsn'], ['--check-dsn', 'X']])
def testMainEndsWithTheExitCodeOfADataSourceCommand(monkeypatch, arguments):
    monkeypatch.setattr(Luck, 'runDsnCommand', lambda args: SilentRun.exitNoConnection)
    monkeypatch.setattr(Luck.sys, 'argv', ['Luck.py', *arguments])

    with pytest.raises(SystemExit) as ended:
        Luck.main()

    assert ended.value.code == SilentRun.exitNoConnection


# --- Numbers kept as exact text ----------------------------------------------------------

def testNumbersKeptAsTextAreToldAndSavedExactly(sqlFile, tmp_path, capsys, monkeypatch):
    from decimal import Decimal
    monkeypatch.setattr(SilentRun, 'defaultCsvSeparator', lambda: ',')
    sqlFile.write_text('SELECT amount, n FROM t;\n', encoding='utf-8')
    number = '5321662823697237632.92372387823687236788234823'
    cursor = FakeCursor(columns=['amount', 'n'], rows=[(Decimal(number), 1)])
    summaryPath, output = tmp_path / 'summary.json', tmp_path / 'out'

    assert run(sqlFile, lambda text, autocommit=False: FakeConnection(cursor), outputDir=output,
               summaryPath=summaryPath) == SilentRun.exitOk

    assert "Column 'amount' saved as exact text: more than 38 digits" in capsys.readouterr().out
    assert number in (output / 'monthly load-01.csv').read_text(encoding='utf-8')
    [statement] = readSummary(summaryPath)['statements']
    assert statement['warnings'] == [{'column': 'amount', 'textNumber': 'too-many-digits'}]


def testAStatementWithoutTextNumbersHasNoWarnings(sqlFile, database, tmp_path):
    summaryPath = tmp_path / 'summary.json'

    run(sqlFile, database[3], summaryPath=summaryPath)

    assert all(entry['warnings'] == [] for entry in readSummary(summaryPath)['statements'])


# --- Decimals that pyodbc cannot read ----------------------------------------------------

@pytest.mark.parametrize('output, script', [
    (True, 'SELECT amount, name FROM t;\n'),
    #Without an output folder the rows are only counted, for the assertion
    (False, '--#assert not empty\nSELECT amount, name FROM t;\n'),
])
def testADecimalThatCannotBeReadIsReportedClearly(sqlFile, tmp_path, capsys, output, script):
    sqlFile.write_text(script, encoding='utf-8')
    cursor = UnreadableNumberCursor(['amount', 'name'], decimals={'amount'})
    summaryPath = tmp_path / 'summary.json'

    code = run(sqlFile, lambda text, autocommit=False: FakeConnection(cursor),
               outputDir=tmp_path / 'out' if output else None, summaryPath=summaryPath)

    assert code == SilentRun.exitSqlError
    error = capsys.readouterr().err
    assert '[1/1] Failed' in error and 'NaN or infinity' in error and 'Numeric columns: amount.' in error
    assert cursor.executed == ['SELECT amount, name FROM t']
    [statement] = readSummary(summaryPath)['statements']
    assert 'CAST(amount AS VARCHAR)' in statement['error']


@pytest.mark.parametrize('raised, code', [(RuntimeError, SilentRun.exitSqlError),
                                          (KeyboardInterrupt, SilentRun.exitInterrupted)])
def testTheSummaryOnlySaysStoppedByTheUserWhenItWas(sqlFile, database, tmp_path, monkeypatch, raised, code):
    """An exception that nothing expects reaches the caller, and the summary has the code of the process."""
    def fail(*args, **options):
        raise raised('unexpected')
    monkeypatch.setattr(SilentRun, 'runStatements', fail)
    summaryPath = tmp_path / 'summary.json'

    with pytest.raises(raised):
        run(sqlFile, database[3], summaryPath=summaryPath)

    summary = readSummary(summaryPath)
    assert summary['exitCode'] == code
    assert {entry['status'] for entry in summary['statements']} == {'not-run'}


@pytest.mark.parametrize('console, environment, built, encoding', [
    (False, {}, False, 'utf-8'), (True, {}, False, 'cp1252'), (False, {'PYTHONIOENCODING': 'cp1252'}, False, 'cp1252'),
    #The built program does not read the variable: its streams keep the encoding of the system
    (False, {'PYTHONIOENCODING': 'utf-8'}, True, 'utf-8'), (False, {}, True, 'utf-8'),
    (True, {'PYTHONIOENCODING': 'utf-8'}, True, 'cp1252')])
def testTheOutputCanWriteAnyText(monkeypatch, console, environment, built, encoding):
    monkeypatch.setattr(sys, 'frozen', built, raising=False)
    streams = [io.TextIOWrapper(io.BytesIO(), encoding='cp1252') for _ in range(2)]
    for name, stream in zip(('stdout', 'stderr'), streams):
        stream.isatty = lambda: console
        monkeypatch.setattr(sys, name, stream)

    Luck.prepareOutput(environment)
    for stream in streams:
        stream.write('\u540d')
        stream.flush()

    expected = '\u540d'.encode(encoding, errors='backslashreplace')
    assert [(stream.encoding, stream.buffer.getvalue()) for stream in streams] == [(encoding, expected)] * 2


# --- Backslashes in typed parameters --------------------------------------------------------

class BackslashCursor(FakeCursor):
    """Cursor of a connection that gives `length` for the text that asks how it reads a backslash."""

    def __init__(self, length):
        super().__init__(columns=['p'], rows=[('x',)])
        self.length = length
        self.asked = False

    def execute(self, query, *params):
        self.asked = query == backslashProbe
        return self if self.asked else super().execute(query, *params)

    def fetchall(self):
        return [(self.length,)] if self.asked else super().fetchall()


#Impala: 3 with native queries, 4 when its ODBC driver translates them (checked on Impala 3.2)
@pytest.mark.parametrize('dbms, length, written', [
    ('Impala', 3, r"SELECT 'C:\\it\'s\\'"), ('Impala', 4, r"SELECT 'C:\it''s\'"), ('SQLite', None, r"SELECT 'C:\it''s\'")])
def testATextIsWrittenAsTheConnectionReadsIt(tmp_path, dbms, length, written):
    path = tmp_path / 'a.sql'
    path.write_text('SELECT {p:str};', encoding='utf-8')
    cursor = BackslashCursor(length)

    code = SilentRun.runSilent(path, 'LUCK_TEST', '{"p": "C:\\\\it\'s\\\\"}',
                               connect=lambda *args, **options: FakeConnection(cursor, dbms))

    assert code == SilentRun.exitOk and cursor.executed == [written]


@pytest.mark.parametrize('dbms', ['Another engine', 'Impala'])       #Impala: it does not answer the question
def testABackslashThatIsNotKnownRunsNothing(tmp_path, capsys, dbms):
    path = tmp_path / 'a.sql'
    path.write_text('SELECT 1; SELECT {p:str};', encoding='utf-8')
    cursor = BackslashCursor(None)
    conn = FakeConnection(cursor, dbms)

    code = SilentRun.runSilent(path, 'LUCK_TEST', '{"p": "C:\\\\temp"}', connect=lambda *args, **options: conn)

    assert code == SilentRun.exitInvalid
    assert cursor.executed == [] and conn.closed
    assert 'has a backslash' in capsys.readouterr().err
