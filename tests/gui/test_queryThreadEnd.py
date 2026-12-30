# SPDX-License-Identifier: GPL-3.0-or-later
"""The window always learns that a query execution ended.

The executor is the real AsyncExecute on a real QThread, bound to a window that is a
real QObject with the execution methods of LUCK. A connection that gives no cursor,
or a tab closed while its query runs, must still end with LUCK no longer working, so
that another query can run.
"""
from unittest.mock import MagicMock

import pyodbc
import pytest

from MyPackages.utils import execute_methods
from helpers.fakes import FakeConnection, fakeI18n
from test_abandonQuery import BlockingCursor, FakeWindow, tabName


class BrokenConnection(FakeConnection):
    """Connection that no longer gives a cursor, as a closed or broken one."""

    def cursor(self):
        raise pyodbc.OperationalError('08S01', '[08S01] Communication link failure')


@pytest.fixture(autouse=True)
def noDialogs(monkeypatch):
    monkeypatch.setattr(execute_methods, 'QMessageBox', MagicMock())


def waitForTheEnd(window, qtbot):
    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    window.asyncExecute.wait(5000)


def testABrokenConnectionEndsTheExecutionAndAnotherQueryRuns(qapp, qtbot):
    window = FakeWindow(BrokenConnection())

    window.runQueries('SELECT 1;')
    waitForTheEnd(window, qtbot)

    failed = fakeI18n('execution', 'status', 'failed')
    window.updateTrayIcon.assert_called_with(failed)
    window.result.loadData.assert_called()
    data, rType = window.result.loadData.call_args.args
    assert (rType, data['status'].to_list()) == ('status', [failed])

    #With a working connection, the next query runs
    cursor = BlockingCursor()
    cursor.release.set()
    window.conn = FakeConnection(cursor)
    window.runQueries('SELECT 2;')
    waitForTheEnd(window, qtbot)
    assert cursor.executed == ['SELECT 2']


def testClosingATabWhileItsPartialQueryRunsEndsTheExecution(qapp, qtbot):
    cursor = BlockingCursor()
    cursor.rows = [(1,), (2,), (3,)]
    window = FakeWindow(FakeConnection(cursor))
    window.fetch = 2                                #the result is partial
    window.runQueries('SELECT n FROM t;')
    assert cursor.started.wait(5)

    window.tabInfo.pop(tabName)                     #what closeTab does with the tab data
    cursor.release.set()
    waitForTheEnd(window, qtbot)

    assert window.cursorIsWorking is False
    assert tabName not in window.tabInfo
    window.updateTrayIcon.assert_called_with(fakeI18n('execution', 'status', 'executed'))


def testThePartialFlagReachesTheTabThroughTheWindow(qapp, qtbot):
    cursor = BlockingCursor()
    cursor.rows = [(1,), (2,), (3,)]
    cursor.release.set()
    window = FakeWindow(FakeConnection(cursor))
    window.fetch = 2

    window.runQueries('SELECT n FROM t;')
    waitForTheEnd(window, qtbot)

    assert window.tabInfo[tabName]['fetched'] is True
