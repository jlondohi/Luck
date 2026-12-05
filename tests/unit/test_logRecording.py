"""Log recording tests for MyPackages.utils.execute_methods (recLog / reportLog, LUCK-063).

The log file is written in a temporary folder; the save dialog is replaced by a mock.
"""
from unittest.mock import MagicMock

import pytest

from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, makeFakeMain

#Same shape as AsyncExecute.toLog: a leading line break and no trailing one
logEntry = '\n[cursor-1]\n  [QUERY]: \n    SELECT 1\n  [STATUS]: OK\n  [EXECUTION TIME]: 0 Sec'


@pytest.fixture
def window(tmp_path, monkeypatch):
    """Fake MainWindow whose save dialog returns a file in tmp_path."""
    logPath = tmp_path / 'luck.log'
    dialog = MagicMock(name='QFileDialog')
    dialog.getSaveFileName.return_value = (str(logPath), '')
    monkeypatch.setattr(execute_methods, 'QFileDialog', dialog)
    monkeypatch.setattr(window_methods, 'QFileDialog', dialog)  #askSaveFileName
    monkeypatch.setattr(execute_methods.time, 'sleep', lambda seconds: None)
    fake = makeFakeMain(
        recordingLog=False,
        cfg_app=FakeConfig({'dataPath': str(tmp_path)}),
        user='tester',
        getFullUsername=lambda: 'Test User',
        dsn='LUCK_TEST',
        timerRec=MagicMock(), bt_log=MagicMock(), actionRecLog=MagicMock(),
        lbl_status=MagicMock(), recIcon1=None,
    )
    fake.logPath = logPath
    return fake


def recordLog(window, *entries) -> list[str]:
    """Start the recording, report the entries, end it and return the file lines."""
    execute_methods.recLog(window)
    for entry in entries:
        execute_methods.reportLog(window, entry)
    execute_methods.recLog(window)
    return window.logPath.read_text(encoding='utf-8').splitlines()


def testClosingBlockStartsOnItsOwnLine(window):
    lines = recordLog(window, logEntry)

    closing = 'log-messages.log-end'
    [closingLine] = [line for line in lines if line.startswith(closing)]
    index = lines.index(closingLine)
    assert lines[index - 2] == '  [EXECUTION TIME]: 0 Sec'
    assert set(lines[index - 1]) == {'='} and set(lines[index + 1]) == {'='}
    assert len(lines[index - 1]) == len(closingLine)


def testEntriesKeepTheirFormat(window):
    lines = recordLog(window, logEntry, logEntry)

    assert lines.count('  [EXECUTION TIME]: 0 Sec') == 2
    assert lines.count('[cursor-1]') == 2
    assert not any('Sec=' in line for line in lines)


def testRecordingWithoutEntries(window):
    lines = recordLog(window)

    assert lines[3] == '[LOG-MESSAGES.USER]: (tester) Test User'
    assert lines[4] == '[DSN]: LUCK_TEST'
    assert lines[5] == ''
    assert set(lines[6]) == {'='}
    assert window.log_file is None and window.recordingLog is False
