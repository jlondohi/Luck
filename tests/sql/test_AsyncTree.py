# SPDX-License-Identifier: GPL-3.0-or-later
"""Database tree download tests for MyPackages.AsyncTree with a mocked pyodbc layer.

A failure reaches the interface instead of raising in the thread.
The tree uses its own short-lived connection, never the shared parent.conn.

``run()`` is called directly for the logic; one test starts the real QThread to
check that the failure reaches the interface thread.
"""
import logging
import threading
from unittest.mock import MagicMock

import pyodbc
import pytest
from PyQt6.QtCore import QObject

from MyPackages.AsyncTree import AsyncTree
from MyPackages.utils import ecosystem_methods
from helpers.fakes import FakeConfig, FakeConnection, makeFakeMain

sessionDsn = 'LUCK_TEST_DSN'


class TreeCursor:
    """Cursor answering SHOW DATABASES / SHOW TABLES IN <db> from a dictionary."""

    def __init__(self, databases: dict, failing=()):
        self.databases = databases
        self.failing = set(failing)  #queries that raise, e.g. {'SHOW DATABASES;'}
        self.rows = []
        self.executed = []

    def execute(self, query, *params):
        self.executed.append(query)
        if query in self.failing:
            raise pyodbc.Error('HY000', '[HY000] simulated failure')
        if query == 'SHOW DATABASES;':
            self.rows = [(name,) for name in self.databases]
        else:
            database = query.removeprefix('SHOW TABLES IN ').removesuffix(';')
            self.rows = [(name,) for name in self.databases[database]]
        return self

    def fetchall(self):
        return list(self.rows)


class FailingCursorConnection(FakeConnection):
    def cursor(self):
        raise pyodbc.Error('08S01', '[08S01] simulated broken connection')


class SharedConnection:
    """The shared parent.conn: any use by the tree thread is a failure."""

    def __getattr__(self, name):
        raise AssertionError(f'AsyncTree used the shared connection ({name})')


@pytest.fixture
def connect(monkeypatch):
    """Replace pyodbc.connect; returns the recorder of the opened connections."""
    recorder = MagicMock(name='pyodbc.connect')
    monkeypatch.setattr(pyodbc, 'connect', recorder)
    return recorder


def makeParent(**attributes):
    return makeFakeMain(conn=SharedConnection(), cfg_session=FakeConfig({'prede_dsn': sessionDsn}),
                        lbl_status=MagicMock(name='lbl_status'), **attributes)


def runTree(parent=None) -> tuple:
    """Run AsyncTree.run synchronously; return (emitted values, parent)."""
    parent = parent or makeParent()
    worker = AsyncTree(parent)
    emitted = []
    worker.asyncTreeFinished.connect(emitted.append)
    worker.run()
    return emitted, parent


def testFailingShowDatabasesEmitsNoneWithoutTouchingWidgets(connect, caplog):
    connection = FakeConnection(TreeCursor({}, failing={'SHOW DATABASES;'}))
    connect.return_value = connection

    with caplog.at_level(logging.WARNING):
        emitted, parent = runTree()

    assert emitted == [None]
    parent.lbl_status.setText.assert_not_called()
    assert 'Unable to download the database tree' in caplog.text
    assert connection.closed


def testFailingCursorCreationEmitsNone(connect):
    connection = FailingCursorConnection()
    connect.return_value = connection

    emitted, parent = runTree()

    assert emitted == [None]
    parent.lbl_status.setText.assert_not_called()
    assert connection.closed


def testFailingConnectionEmitsNone(connect, caplog):
    connect.side_effect = pyodbc.Error('08001', '[08001] simulated unreachable server')

    with caplog.at_level(logging.WARNING):
        emitted, parent = runTree()

    assert emitted == [None]
    parent.lbl_status.setText.assert_not_called()
    assert 'Unable to download the database tree' in caplog.text


def testNormalPathEmitsTheTree(connect):
    connection = FakeConnection(TreeCursor({'default': ['luck_dogs', 'luck_owners'], 'examples': ['sample']}))
    connect.return_value = connection

    emitted, parent = runTree()

    [localTree] = emitted
    assert set(localTree) == {'date', 'tree'}
    assert localTree['tree'] == {
        'default': {'luck_dogs': [None, None], 'luck_owners': [None, None]},
        'examples': {'sample': [None, None]},
    }
    parent.lbl_status.setText.assert_not_called()


def testTreeOpensItsOwnConnectionToTheSessionDsnAndClosesIt(connect):
    connection = FakeConnection(TreeCursor({'default': []}))
    connect.return_value = connection

    runTree()  #SharedConnection raises if parent.conn is touched

    connect.assert_called_once_with(f'DSN={sessionDsn}', autocommit=True)
    assert connection.closed


def testDatabaseWhoseTablesFailIsLeftOut(connect):
    connect.return_value = FakeConnection(TreeCursor({'default': ['luck_dogs'], 'locked': ['secret']},
                                                     failing={'SHOW TABLES IN locked;'}))

    [localTree], _ = runTree()

    assert localTree['tree'] == {'default': {'luck_dogs': [None, None]}}


def testEndAsyncTreeShowsTheErrorForNone():
    window = makeFakeMain(lbl_status=MagicMock(), actualSession=MagicMock(),
                          dataBaseTree=MagicMock(), asyncTree=MagicMock())

    ecosystem_methods.endAsyncTree(window, None)

    window.lbl_status.setText.assert_called_once_with('status-bar.update-error')
    window.actualSession.saveSessionTree.assert_not_called()
    window.dataBaseTree.loadData.assert_not_called()


class Window(QObject):
    """Stands in for MainWindow: lives in the interface thread and owns endAsyncTree."""

    def __init__(self):
        super().__init__()
        self.conn = SharedConnection()
        self.cfg_session = FakeConfig({'prede_dsn': sessionDsn})
        self.results = []

    def endAsyncTree(self, localTree, *args):
        self.results.append((threading.get_ident(), localTree))


def testFailureReachesTheInterfaceThread(qtbot, connect):
    connectThreads = []

    def failingConnect(*args, **kwargs):
        connectThreads.append(threading.get_ident())
        return FakeConnection(TreeCursor({}, failing={'SHOW DATABASES;'}))
    connect.side_effect = failingConnect
    window = Window()
    worker = AsyncTree(window)
    worker.asyncTreeFinished.connect(window.endAsyncTree)

    worker.start()
    qtbot.waitUntil(lambda: bool(window.results), timeout=5000)
    assert worker.wait(5000)

    assert window.results == [(threading.get_ident(), None)]
    assert connectThreads and connectThreads[0] != threading.get_ident()  #opened in the tree thread


def testADatabaseWhoseTablesCannotBeListedIsLoggedAndLeftOut(connect, caplog):
    #The failure used to be silent: the database just disappeared from the tree
    connect.return_value = FakeConnection(TreeCursor({'sales': ['orders'], 'hr': ['people']},
                                                     failing={'SHOW TABLES IN hr;'}))

    with caplog.at_level(logging.WARNING):
        emitted, parent = runTree()

    assert list(emitted[0]['tree']) == ['sales']
    assert 'Unable to list the tables of the database hr: Error' in caplog.text
