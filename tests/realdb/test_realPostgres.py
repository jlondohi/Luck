# SPDX-License-Identifier: GPL-3.0-or-later
"""Decimals that pyodbc cannot read, against a real PostgreSQL database.

PostgreSQL allows ``NaN`` and infinity in ``numeric`` columns, and pyodbc fails to read
them (``decimal.InvalidOperation``). These tests check that LUCK reports that failure
with its clear message, in the window and in the silent mode, and that it does not
change the query. They run only when the environment variable
``LUCK_REALDB_POSTGRES_DSN`` names an ODBC data source of a **PostgreSQL** database
(driver psqlODBC, with its password saved in the DSN); otherwise they are skipped. They
run only ``SELECT`` statements on literal values: no table is read or written.

When a later pyodbc reads these values, the first test fails: the message is then no
longer needed, and the values reach the columns kept as exact text.
"""
import json
import os

import polars as pl
import pyodbc
import pytest

from MyPackages import SilentRun
from MyPackages.AsyncExecute import AsyncExecute
from MyPackages.ConnectionOptions import openConnection
from MyPackages.core.queryRunner import runStatement
from helpers.fakes import fakeI18n, makeFakeMain

dsnVariable = 'LUCK_REALDB_POSTGRES_DSN'
tabName = 'tab_1'
nanQuery = "SELECT 'NaN'::numeric AS amount, 'x' AS name, '-Infinity'::numeric AS rate"
countQuery = "SELECT v::numeric AS amount FROM (VALUES ('1'), ('2'), ('3'), ('NaN')) AS t(v)"


@pytest.fixture(scope='module')
def postgresDsn() -> str:
    """The DSN of the tests, or a skip when it is not configured."""
    dsn = os.environ.get(dsnVariable, '').strip()
    if not dsn:
        pytest.skip(f'{dsnVariable} is not set: no real PostgreSQL database for these tests')
    if dsn not in pyodbc.dataSources():
        pytest.skip(f'The DSN {dsn} of {dsnVariable} does not exist')
    connection = pyodbc.connect(f'DSN={dsn}', timeout=10)
    try:
        dbms = connection.getinfo(pyodbc.SQL_DBMS_NAME)
    finally:
        connection.close()
    if dbms != 'PostgreSQL':
        pytest.skip(f'{dsnVariable} must name a PostgreSQL database, not {dbms}')
    return dsn


@pytest.fixture
def conn(postgresDsn):
    """A connection to the PostgreSQL database, opened as LUCK opens it."""
    connection = openConnection(f'DSN={postgresDsn}', 10, pyodbc.connect)
    yield connection
    connection.close()


def runTasks(conn, query, fetch=100, condition=''):
    """Run `query` with AsyncExecute on the real connection; return the last status table."""
    parent = makeFakeMain(conn=conn, fetch=fetch, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    statuses = []
    executor.status.connect(lambda data, tab, kind: statuses.append(data) if kind == 'status' else None)
    executor.prepareTask(pl.DataFrame([{'status': '', 'query': query, 'params': '{}', 'shape': '',
                                        'time': '', 'resources': '', 'error': '', 'cls': 'console',
                                        'saveAs': False, 'assert': condition}]))
    executor.run()
    return statuses[-1]


def testTheDriverStillCannotReadTheValue(conn):
    result = runStatement(conn.cursor(), nanQuery)

    assert not result.ok and result.unreadableNumbers == ('amount', 'rate')
    assert 'CAST(amount AS VARCHAR)' in result.error


def testTheWindowReportsTheClearMessage(conn):
    status = runTasks(conn, nanQuery)

    assert status['status'].to_list() == [fakeI18n('execution', 'status', 'failed')]
    assert status['error'].to_list() == [fakeI18n('execution', 'msgs', 'unreadable-numbers')]


def testTheWindowReportsItWhileCountingTheRowsOfAnAssertion(conn):
    status = runTasks(conn, countQuery, fetch=2, condition='rows = 4')

    assert status['error'].to_list() == [fakeI18n('execution', 'msgs', 'unreadable-numbers')]


def testTheSilentModeReportsItAndTheCastOfTheMessageReadsTheValue(postgresDsn, tmp_path):
    sqlPath = tmp_path / 'nan.sql'
    sqlPath.write_text("SELECT CAST(amount AS VARCHAR) AS amount FROM (SELECT 'NaN'::numeric AS amount) AS t;\n"
                       f'{nanQuery};\n', encoding='utf-8')
    output, summaryPath = tmp_path / 'out', tmp_path / 'summary.json'

    code = SilentRun.runSilent(sqlPath, postgresDsn, outputDir=output, summaryPath=summaryPath)

    assert code == SilentRun.exitSqlError
    [saved] = output.glob('*.csv')
    assert pl.read_csv(saved, infer_schema=False)['amount'].to_list() == ['NaN']
    statements = json.loads(summaryPath.read_text(encoding='utf-8'))['statements']
    assert 'Numeric columns: amount, rate.' in statements[1]['error']
