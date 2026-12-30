# SPDX-License-Identifier: GPL-3.0-or-later
"""One LUCK per user: a second start hands its files to the running LUCK.

The server and the client of MyPackages.SingleInstance talk here through a real local
socket (a named pipe on Windows, a socket file on Linux) with a name of the test, so the
socket of a LUCK the user may have open is never used.
"""
import threading
import uuid
from types import MethodType
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QCoreApplication

from MyPackages import SingleInstance
from MyPackages.SingleInstance import (InstanceServer, decodeFiles, encodeFiles, instanceName,
                                       sendToRunning)
from MyPackages.utils import window_methods


@pytest.fixture
def server(qtbot):
    received = []
    instance = InstanceServer()
    name = f'luck-test-{uuid.uuid4().hex}'
    assert instance.start(name)
    yield instance, name, received
    instance.close()


def sendFromAnotherStart(qtbot, name, files, timeoutMs=1500):
    """Send as a second start does, from another thread: the server of this thread keeps
    processing its events meanwhile, as the running LUCK does in its own process."""
    result = []
    thread = threading.Thread(target=lambda: result.append(sendToRunning(name, files, timeoutMs)))
    thread.start()
    qtbot.waitUntil(lambda: not thread.is_alive(), timeout=10000)
    return result[0]


def waitForFiles(qtbot, collected, count=1):
    qtbot.waitUntil(lambda: len(collected) >= count, timeout=5000)


def testTheMessageCarriesTheFiles():
    files = ['C:/scripts/a b.sql', '/home/user/ñ.sql']

    assert decodeFiles(encodeFiles(files).rstrip(b'\n')) == files


@pytest.mark.parametrize('data', [b'not json', b'[1, 2]', b'{"files": "a.sql"}', b'{"files": [1]}', b'\xff'])
def testAnInvalidMessageIsIgnored(data):
    assert decodeFiles(data) is None


def testTheNameDependsOnTheDataFolder(tmp_path):
    first, second = instanceName(tmp_path / 'one'), instanceName(tmp_path / 'two')

    assert first != second and first == instanceName(tmp_path / 'one')
    assert first.startswith('luck-') and len(first) < 40


def testWithoutARunningLuckTheStartGoesOn(qtbot):
    assert sendToRunning(f'luck-test-{uuid.uuid4().hex}', ['a.sql'], timeoutMs=200) is False


def testASecondStartHandsItsFilesToTheRunningLuck(qtbot, server):
    instance, name, received = server
    instance.setReceiver(received.extend)

    assert sendFromAnotherStart(qtbot, name, ['C:/scripts/load.sql', 'C:/scripts/check.sql']) is True
    waitForFiles(qtbot, received, 2)

    assert received == ['C:/scripts/load.sql', 'C:/scripts/check.sql']


def testAStartWithoutFilesOnlyBringsTheWindowToTheFront(qtbot, server):
    instance, name, received = server
    calls = []
    instance.setReceiver(calls.append)

    assert sendFromAnotherStart(qtbot, name, []) is True
    qtbot.waitUntil(lambda: bool(calls), timeout=5000)

    assert calls == [[]]


def testTheFilesThatArriveBeforeTheWindowWaitForIt(qtbot, server):
    instance, name, received = server

    assert sendFromAnotherStart(qtbot, name, ['early.sql'])
    qtbot.waitUntil(lambda: bool(instance.pending), timeout=5000)
    instance.setReceiver(received.extend)

    assert received == ['early.sql'] and instance.pending == []


def testAMessageTooLongIsIgnored(qtbot, server, monkeypatch):
    instance, name, received = server
    instance.setReceiver(received.extend)
    monkeypatch.setattr(SingleInstance, 'maxMessageBytes', 50)

    sendFromAnotherStart(qtbot, name, ['x' * 200 + '.sql'])
    for _ in range(20):
        QCoreApplication.processEvents()
        qtbot.wait(10)

    assert received == []


def testAClosedServerReceivesNothing(qtbot, server):
    """restartApp closes the server before the new process starts, which then opens its window."""
    instance, name, received = server
    instance.close()

    assert sendFromAnotherStart(qtbot, name, ['a.sql'], timeoutMs=300) is False


def testANewServerTakesTheNameOfOneThatEnded(qtbot, server):
    instance, name, received = server
    instance.close()
    second = InstanceServer()
    collected = []

    assert second.start(name)
    second.setReceiver(collected.extend)
    assert sendFromAnotherStart(qtbot, name, ['b.sql'])
    waitForFiles(qtbot, collected)
    assert collected == ['b.sql']
    second.close()


# --- The start of LUCK --------------------------------------------------------------------

@pytest.fixture
def Luck():
    import importlib
    return importlib.import_module('Luck')


def parse(Luck, monkeypatch, *arguments):
    monkeypatch.setattr(Luck.sys, 'argv', ['Luck.py', *arguments])
    return Luck.parseArguments()


def testTheFilesToOpenAreArgumentsOfTheCommandLine(Luck, monkeypatch, tmp_path):
    first, second = tmp_path / 'a.sql', tmp_path / 'b.sql'
    first.write_text('SELECT 1;', encoding='utf-8')
    second.write_text('SELECT 2;', encoding='utf-8')

    args = parse(Luck, monkeypatch, str(first), str(second), '--debug')

    assert args.files == [str(first), str(second)] and args.debug
    assert parse(Luck, monkeypatch).files == []


@pytest.mark.parametrize('arguments', [
    ['{missing}'],
    ['{sql}', '--silent', '--path', '{sql}', '--dsn', 'X'],
    ['{sql}', '--list-dsn'],
    ['{sql}', '--check-dsn', 'X'],
])
def testInvalidFilesToOpenEndWithCode2(Luck, monkeypatch, tmp_path, arguments):
    script = tmp_path / 'a.sql'
    script.write_text('SELECT 1;', encoding='utf-8')
    arguments = [argument.replace('{sql}', str(script)).replace('{missing}', str(tmp_path / 'no.sql'))
                 for argument in arguments]

    with pytest.raises(SystemExit) as ended:
        parse(Luck, monkeypatch, *arguments)

    assert ended.value.code == 2


@pytest.fixture
def startEnvironment(Luck, monkeypatch, tmp_path):
    """No policy of the system; the user's settings and the handoff are given by each test."""
    from MyPackages.AdminPolicy import AdminPolicy
    monkeypatch.setattr(Luck, 'AdminPolicy', lambda: AdminPolicy(tmp_path / 'no-policy.yaml'))
    def configure(settings=None, running=False):
        sent = []
        monkeypatch.setattr(Luck, 'readUserAppSettings', lambda: (settings, []))
        monkeypatch.setattr(SingleInstance, 'sendToRunning', lambda name, files: sent.append(files) or running)
        return sent
    return configure


def testWithARunningLuckTheStartHandsItsFilesAndEnds(Luck, qtbot, startEnvironment):
    sent = startEnvironment(running=True)

    assert Luck.startSingleInstance(QCoreApplication.instance(), ['C:/a.sql']) is False
    assert sent == [['C:/a.sql']]


def testWithoutARunningLuckTheStartListens(Luck, qtbot, startEnvironment, monkeypatch):
    startEnvironment(running=False)
    monkeypatch.setattr(SingleInstance, 'instanceName', lambda folder: f'luck-test-{uuid.uuid4().hex}')

    server = Luck.startSingleInstance(QCoreApplication.instance(), [])

    assert isinstance(server, InstanceServer) and server.server.isListening()
    server.close()


def testTheSingleInstanceCanBeTurnedOff(Luck, qtbot, startEnvironment):
    sent = startEnvironment({'single-instance': False}, running=True)

    assert Luck.startSingleInstance(QCoreApplication.instance(), ['C:/a.sql']) is None
    assert sent == []


def testTheDistributedSettingsKeepTheSingleInstanceOn(srcPath):
    import yaml
    from MyPackages.AppPaths import AppPaths
    settings = yaml.safe_load((AppPaths(srcPath).settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))

    assert settings['single-instance'] is True


# --- The window ---------------------------------------------------------------------------

def testTheWindowOpensTheReceivedFilesThatExist(tmp_path):
    script = tmp_path / 'load.sql'
    script.write_text('SELECT 1;', encoding='utf-8')
    window = MagicMock(name='MainWindow')
    window.isMinimized.return_value = True

    opened = window_methods.openReceivedFiles(window, [str(script), str(tmp_path / 'missing.sql')])

    assert opened == [str(script)]
    window.newScriptTab.assert_called_once_with(str(script))
    window.showNormal.assert_called_once()
    window.raise_.assert_called_once()
    window.activateWindow.assert_called_once()
