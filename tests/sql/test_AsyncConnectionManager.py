"""Connection tests for MyPackages.AsyncConnectionManager with a mocked pyodbc layer.

No real DSN is used: ``pyodbc.dataSources`` and ``pyodbc.connect`` are replaced
in every test. ``run()`` is called directly instead of starting the QThread.
"""
import io

import pyodbc
import pytest

from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from helpers.fakes import FakeConfig, FakeConnection, makeFakeMain

testDsn = 'LUCK_TEST_DSN'


@pytest.fixture
def runManager(qtbot):
    """Run the connection attempt synchronously and collect the emitted results."""
    def runner(logFile=None):
        parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': testDsn}), log_file=logFile)
        manager = AsyncConnectionManager(parent)
        results = []
        manager.conManFinished.connect(results.append)
        manager.run()
        return results
    return runner


def testUnknownDsnEmitsNoneWithoutConnecting(monkeypatch, runManager):
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {'OTHER_DSN': 'Driver'})
    # connect stays blocked by conftest: calling it would fail the test.

    assert runManager() == [None]


def testSuccessfulConnectionIsEmitted(monkeypatch, runManager):
    connection = FakeConnection()
    calls = []
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', lambda *args, **kwargs: calls.append((args, kwargs)) or connection)

    assert runManager() == [connection]
    assert calls == [((f'DSN={testDsn}',), {'autocommit': True})]


def testConnectionFailureEmitsNoneAndWritesLog(monkeypatch, runManager):
    def failingConnect(*args, **kwargs):
        raise pyodbc.OperationalError('08001', 'Unable to connect')
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {testDsn: 'Driver'})
    monkeypatch.setattr(pyodbc, 'connect', failingConnect)
    logFile = io.StringIO()

    assert runManager(logFile) == [None]
    assert 'Unable to connect' in logFile.getvalue()
