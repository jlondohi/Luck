# SPDX-License-Identifier: GPL-3.0-or-later
"""The export worker thread (AsyncExport) and its wiring in the window (startExport,
finishExport, waitForExports)."""
import time
from types import MethodType, SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QTimer

from MyPackages import ResultExport
from MyPackages.AsyncExport import AsyncExport
from MyPackages.ResultExport import ExportOutcome, ExportPlan
from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, makeFakeMain


@pytest.fixture
def data() -> pl.DataFrame:
    return pl.DataFrame({'id': [1, 2], 'name': ['Luck', 'Wolf']})


@pytest.fixture
def slowWrite(monkeypatch):
    """Each write takes 0.6 s, as a large file would."""
    write = ResultExport.writeResult

    def slow(*args, **kwargs):
        time.sleep(0.6)
        write(*args, **kwargs)
    monkeypatch.setattr(ResultExport, 'writeResult', slow)


class FakeWindow(SimpleNamespace):
    """A fake window that, like a QObject, can be weakly referenced by a signal connection."""


@pytest.fixture
def window(tmp_path, monkeypatch):
    """A fake window with the real startExport and finishExport."""
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = FakeWindow(**vars(makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path)}),
                                          exportWorkers=set(), messageBox=messageBox)))
    for name in ('startExport', 'finishExport', 'toFile_save', 'toFile_defaultSave'):
        setattr(fake, name, MethodType(getattr(execute_methods, name), fake))
    return fake


def testTheWorkerWritesTheFileAndReportsTheOutcome(qtbot, data, tmp_path):
    path = str(tmp_path / 'out.csv')
    worker = AsyncExport(data, ExportPlan('save', path, '', 'csv', ','))

    with qtbot.waitSignal(worker.exported, timeout=5000) as blocker:
        worker.start()
    worker.wait(5000)

    assert blocker.args == [ExportOutcome('saved', path)]
    assert pl.read_csv(path).equals(data)
    assert worker.data is None  #the frame is freed when the export ends


def testAnUnexpectedErrorOfTheWorkerIsReportedAsFailed(qtbot, data, monkeypatch):
    def broken(*args):
        raise RuntimeError('unexpected')
    monkeypatch.setattr('MyPackages.AsyncExport.exportResult', broken)
    worker = AsyncExport(data, ExportPlan('save', 'x.csv'))

    with qtbot.waitSignal(worker.exported, timeout=5000) as blocker:
        worker.start()
    worker.wait(5000)

    assert blocker.args == [ExportOutcome('failed', 'x.csv', error='RuntimeError: unexpected')]


def testTheWindowStaysResponsiveWhileAFileIsWritten(qtbot, window, data, tmp_path, slowWrite):
    """The write took place in the slot of the interface thread, which froze the window."""
    ticks = []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(time.monotonic()))
    timer.start(50)

    window.toFile_save(data, str(tmp_path / 'out.csv'), str(tmp_path / 'fallback.csv'), 'csv', ',')
    assert window.exportWorkers  #the call returns while the file is written
    qtbot.waitUntil(lambda: not window.exportWorkers, timeout=5000)
    timer.stop()

    assert len(ticks) >= 5
    assert pl.read_csv(tmp_path / 'out.csv').equals(data)
    window.app.setOverrideCursor.assert_called_once()
    window.app.restoreOverrideCursor.assert_called_once()
    window.messageBox.return_value.setText.assert_called_once_with('save-files.saveM4')


def testAFailedExportIsShownAsAnError(window):
    window.finishExport(ExportOutcome('failed', 'x.csv', error='disk full'))

    msg = window.messageBox.return_value
    msg.setWindowTitle.assert_called_once_with('save-files.error2')
    msg.setInformativeText.assert_called_once_with('disk full')
    window.app.restoreOverrideCursor.assert_called_once()


def testASaveToTheDataFolderShowsItsTitleAndPath(window):
    window.finishExport(ExportOutcome('savedDefault', 'd.csv', title='Cancelled'))

    msg = window.messageBox.return_value
    msg.setWindowTitle.assert_called_once_with('Cancelled')
    msg.setInformativeText.assert_called_once_with('d.csv')


def testClosingLuckWaitsForTheExportsStillWriting(qtbot, window, data, tmp_path, slowWrite, monkeypatch):
    monkeypatch.setattr(window_methods, 'QApplication', MagicMock(name='QApplication'))
    window.toFile_defaultSave(data, str(tmp_path / 'default.csv'), 'Title')

    window_methods.waitForExports(window)

    assert pl.read_csv(tmp_path / 'default.csv', separator=';').equals(data)
    qtbot.waitUntil(lambda: not window.exportWorkers, timeout=5000)
