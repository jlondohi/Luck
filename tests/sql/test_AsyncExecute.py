"""Query execution tests for MyPackages.AsyncExecute with a mocked pyodbc layer.

``run()`` is called directly (synchronously) instead of starting the QThread:
the execution logic is the same, and the test stays deterministic.
"""
import logging
from unittest.mock import MagicMock

import polars as pl
import pyodbc
import pytest

from MyPackages.AsyncExecute import AsyncExecute
from helpers.fakes import FakeConnection, FakeCursor, fakeI18n, makeFakeMain

tabName = 'tab_1'


def makeTasks(*queries, params: str = '{}', cls: str = 'console') -> pl.DataFrame:
    """Build the task DataFrame the way execute_methods.runQueries does."""
    return pl.DataFrame([
        {'status': '', 'query': query, 'params': params, 'shape': '', 'time': '',
         'resources': '', 'error': '', 'cls': cls, 'saveAs': False}
        for query in queries
    ])


@pytest.fixture
def runExecutor(qtbot):
    """Run AsyncExecute synchronously and collect the signals it emits."""
    def runner(cursor: FakeCursor, tasks: pl.DataFrame, fetch: int = 100):
        parent = makeFakeMain(conn=FakeConnection(cursor), fetch=fetch,
                              tabInfo={tabName: {'fetched': None}})
        executor = AsyncExecute(tabName, parent)
        emitted = {'status': [], 'finished': [], 'log': []}
        executor.status.connect(lambda data, tab, kind: emitted['status'].append((kind, data)))
        executor.finished.connect(emitted['finished'].append)
        executor.recInLog.connect(emitted['log'].append)
        executor.prepareTask(tasks)
        executor.run()
        return parent, emitted
    return runner


def resultFrames(emitted) -> list:
    return [data for kind, data in emitted['status'] if kind == 'result']


def testSingleQueryReturnsResultFrame(runExecutor):
    cursor = FakeCursor(columns=['id', 'name'], rows=[(1, 'a'), (2, 'b')])

    parent, emitted = runExecutor(cursor, makeTasks('SELECT id, name FROM t'))

    [result] = resultFrames(emitted)
    assert result.to_dicts() == [{'id': 1, 'name': 'a'}, {'id': 2, 'name': 'b'}]
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]
    assert parent.tabInfo[tabName]['fetched'] is False
    assert cursor.closed is True


def testResultIsTruncatedToFetchLimit(runExecutor):
    cursor = FakeCursor(columns=['n'], rows=[(n,) for n in range(5)])

    parent, emitted = runExecutor(cursor, makeTasks('SELECT n FROM t'), fetch=3)

    [result] = resultFrames(emitted)
    assert result['n'].to_list() == [0, 1, 2]
    assert parent.tabInfo[tabName]['fetched'] is True


def testParametersAreReplacedBeforeExecution(runExecutor):
    cursor = FakeCursor(columns=['n'], rows=[(1,)])

    runExecutor(cursor, makeTasks('SELECT * FROM t WHERE y = {year}', params="'{year}': '2026'"))

    assert cursor.executed == ['SELECT * FROM t WHERE y = 2026']


def testDatabaseErrorIsReportedAndStopsExecution(runExecutor):
    error = pyodbc.ProgrammingError('42000', '[42000] Syntax error near FROM')
    cursor = FakeCursor(executeError=error)

    _, emitted = runExecutor(cursor, makeTasks('SELECT FROM', 'SELECT 2'))

    failed = fakeI18n('execution', 'status', 'failed')
    assert emitted['finished'] == [failed]
    assert cursor.executed == ['SELECT FROM']  # the second query never runs
    lastStatus = emitted['status'][-1][1]
    assert lastStatus.row(0, named=True)['error'] == '[42000] Syntax error near FROM'
    assert 'Syntax error near FROM' in emitted['log'][-1]
    assert resultFrames(emitted) == []


def testStatementWithoutResultSetProducesNoFrame(runExecutor):
    cursor = FakeCursor(columns=None)

    _, emitted = runExecutor(cursor, makeTasks('UPDATE t SET a = 1'))

    assert resultFrames(emitted) == []
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testNoTasksFinishesWithoutError(runExecutor):
    """LUCK-060: with zero tasks, run() raised UnboundLocalError and closed the application."""
    cursor = FakeCursor()

    _, emitted = runExecutor(cursor, pl.DataFrame())

    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]
    assert cursor.executed == []
    assert cursor.closed is True


def testSeveralQueriesRunInOrderWithoutDownloadingResults(runExecutor):
    cursor = FakeCursor(columns=['n'], rows=[(1,)])

    _, emitted = runExecutor(cursor, makeTasks('SELECT 1', 'SELECT 2'))

    assert cursor.executed == ['SELECT 1', 'SELECT 2']
    assert resultFrames(emitted) == []


def testClosingTheCursorOfAClosedConnectionIsTolerated(caplog):
    """When LUCK is closed with a query running, the shared connection may be closed
    before the queued closeCursor slot runs (LUCK-014)."""
    executor = MagicMock()
    executor.cursor.close.side_effect = pyodbc.ProgrammingError("The cursor's connection has been closed.")

    with caplog.at_level(logging.DEBUG):
        AsyncExecute.closeCursor(executor)

    assert 'its connection is already closed' in caplog.text
