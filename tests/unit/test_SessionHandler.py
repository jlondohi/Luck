"""Persistence tests for MyPackages.SessionHandler.

The autouse fixture ``isolatedUserDirs`` points LOCALAPPDATA to a temporary
folder, so the real sessions of the developer are never touched. The fake
MainWindow receives ``UserDataDir`` computed as ``Luck.py`` does on Windows
(``LOCALAPPDATA/Luck``).
"""
import os
from pathlib import Path

import pytest

from MyPackages.SessionHandler import SessionHandler
from helpers.fakes import FakeConfig, makeFakeMain


def makeParent(version: str = '1.2.0', userDataDir: Path | None = None):
    if userDataDir is None:
        userDataDir = Path(os.environ['LOCALAPPDATA']) / 'Luck'
    return makeFakeMain(version=FakeConfig({'version': version}), UserDataDir=userDataDir)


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


def testWindowsSessionsPathIsUnchanged(sessionsDir):
    """On Windows the sessions stay in LOCALAPPDATA/Luck/Sessions (LUCK-036)."""
    handler = SessionHandler(makeParent())

    assert handler.path == Path(os.environ['LOCALAPPDATA']) / 'Luck' / 'Sessions'


def testUsesTheUserDataDirOfTheApplication(tmp_path):
    """Sessions follow MainWindow.UserDataDir, e.g. ~/.local/share/Luck on Linux (LUCK-036)."""
    userDataDir = tmp_path / 'share' / 'Luck'
    (userDataDir / 'Sessions').mkdir(parents=True)
    handler = SessionHandler(makeParent(userDataDir=userDataDir))
    handler.saveSessionHistory(['SELECT 1'])

    reloaded = SessionHandler(makeParent(userDataDir=userDataDir))

    assert Path(handler.sessionHistoryPath).parent == userDataDir / 'Sessions'
    assert reloaded.history == ['SELECT 1']


def testWorksWithoutLocalAppData(monkeypatch, tmp_path):
    """Linux has no LOCALAPPDATA: the handler must not depend on it (LUCK-036)."""
    monkeypatch.delenv('LOCALAPPDATA')

    handler = SessionHandler(makeParent(userDataDir=tmp_path / 'Luck'))

    assert handler.path == tmp_path / 'Luck' / 'Sessions'
    assert handler.session is None
