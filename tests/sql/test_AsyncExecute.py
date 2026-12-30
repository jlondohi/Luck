# SPDX-License-Identifier: GPL-3.0-or-later
"""Query execution tests for MyPackages.AsyncExecute with a mocked pyodbc layer.

``run()`` is called directly (synchronously) instead of starting the QThread:
the execution logic is the same, and the test stays deterministic.
"""
import logging
from unittest.mock import MagicMock

import polars as pl
import pyodbc
import pytest
import yaml

from MyPackages.core.queryRunner import backslashProbe
from MyPackages.AsyncExecute import AsyncExecute
from helpers.fakes import FakeConnection, FakeCursor, UnreadableNumberCursor, fakeI18n, makeFakeMain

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
    def runner(cursor: FakeCursor, tasks: pl.DataFrame, fetch: int = 100, onExecutor=None):
        parent = makeFakeMain(conn=FakeConnection(cursor), fetch=fetch,
                              tabInfo={tabName: {'fetched': None}})
        executor = AsyncExecute(tabName, parent)
        emitted = {'status': [], 'finished': [], 'log': []}
        executor.status.connect(lambda data, tab, kind: emitted['status'].append((kind, data)))
        #The window writes the flag the worker reports (setTabFetched)
        executor.fetchedState.connect(
            lambda tab, fetched: parent.tabInfo[tab].__setitem__('fetched', fetched))
        executor.executionFinished.connect(emitted['finished'].append)
        executor.recInLog.connect(emitted['log'].append)
        if onExecutor is not None:
            onExecutor(executor)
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


def testTypedParametersAreWrittenAsTheirTypeSays(runExecutor):
    cursor = FakeCursor(columns=['n'], rows=[(1,)])
    #The parameters as runQueries stores them: YAML of the values checked by verifyFilterParams
    params = str(yaml.dump({'{r:str}': "O'Brien", '{d:date=2026-01-31}': '2026-01-31', '{ids:numlist}': '1,2'},
                           allow_unicode=True)).rstrip('\n')

    runExecutor(cursor, makeTasks('SELECT {r:str}, {d:date=2026-01-31}, ({ids:numlist})', params=params))

    #The fake Impala is asked first how it reads a backslash, because of the quote
    assert cursor.executed == [backslashProbe, "SELECT 'O''Brien', '2026-01-31', (1, 2)"]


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
    """With zero tasks, run() raised UnboundLocalError and closed the application."""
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
    before the queued closeCursor slot runs."""
    executor = MagicMock()
    executor.cursor.close.side_effect = pyodbc.ProgrammingError("The cursor's connection has been closed.")

    with caplog.at_level(logging.DEBUG):
        AsyncExecute.closeCursor(executor)

    assert 'its connection is already closed' in caplog.text


class StoppingCursor(FakeCursor):
    """Cursor whose first query is stopped while it runs, as the stop execution button
    does from the GUI thread: the engine cancels it and ``execute`` fails."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.executor = None

    def execute(self, query, *params):
        if self.executor is not None and not self.executed:
            self.executor.killProcess()
            self.executed.append(query)
            raise pyodbc.OperationalError('HY008', '[HY008] Operation canceled')
        return super().execute(query, *params)


def testStoppedExecutionFinishesAndClosesTheCursor(qtbot):
    """A stopped execution still emits executionFinished and closes the cursor."""
    cursor = StoppingCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    cursor.executor = executor
    finished = []
    executor.executionFinished.connect(finished.append)
    executor.prepareTask(makeTasks('SELECT 1', 'SELECT 2'))

    executor.run()

    assert cursor.cancelled is True
    assert cursor.executed == ['SELECT 1']  # the second query never runs
    assert finished == [fakeI18n('execution', 'status', 'failed')]
    assert cursor.closed is True
    assert executor.working is False


def testTheSameExecutorRunsSeveralExecutions(qtbot):
    """The executor is reused for every execution, so finishing one must not
    destroy it or leave its cursor open."""
    cursor = FakeCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    finished = []
    executor.executionFinished.connect(finished.append)

    for query in ('SELECT 1', 'SELECT 2'):
        cursor.closed = False
        executor.prepareTask(makeTasks(query))
        executor.run()
        assert cursor.closed is True

    assert finished == [fakeI18n('execution', 'status', 'executed')] * 2
    assert cursor.executed == ['SELECT 1', 'SELECT 2']


def testQThreadFinishedSignalIsNotHidden(qtbot):
    """The custom signal no longer hides QThread.finished, which Qt emits
    without arguments when the thread ends, after executionFinished."""
    cursor = FakeCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    order = []
    executor.executionFinished.connect(lambda status: order.append(('executionFinished', status)))
    executor.finished.connect(lambda: order.append(('finished',)))
    executor.prepareTask(makeTasks('SELECT 1'))

    with qtbot.waitSignal(executor.finished, timeout=5000):
        executor.start()
    executor.wait(5000)
    qtbot.waitUntil(lambda: cursor.closed, timeout=5000)

    assert order == [('executionFinished', fakeI18n('execution', 'status', 'executed')), ('finished',)]
    assert executor.isFinished()


class StopWithoutCancelCursor(FakeCursor):
    """Cursor whose first query is stopped while it runs but ends normally, as an engine
    that does not cancel it (Impala waits for the query in ``cancel``)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.executor = None

    def execute(self, query, *params):
        if self.executor is not None and not self.executed:
            self.executor.killProcess()
        return super().execute(query, *params)


def testStoppingABlockWhoseQueryIsNotCancelledEndsTheExecution(qtbot):
    """The stop branch used the boolean stop flag as the status text, so run()
    raised SchemaError and executionFinished was never emitted."""
    cursor = StopWithoutCancelCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    cursor.executor = executor
    finished, statuses = [], []
    executor.executionFinished.connect(finished.append)
    executor.status.connect(lambda data, tab, kind: statuses.append((kind, data)))
    executor.prepareTask(makeTasks('SELECT 1', 'SELECT 2'))

    executor.run()

    failed = fakeI18n('execution', 'status', 'failed')
    assert cursor.executed == ['SELECT 1']  # the second query never runs
    assert finished == [failed]
    assert cursor.closed is True
    assert executor.working is False
    assert executor._stop is False
    lastTasks = [data for kind, data in statuses if kind == 'status'][-1]
    first, second = lastTasks.rows(named=True)
    assert first['status'] == fakeI18n('execution', 'status', 'executed')
    assert second['status'] == failed
    assert second['error'] == fakeI18n('execution', 'msgs', 'msg5')


class BrokenConnection(FakeConnection):
    """Connection that no longer gives a cursor, as a closed or broken one."""

    def cursor(self):
        raise pyodbc.OperationalError('08S01', '[08S01] Communication link failure')


def testAConnectionWithoutCursorStillEndsTheExecution(qtbot):
    """cursor() was called outside any try: its error ended the thread without
    executionFinished, so LUCK stayed working until the user abandoned the query."""
    parent = makeFakeMain(conn=BrokenConnection(), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    finished, statuses = [], []
    executor.executionFinished.connect(finished.append)
    executor.status.connect(lambda data, tab, kind: statuses.append((kind, data)))
    executor.prepareTask(makeTasks('SELECT 1', 'SELECT 2'))

    executor.run()

    failed = fakeI18n('execution', 'status', 'failed')
    assert finished == [failed]
    assert executor.working is False
    assert executor.queue == []
    kind, table = statuses[-1]
    assert kind == 'status'
    assert table['status'].to_list() == [failed, failed]
    assert table['error'].to_list() == ['[08S01] Communication link failure'] * 2


def testAnUnexpectedErrorInTheLoopMarksTheRunningTaskAsFailed(qtbot, monkeypatch):
    """Any error outside the guarded calls ends the execution with the failed status."""
    cursor = FakeCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=100, tabInfo={tabName: {'fetched': None}})
    executor = AsyncExecute(tabName, parent)
    finished, statuses = [], []
    executor.executionFinished.connect(finished.append)
    executor.status.connect(lambda data, tab, kind: statuses.append((kind, data)))
    monkeypatch.setattr(executor, 'executionConsole', MagicMock(side_effect=RuntimeError('boom')))
    executor.prepareTask(makeTasks('SELECT 1', 'SELECT 2'))

    executor.run()

    failed = fakeI18n('execution', 'status', 'failed')
    assert finished == [failed]
    assert statuses[-1][1]['status'].to_list() == [failed, failed]
    assert statuses[-1][1]['error'].to_list() == ['boom', 'boom']
    assert cursor.closed is True


def testTheWorkerReportsTheFetchFlagInsteadOfWritingTheTabData(qtbot):
    """The worker wrote tabInfo from its thread: with the tab closed while its query ran,
    the write raised KeyError and executionFinished was never emitted."""
    cursor = FakeCursor(columns=['n'], rows=[(n,) for n in range(5)])
    parent = makeFakeMain(conn=FakeConnection(cursor), fetch=3, tabInfo={})  #the tab is closed
    executor = AsyncExecute(tabName, parent)
    finished, flags = [], []
    executor.executionFinished.connect(finished.append)
    executor.fetchedState.connect(lambda tab, fetched: flags.append((tab, fetched)))
    executor.prepareTask(makeTasks('SELECT n FROM t'))

    executor.run()

    assert finished == [fakeI18n('execution', 'status', 'executed')]
    assert flags == [(tabName, False), (tabName, True)]
    assert parent.tabInfo == {}


def testStoppingBeforeTheCursorExistsDoesNotFail(qtbot):
    """killProcess and closeCursor accept an executor that has no cursor yet."""
    parent = makeFakeMain(conn=FakeConnection(FakeCursor()), fetch=100, tabInfo={})
    executor = AsyncExecute(tabName, parent)

    executor.killProcess()
    executor.closeCursor()

    assert executor._stop is True

def testABlockOfQueriesRunsNoGarbageCollection(runExecutor, monkeypatch):
    """A full collection ran before every query of a block and paused the interface too."""
    import gc
    collections = []
    monkeypatch.setattr(gc, 'collect', lambda *args: collections.append(args) or 0)
    cursor = FakeCursor(columns=['n'], rows=[(1,)])

    runExecutor(cursor, makeTasks('SELECT 1', 'SELECT 2', 'SELECT 3'))

    assert cursor.executed == ['SELECT 1', 'SELECT 2', 'SELECT 3']
    assert collections == []


# --- File mode (Query and save) -----------------------------------------------------------

def runFileTask(runExecutor, cursor, saveAs=False):
    """Run one query in file mode and return the frames sent to toFile and the signals."""
    saved = []
    tasks = makeTasks('SELECT * FROM t', cls='file').with_columns(pl.lit(saveAs).alias('saveAs'))
    parent, emitted = runExecutor(cursor, tasks, onExecutor=lambda executor: executor.toFile.connect(
        lambda data, asked: saved.append((data, asked))))
    return saved, emitted


def testTheFileModeSavesEveryRowFromTheCursorOfTheExecution(runExecutor):
    cursor = FakeCursor(columns=['n'], rows=[(n,) for n in range(250)])

    saved, emitted = runFileTask(runExecutor, cursor, saveAs=True)

    [(data, saveAs)] = saved
    assert data['n'].to_list() == list(range(250)) and saveAs is True
    assert cursor.executed == ['SELECT * FROM t']
    assert resultFrames(emitted) == []
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testTheFileModeKeepsRepeatedColumnNames(runExecutor):
    """pl.read_database raised DuplicateError for SELECT a.id, b.id."""
    saved, _ = runFileTask(runExecutor, FakeCursor(columns=['id', 'id'], rows=[(1, 2)]))

    [(data, _)] = saved
    assert data.columns == ['id', 'id_2'] and data.row(0) == (1, 2)


def testTheFileModeWithoutAResultSetSavesNothing(runExecutor):
    saved, emitted = runFileTask(runExecutor, FakeCursor(columns=None))

    assert saved == []
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testAnErrorOfTheFileModeIsReported(runExecutor):
    error = pyodbc.ProgrammingError('42S02', '[42S02] Table not found')
    saved, emitted = runFileTask(runExecutor, FakeCursor(executeError=error))

    assert saved == []
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'failed')]
    assert emitted['status'][-1][1].row(0, named=True)['error'] == '[42S02] Table not found'


def testStoppingTheFileModeCancelsTheCursorOfTheExecution(runExecutor):
    """pl.read_database used a cursor of its own, which killProcess could not cancel."""
    class SlowCursor(FakeCursor):
        def fetchall(self):
            executor.killProcess()
            return super().fetchall()
    cursor = SlowCursor(columns=['n'], rows=[(1,)])
    executor = None

    def keep(created):
        nonlocal executor
        executor = created
    tasks = makeTasks('SELECT * FROM t', cls='file')
    runExecutor(cursor, tasks, onExecutor=keep)

    assert cursor.cancelled is True


#Details of each statement for the query history
#------------------------------------------------
def collectFinished(collected):
    return lambda executor: executor.statementFinished.connect(
        lambda query, params, details: collected.append((query, params, details)))


def testAResultReportsItsRowsAndItsStatus(runExecutor):
    collected = []
    cursor = FakeCursor(columns=['n'], rows=[(n,) for n in range(4)])

    runExecutor(cursor, makeTasks('SELECT n FROM t'), onExecutor=collectFinished(collected))

    [(query, params, details)] = collected
    assert (query, details['status'], details['rows']) == ('SELECT n FROM t', 'executed', '4')
    assert float(details['seconds']) >= 0


def testABlockReportsEachStatementWithoutRows(runExecutor):
    collected = []
    cursor = FakeCursor(columns=None)

    runExecutor(cursor, makeTasks('CREATE TABLE a (x int)', 'INSERT INTO a VALUES (1)'),
                onExecutor=collectFinished(collected))

    assert [(query, details['status'], details['rows']) for query, params, details in collected] == [
        ('CREATE TABLE a (x int)', 'executed', ''), ('INSERT INTO a VALUES (1)', 'executed', '')]


def testAFailedStatementReportsItsStatus(runExecutor):
    collected = []
    cursor = FakeCursor(executeError=pyodbc.Error('42000', '[42000] syntax error'))

    runExecutor(cursor, makeTasks('SELEC 1'), onExecutor=collectFinished(collected))

    [(query, params, details)] = collected
    assert (details['status'], details['rows']) == ('failed', '')


#Assertions on the rows of a query (--#assert)
#---------------------------------------------
class ConsumingCursor(FakeCursor):
    """A cursor whose rows are consumed by fetchmany, as a database cursor."""

    def execute(self, query, *params):
        self.left = list(self.rows)
        return super().execute(query, *params)

    def fetchmany(self, size=1):
        taken, self.left = self.left[:size], self.left[size:]
        return taken


def withAssertions(tasks: pl.DataFrame, *conditions: str) -> pl.DataFrame:
    return tasks.with_columns(pl.Series('assert', list(conditions)))


def lastStatus(emitted) -> pl.DataFrame:
    return [data for kind, data in emitted['status'] if kind == 'status'][-1]


def testAnAssertionCountsTheRowsPastTheFetchLimit(runExecutor):
    collected = []
    cursor = ConsumingCursor(columns=['n'], rows=[(n,) for n in range(10)])
    tasks = withAssertions(makeTasks('SELECT n FROM t'), 'rows = 10')

    parent, emitted = runExecutor(cursor, tasks, fetch=3, onExecutor=collectFinished(collected))

    [result] = resultFrames(emitted)
    assert result['n'].to_list() == [0, 1, 2]
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]
    assert collected[0][2]['rows'] == '10'


def testAnAssertionNotMetFailsTheQuery(runExecutor):
    collected = []
    cursor = ConsumingCursor(columns=['n'], rows=[(1,), (2,)])
    tasks = withAssertions(makeTasks('SELECT n FROM errors'), 'empty')

    parent, emitted = runExecutor(cursor, tasks, onExecutor=collectFinished(collected))

    status = lastStatus(emitted)
    assert status['status'].to_list() == [fakeI18n('execution', 'status', 'failed')]
    assert status['error'].to_list() == [fakeI18n('execution', 'msgs', 'assert-failed')]
    assert (collected[0][2]['status'], collected[0][2]['rows']) == ('failed', '2')


def testAnAssertionNotMetStopsTheBlock(runExecutor):
    cursor = ConsumingCursor(columns=['n'], rows=[(1,), (2,), (3,)])
    tasks = withAssertions(makeTasks('SELECT n FROM a', 'SELECT n FROM b', 'SELECT n FROM c'),
                           'rows >= 1', 'rows = 2', '')

    parent, emitted = runExecutor(cursor, tasks)

    assert cursor.executed == ['SELECT n FROM a', 'SELECT n FROM b']
    failed = fakeI18n('execution', 'status', 'failed')
    assert lastStatus(emitted)['status'].to_list()[:2] == [fakeI18n('execution', 'status', 'executed'), failed]


def testAnAssertionOnAStatementWithoutRowsFails(runExecutor):
    cursor = ConsumingCursor(columns=None)
    tasks = withAssertions(makeTasks('INSERT INTO t VALUES (1)'), 'not empty')

    parent, emitted = runExecutor(cursor, tasks)

    assert lastStatus(emitted)['error'].to_list() == [fakeI18n('execution', 'msgs', 'assert-no-rows')]


def testAnAssertionOfTheFileModeCountsTheSavedRows(runExecutor):
    saved = []
    cursor = ConsumingCursor(columns=['n'], rows=[(n,) for n in range(5)])
    tasks = withAssertions(makeTasks('SELECT n FROM t', cls='file'), 'rows > 4')

    parent, emitted = runExecutor(cursor, tasks, onExecutor=lambda executor: executor.toFile.connect(
        lambda data, asked: saved.append(data)))

    assert [data.height for data in saved] == [5]
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testTasksWithoutTheAssertColumnStillRun(runExecutor):
    """Status tables kept before the assertions existed have no 'assert' column."""
    cursor = ConsumingCursor(columns=['n'], rows=[(1,)])

    parent, emitted = runExecutor(cursor, makeTasks('SELECT n FROM t'))

    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testTheWorkerTellsTheColumnsOfNumbersKeptAsText(runExecutor):
    from decimal import Decimal
    cursor = FakeCursor(columns=['amount'], rows=[(Decimal('5321662823697237632.92372387823687236788234823'),)])
    found = []

    parent, emitted = runExecutor(cursor, makeTasks('SELECT amount FROM t'),
                                  onExecutor=lambda executor: executor.textNumbersFound.connect(
                                      lambda tab, textNumbers: found.append((tab, textNumbers))))

    [result] = resultFrames(emitted)
    assert result['amount'].to_list() == ['5321662823697237632.92372387823687236788234823']
    assert found == [(tabName, {'amount': 'too-many-digits'})]
    assert emitted['finished'] == [fakeI18n('execution', 'status', 'executed')]


def testAResultWithoutTextNumbersTellsAnEmptyList(runExecutor):
    found = []
    runExecutor(FakeCursor(columns=['n'], rows=[(1,)]), makeTasks('SELECT n FROM t'),
                onExecutor=lambda executor: executor.textNumbersFound.connect(
                    lambda tab, textNumbers: found.append(textNumbers)))

    assert found == [{}]


#Decimals that pyodbc cannot read (NaN or infinity of PostgreSQL)
#----------------------------------------------------------------
@pytest.mark.parametrize('cls', ['console', 'file'])
def testADecimalThatCannotBeReadIsReportedClearly(runExecutor, cls):
    cursor = UnreadableNumberCursor(['amount', 'name'], decimals={'amount'})
    saved = []

    parent, emitted = runExecutor(cursor, makeTasks('SELECT amount, name FROM t', cls=cls),
                                  onExecutor=lambda executor: executor.toFile.connect(
                                      lambda data, asked: saved.append(data)))

    assert emitted['finished'] == [fakeI18n('execution', 'status', 'failed')]
    assert lastStatus(emitted)['error'].to_list() == [fakeI18n('execution', 'msgs', 'unreadable-numbers')]
    assert cursor.executed == ['SELECT amount, name FROM t']
    assert resultFrames(emitted) == [] and saved == []


def testADecimalThatCannotBeCountedIsReportedClearly(runExecutor):
    """The rows past the fetch limit are counted for an assertion: the value may be there."""
    cursor = UnreadableNumberCursor(['amount'], decimals={'amount'}, readable=[(1,), (2,), (3,)])
    tasks = withAssertions(makeTasks('SELECT amount FROM t'), 'rows > 5')

    parent, emitted = runExecutor(cursor, tasks, fetch=2)

    assert lastStatus(emitted)['error'].to_list() == [fakeI18n('execution', 'msgs', 'unreadable-numbers')]
    assert cursor.executed == ['SELECT amount FROM t']


def testTheMessageNamesTheDecimalColumns(qtbot):
    executor = AsyncExecute(tabName, makeFakeMain(conn=FakeConnection(FakeCursor()), fetch=10, tabInfo={}))
    executor.i18nNes = lambda *keys: 'columns {} cast {}'

    assert executor.unreadableNumbersText(('amount', 'rate')) == 'columns amount, rate cast amount'
