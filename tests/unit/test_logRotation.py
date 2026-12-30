# SPDX-License-Identifier: GPL-3.0-or-later
"""The debug log is rotated instead of growing without limit.

``Luck.createLogHandler`` creates a ``RotatingFileHandler``: when ``Luck-Debug.log``
reaches ``logMaxBytes`` it is renamed to ``Luck-Debug.log.1`` (the older files move to
``.2``, ``.3``, ...) and at most ``logBackupCount`` older files are kept. The tests use
small limits in a temporary folder.
"""
import importlib
import logging
import subprocess
import sys
import textwrap
from logging.handlers import RotatingFileHandler

import pytest

logFormat = '%(asctime)s - [%(levelname)s] - %(message)s'


@pytest.fixture
def Luck():
    """The Luck module, imported after conftest isolated the user folders."""
    return importlib.import_module('Luck')


def makeLogger(handler, name):
    handler.setFormatter(logging.Formatter(logFormat))
    logger = logging.getLogger(f'luck038.{name}')
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    return logger


def logFiles(folder):
    return sorted(path.name for path in folder.iterdir())


def testTheLimitsKeepTheLogsSmall(Luck):
    assert Luck.logMaxBytes == 5 * 1024 * 1024
    assert Luck.logBackupCount == 3


def testTheHandlerRotatesTheLog(Luck, tmp_path):
    handler = Luck.createLogHandler(tmp_path / 'Luck-Debug.log')

    assert isinstance(handler, RotatingFileHandler)
    assert handler.maxBytes == Luck.logMaxBytes
    assert handler.backupCount == Luck.logBackupCount
    assert handler.encoding == 'utf-8'
    assert handler.mode == 'a'
    assert handler.baseFilename == str(tmp_path / 'Luck-Debug.log')
    handler.close()


def testWritingBeyondTheLimitRotatesAndKeepsTheBackupCount(Luck, tmp_path, monkeypatch):
    monkeypatch.setattr(Luck, 'logMaxBytes', 300)
    monkeypatch.setattr(Luck, 'logBackupCount', 2)
    handler = Luck.createLogHandler(tmp_path / 'Luck-Debug.log')
    logger = makeLogger(handler, 'rotation')

    for number in range(40):
        logger.info(f'line {number:02d} ' + 'x' * 40)
    handler.close()

    assert logFiles(tmp_path) == ['Luck-Debug.log', 'Luck-Debug.log.1', 'Luck-Debug.log.2']
    for name in logFiles(tmp_path):
        assert (tmp_path / name).stat().st_size <= 300
    #The newest lines are in the current file, the older ones in the backups
    assert 'line 39 ' in (tmp_path / 'Luck-Debug.log').read_text(encoding='utf-8')
    assert 'line 39 ' not in (tmp_path / 'Luck-Debug.log.1').read_text(encoding='utf-8')


def testTheHandlerAppendsToAnExistingLog(Luck, tmp_path):
    logPath = tmp_path / 'Luck-Debug.log'
    logPath.write_text('previous session\n', encoding='utf-8')
    handler = Luck.createLogHandler(logPath)
    logger = makeLogger(handler, 'append')

    logger.info('new session ñ')
    handler.close()

    lines = logPath.read_text(encoding='utf-8').splitlines()
    assert lines[0] == 'previous session'
    assert lines[1].endswith(' - [INFO] - new session ñ')


setupScript = textwrap.dedent('''
    import logging
    import Luck

    Luck.setupLogging()
    [handler] = logging.getLogger().handlers
    logging.info('written through setupLogging')
    handler.flush()
    print(type(handler).__name__, handler.maxBytes, handler.backupCount)
    print(handler.baseFilename == str(Luck.logsDir / 'Luck-Debug.log'))
    print(logging.getLogger().level == logging.INFO)
''')


def testSetupLoggingInstallsTheRotatingHandler(srcPath, isolatedUserDirs):
    """setupLogging is run in a child process: the test process already has handlers on
    the root logger, so basicConfig would do nothing there."""
    result = subprocess.run([sys.executable, '-c', setupScript], cwd=srcPath,
                            capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ['RotatingFileHandler', str(5 * 1024 * 1024), '3', 'True', 'True']
    [logPath] = list(isolatedUserDirs.rglob('Luck-Debug.log'))
    assert ' - [INFO] - written through setupLogging' in logPath.read_text(encoding='utf-8')
