# SPDX-License-Identifier: GPL-3.0-or-later
"""The login timeout of the connections, set by the user or by the administrator.

Opening a connection had no time limit: an unreachable source kept the attempt waiting
as long as the ODBC driver decided. ``login-timeout`` (seconds, 0 = no limit, the
default) is resolved like the limits of the debug log, and every place that opens a
connection passes it to ``pyodbc.connect`` only when it is not 0.
"""
import textwrap
from pathlib import Path

import pyodbc
import pytest
import yaml

from MyPackages import SilentRun
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from MyPackages.AsyncMetadata import AsyncMetadata
from MyPackages.AsyncTree import AsyncTree
from MyPackages.ConnectionOptions import (connectArgs, describeLoginTimeout, loginTimeoutDefault,
                                          loginTimeoutSetting, resolveLoginTimeout)
from helpers.fakes import FakeConfig, FakeConnection, FakeCursor, makeFakeMain

dsn = 'LUCK_TEST_DSN'


@pytest.fixture
def policyAt(tmp_path):
    def write(text=None):
        path = tmp_path / 'policy.yaml'
        if text is not None:
            path.write_text(textwrap.dedent(text), encoding='utf-8')
        return AdminPolicy(path)
    return write


@pytest.fixture
def connectCalls(monkeypatch):
    calls = []

    def connect(*args, **kwargs):
        calls.append((args, kwargs))
        return FakeConnection(FakeCursor(columns=['n'], rows=[(1,)]))
    monkeypatch.setattr(pyodbc, 'connect', connect)
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {dsn: 'Fake driver'})
    return calls


# --- Resolution -------------------------------------------------------------------------

def testWithoutSettingsThereIsNoLimit(policyAt):
    assert resolveLoginTimeout(None, policyAt())[:2] == (0, 'default')
    assert connectArgs(0) == {'autocommit': True}       #the call is the same as before


def testTheUserValueIsUsed(policyAt):
    assert resolveLoginTimeout({loginTimeoutSetting: 30}, policyAt())[:2] == (30, 'user')
    assert connectArgs(30) == {'autocommit': True, 'timeout': 30}


def testALockedAdministratorValueWins(policyAt):
    policy = policyAt('''
        locked:
          login-timeout: 15
    ''')

    assert resolveLoginTimeout({loginTimeoutSetting: 0}, policy)[:2] == (15, 'administrator (locked)')


def testTheAdministratorDefaultAppliesWhenTheUserHasNone(policyAt):
    policy = policyAt('''
        defaults:
          login-timeout: 20
    ''')

    assert resolveLoginTimeout({}, policy)[:2] == (20, 'administrator (default)')
    assert resolveLoginTimeout({loginTimeoutSetting: 5}, policy)[:2] == (5, 'user')


@pytest.mark.parametrize('value', [-1, 3601, 'ten', True, 2.5])
def testInvalidValuesAreIgnoredWithAWarning(policyAt, value):
    seconds, source, problems = resolveLoginTimeout({loginTimeoutSetting: value}, policyAt())

    assert (seconds, source) == (0, 'default')
    assert len(problems) == 1 and loginTimeoutSetting in problems[0]


def testTheDescriptionSaysTheValueAndItsSource():
    assert describeLoginTimeout(0, 'default') == 'Login timeout of the connections: no limit (default)'
    assert describeLoginTimeout(12, 'user') == 'Login timeout of the connections: 12 s (user)'


def testTheDistributedSettingHoldsTheBuiltInValue(srcPath):
    settings = yaml.safe_load((srcPath / 'resources' / 'settings' / 'config_app.yaml').read_text(encoding='utf-8'))

    assert settings[loginTimeoutSetting] == loginTimeoutDefault


# --- The four places that open a connection ------------------------------------------------

def testTheConnectionOfTheQueriesUsesTheLimit(qtbot, connectCalls):
    parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': dsn}), loginTimeout=8)

    AsyncConnectionManager(parent).run()

    assert connectCalls == [((f'DSN={dsn}',), {'autocommit': True, 'timeout': 8})]


def testTheConnectionOfTheTreeUsesTheLimit(qtbot, connectCalls):
    parent = makeFakeMain(cfg_session=FakeConfig({'prede_dsn': dsn}), loginTimeout=9)

    AsyncTree(parent).run()

    assert connectCalls[0] == ((f'DSN={dsn}',), {'autocommit': True, 'timeout': 9})


def testTheMetadataConnectionUsesTheLimit(qtbot, connectCalls):
    worker = AsyncMetadata()
    worker.loginTimeout = 10

    worker.ensureConnection(dsn)

    assert connectCalls == [((f'DSN={dsn}',), {'autocommit': True, 'timeout': 10})]
    worker.closeConnection()


def testTheSilentModeUsesTheLimitOfThePolicy(tmp_path, policyAt):
    script = tmp_path / 'q.sql'
    script.write_text('SELECT 1', encoding='utf-8')
    settings = tmp_path / 'Settings'
    settings.mkdir()
    (settings / 'config_app.yaml').write_text(f'{loginTimeoutSetting}: 30\n', encoding='utf-8')
    calls = []

    def connect(*args, **kwargs):
        calls.append(kwargs)
        return FakeConnection(FakeCursor(columns=['n'], rows=[(1,)]))

    policy = policyAt('''
        locked:
          login-timeout: 5
    ''')
    assert SilentRun.runSilent(script, dsn, settingsDir=settings, connect=connect, policy=policy) == 0
    noPolicy = AdminPolicy(tmp_path / 'none' / 'policy.yaml')
    assert SilentRun.runSilent(script, dsn, settingsDir=settings, connect=connect, policy=noPolicy) == 0
    assert SilentRun.runSilent(script, dsn, connect=connect, policy=noPolicy) == 0

    assert calls == [{'autocommit': True, 'timeout': 5}, {'autocommit': True, 'timeout': 30},
                     {'autocommit': True}]


# --- LUCK waits for the attempt itself ----------------------------------------------------

import threading
import time

from MyPackages.ConnectionOptions import LoginTimeoutError, openConnection


class SlowConnect:
    """A driver that ignores the login timeout: it answers when `release` is set."""

    def __init__(self, error=None):
        self.release = threading.Event()
        self.ended = threading.Event()
        self.error = error
        self.conn = FakeConnection()
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        self.release.wait(10)
        try:
            if self.error:
                raise self.error
            return self.conn
        finally:
            self.ended.set()


def testAnAttemptThatDoesNotAnswerEndsAfterTheLimit():
    slow = SlowConnect()
    start = time.monotonic()

    with pytest.raises(LoginTimeoutError) as raised:
        openConnection(f'DSN={dsn}', 1, slow)

    assert 0.9 <= time.monotonic() - start < 3
    assert raised.value.args[0] == 'HYT00' and 'login timeout of 1 s' in raised.value.args[1]
    assert isinstance(raised.value, pyodbc.Error)              #handled as any connection error
    assert slow.calls == [((f'DSN={dsn}',), {'autocommit': True, 'timeout': 1})]
    #The connection that answers late is closed, not left open
    slow.release.set()
    assert slow.ended.wait(5)
    for _ in range(100):
        if slow.conn.closed:
            break
        time.sleep(0.01)
    assert slow.conn.closed


def testAnAttemptWithinTheLimitGivesItsConnectionOrItsError():
    quick = SlowConnect()
    quick.release.set()
    assert openConnection(f'DSN={dsn}', 5, quick) is quick.conn
    assert not quick.conn.closed

    failing = SlowConnect(error=pyodbc.OperationalError('08001', 'Unable to connect'))
    failing.release.set()
    with pytest.raises(pyodbc.OperationalError, match='Unable to connect'):
        openConnection(f'DSN={dsn}', 5, failing)


def testWithoutALimitTheDriverIsCalledDirectly():
    calls = []

    def connect(*args, **kwargs):
        calls.append(threading.current_thread())
        return 'conn'

    assert openConnection(f'DSN={dsn}', 0, connect) == 'conn'
    assert calls == [threading.current_thread()]
