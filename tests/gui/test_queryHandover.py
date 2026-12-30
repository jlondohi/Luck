# SPDX-License-Identifier: GPL-3.0-or-later
"""What follows the end of a block, and an abandoned query, with the real window.

- A query sent after the thread of the block ended, but before the window received that end,
  joined a block that nothing ran: it stayed waiting for ever.
- Abandoning a query connected again the last data source connected, not the one of the query.
"""
from unittest.mock import MagicMock

import pytest
from PyQt6.QtWidgets import QMessageBox

from helpers.fakes import FakeConnection, FakeCursor
from test_MainWindow import fakeDsn, userDataDir  # noqa: F401  (fixtures)
from test_abandonQuery import BlockingCursor
from test_dsnPerTab import driver, keptConnections, showTab, twoTabs, window  # noqa: F401  (fixtures)
from MyPackages.core.queryRunner import backslashProbe
from MyPackages.utils import execute_methods


class FailingCursor(FakeCursor):
    """Every query fails."""

    def execute(self, query, *params):
        super().execute(query, *params)
        raise RuntimeError('the query failed')


def useCursor(window, cursor, dsn=fakeDsn):
    """Gives `window` a connection to `dsn` with `cursor`."""
    conn = FakeConnection(cursor)
    window.connections.connections[dsn] = conn
    window.conn = conn
    return cursor


def runToTheEndOfTheThread(window, query):
    """Runs `query` until its thread ends; the window has not received that end yet."""
    window.runQueries(query)
    assert window.asyncExecute.wait(5000)
    assert window.cursorIsWorking


def testAQuerySentWhenTheBlockEndsRuns(qtbot, window):
    cursor = useCursor(window, FakeCursor(columns=['n'], rows=[(1,)]))
    runToTheEndOfTheThread(window, 'SELECT 1')

    window.runQueries('SELECT 2')

    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    assert cursor.executed == ['SELECT 1', 'SELECT 2']
    executed = window.i18nNes('execution', 'status', 'executed')
    assert window.asyncExecute.tasks['status'].to_list() == [executed, executed]


def testARowRunAgainWhenTheBlockEndsRuns(qtbot, window):
    cursor = useCursor(window, FakeCursor(columns=['n'], rows=[(1,)]))
    runToTheEndOfTheThread(window, 'SELECT 1; SELECT 2')

    window.asyncExecute.requeueTasks([1])

    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    assert cursor.executed == ['SELECT 1', 'SELECT 2', 'SELECT 2']


def testAQuerySentWhenTheBlockFailsStaysWaiting(qtbot, window):
    cursor = useCursor(window, FailingCursor(columns=['n'], rows=[(1,)]))
    runToTheEndOfTheThread(window, 'SELECT 1')

    window.runQueries('SELECT 2')

    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    qtbot.wait(100)
    assert cursor.executed == ['SELECT 1']
    assert window.asyncExecute.tasks['status'].to_list()[1] == window.i18nNes('execution', 'status', 'waiting')


@pytest.fixture
def confirm(monkeypatch):
    """The confirmation of the abandon answers Yes."""
    box = MagicMock(StandardButton=QMessageBox.StandardButton, Icon=QMessageBox.Icon)
    box.return_value.exec.return_value = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(execute_methods, 'QMessageBox', box)


def testAbandoningConnectsTheDataSourceOfTheQuery(qtbot, window, confirm):
    first, _ = twoTabs(qtbot, window)            #DSN_B, of the second tab, is the last one connected
    showTab(window, first)
    cursor = useCursor(window, BlockingCursor(), 'DSN_A')
    abandoned = window.conn
    window.runQueries('SELECT 1')
    assert cursor.started.wait(5)

    window.abandonQuery()

    try:
        qtbot.waitUntil(lambda: window.connections.connection('DSN_A') is not None, timeout=5000)
        assert window.asyncConnMan.targetDsn == 'DSN_A'
        assert window.conn is window.connections.connection('DSN_A') is not abandoned
    finally:
        cursor.release.set()
        qtbot.waitUntil(lambda: not window.abandonedExecutions, timeout=5000)


@pytest.mark.parametrize('dbms, executed', [
    ('Impala', [backslashProbe, "SELECT 'a\\\\b'", "SELECT 'a\\\\b', 2"]), ('SQLite', ["SELECT 'a\\b'", "SELECT 'a\\b', 2"]),
    ('Another engine', [])])
def testABackslashOfATypedParameterFollowsTheEngine(qtbot, window, dbms, executed):
    cursor = useCursor(window, FakeCursor(columns=['n'], rows=[(3,)]))
    window.conn.dbmsName = dbms
    window.current_paramsEtl['{p:str}'] = 'a\\b'

    window.runQueries('SELECT {p:str}; SELECT {p:str}, 2')

    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    assert cursor.executed == executed
    if not executed:
        tasks = window.asyncExecute.tasks
        assert tasks['status'].to_list() == [window.i18nNes('execution', 'status', name) for name in ('failed', 'waiting')]
        assert 'has a backslash' in tasks['error'][0]
