# SPDX-License-Identifier: GPL-3.0-or-later
"""Connection tests for MyPackages.AsyncConnectionManager with a mocked pyodbc layer.

No real DSN is used: ``pyodbc.dataSources`` and ``pyodbc.connect`` are replaced
in every test. ``run()`` is called directly instead of starting the QThread.
"""
import io

import pyodbc
import pytest
from PyQt6.QtCore import QThread
from PyQt6.QtWidgets import QApplication

from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from MyPackages.utils import execute_methods
from helpers.fakes import FakeConfig, FakeConnection, makeFakeMain

testDsn = 'LUCK_TEST_DSN'


@pytest.fixture
def runManager(qtbot):
    """Run the connection attempt synchronously and collect the emitted results."""
    def runner(logFile=None):
        parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': testDsn}), log_file=logFile)
        manager = AsyncConnectionManager(parent)
        results = []
        manager.conManFinished.connect(lambda conn, dsn: results.append((conn, dsn)))
        manager.run()
        return results
    return runner


def testUnknownDsnEmitsNoneWithoutConnecting(monkeypatch, runManager):
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {'OTHER_DSN': 'Driver'})
    # connect stays blocked by conftest: calling it would fail the test.

    assert runManager() == [(None, testDsn)]


def testSuccessfulConnectionIsEmitted(monkeypatch, runManager):
    connection = FakeConnection()
    calls = []
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', lambda *args, **kwargs: calls.append((args, kwargs)) or connection)

    assert runManager() == [(connection, testDsn)]
    assert calls == [((f'DSN={testDsn}',), {'autocommit': True})]


def failingConnect(*args, **kwargs):
    raise pyodbc.OperationalError('08001', 'Unable to connect')


def testConnectionFailureEmitsTheLogEntryBeforeNone(monkeypatch, qtbot):
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', failingConnect)
    logFile = io.StringIO()
    parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': testDsn}), log_file=logFile)
    manager = AsyncConnectionManager(parent)
    emitted = []
    manager.conManError.connect(lambda entry: emitted.append(('error', entry)))
    manager.conManFinished.connect(lambda conn, dsn: emitted.append(('finished', conn, dsn)))

    manager.run()

    [(kind, entry), finished] = emitted
    assert kind == 'error'
    #Same shape as the other log entries: a leading line break and no trailing one
    assert entry.startswith('\n[DSN]: Error in connection: ') and not entry.endswith('\n')
    assert 'Unable to connect' in entry
    assert finished == ('finished', None, testDsn)
    #The thread never writes the log file itself
    assert logFile.getvalue() == ''


def testSuccessfulConnectionEmitsNoLogEntry(monkeypatch, runManager):
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', lambda *args, **kwargs: FakeConnection())
    parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': testDsn}))
    manager = AsyncConnectionManager(parent)
    entries = []
    manager.conManError.connect(entries.append)

    manager.run()

    assert entries == []


@pytest.mark.parametrize('recording', [True, False])
def testFailedConnectionReachesTheRecordedLogOnTheInterfaceThread(monkeypatch, qtbot, recording):
    """The real thread runs; the entry is written by reportLog on the interface thread,
    and only while the log is being recorded."""
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', failingConnect)
    logFile = io.StringIO()
    window = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': testDsn}),
                          recordingLog=recording, log_file=logFile if recording else None)
    writerThreads = []

    def reportLog(entry):
        writerThreads.append(QThread.currentThread())
        execute_methods.reportLog(window, entry)

    manager = AsyncConnectionManager(window)
    #Connected from the interface thread, as in MainWindow: the slots run there
    manager.conManError.connect(reportLog)
    finished = []
    manager.conManFinished.connect(lambda conn, dsn: finished.append(conn))
    manager.start()
    qtbot.waitUntil(lambda: bool(finished) and manager.isFinished(), timeout=5000)

    assert writerThreads == [QApplication.instance().thread()]
    if recording:
        assert logFile.getvalue().startswith('\n[DSN]: Error in connection: ')
        assert 'Unable to connect' in logFile.getvalue()
