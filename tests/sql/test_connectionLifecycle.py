"""Life cycle of the shared connection of the query execution (LUCK-030).

The periodic reconnection, the manual reconnection and the DSN change replace
``self.conn``; the replaced connection must be closed, but never while a running
query may still be using it. pyodbc is mocked by a counter of opened and closed
connections: no database is needed.
"""
import logging
from functools import partial
from unittest.mock import MagicMock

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
    attributes = {'sender': MagicMock(return_value=None), **attributes}
    window = makeFakeMain(
        cfg_session=FakeConfig({'prede_dsn': dsn}), lbl_status=MagicMock(), bt_connect=MagicMock(),
        firstConexionSignal=MagicMock(), recordingLog=False, metadataDsn=None,
        openMetadataConnection=MagicMock(), cursorIsWorking=False, retiredConnections=[], abandonedExecutions=[], resultCopyWindows=[], relinkResults=MagicMock(),
        timerDsn=MagicMock(), animationTimer=MagicMock(), updateTrayIcon=MagicMock(),
        tabChanged=MagicMock(), setAbandonEnabled=MagicMock(), **attributes)
    for name in ('retireConnection', 'closeRetiredConnections', 'endAbandonedQueries'):
        if hasattr(execute_methods, name):
            setattr(window, name, partial(getattr(execute_methods, name), window))
    return window


def connectWith(window, connector):
    """What AsyncConnectionManager does: open a connection and hand it to connectedDSN."""
    window.asyncConnMan = MagicMock()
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
    previous = window.conn = FakeConnection()

    execute_methods.applySelectedDSN(window)

    assert previous.closed
    assert window.conn is None
    window.asyncConnMan.start.assert_called_once()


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
    """A query thread still running after the time limit keeps its connection (LUCK-014)."""
    monkeypatch.setattr(window_methods, 'QApplication', MagicMock())     #no real process exit
    window = makeClosingWindow(askCloseWithRunningQuery=MagicMock(return_value='cancel'),
                               trayIcon=MagicMock())
    window.asyncExecute.isRunning.return_value = True
    window.asyncExecute.wait.return_value = False
    current = window.conn = FakeConnection()
    window.cursorIsWorking = True

    window_methods.closeEvent(window, MagicMock())

    assert not current.closed
