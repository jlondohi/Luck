"""Database tree download tests for MyPackages.AsynTree with a mocked pyodbc layer (LUCK-013).

``run()`` is called directly for the logic; one test starts the real QThread to
check that the failure reaches the interface thread.
"""
import logging
import threading
from unittest.mock import MagicMock

import pyodbc
import pytest
from PyQt6.QtCore import QObject

from MyPackages.AsynTree import AsynTree
from MyPackages.utils import ecosystem_methods
from helpers.fakes import FakeConnection, makeFakeMain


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


class FailingConnection:
    def cursor(self):
        raise pyodbc.Error('08S01', '[08S01] simulated broken connection')


def runTree(conn) -> tuple:
    """Run AsynTree.run synchronously; return (emitted values, status bar mock)."""
    statusBar = MagicMock(name='lbl_status')
    worker = AsynTree(makeFakeMain(conn=conn, lbl_status=statusBar))
    emitted = []
    worker.asynTreeFinished.connect(emitted.append)
    worker.run()
    return emitted, statusBar


def testFailingShowDatabasesEmitsNoneWithoutTouchingWidgets(caplog):
    cursor = TreeCursor({}, failing={'SHOW DATABASES;'})

    with caplog.at_level(logging.WARNING):
        emitted, statusBar = runTree(FakeConnection(cursor))

    assert emitted == [None]
    statusBar.setText.assert_not_called()
    assert 'Unable to download the database tree' in caplog.text


def testFailingCursorCreationEmitsNone():
    emitted, statusBar = runTree(FailingConnection())

    assert emitted == [None]
    statusBar.setText.assert_not_called()


def testNormalPathEmitsTheTree():
    cursor = TreeCursor({'default': ['luck_dogs', 'luck_owners'], 'examples': ['sample']})

    emitted, statusBar = runTree(FakeConnection(cursor))

    [localTree] = emitted
    assert set(localTree) == {'date', 'tree'}
    assert localTree['tree'] == {
        'default': {'luck_dogs': [None, None], 'luck_owners': [None, None]},
        'examples': {'sample': [None, None]},
    }
    statusBar.setText.assert_not_called()


def testDatabaseWhoseTablesFailIsLeftOut():
    cursor = TreeCursor({'default': ['luck_dogs'], 'locked': ['secret']},
                        failing={'SHOW TABLES IN locked;'})

    [localTree], _ = runTree(FakeConnection(cursor))

    assert localTree['tree'] == {'default': {'luck_dogs': [None, None]}}


def testEndAsynTreeShowsTheErrorForNone():
    window = makeFakeMain(lbl_status=MagicMock(), actualSession=MagicMock(),
                          dataBaseTree=MagicMock(), asynTree=MagicMock())

    ecosystem_methods.endAsynTree(window, None)

    window.lbl_status.setText.assert_called_once_with('status-bar.update-error')
    window.actualSession.saveSessionTree.assert_not_called()
    window.dataBaseTree.loadData.assert_not_called()


class Window(QObject):
    """Stands in for MainWindow: lives in the interface thread and owns endAsynTree."""

    def __init__(self, conn):
        super().__init__()
        self.conn = conn
        self.results = []

    def endAsynTree(self, localTree, *args):
        self.results.append((threading.get_ident(), localTree))


def testFailureReachesTheInterfaceThread(qtbot):
    window = Window(FakeConnection(TreeCursor({}, failing={'SHOW DATABASES;'})))
    worker = AsynTree(window)
    worker.asynTreeFinished.connect(window.endAsynTree)

    worker.start()
    qtbot.waitUntil(lambda: bool(window.results), timeout=5000)
    assert worker.wait(5000)

    assert window.results == [(threading.get_ident(), None)]
