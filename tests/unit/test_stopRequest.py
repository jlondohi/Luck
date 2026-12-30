# SPDX-License-Identifier: GPL-3.0-or-later
"""The request to stop a silent run made by the program that started it (``--stop-on-stdin``).

``tests/integration/test_commandLineContract.py`` checks it with a real process; here, the
moments that a process cannot choose: before, between, during and after the statements.
"""
import json
import os
import threading
from pathlib import Path

import pyodbc
import pytest

from helpers.fakes import FakeConnection, FakeCursor
from MyPackages import SilentRun
from MyPackages.core import stopRequest
from MyPackages.core.stopRequest import StopRequest, listenForStop, readStopLine


@pytest.mark.parametrize('chunks, expected', [
    ([b'stop\n'], True), ([b'stop\r\n'], True), ([b'st', b'op', b'\n'], True), ([b'hello\nstop\nmore'], True),
    ([], False), ([b'stop'], False), ([b'STOP\n'], False), ([b'stop now\n'], False), ([b'\n\n'], False),
    ([b'x' * 5000, b'stop\n'], False), ([b'x' * 5000, b'\nstop\n'], True), ([b'\xff\xfe\n'], False),
])
def testOnlyTheLineStopIsTheRequest(chunks, expected):
    data = iter(chunks)

    assert readStopLine(lambda: next(data, b'')) is expected


def testTheInputIsReadInAThreadThatDoesNotKeepTheProcess():
    readEnd, writeEnd = os.pipe()
    stop = StopRequest()
    with os.fdopen(readEnd) as stream:
        thread = listenForStop(stop, stream)
        assert thread.daemon and not stop.requested.is_set()
        os.write(writeEnd, b'stop\n')
        thread.join(5)
        assert stop.requested.is_set() and not thread.is_alive()
    os.close(writeEnd)


def testWithoutAnInputNothingIsRead(monkeypatch):
    monkeypatch.setattr('sys.stdin', None)

    assert listenForStop(StopRequest()) is None


class ScriptedCursor(FakeCursor):
    """Cursor that runs a function of the test when a query contains its key."""

    def __init__(self, actions=None):
        super().__init__(columns=['n'], rows=[(1,)])
        self.actions = actions or {}
        self.cancels = 0

    def execute(self, query, *params):
        super().execute(query, *params)
        for key, action in self.actions.items():
            if key in query:
                action()
        return self

    def cancel(self):
        self.cancels += 1


def runWith(cursor, stop, statements=('SELECT 1', 'SELECT 2', 'SELECT 3'), **options):
    """Run `statements`; return the exit code and the state of each one."""
    records = []
    code = SilentRun.runStatements(FakeConnection(cursor), list(statements), {}, Path('a.sql'), None, None,
                                   SilentRun.defaultLabels, records=records, stop=stop, **options)
    return code, [(record['status'], record['error']) for record in records]


def testARequestBeforeTheFirstStatementRunsNothing():
    stop, cursor = StopRequest(), ScriptedCursor()
    stop.request()

    assert runWith(cursor, stop) == (SilentRun.exitInterrupted, [])
    assert cursor.executed == [] and cursor.cancels == 0


@pytest.mark.parametrize('connects, code, states', [
    (True, SilentRun.exitInterrupted, ['not-run', 'not-run']), (False, SilentRun.exitNoConnection, [])])
def testARequestWhileConnectingWaitsForTheConnection(tmp_path, connects, code, states):
    path, summaryPath = tmp_path / 'a.sql', tmp_path / 'summary.json'
    path.write_text('SELECT 1; SELECT 2;', encoding='utf-8')
    stop, cursor = StopRequest(), ScriptedCursor()

    def connect(*args, **options):
        stop.request()                           #it arrives before the driver answers
        if not connects:
            raise pyodbc.OperationalError('08001', 'no server')
        return FakeConnection(cursor)

    assert SilentRun.runSilent(path, 'LUCK_TEST', connect=connect, summaryPath=summaryPath, stop=stop) == code

    summary = json.loads(summaryPath.read_text(encoding='utf-8'))
    assert (summary['exitCode'], [entry['status'] for entry in summary['statements']]) == (code, states)
    assert cursor.executed == [] and cursor.cancels == 0


def testAStatementThatEndsWellIsExecutedAndNoOtherStarts():
    stop = StopRequest()
    cursor = ScriptedCursor({'2': stop.requested.set})

    assert runWith(cursor, stop) == (SilentRun.exitInterrupted, [('executed', None), ('executed', None)])
    assert cursor.executed == ['SELECT 1', 'SELECT 2']


def testARequestDuringTheLastStatementThatEndsWellChangesNothing():
    stop = StopRequest()
    cursor = ScriptedCursor({'3': stop.requested.set})

    code, states = runWith(cursor, stop)

    assert code == SilentRun.exitOk and [state for state, _ in states] == ['executed'] * 3


def testTheRunningStatementIsCancelledUntilItEnds(monkeypatch):
    """A cancel sent just before the statement starts has no effect in a driver: it is sent again."""
    monkeypatch.setattr(stopRequest, 'cancelInterval', 0.01)
    stop, third = StopRequest(), threading.Event()

    class SlowCursor(ScriptedCursor):
        def cancel(self):
            super().cancel()
            if self.cancels == 3:
                third.set()

    def wait():
        threading.Thread(target=stop.request, daemon=True).start()
        assert third.wait(5)
        raise pyodbc.Error('HY008', '[HY008] Query was canceled from another thread')

    cursor = SlowCursor({'2': wait})

    code, states = runWith(cursor, stop)

    assert code == SilentRun.exitInterrupted
    assert states == [('executed', None), ('stopped', '[HY008] Query was canceled from another thread')]
    #Nothing is sent to the cursor once the statement ended
    sent = cursor.cancels
    assert stop.cancel() is False and cursor.cancels == sent


def testAFailureWithoutARequestIsStillAFailure():
    def fail():
        raise pyodbc.Error('42000', '[42000] syntax error')

    code, states = runWith(ScriptedCursor({'2': fail}), StopRequest())

    assert code == SilentRun.exitSqlError and states[1] == ('failed', '[42000] syntax error')


def testACancelThatFailsIsOnlyLogged(caplog):
    class Refusing(FakeCursor):
        def cancel(self):
            raise pyodbc.Error('HYC00', 'not supported')

    stop = StopRequest()
    stop.begin(Refusing())

    assert stop.cancel() is True
    assert 'could not be cancelled' in caplog.text
