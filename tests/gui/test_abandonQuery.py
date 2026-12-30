# SPDX-License-Identifier: GPL-3.0-or-later
"""Abandon a running query and keep working with a new connection.

Some engines (Impala) do not cancel a query, so "Stop execution" waits until the
query ends and LUCK cannot run anything else meanwhile. "Abandon query" detaches the
running executor: it keeps running in the background with its connection, a new
executor and a new connection take its place, and the abandoned connection is closed
when the query ends. The executor is the real AsyncExecute on a real QThread; the
connection is a fake whose query blocks until the test releases it. The window is a
real QObject, so the slots receive the executor as their sender. Dialogs are mocked.
"""
import threading
from types import MethodType
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QMessageBox

from MyPackages.utils import execute_methods
from helpers.fakes import FakeConfig, FakeConnection, FakeCursor, fakeI18n
from MyPackages.MainWindow import MainWindow

reParameters = MainWindow.re_parameters
tabName = 'Script 1'


class BlockingCursor(FakeCursor):
    """Cursor whose query blocks until `release` is set; cancel() is not supported."""

    def __init__(self):
        super().__init__(columns=['n'], rows=[(1,)])
        self.release = threading.Event()
        self.started = threading.Event()

    def execute(self, query, *params):
        self.started.set()
        self.release.wait(30)
        return super().execute(query, *params)


class FakeWindow(QObject):
    """MainWindow with the execution methods of LUCK bound to it."""

    runQueries = execute_methods.runQueries
    startAsyncExecute = execute_methods.startAsyncExecute
    anchorQueries = execute_methods.anchorQueries
    pruneQueryAnchors = execute_methods.pruneQueryAnchors
    verifyFilterParams = execute_methods.verifyFilterParams
    verifyConn = execute_methods.verifyConn
    newAsyncExecute = execute_methods.newAsyncExecute
    fromExecutor = execute_methods.fromExecutor
    setTabFetched = execute_methods.setTabFetched
    setTabTextNumbers = execute_methods.setTabTextNumbers
    setAbandonEnabled = execute_methods.setAbandonEnabled
    abandonQuery = execute_methods.abandonQuery
    endAbandonedQueries = execute_methods.endAbandonedQueries
    endAsyncExecute = execute_methods.endAsyncExecute
    reportData = execute_methods.reportData
    retireConnection = execute_methods.retireConnection
    closeRetiredConnections = execute_methods.closeRetiredConnections

    def __init__(self, conn):
        super().__init__()
        self.i18nNes = fakeI18n
        self.icon = None
        self.dict_styledSheets = {'QMessageBox': ''}
        self.fetch = 100
        self.conn = conn
        self.cfg_app = FakeConfig()
        self.current_paramsEtl = {}
        self.re_parameters = reParameters
        self.tabWidget = MagicMock()
        self.current_tabName = tabName
        self.result = MagicMock()
        self.tabInfo = {tabName: {'result': self.result, 'fetched': False, 'dsn': 'DSN_A'}}
        self.updateTabTooltips = MagicMock(name='updateTabTooltips')
        self.actualSession = MagicMock()
        self.cursorIsWorking = False
        self.stoppingQuery = False
        self.textNumbersNotice = 0
        self.retiredConnections = []
        self.abandonedExecutions = []
        self.queryAnchors = {}
        self.lbl_status = MagicMock()
        self.animationTimer = MagicMock()
        self.timerDsn = MagicMock()
        self.asyncConnMan = MagicMock()
        self.asyncConnMan.isRunning.return_value = False
        self.actionAbandonRun = MagicMock()
        self.trayAbandonAction = MagicMock()
        self.updateTrayIcon = MagicMock()
        self.tabChanged = MagicMock()
        self.processHistory = MagicMock()
        self.reportLog = MagicMock()
        self.logScheduledStatement = MagicMock()
        self.toFile = MagicMock()
        self.asyncExecute = self.newAsyncExecute()


@pytest.fixture
def confirm(monkeypatch):
    """The confirmation dialog: answers Yes unless a test changes it."""
    messageBox = MagicMock()
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    messageBox.return_value.exec.return_value = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    return messageBox


@pytest.fixture
def running(qapp, qtbot, confirm):
    """A window with a long query running on its first connection."""
    cursor = BlockingCursor()
    conn = FakeConnection(cursor)
    window = FakeWindow(conn)
    window.runQueries('SELECT 1;')
    assert cursor.started.wait(5)
    yield window, conn, cursor
    cursor.release.set()
    for worker in [window.asyncExecute] + [worker for worker, _ in window.abandonedExecutions]:
        worker.wait(5000)


def testTheAbandonActionsAreEnabledOnlyWhileAQueryRuns(running):
    window, _, cursor = running

    window.actionAbandonRun.setEnabled.assert_called_with(True)
    window.trayAbandonAction.setEnabled.assert_called_with(True)

    window.abandonQuery()

    window.actionAbandonRun.setEnabled.assert_called_with(False)
    window.trayAbandonAction.setEnabled.assert_called_with(False)


def testAbandoningAsksForConfirmationAndNoKeepsTheQuery(running, confirm):
    window, conn, _ = running
    confirm.return_value.exec.return_value = QMessageBox.StandardButton.No
    executor = window.asyncExecute

    window.abandonQuery()

    confirm.return_value.setText.assert_called_once_with('execution.msgs.msg14')
    assert window.asyncExecute is executor
    assert window.cursorIsWorking is True
    assert window.conn is conn
    assert executor.abandoned is False
    window.asyncConnMan.start.assert_not_called()


def testAbandoningFreesTheWindowAndOpensANewConnection(running):
    window, conn, _ = running
    executor = window.asyncExecute

    window.abandonQuery()

    assert window.asyncExecute is not executor
    assert executor.abandoned is True
    assert executor.isRunning()                    #the query goes on in the background
    assert window.cursorIsWorking is False
    assert window.conn is None
    assert not conn.closed                         #still used by the abandoned query
    window.asyncConnMan.start.assert_called_once()
    window.lbl_status.setText.assert_called_with('status-bar.abandoned')


def testTheAbandonedTaskIsShownAsFailed(running):
    window, _, _ = running

    window.abandonQuery()

    data, rType = window.result.loadData.call_args.args
    assert rType == 'status'
    assert data['status'].to_list() == ['execution.status.failed']
    assert data['error'].to_list() == ['execution.msgs.msg15']


def testANewQueryRunsOnTheNewConnection(running, qtbot):
    window, _, cursor = running
    window.abandonQuery()
    newConn = FakeConnection(FakeCursor(columns=['n'], rows=[(2,)]))
    window.conn = newConn                          #what the connection manager hands over

    window.runQueries('SELECT 2;')
    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)

    assert newConn.fakeCursor.executed == ['SELECT 2']
    assert cursor.executed == []                   #the abandoned query is still blocked


def testTheAbandonedConnectionIsClosedWhenTheQueryEnds(running, qtbot):
    window, conn, cursor = running
    retired = FakeConnection()
    window.retiredConnections = [retired]          #replaced while the query was running
    window.abandonQuery()
    assert not conn.closed and not retired.closed
    assert window.retiredConnections == []

    cursor.release.set()
    qtbot.waitUntil(lambda: not window.abandonedExecutions, timeout=5000)

    assert conn.closed and retired.closed


def testTheAbandonedQueryDoesNotChangeTheWindowWhenItEnds(running, qtbot):
    window, _, cursor = running
    window.abandonQuery()
    newConn = FakeConnection(BlockingCursor())
    window.conn = newConn
    window.runQueries('SELECT 2;')                 #a new query is running
    assert newConn.fakeCursor.started.wait(5)
    window.result.loadData.reset_mock()
    window.updateTrayIcon.reset_mock()

    cursor.release.set()
    qtbot.waitUntil(lambda: not window.abandonedExecutions, timeout=5000)

    assert window.cursorIsWorking is True          #the new query is still running
    #Only the status of the new query reaches the results: no row nor result of SELECT 1
    for call in window.result.loadData.call_args_list:
        data, rType = call.args
        assert rType == 'status'
        assert data['query'].to_list() == ['SELECT 2']
    window.updateTrayIcon.assert_not_called()
    assert window.tabInfo[tabName]['fetched'] is False
    window.processHistory.assert_not_called()
    newConn.fakeCursor.release.set()


def testNothingHappensWithoutARunningQuery(qapp, confirm):
    window = FakeWindow(FakeConnection())

    window.abandonQuery()

    confirm.return_value.exec.assert_not_called()
    window.asyncConnMan.start.assert_not_called()


def testALateEndOfTheAbandonedQueryIsIgnored(qapp):
    window = FakeWindow(FakeConnection())
    window.cursorIsWorking = True
    abandoned = window.newAsyncExecute()
    abandoned.abandoned = True

    abandoned.executionFinished.emit('execution.status.executed')
    abandoned.status.emit(pl.DataFrame({'n': [1]}), tabName, 'result')
    abandoned.fetchedState.emit(tabName, True)
    abandoned.textNumbersFound.emit(tabName, {'n': 'not-finite'})

    assert window.cursorIsWorking is True
    window.result.loadData.assert_not_called()
    assert window.tabInfo[tabName]['fetched'] is False
    assert window.textNumbersNotice == 0


def testTheSignalsOfTheRunningExecutorDoNotAskForTheirSender(qapp):
    """PyQt keeps the last sender in one variable for every thread: a slot running in another
    thread changes it, and the process ended with an access violation when that object was
    already destroyed."""
    window = FakeWindow(FakeConnection())
    window.sender = MagicMock(side_effect=AssertionError('sender() is not reliable here'))
    window.cursorIsWorking = True

    window.asyncExecute.status.emit(pl.DataFrame({'n': [1]}), tabName, 'result')
    window.asyncExecute.fetchedState.emit(tabName, True)
    window.asyncExecute.executionFinished.emit('execution.status.executed')

    window.result.loadData.assert_called_once()
    assert window.tabInfo[tabName]['fetched'] is True
    assert window.cursorIsWorking is False


def testTheSignalsOfTheThreadReachTheInterfaceThread(qtbot):
    window = FakeWindow(FakeConnection(FakeCursor(columns=['n'], rows=[(1,)])))
    threads = []
    window.reportData = lambda *args: threads.append(threading.current_thread())
    window.asyncExecute = window.newAsyncExecute()

    window.runQueries('SELECT 1')
    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)

    assert threads and set(threads) == {threading.main_thread()}
