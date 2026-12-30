# SPDX-License-Identifier: GPL-3.0-or-later
"""Stop execution does not freeze the interface.

"Stop execution" used to call ``cursor.cancel()`` on the interface thread: some
drivers (Impala) do not return from it until the query ends, so LUCK froze. A
cancel error escaped from the slot, nothing showed that a stop was requested, and
a query run while the stop was pending undid it and was lost. The executor and the
dialogs are mocked; the cancel request runs in a real helper thread.
"""
import logging
import threading
import time
from types import MethodType
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QObject, pyqtSignal

from MyPackages.utils import execute_methods
from helpers.fakes import fakeI18n
from MyPackages.MainWindow import MainWindow

reParameters = MainWindow.re_parameters


class WindowSignals(QObject):
    queryCancelFailed = pyqtSignal(str)


@pytest.fixture
def window(qapp):
    """Fake MainWindow with a query running and the stop methods of LUCK."""
    signals = WindowSignals()
    fake = MagicMock(name='MainWindow')
    fake.signals = signals                     #keeps the QObject alive
    fake.queryCancelFailed = signals.queryCancelFailed
    fake.i18nNes = fakeI18n
    fake.cursorIsWorking = True
    fake.stoppingQuery = False
    fake.dict_styledSheets = {'QMessageBox': ''}
    #No scheduled run is running (a mock attribute would act as one)
    fake.activeScheduledRun = None
    return fake


def stop(window):
    execute_methods.stopExcWorker(window)


def testACancelThatBlocksDoesNotFreezeTheInterface(window):
    released = threading.Event()
    window.asyncExecute.killProcess.side_effect = lambda: released.wait(5)

    started = time.monotonic()
    stop(window)
    elapsed = time.monotonic() - started
    released.set()

    assert elapsed < 0.5
    assert window.stoppingQuery is True
    window.lbl_status.setText.assert_called_once_with('status-bar.stopping')


def testTheCancelIsRequestedOnceWhileTheStopIsPending(window):
    done = threading.Event()
    window.asyncExecute.killProcess.side_effect = lambda: done.set()

    stop(window)
    assert done.wait(5)
    stop(window)                               #second click while the query ends

    window.asyncExecute.killProcess.assert_called_once()


def testNothingHappensWithoutARunningQuery(window):
    window.cursorIsWorking = False

    stop(window)

    window.asyncExecute.killProcess.assert_not_called()
    assert window.stoppingQuery is False


def testACancelErrorIsLoggedAndReported(window, qtbot, caplog):
    window.asyncExecute.killProcess.side_effect = RuntimeError('cancel not supported by the driver')

    with caplog.at_level(logging.WARNING), \
            qtbot.waitSignal(window.queryCancelFailed, timeout=5000) as blocker:
        stop(window)

    assert blocker.args == ['cancel not supported by the driver']
    assert 'Unable to cancel the running query: cancel not supported by the driver' in caplog.text


def testTheCancelErrorMessageExplainsThatTheQueryMayGoOn(window, monkeypatch):
    messageBox = MagicMock()
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)

    execute_methods.showQueryCancelFailed(window, 'cancel not supported')

    msg = messageBox.return_value
    msg.setText.assert_called_once_with('execution.msgs.msg12')
    msg.setDetailedText.assert_called_once_with('cancel not supported')
    msg.exec.assert_called_once()


def testANewQueryIsNotQueuedWhileAStopIsPending(window, monkeypatch):
    messageBox = MagicMock()
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    window.stoppingQuery = True
    window.current_paramsEtl = {}
    window.re_parameters = reParameters
    window.verifyFilterParams = MethodType(execute_methods.verifyFilterParams, window)

    assert execute_methods.runQueries(window, 'SELECT 2;') is None

    messageBox.return_value.setText.assert_called_once_with('execution.msgs.msg13')
    window.asyncExecute.prepareTask.assert_not_called()
    window.asyncExecute.start.assert_not_called()


def testANewQueryIsQueuedWhenNoStopIsPending(window):
    window.current_paramsEtl = {}
    window.re_parameters = reParameters
    window.verifyFilterParams = MethodType(execute_methods.verifyFilterParams, window)
    window.cfg_app.index.get.return_value = None              #no queue limit
    window.asyncExecute.tasks = execute_methods.pl.DataFrame()
    #The running block is on the DSN of the window
    window.asyncExecute.dsn = None

    execute_methods.runQueries(window, 'SELECT 2;')

    window.asyncExecute.prepareTask.assert_called_once()


def testTheEndOfTheExecutionClearsThePendingStop(window):
    window.stoppingQuery = True

    execute_methods.endAsyncExecute(window, 'ok')

    assert window.stoppingQuery is False
    assert window.cursorIsWorking is False
