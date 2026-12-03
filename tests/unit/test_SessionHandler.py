"""Persistence tests for MyPackages.SessionHandler.

The autouse fixture ``isolatedUserDirs`` points LOCALAPPDATA to a temporary
folder, so the real sessions of the developer are never touched.
"""
import os
from pathlib import Path

import pytest

from MyPackages.SessionHandler import SessionHandler
from helpers.fakes import FakeConfig, makeFakeMain


def makeParent(version: str = '1.2.0'):
    return makeFakeMain(version=FakeConfig({'version': version}))


@pytest.fixture
def sessionsDir() -> Path:
    folder = Path(os.environ['LOCALAPPDATA']) / 'Luck' / 'Sessions'
    folder.mkdir(parents=True)
    return folder


def testUsesTheIsolatedSessionsFolder(sessionsDir):
    handler = SessionHandler(makeParent())

    assert Path(handler.sessionPath).parent == sessionsDir
    assert handler.session is None
    assert handler.sessionExists is False


def testTreeAndHistoryRoundTrip(sessionsDir):
    handler = SessionHandler(makeParent())
    handler.saveSessionTree({'DSN_TEST': ['db1', 'db2']})
    handler.saveSessionHistory(['SELECT 1'])

    reloaded = SessionHandler(makeParent())

    assert reloaded.tree == {'DSN_TEST': ['db1', 'db2']}
    assert reloaded.history == ['SELECT 1']


@pytest.mark.parametrize(('sessionVersion', 'expected'), [
    ('1.2.0', True),    # same major.minor
    ('1.2.9', True),    # patch is ignored
    ('1.3.0', False),   # session newer than the application
    ('1.1.0', True),    # older session from a compatible version (>= 0.63)
    ('0.62.0', False),  # older session from an incompatible version
    (None, False),
])
def testCheckVersion(sessionsDir, sessionVersion, expected):
    handler = SessionHandler(makeParent('1.2.0'))

    assert handler.checkVersion(sessionVersion) is expected


@pytest.mark.xfail(raises=TypeError,
                   reason='LUCK-036: SessionHandler requires LOCALAPPDATA (missing on Linux).')
def testWorksWithoutLocalAppData(monkeypatch):
    monkeypatch.delenv('LOCALAPPDATA')

    SessionHandler(makeParent())
