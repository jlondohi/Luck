# SPDX-License-Identifier: GPL-3.0-or-later
"""Life cycle of the connections of the query execution.

Each DSN in use has its connection in the registry of the window, and the shared
connection ``self.conn`` is the one of the DSN of the window. The periodic reconnection,
the manual reconnection and the DSN change replace them; a replaced connection, or one that
no tab uses any more, must be closed, but never while a running query may still be using
it. A DSN chosen while the connection thread is still connecting to the previous one must
end connected to the DSN chosen. pyodbc is mocked by a counter of opened and closed
connections: no database is needed.
"""
import logging
import threading
from functools import partial
from unittest.mock import MagicMock

import pyodbc

from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, FakeConnection, fakeI18n, makeFakeMain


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
    attributes = {**attributes}
    window = makeFakeMain(
        cfg_session=FakeConfig({'prede_dsn': dsn}), lbl_status=MagicMock(), bt_connect=MagicMock(),
        firstConnectionSignal=MagicMock(), recordingLog=False, metadataDsn=None,
        openMetadataConnection=MagicMock(), cursorIsWorking=False, textNumbersNotice=0, retiredConnections=[], abandonedExecutions=[], resultCopyWindows=[], relinkResults=MagicMock(),
        timerDsn=MagicMock(), animationTimer=MagicMock(), updateTrayIcon=MagicMock(),
        tabChanged=MagicMock(), setAbandonEnabled=MagicMock(), refreshCompletionWords=MagicMock(), **attributes)
    for name in ('retireConnection', 'closeRetiredConnections', 'endAbandonedQueries', 'connectingDSN'):
        if hasattr(execute_methods, name):
            setattr(window, name, partial(getattr(execute_methods, name), window))
    return window


def connectWith(window, connector):
    """What AsyncConnectionManager does: open a connection and hand it to connectedDSN."""
    window.asyncConnMan = MagicMock(targetDsn=None)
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


def menuAction(dsn):
    """The action of `dsn` in the DSN menu."""
    return MagicMock(data=MagicMock(return_value=dsn))


def testDsnChangesKeepOneOpenConnection():
    connector = CountingConnector()
    window = makeWindow()
    connectWith(window, connector)
    window.cfg_session.save = MagicMock()
    window.asyncConnMan.start()

    for dsn in ('DSN_B', 'DSN_A', 'DSN_B'):
        execute_methods.applySelectedDSN(window, menuAction(dsn))

    assert len(connector.connections) == 4
    assert connector.openConnections() == [window.conn]
    assert window.dsn == 'DSN_B'


def testDsnChangeClosesTheConnectionBeforeTheNewOneArrives():
    window = makeWindow()
    window.cfg_session.save = MagicMock()
    window.asyncConnMan = MagicMock()
    window.asyncConnMan.isRunning.return_value = False
    previous = window.conn = FakeConnection()

    execute_methods.applySelectedDSN(window, menuAction('DSN_B'))

    assert previous.closed
    assert window.conn is None
    window.asyncConnMan.start.assert_called_once()
    #The autocompletion keeps only the columns read from the new DSN
    window.refreshCompletionWords.assert_called_once_with()


def chooseDsn(window, dsn):
    """What the DSN menu does: applySelectedDSN with the action of `dsn`."""
    execute_methods.applySelectedDSN(window, menuAction(dsn))


def testDsnChosenWhileConnectingEndsConnectedToTheDsnChosen():
    window = makeWindow()
    window.cfg_session.save = MagicMock()
    window.asyncConnMan = MagicMock(targetDsn='DSN_A')
    window.asyncConnMan.isRunning.return_value = True     #still connecting to DSN_A

    chooseDsn(window, 'DSN_B')

    #start() would do nothing while the thread runs: the DSN chosen waits for it
    window.asyncConnMan.start.assert_not_called()
    assert window.connectionQueue == ['DSN_B']
    #The status bar shows the connection in progress (the DSN chosen is shown next to it)
    window.lbl_status.setText.assert_called_with(fakeI18n('status-bar', 'sc-db'))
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
    assert window.connectionQueue == []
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
    assert window.connectionQueue == []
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
        asyncConnMan=MagicMock(), asyncTree=MagicMock(), metadataThread=MagicMock(isRunning=MagicMock(return_value=False)),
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
