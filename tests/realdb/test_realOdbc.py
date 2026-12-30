# SPDX-License-Identifier: GPL-3.0-or-later
"""Query execution against a real ODBC driver: an SQLite database through its ODBC driver.

The rest of the suite replaces pyodbc with fakes, so it never sees how a real driver
reports column types, errors or a cancelled statement. These tests run only when the
environment variable ``LUCK_REALDB_DSN`` names an ODBC data source of an **SQLite**
database (driver ``SQLite3``); otherwise they are skipped, or fail when
``LUCK_REALDB_REQUIRED`` is ``1``. They create only temporary
tables (``CREATE TEMP TABLE``), which SQLite drops when the connection closes, and they
refuse any other database system.

The CI job ``Real ODBC database`` creates such a DSN on Linux; see tests/README.md to run
them locally.
"""
import datetime as dt
import os
import time

import polars as pl
import pyodbc
import pytest

from MyPackages import SilentRun
from MyPackages.AsyncExecute import AsyncExecute
from MyPackages.ConnectionOptions import openConnection
from MyPackages.core import metadataCatalog
from helpers.fakes import fakeI18n, makeFakeMain

dsnVariable = 'LUCK_REALDB_DSN'
#Set by the CI job: there, a missing or wrong DSN fails the tests instead of skipping them
requiredVariable = 'LUCK_REALDB_REQUIRED'
tabName = 'tab_1'
#A statement that SQLite needs several seconds to finish: only a cancel ends it sooner
slowQuery = ('WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 300000000) '
             'SELECT count(*) AS n FROM c')
countQuery = ('WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 10) '
              'SELECT x FROM c')


def notAvailable(reason: str):
    """Skip the test, or fail it when the run requires the real database."""
    if os.environ.get(requiredVariable, '').strip() == '1':
        pytest.fail(f'{reason} ({requiredVariable} is set)')
    pytest.skip(reason)


@pytest.fixture(scope='module')
def realDsn() -> str:
    """The DSN of the tests, or a skip when it is not configured."""
    dsn = os.environ.get(dsnVariable, '').strip()
    if not dsn:
        notAvailable(f'{dsnVariable} is not set: no real ODBC database for these tests')
    if dsn not in pyodbc.dataSources():
        notAvailable(f'The DSN {dsn} of {dsnVariable} does not exist')
    connection = pyodbc.connect(f'DSN={dsn}', timeout=10)
    try:
        dbms = connection.getinfo(pyodbc.SQL_DBMS_NAME)
    finally:
        connection.close()
    if dbms != 'SQLite':
        notAvailable(f'{dsnVariable} must name an SQLite database, not {dbms}')
    return dsn


@pytest.fixture
def conn(realDsn):
    """A connection to the SQLite database, opened as LUCK opens it."""
    connection = openConnection(f'DSN={realDsn}', 10, pyodbc.connect)
    yield connection
    connection.close()


def makeTasks(*queries, cls: str = 'console') -> pl.DataFrame:
    """Build the task DataFrame the way execute_methods.runQueries does."""
    return pl.DataFrame([
        {'status': '', 'query': query, 'params': '{}', 'shape': '', 'time': '',
         'resources': '', 'error': '', 'cls': cls, 'saveAs': False}
        for query in queries
    ])


def makeExecutor(conn, tasks, fetch=100):
    """An AsyncExecute on the real connection, with the signals it emits collected."""
    parent = makeFakeMain(conn=conn, fetch=fetch, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    emitted = {'status': [], 'finished': [], 'log': []}
    executor.status.connect(lambda data, tab, kind: emitted['status'].append((kind, data)))
    executor.fetchedState.connect(
        lambda tab, fetched: parent.tabInfo[tab].__setitem__('fetched', fetched))
    executor.executionFinished.connect(emitted['finished'].append)
    executor.recInLog.connect(emitted['log'].append)
    executor.prepareTask(tasks)
    return executor, parent, emitted


def resultFrames(emitted) -> list:
    return [data for kind, data in emitted['status'] if kind == 'result']


def testAQueryReturnsItsRowsAndClosesItsCursor(conn):
    executor, parent, emitted = makeExecutor(conn, makeTasks(countQuery))

    executor.run()

    [result] = resultFrames(emitted)
    assert result['x'].to_list() == list(range(1, 11))
    assert parent.tabInfo[tabName]['fetched'] is False
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]
    with pytest.raises(pyodbc.ProgrammingError):
        executor.cursor.execute('SELECT 1')
    assert conn.cursor().execute('SELECT 41 + 1').fetchone()[0] == 42


def testTheFetchLimitKeepsTheFirstRowsAndMarksTheResultAsCut(conn):
    executor, parent, emitted = makeExecutor(conn, makeTasks(countQuery), fetch=3)

    executor.run()

    [result] = resultFrames(emitted)
    assert result['x'].to_list() == [1, 2, 3]
    assert parent.tabInfo[tabName]['fetched'] is True


def testTheColumnTypesOfTheDriverReachTheFrame(conn):
    cursor = conn.cursor()
    cursor.execute('CREATE TEMP TABLE luckTypes (i INTEGER, b BIGINT, r REAL, t TEXT, '
                   'd DATE, ts TIMESTAMP, bo BOOLEAN)')
    cursor.execute("INSERT INTO luckTypes VALUES (1, 9000000000, 1.5, 'á', '2026-12-14', "
                   "'2026-12-14 10:20:30', 1)")
    cursor.execute('INSERT INTO luckTypes VALUES (NULL, NULL, NULL, NULL, NULL, NULL, NULL)')
    cursor.close()
    executor, _, emitted = makeExecutor(conn, makeTasks('SELECT * FROM luckTypes'))

    executor.run()

    [result] = resultFrames(emitted)
    assert result.schema == pl.Schema({'i': pl.Int64, 'b': pl.Int64, 'r': pl.Float64,
                                       't': pl.String, 'd': pl.Date, 'ts': pl.Datetime('us'),
                                       'bo': pl.Boolean})
    assert result.row(0) == (1, 9000000000, 1.5, 'á', dt.date(2026, 12, 14),
                             dt.datetime(2026, 12, 14, 10, 20, 30), True)
    assert result.row(1) == (None,) * 7


def testRepeatedColumnNamesKeepEveryColumnInBothModes(conn):
    """The console mode kept one of the two columns; the file mode failed (DuplicateError)."""
    query = 'SELECT 1 AS id, 2 AS id'
    console, _, consoleSignals = makeExecutor(conn, makeTasks(query))
    console.run()
    fileExecutor, _, _ = makeExecutor(conn, makeTasks(query, cls='file'))
    saved = []
    fileExecutor.toFile.connect(lambda data, saveAs: saved.append(data))
    fileExecutor.run()

    [shown] = resultFrames(consoleSignals)
    assert shown.columns == ['id', 'id_2'] and shown.row(0) == (1, 2)
    assert saved[0].equals(shown)


def testBothModesGiveTheSameTypes(conn):
    cursor = conn.cursor()
    cursor.execute('CREATE TEMP TABLE luckModes (i INTEGER, r REAL, t TEXT, d DATE, ts TIMESTAMP)')
    cursor.execute("INSERT INTO luckModes VALUES (1, 1.5, 'a', '2026-12-14', '2026-12-14 10:20:30')")
    cursor.close()
    console, _, consoleSignals = makeExecutor(conn, makeTasks('SELECT * FROM luckModes'))
    console.run()
    fileExecutor, _, _ = makeExecutor(conn, makeTasks('SELECT * FROM luckModes', cls='file'))
    saved = []
    fileExecutor.toFile.connect(lambda data, saveAs: saved.append(data))
    fileExecutor.run()

    [shown] = resultFrames(consoleSignals)
    assert saved[0].schema == shown.schema and saved[0].equals(shown)


def testAStatementErrorKeepsTheMessageOfTheDriverAndStopsTheBlock(conn):
    executor, _, emitted = makeExecutor(conn, makeTasks('SELECT * FROM luckMissingTable',
                                                        'SELECT 1 AS n'))

    executor.run()

    assert emitted['finished'] == [fakeI18n('execution', 'status', 'failed')]
    error = emitted['status'][-1][1].row(0, named=True)['error']
    assert error.startswith('[HY000]') and 'no such table: luckMissingTable' in error
    assert resultFrames(emitted) == []


def testStoppingARunningQueryCancelsItInTheDatabase(conn, qtbot):
    executor, _, emitted = makeExecutor(conn, makeTasks(slowQuery))

    with qtbot.waitSignal(executor.executionFinished, timeout=20000):
        executor.start()
        qtbot.waitUntil(lambda: executor.cursor is not None, timeout=5000)
        time.sleep(0.3)
        started = time.monotonic()
        executor.killProcess()
    executor.wait(5000)

    assert time.monotonic() - started < 5
    assert resultFrames(emitted) == []
    assert conn.cursor().execute('SELECT 41 + 1').fetchone()[0] == 42


def testTheSilentModeRunsAScriptAndSavesItsRows(realDsn, tmp_path):
    sqlPath = tmp_path / 'real load.sql'
    sqlPath.write_text('CREATE TEMP TABLE luckSilent (n INTEGER, name TEXT);\n'
                       "INSERT INTO luckSilent VALUES (1, 'a'), (2, 'b');\n"
                       'SELECT n, name FROM luckSilent WHERE n >= {minimum} ORDER BY n;\n',
                       encoding='utf-8')
    output = tmp_path / 'out'

    code = SilentRun.runSilent(sqlPath, realDsn, '{"minimum": 2}', outputDir=output)

    assert code == SilentRun.exitOk
    [saved] = output.glob('*.csv')
    assert pl.read_csv(saved).to_dicts() == [{'n': 2, 'name': 'b'}]


def testTheSilentModeReportsAStatementError(realDsn, tmp_path):
    sqlPath = tmp_path / 'broken.sql'
    sqlPath.write_text('SELECT 1;\nSELECT * FROM luckMissingTable;\n', encoding='utf-8')

    assert SilentRun.runSilent(sqlPath, realDsn) == SilentRun.exitSqlError


def testTheAssertionsOfABlockCountTheRowsOfTheDriver(conn):
    tasks = makeTasks(countQuery, countQuery).with_columns(pl.Series('assert', ['rows = 10', 'empty']))
    executor, parent, emitted = makeExecutor(conn, tasks, fetch=3)

    executor.run()

    status = [data for kind, data in emitted['status'] if kind == 'status'][-1]
    assert status['status'].to_list() == [fakeI18n('execution', 'status', 'executed'),
                                          fakeI18n('execution', 'status', 'failed')]
    assert status['error'].to_list()[1] == fakeI18n('execution', 'msgs', 'assert-failed')


def testTheSilentModeSavesParquetAndWritesItsSummary(realDsn, tmp_path):
    import json
    sqlPath = tmp_path / 'report.sql'
    sqlPath.write_text(f'{countQuery};\nSELECT * FROM luckMissingTable;\nSELECT 1;\n', encoding='utf-8')
    summaryPath = tmp_path / 'summary.json'

    code = SilentRun.runSilent(sqlPath, realDsn, outputDir=tmp_path / 'out', outputFormat='parquet',
                               summaryPath=summaryPath)

    assert code == SilentRun.exitSqlError
    assert pl.read_parquet(tmp_path / 'out' / 'report-01.parquet')['x'].to_list() == list(range(1, 11))
    summary = json.loads(summaryPath.read_text(encoding='utf-8'))
    assert [(entry['status'], entry['rows']) for entry in summary['statements']] == [
        ('executed', 10), ('failed', None), ('not-run', None)]
    assert 'luckMissingTable' in summary['statements'][1]['error']


def testTheDataSourceIsCheckedAndListed(realDsn, capsys):
    assert SilentRun.checkDsn(realDsn) == SilentRun.exitOk
    assert SilentRun.listDataSources() == SilentRun.exitOk
    assert realDsn in capsys.readouterr().out


def testTheSilentModeEndsWithCode4WhenAnAssertionIsNotMet(realDsn, tmp_path):
    sqlPath = tmp_path / 'checks.sql'
    sqlPath.write_text(f'--#assert rows = 10\n{countQuery};\n--#assert empty\n{countQuery};\nSELECT 1;\n',
                       encoding='utf-8')

    assert SilentRun.runSilent(sqlPath, realDsn) == SilentRun.exitAssertion


def testTheSchemaTreeOfSqliteComesFromTheOdbcCatalog(conn):
    tree = metadataCatalog.readTree(conn)

    assert not metadataCatalog.usesShowStatements(metadataCatalog.dbmsName(conn))
    assert set(tree) <= {metadataCatalog.defaultContainer}
    names = [row[0] for row in conn.cursor().execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite%' ORDER BY name")]
    assert tree.get(metadataCatalog.defaultContainer, []) == sorted(names)
    for table in names:
        described = metadataCatalog.describeTable(conn, metadataCatalog.defaultContainer, table)
        columns = [row[1] for row in conn.cursor().execute(f'PRAGMA table_info("{table}")')]
        assert described['name'].to_list() == columns
