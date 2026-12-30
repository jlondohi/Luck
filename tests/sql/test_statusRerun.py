# SPDX-License-Identifier: GPL-3.0-or-later
"""The executor runs rows of the status table again, in place.

AsyncExecute keeps a queue of rows. A block queues all its rows; the status table
menu queues again some rows of the same table: they go back to waiting and keep
their place, and the other rows keep their result. ``run()`` is called directly
(synchronously), as in test_AsyncExecute.
"""
import polars as pl
import pytest

from MyPackages.AsyncExecute import AsyncExecute
from helpers.fakes import FakeConnection, FakeCursor, fakeI18n, makeFakeMain

tabName = 'tab_1'
executed = fakeI18n('execution', 'status', 'executed')
failed = fakeI18n('execution', 'status', 'failed')
waiting = fakeI18n('execution', 'status', 'waiting')


class FailingCursor(FakeCursor):
    """Cursor whose queries fail when they contain FAIL."""

    def execute(self, query, *params):
        self.executed.append(query)
        if 'FAIL' in query:
            raise RuntimeError(f'failed: {query}')
        return self


def statusTable(*rows) -> pl.DataFrame:
    """A status table, as runQueries builds it: (query, status) per row."""
    return pl.DataFrame([
        {'status': status, 'query': query, 'params': '{}', 'shape': '', 'time': '1 s',
         'resources': '', 'error': 'old error' if status == failed else '', 'cls': 'console',
         'saveAs': False, 'anchor': ''}
        for query, status in rows
    ])


@pytest.fixture
def executor(qtbot):
    cursor = FailingCursor(columns=['n'], rows=[(1,)])
    parent = makeFakeMain(conn=FakeConnection(cursor), tabInfo={tabName: {'fetched': None}})
    worker = AsyncExecute(tabName, parent)
    worker.cursorUsed = cursor
    worker.emitted = []
    worker.status.connect(lambda data, tab, kind: worker.emitted.append((kind, data)))
    return worker


def testOnlyTheQueuedRowsRunAndTheOthersKeepTheirResult(executor):
    table = statusTable(('SELECT 1', executed), ('SELECT 2', failed), ('SELECT 3', waiting))

    queued = executor.requeueTasks([1, 2], table)
    assert queued == [1, 2]
    assert executor.tasks['status'].to_list() == [executed, waiting, waiting]
    assert executor.tasks['error'][1] == ''
    executor.run()

    assert executor.cursorUsed.executed == ['SELECT 2', 'SELECT 3']
    assert executor.tasks['status'].to_list() == [executed, executed, executed]
    assert executor.tasks['time'][0] == '1 s'
    assert executor.tasks.height == 3


def testATableOfSeveralRowsStaysAStatusTable(executor):
    table = statusTable(('SELECT 1', executed), ('SELECT 2', failed))

    executor.requeueTasks([1], table)
    executor.run()

    assert [kind for kind, _ in executor.emitted if kind == 'result'] == []


def testATableOfOneRowShowsItsData(executor):
    table = statusTable(('SELECT 1', failed))

    executor.requeueTasks([0], table)
    executor.run()

    [result] = [data for kind, data in executor.emitted if kind == 'result']
    assert result['n'].to_list() == [1]


def testAFailureLeavesTheFollowingRowsWaiting(executor):
    table = statusTable(('SELECT 1', executed), ('SELECT FAIL', failed), ('SELECT 3', failed))

    executor.requeueTasks([1, 2], table)
    executor.run()

    assert executor.cursorUsed.executed == ['SELECT FAIL']
    assert executor.tasks['status'].to_list() == [executed, failed, waiting]
    assert executor.queue == []


def testRowsAlreadyQueuedOrRunningAreNotQueuedTwice(executor):
    executor.requeueTasks([2], statusTable(('A', executed), ('B', executed), ('C', executed)))
    #The executor is now running row 1
    executor.working = True
    executor.current_task = 1

    queued = executor.requeueTasks([0, 1, 2, 7])

    assert queued == [0]
    assert executor.queue == [2, 0]


def testWhileRunningTheTableOfTheBlockIsKept(executor):
    executor.requeueTasks([0], statusTable(('A', executed), ('B', executed)))
    executor.working = True
    other = statusTable(('X', executed))

    executor.requeueTasks([1], other)

    assert executor.tasks['query'].to_list() == ['A', 'B']
    assert executor.queue == [0, 1]


def testANewBlockQueuesAllItsRowsAndAddsToTheRunningOne(executor):
    executor.prepareTask(statusTable(('A', waiting), ('B', waiting)))
    assert executor.queue == [0, 1]

    executor.working = True
    executor.prepareTask(statusTable(('C', waiting)))

    assert executor.tasks['query'].to_list() == ['A', 'B', 'C']
    assert executor.queue == [0, 1, 2]


def testAStopLeavesNothingQueued(executor):
    executor.requeueTasks([0, 1], statusTable(('SELECT 1', failed), ('SELECT 2', failed)))
    executor._stop = True

    executor.run()

    assert executor.cursorUsed.executed == []
    assert executor.queue == []
    assert executor.tasks['status'].to_list() == [failed, waiting]
    assert executor.working is False
