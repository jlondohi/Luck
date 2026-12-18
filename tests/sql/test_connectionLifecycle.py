"""Life cycle of the shared connection of the query execution.

The periodic reconnection, the manual reconnection and the DSN change replace
``self.conn``; the replaced connection must be closed, but never while a running
query may still be using it. A DSN chosen while the connection thread is still
connecting to the previous one must end connected to the DSN chosen. pyodbc is
mocked by a counter of opened and closed connections: no database is needed.
"""
import logging
import threading
from functools import partial
from unittest.mock import MagicMock

import pyodbc

from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, FakeConnection, makeFakeMain


class CountingConnector:
    """Replacement for pyodbc.connect that records every connection it opens."""

    def __init__(self):
        self.connections = []

    def __call__(self, *args, **kwargs):
        conn = FakeConnection()
        self.connections.append(conn)
        return conn

    def openConnections(self):
        return [conn for conn in self.connections if not conn.closed]


class FailingCloseConnection(FakeConnection):
    def close(self):
        raise RuntimeError('network down')


def makeWindow(dsn='DSN_A', **attributes):
    """Fake MainWindow with the methods of the connection life cycle bound to it."""
    attributes = {'sender': MagicMock(return_value=None), 'pendingDsnConnection': False, **attributes}
    window = makeFakeMain(
        cfg_session=FakeConfig({'prede_dsn': dsn}), lbl_status=MagicMock(), bt_connect=MagicMock(),
        firstConnectionSignal=MagicMock(), recordingLog=False, metadataDsn=None,
        openMetadataConnection=MagicMock(), cursorIsWorking=False, retiredConnections=[], abandonedExecutions=[], resultCopyWindows=[], relinkResults=MagicMock(),
        timerDsn=MagicMock(), animationTimer=MagicMock(), updateTrayIcon=MagicMock(),
        tabChanged=MagicMock(), setAbandonEnabled=MagicMock(), refreshCompletionWords=MagicMock(), **attributes)
    for name in ('retireConnection', 'closeRetiredConnections', 'endAbandonedQueries', 'connectingDSN'):
        if hasattr(execute_methods, name):
            setattr(window, name, partial(getattr(execute_methods, name), window))
    return window


def connectWith(window, connector):
    """What AsyncConnectionManager does: open a connection and hand it to connectedDSN."""
    window.asyncConnMan = MagicMock()
    window.asyncConnMan.isRunning.return_value = False
    window.asyncConnMan.start.side_effect = lambda: execute_methods.connectedDSN(window, connector())


def testPeriodicReconnectionsKeepOneOpenConnection():
    connector = CountingConnector()
    window = makeWindow()
    connectWith(window, connector)

    window.asyncConnMan.start()                     #start of LUCK
    for _ in range(5):
        execute_methods.reconnectDsn(window)        #every 1795 s

    assert len(connector.connections) == 6
    assert connector.openConnections() == [window.conn]


def testDsnChangesKeepOneOpenConnection():
    connector = CountingConnector()
    window = makeWindow()
    connectWith(window, connector)
    window.cfg_session.save = MagicMock()
    window.asyncConnMan.start()

    for dsn in ('DSN_B', 'DSN_A', 'DSN_B'):
        window.sender = MagicMock(return_value=MagicMock(text=MagicMock(return_value=dsn)))
        execute_methods.applySelectedDSN(window)

    assert len(connector.connections) == 4
    assert connector.openConnections() == [window.conn]
    assert window.dsn == 'DSN_B'


def testDsnChangeClosesTheConnectionBeforeTheNewOneArrives():
    window = makeWindow(sender=MagicMock(return_value=MagicMock(text=MagicMock(return_value='DSN_B'))))
    window.cfg_session.save = MagicMock()
    window.asyncConnMan = MagicMock()
    window.asyncConnMan.isRunning.return_value = False
    previous = window.conn = FakeConnection()

    execute_methods.applySelectedDSN(window)

    assert previous.closed
    assert window.conn is None
    window.asyncConnMan.start.assert_called_once()
    #The autocompletion keeps only the columns read from the new DSN
    window.refreshCompletionWords.assert_called_once_with()


def chooseDsn(window, dsn):
    """What the DSN menu does: applySelectedDSN with the action of `dsn` as sender."""
    window.sender = MagicMock(return_value=MagicMock(text=MagicMock(return_value=dsn)))
    execute_methods.applySelectedDSN(window)


def testDsnChosenWhileConnectingEndsConnectedToTheDsnChosen():
    window = makeWindow()
    window.cfg_session.save = MagicMock()
    window.asyncConnMan = MagicMock()
    window.asyncConnMan.isRunning.return_value = True     #still connecting to DSN_A

    chooseDsn(window, 'DSN_B')

    #start() would do nothing while the thread runs: the connection is left pending
    window.asyncConnMan.start.assert_not_called()
    assert window.pendingDsnConnection
    #The status bar shows the connection in progress to the DSN chosen
    window.lbl_status.setText.assert_called_once()
    assert window.dsn == 'DSN_B'

    #The attempt to DSN_A ends: its connection is discarded, nothing shows it as connected
    stale = FakeConnection()
    window.lbl_status.reset_mock()
    execute_methods.connectedDSN(window, stale, 'DSN_A')

    assert stale.closed
    assert window.conn is None
    window.lbl_status.setText.assert_not_called()
    window.firstConnectionSignal.emit.assert_not_called()
    window.openMetadataConnection.emit.assert_not_called()

    #The thread ends: the pending connection starts, now to DSN_B
    chosen = FakeConnection()
    window.asyncConnMan.start.side_effect = lambda: execute_methods.connectedDSN(window, chosen, 'DSN_B')
    execute_methods.startPendingConnection(window)

    window.asyncConnMan.start.assert_called_once()
    assert not window.pendingDsnConnection
    assert window.conn is chosen and not chosen.closed
    assert window.dsn == 'DSN_B'
    window.openMetadataConnection.emit.assert_called_once_with('DSN_B')


def testFailedAttemptToThePreviousDsnDoesNotShowTheChosenOneAsNotConnected():
    window = makeWindow(dsn='DSN_B')

    execute_methods.connectedDSN(window, None, 'DSN_A')

    window.lbl_status.setText.assert_not_called()
    window.bt_connect.setProperty.assert_not_called()


def testEndOfTheThreadWithoutAPendingDsnStartsNothing():
    window = makeWindow()
    window.asyncConnMan = MagicMock()

    execute_methods.startPendingConnection(window)

    window.asyncConnMan.start.assert_not_called()


def testResultWithoutDsnIsHandledAsBefore():
    #The DSN check is skipped when no DSN is given (callers other than the thread)
    window = makeWindow(dsn='DSN_B')
    conn = FakeConnection()

    execute_methods.connectedDSN(window, conn)

    assert window.conn is conn


def testDsnChosenDuringASlowConnectionWithTheRealThread(monkeypatch, qtbot):
    """The real connection thread, connected as in MainWindow: the result of the slow
    attempt arrives before ``finished``, so it is discarded and the new DSN follows."""
    releaseFirst = threading.Event()
    firstStarted = threading.Event()
    opened = {}

    def connect(text, **kwargs):
        dsn = text.removeprefix('DSN=')
        if dsn == 'DSN_A':
            firstStarted.set()
            assert releaseFirst.wait(5)
        opened[dsn] = FakeConnection()
        return opened[dsn]

    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {'DSN_A': 'Driver', 'DSN_B': 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', connect)
    window = makeWindow()
    window.cfg_session.save = MagicMock()
    for name in ('connectedDSN', 'startPendingConnection'):
        setattr(window, name, partial(getattr(execute_methods, name), window))
    manager = window.asyncConnMan = AsyncConnectionManager(window)
    manager.conManFinished.connect(window.connectedDSN)
    manager.finished.connect(window.startPendingConnection)

    manager.start()
    assert firstStarted.wait(5)
    chooseDsn(window, 'DSN_B')
    releaseFirst.set()

    qtbot.waitUntil(lambda: 'DSN_B' in opened and window.conn is opened['DSN_B'] and manager.isFinished(), timeout=5000)
    assert opened['DSN_A'].closed
    assert not opened['DSN_B'].closed
    assert not window.pendingDsnConnection
    window.openMetadataConnection.emit.assert_called_once_with('DSN_B')


def testConnectionOfARunningQueryIsClosedWhenTheQueryEnds():
    window = makeWindow()
    running = window.conn = FakeConnection()
    window.cursorIsWorking = True

    #Manual reconnection while the query runs: the query keeps its connection
    replacement = FakeConnection()
    execute_methods.connectedDSN(window, replacement)

    assert window.conn is replacement
    assert not running.closed
    assert window.retiredConnections == [running]

    execute_methods.endAsyncExecute(window, 'ok')

    assert running.closed
    assert not replacement.closed
    assert window.retiredConnections == []


def testFailedReconnectionKeepsTheCurrentConnection():
    window = makeWindow()
    current = window.conn = FakeConnection()

    execute_methods.connectedDSN(window, None)

    assert window.conn is current
    assert not current.closed


def testSameConnectionIsNotClosed():
    window = makeWindow()
    current = window.conn = FakeConnection()

    execute_methods.connectedDSN(window, current)

    assert window.conn is current
    assert not current.closed


def testCloseFailureIsLoggedAndDoesNotStopLuck(caplog):
    window = makeWindow()
    window.conn = FailingCloseConnection()
    replacement = FakeConnection()

    with caplog.at_level(logging.WARNING):
        execute_methods.connectedDSN(window, replacement)

    assert window.conn is replacement
    assert 'Unable to close a replaced connection' in caplog.text


def makeClosingWindow(**attributes):
    window = makeWindow(
        actualSession=MagicMock(), stopAutosave=MagicMock(), editorThread=MagicMock(),
        asyncExecute=MagicMock(isRunning=MagicMock(return_value=False)),
        asyncConnMan=MagicMock(), asynTree=MagicMock(), metadataThread=MagicMock(isRunning=MagicMock(return_value=False)),
        **attributes)
    window.cfg_session.save = MagicMock()
    return window


def testClosingLuckClosesTheConnections():
    window = makeClosingWindow()
    current = window.conn = FakeConnection()
    retired = FakeConnection()
    window.retiredConnections = [retired]

    window_methods.closeEvent(window, MagicMock())

    assert current.closed and retired.closed
    assert window.conn is None


def testClosingLuckDuringAQueryThatDoesNotStopDoesNotCloseItsConnection(monkeypatch):
    """A query thread still running after the time limit keeps its connection."""
    monkeypatch.setattr(window_methods, 'QApplication', MagicMock())     #no real process exit
    window = makeClosingWindow(askCloseWithRunningQuery=MagicMock(return_value='cancel'),
                               trayIcon=MagicMock())
    window.asyncExecute.isRunning.return_value = True
    window.asyncExecute.wait.return_value = False
    current = window.conn = FakeConnection()
    window.cursorIsWorking = True

    window_methods.closeEvent(window, MagicMock())

    assert not current.closed
