# SPDX-License-Identifier: GPL-3.0-or-later
"""Second threads are stopped when LUCK is closed.

``closeEvent`` used to call ``quit()`` on QThreads that override ``run()``, which does
not stop them: a running query was neither cancelled nor waited for, so Qt could
abort with "QThread: Destroyed while thread is still running". Now, with a query
running, the user chooses: keep working, cancel the query and close, or close
without waiting. The threads here are real QThreads; the query is a fake one that
blocks until it is cancelled. Dialogs and the process exit are mocked.
"""
import importlib
import logging
import threading
import time
from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pyodbc
import pytest
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMessageBox, QWidget

from MyPackages.AsyncMetadata import AsyncMetadata
from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, FakeConnection, fakeI18n, makeFakeMain


class BlockingQuery(QThread):
    """Stand-in for AsyncExecute: run() blocks like a long query until killProcess()."""

    def __init__(self, cancellable=True):
        super().__init__()
        self.cancelled = threading.Event()
        self.started_ = threading.Event()
        self.cancellable = cancellable

    def run(self):
        self.started_.set()
        self.cancelled.wait(30)

    def killProcess(self):
        if not self.cancellable:
            raise RuntimeError('cancel not supported by the driver')
        self.cancelled.set()


class ShortTask(QThread):
    """Stand-in for a thread that ends by itself (a connection attempt or the tree)."""

    def __init__(self, seconds=0.3):
        super().__init__()
        self.seconds = seconds

    def run(self):
        threading.Event().wait(self.seconds)


@pytest.fixture
def window(qapp):
    """Fake MainWindow with real second threads, stopped in any case after the test."""
    editorThread = QThread()
    editorThread.start()
    window = makeFakeMain(
        cfg_session=FakeConfig(), actualSession=MagicMock(), recordingLog=False,
        asyncExecute=BlockingQuery(), asyncConnMan=ShortTask(), asyncTree=ShortTask(),
        editorThread=editorThread, metadataThread=MagicMock(isRunning=MagicMock(return_value=False)),
        cursorIsWorking=False, retiredConnections=[], abandonedExecutions=[], resultCopyWindows=[], relinkResults=MagicMock(), conn=FakeConnection(),
        askCloseWithRunningQuery=MagicMock(return_value='cancel'), trayIcon=MagicMock(),
        stopAutosave=MagicMock())
    window.cfg_session.save = MagicMock()
    window.retireConnection = partial(execute_methods.retireConnection, window)
    window.closeRetiredConnections = partial(execute_methods.closeRetiredConnections, window)
    window.endAbandonedQueries = partial(execute_methods.endAbandonedQueries, window)
    yield window
    window.asyncExecute.cancelled.set()
    for thread in (window.asyncExecute, window.asyncConnMan, window.asyncTree, window.editorThread):
        try:
            thread.quit()
            thread.wait(5000)
        except RuntimeError:
            pass        #already deleted by the deleteLater() of closeEvent


def startQuery(window):
    window.asyncExecute.start()
    assert window.asyncExecute.started_.wait(5)
    window.cursorIsWorking = True


def testClosingDuringAQueryCancelsItAndClosesTheConnection(window, caplog):
    startQuery(window)
    window.asyncConnMan.start()
    window.asyncTree.start()
    connection = window.conn

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, MagicMock())

    assert window.asyncExecute.cancelled.is_set()
    for thread in (window.asyncExecute, window.asyncConnMan, window.asyncTree, window.editorThread):
        assert not thread.isRunning()
    assert connection.closed
    assert window.conn is None
    assert 'WARNING' not in caplog.text
    assert 'The running query stopped' in caplog.text


def testACancelErrorIsLoggedAndTheCloseGoesOn(window, monkeypatch, caplog):
    window.asyncExecute = BlockingQuery(cancellable=False)
    startQuery(window)
    #The query ends by itself shortly after the failed cancel
    threading.Timer(0.3, window.asyncExecute.cancelled.set).start()

    with caplog.at_level(logging.WARNING):
        window_methods.closeEvent(window, MagicMock())

    assert 'Unable to cancel the running query while closing LUCK' in caplog.text
    assert not window.asyncExecute.isRunning()
    assert window.conn is None


def testAQueryThatDoesNotStopIsLoggedKeepsItsConnectionAndEndsTheProcess(window, monkeypatch, caplog):
    monkeypatch.setattr(window_methods, 'threadStopTimeout', 200)
    application = MagicMock()
    monkeypatch.setattr(window_methods, 'QApplication', application)
    window.asyncExecute.killProcess = MagicMock()          #the driver ignores the cancel
    startQuery(window)
    connection = window.conn
    event = MagicMock()

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, event)

    assert 'The query execution thread did not stop within 200 ms while closing LUCK' in caplog.text
    assert 'LUCK ends without waiting for the query that did not stop' in caplog.text
    assert not connection.closed
    application.instance.return_value.aboutToQuit.connect.assert_called_once_with(window_methods.exitWithoutWaiting)
    window.trayIcon.hide.assert_called_once()
    event.accept.assert_called_once()


def testACancelThatBlocksDoesNotFreezeTheCloseBeyondTheLimit(window, monkeypatch, caplog):
    """Some drivers (Impala) do not return from the cancel until the query ends."""
    monkeypatch.setattr(window_methods, 'threadStopTimeout', 200)
    monkeypatch.setattr(window_methods, 'QApplication', MagicMock())
    window.asyncExecute.killProcess = lambda: threading.Event().wait(5)
    startQuery(window)

    started = time.monotonic()
    with caplog.at_level(logging.WARNING):
        window_methods.closeEvent(window, MagicMock())

    assert time.monotonic() - started < 2
    assert 'did not stop within 200 ms' in caplog.text


def testANormalCloseDoesNotWaitAndSavesTheSession(window, caplog):
    connection = window.conn

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, MagicMock())

    window.cfg_session.save.assert_called_once()
    window.actualSession.saveSession.assert_called_once_with(window.tabInfo)
    assert 'Luck ended well' in caplog.text
    assert not window.editorThread.isRunning()
    assert connection.closed


def testAnAbandonedQueryStillRunningIsNotWaitedFor(window, monkeypatch, caplog):
    """An abandoned query may never end: LUCK closes without waiting."""
    application = MagicMock()
    monkeypatch.setattr(window_methods, 'QApplication', application)
    abandoned = BlockingQuery()
    abandoned.start()
    assert abandoned.started_.wait(5)
    abandonedConn = FakeConnection()
    window.abandonedExecutions = [(abandoned, [abandonedConn])]
    event = MagicMock()

    try:
        with caplog.at_level(logging.INFO):
            window_methods.closeEvent(window, event)
    finally:
        abandoned.cancelled.set()
        abandoned.wait(5000)

    assert 'LUCK ends without waiting for the abandoned queries still running' in caplog.text
    assert not abandonedConn.closed
    application.instance.return_value.aboutToQuit.connect.assert_called_once_with(window_methods.exitWithoutWaiting)
    event.accept.assert_called_once()


def testTheConnectionOfAnEndedAbandonedQueryIsClosedOnClose(window, monkeypatch):
    application = MagicMock()
    monkeypatch.setattr(window_methods, 'QApplication', application)
    abandoned = ShortTask(seconds=0)
    abandoned.start()
    assert abandoned.wait(5000)
    abandonedConn = FakeConnection()
    window.abandonedExecutions = [(abandoned, [abandonedConn])]

    window_methods.closeEvent(window, MagicMock())

    assert abandonedConn.closed
    assert window.abandonedExecutions == []
    application.instance.return_value.aboutToQuit.connect.assert_not_called()


def testKeepWorkingDoesNotClose(window):
    window.askCloseWithRunningQuery.return_value = 'keep'
    startQuery(window)
    connection = window.conn
    event = MagicMock()

    window_methods.closeEvent(window, event)

    event.ignore.assert_called_once()
    event.accept.assert_not_called()
    window.actualSession.saveSession.assert_not_called()
    assert not window.asyncExecute.cancelled.is_set()
    assert window.asyncExecute.isRunning()
    assert not connection.closed


def testClosingWithoutWaitingSavesEverythingAndEndsTheProcessAtQuit(window, monkeypatch, caplog):
    window.askCloseWithRunningQuery.return_value = 'exit'
    window.recordingLog = True
    window.recLog = MagicMock()
    application = MagicMock()
    monkeypatch.setattr(window_methods, 'QApplication', application)
    startQuery(window)
    event = MagicMock()

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, event)

    window.cfg_session.save.assert_called_once()
    window.actualSession.saveSession.assert_called_once_with(window.tabInfo)
    window.recLog.assert_called_once()
    assert 'Luck ended well' in caplog.text
    assert 'LUCK was closed without waiting for the running query' in caplog.text
    application.instance.return_value.aboutToQuit.connect.assert_called_once_with(window_methods.exitWithoutWaiting)
    window.trayIcon.hide.assert_called_once()
    event.accept.assert_called_once()
    assert not window.asyncExecute.cancelled.is_set()      #the query is left to the server


def testNothingIsAskedWithoutARunningQuery(window):
    window_methods.closeEvent(window, MagicMock())

    window.askCloseWithRunningQuery.assert_not_called()


def testExitWithoutWaitingFlushesTheLogAndEndsTheProcess(monkeypatch):
    steps = []
    monkeypatch.setattr(window_methods.logging, 'shutdown', lambda: steps.append('log flushed'))
    monkeypatch.setattr(window_methods.os, '_exit', lambda code: steps.append(f'exit {code}'))

    window_methods.exitWithoutWaiting()

    assert steps == ['log flushed', 'exit 0']


@pytest.mark.parametrize('pressed, expected', [('close-app.keep', 'keep'), ('close-app.cancel', 'cancel'),
                                               ('close-app.exit', 'exit'), (None, 'keep')])
def testTheDialogReturnsTheChoice(qapp, monkeypatch, pressed, expected):
    """None stands for closing the dialog or pressing Escape."""
    dialogs = []

    def fakeExec(msg):
        dialogs.append(msg)
        for button in msg.buttons():
            if button.text() == pressed:
                button.click()
        if pressed is None:
            msg.escapeButton().click()
        return 0
    monkeypatch.setattr(QMessageBox, 'exec', fakeExec)
    window = QWidget()          #the dialog needs a real parent widget
    window.i18nNes, window.dict_styledSheets, window.icon = fakeI18n, {'QMessageBox': ''}, QIcon()

    assert window_methods.askCloseWithRunningQuery(window) == expected
    assert dialogs[0].defaultButton().text() == 'close-app.keep'
    assert dialogs[0].escapeButton().text() == 'close-app.keep'


def testWaitForThreadReturnsAtOnceForAStoppedThread():
    thread = MagicMock(isRunning=MagicMock(return_value=False))

    assert window_methods.waitForThread(thread, 'test')
    thread.wait.assert_not_called()


#Metadata worker: its queued requests are dropped and it is waited for with a limit
#---------------------------------------------------------------------------------
#The package re-exports the class under the module name, so the module is loaded by path
metadataModule = importlib.import_module('MyPackages.AsyncMetadata')


class MetadataSender(QObject):
    """Stands in for the window: queues requests to the worker in its thread."""
    request = pyqtSignal(int, str, str, str, object)


@pytest.fixture
def metadataWorker(qapp, monkeypatch):
    """A real metadata worker in its own QThread, on a fake server whose DESCRIBE is slow."""
    state = SimpleNamespace(delay=0.4, ran=[], opened=[], started=threading.Event())

    def connect(connectionString, **kwargs):
        connection = FakeConnection()
        state.opened.append(connection)
        return connection

    def readDatabase(query, connection):
        state.ran.append(query)
        state.started.set()
        time.sleep(state.delay)
        return pl.DataFrame({'name': ['n']})
    monkeypatch.setattr(pyodbc, 'connect', connect)
    monkeypatch.setattr(pl, 'read_database', readDatabase)
    state.thread, state.worker, state.sender = QThread(), AsyncMetadata(), MetadataSender()
    state.worker.moveToThread(state.thread)
    state.sender.request.connect(state.worker.runRequest)
    state.thread.start()
    yield state
    state.worker.stopRequests()
    state.thread.quit()
    state.thread.wait(10000)


def queueDescribes(window, state, count):
    """Queue `count` DESCRIBE requests, wait until the first one runs, and give the worker to the window."""
    for number in range(count):
        state.sender.request.emit(number, 'describe', 'DSN_A', f'DESCRIBE t{number}', None)
    assert state.started.wait(5)
    window.metadataThread, window.asyncMetadata = state.thread, state.worker


def testClosingDropsTheQueuedMetadataRequestsAndClosesItsConnection(window, metadataWorker, caplog):
    """Closing used to wait for every queued request: here 6 × 0.4 s."""
    queueDescribes(window, metadataWorker, 6)
    started = time.monotonic()

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, MagicMock())

    assert time.monotonic() - started < 2
    assert metadataWorker.ran == ['DESCRIBE t0']
    assert not metadataWorker.thread.isRunning()
    assert metadataWorker.opened[0].closed
    assert 'WARNING' not in caplog.text and 'without waiting' not in caplog.text


def testAMetadataRequestLongerThanTheLimitIsNotWaitedFor(window, metadataWorker, monkeypatch, caplog):
    monkeypatch.setattr(window_methods, 'metadataStopTimeout', 200)
    application = MagicMock()
    monkeypatch.setattr(window_methods, 'QApplication', application)
    metadataWorker.delay = 1.5
    queueDescribes(window, metadataWorker, 3)
    event = MagicMock()
    started = time.monotonic()

    with caplog.at_level(logging.INFO):
        window_methods.closeEvent(window, event)

    assert time.monotonic() - started < 1.2
    assert 'The metadata thread did not stop within 200 ms while closing LUCK' in caplog.text
    assert 'LUCK ends without waiting for the metadata request still running' in caplog.text
    application.instance.return_value.aboutToQuit.connect.assert_called_once_with(window_methods.exitWithoutWaiting)
    event.accept.assert_called_once()
    #The running request ends by itself; the queued ones are never run
    assert metadataWorker.thread.wait(5000)
    assert metadataWorker.ran == ['DESCRIBE t0'] and metadataWorker.opened[0].closed
