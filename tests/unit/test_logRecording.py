"""Log recording tests for MyPackages.utils.execute_methods (recLog / reportLog, LUCK-063, LUCK-049).

The log file is written in a temporary folder; the save dialog is replaced by a mock.
"""
import time
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import Q_ARG, QMetaObject, QObject, Qt, QThread, pyqtSignal, pyqtSlot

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


def numberedEntry(number):
    return logEntry.replace('cursor-1', f'cursor-{number}')


def testReportingAnEntryDoesNotWait(window):
    """LUCK-049: reportLog runs on the interface thread; it used to sleep 0.5 s per entry."""
    execute_methods.recLog(window)
    start = time.perf_counter()
    for number in range(10):
        execute_methods.reportLog(window, numberedEntry(number))
    elapsed = time.perf_counter() - start
    execute_methods.recLog(window)

    assert elapsed < 0.5


def testNothingIsWrittenWhenNotRecording(window):
    window.log_file = None

    execute_methods.reportLog(window, logEntry)   #no file: it must not fail

    assert not window.logPath.exists()


class EntryEmitter(QObject):
    """Emits log entries from its own thread, like AsyncExecute.recInLog."""
    entry = pyqtSignal(object)

    @pyqtSlot(int)
    def emitAll(self, count):
        for number in range(count):
            self.entry.emit(numberedEntry(number))


class EntryReceiver(QObject):
    """Receiver living on the interface thread, like MainWindow.reportLog."""

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.received = 0

    def report(self, data):
        execute_methods.reportLog(self.window, data)
        self.received += 1


def testEntriesFromTheExecutionThreadAreWrittenInOrderWithoutWaiting(window, qtbot):
    count = 20
    execute_methods.recLog(window)
    receiver = EntryReceiver(window)
    emitter = EntryEmitter()
    thread = QThread()
    emitter.moveToThread(thread)
    emitter.entry.connect(receiver.report)   #queued: the receiver lives on this thread
    thread.start()
    try:
        qtbot.waitUntil(thread.isRunning, timeout=2000)
        start = time.perf_counter()
        QMetaObject.invokeMethod(emitter, 'emitAll', Qt.ConnectionType.QueuedConnection, Q_ARG(int, count))
        qtbot.waitUntil(lambda: receiver.received == count, timeout=3000)
        elapsed = time.perf_counter() - start
    finally:
        thread.quit()
        thread.wait(2000)
    execute_methods.recLog(window)

    cursors = [line for line in window.logPath.read_text(encoding='utf-8').splitlines() if line.startswith('[cursor-')]
    assert cursors == [f'[cursor-{number}]' for number in range(count)]
    assert elapsed < 2   #20 x 0.5 s = 10 s with the previous wait
