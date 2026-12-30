# SPDX-License-Identifier: GPL-3.0-or-later
"""The restart of LUCK (after restoring the default settings) runs the closing tasks.

``restartApp`` used to start the new process and end the current one with
``QApplication.exit(0)``, without closing the window: ``closeEvent`` did not run,
so the session, the recorded log and the connections were not saved or closed.
The new process and the exit are mocked: nothing is started and pytest goes on.
"""
import importlib
import logging
from functools import partial
from unittest.mock import MagicMock

import pytest
from PyQt6.QtWidgets import QApplication, QMainWindow

from MyPackages.utils import execute_methods, schedule_methods, settings_tab_methods, window_methods
from helpers.fakes import FakeConfig, FakeConnection

#The package re-exports the class under the module name, so the module is loaded by path
mainWindowModule = importlib.import_module('MyPackages.MainWindow')


@pytest.fixture
def restart(monkeypatch):
    """Mock the new process and the exit, recording the order of the steps in `steps`."""
    steps = []
    popen = MagicMock(side_effect=lambda *args, **kwargs: steps.append('new process'))
    exitApp = MagicMock(side_effect=lambda *args: steps.append('exit'))
    monkeypatch.setattr(mainWindowModule.subprocess, 'Popen', popen)
    monkeypatch.setattr(QApplication, 'exit', exitApp)
    return steps, popen, exitApp


class ClosingWindow(QMainWindow):
    """Window with the closeEvent and restartApp of LUCK and fake components."""
    restartApp = mainWindowModule.MainWindow.restartApp

    def __init__(self, steps):
        super().__init__()
        self.cfg_session = FakeConfig({'language': 'es-CO'})
        self.cfg_session.save = MagicMock()
        self.actualSession = MagicMock()
        self.actualSession.saveSession.side_effect = lambda *args: steps.append('session saved')
        self.stopAutosave = MagicMock(side_effect=lambda *args: steps.append('autosave stopped'))
        self.tabInfo = {'tab-1': {}}
        self.settingsTabs = {}
        self.confirmSettingsTabsClose = partial(settings_tab_methods.confirmSettingsTabsClose, self)
        self.scheduledRuns = []
        self.confirmScheduledRunsClose = partial(schedule_methods.confirmScheduledRunsClose, self)
        self.closeScheduledRunLogs = partial(schedule_methods.closeScheduledRunLogs, self)
        self.screenAwake = MagicMock()
        self.releaseKeepAwake = MagicMock(side_effect=lambda *args: steps.append('keep awake released'))
        self.recordingLog = True
        self.recLog = MagicMock(side_effect=lambda *args: steps.append('log saved'))
        self.exportWorkers = set()
        self.editorThread = MagicMock()
        self.asyncExecute = MagicMock(isRunning=MagicMock(return_value=False))
        self.asyncConnMan = MagicMock()
        self.asyncTree = MagicMock()
        self.metadataThread = MagicMock(isRunning=MagicMock(return_value=False))
        self.cursorIsWorking = False
        self.conn = FakeConnection()
        self.retiredConnections = []
        self.retireConnection = partial(execute_methods.retireConnection, self)
        self.closeRetiredConnections = partial(execute_methods.closeRetiredConnections, self)
        self.abandonedExecutions = []
        self.resultCopyWindows = []
        self.unlinkedWindow = None
        self.unlinkedResults = {}
        self.relinkResults = partial(window_methods.relinkResults, self)
        self.endAbandonedQueries = partial(execute_methods.endAbandonedQueries, self)

    def closeEvent(self, event):
        window_methods.closeEvent(self, event)


class RefusingWindow(QMainWindow):
    restartApp = mainWindowModule.MainWindow.restartApp

    def closeEvent(self, event):
        event.ignore()


def testTheClosingTasksRunBeforeTheNewProcessStarts(qtbot, restart, caplog):
    steps, popen, exitApp = restart
    window = ClosingWindow(steps)
    qtbot.addWidget(window)
    window.show()
    connection = window.conn

    with caplog.at_level(logging.INFO):
        window.restartApp()

    #The autosave stops after the last save, before the new process reads the session; the
    ##request to keep the computer awake is given back before the new process can ask again
    assert steps == ['session saved', 'keep awake released', 'autosave stopped', 'log saved', 'new process', 'exit']
    window.actualSession.saveSession.assert_called_once_with(window.tabInfo)
    assert connection.closed
    assert 'Luck ended well' in caplog.text
    assert not window.isVisible()


def testARefusedCloseDoesNotRestart(qtbot, restart):
    steps, popen, exitApp = restart
    window = RefusingWindow()
    qtbot.addWidget(window)
    window.show()

    window.restartApp()

    popen.assert_not_called()
    exitApp.assert_not_called()
    assert window.isVisible()


def testFromTheSourceTheNewProcessRunsTheScriptWithItsArguments(monkeypatch):
    monkeypatch.delattr(mainWindowModule.sys, 'frozen', raising=False)
    monkeypatch.setattr(mainWindowModule.sys, 'executable', 'C:/Python/python.exe')
    monkeypatch.setattr(mainWindowModule.sys, 'argv', ['C:/Luck/src/Luck.py', '--debug'])

    assert mainWindowModule.restartCommand() == ['C:/Python/python.exe', 'C:/Luck/src/Luck.py', '--debug']


@pytest.mark.parametrize('argv, expected', [
    (['C:/Luck/Luck.exe'], ['C:/Luck/Luck.exe']),
    (['C:/Luck/Luck.exe', '--debug'], ['C:/Luck/Luck.exe', '--debug']),
])
def testInTheBuildTheExecutableIsNotPassedToItselfAsAnArgument(monkeypatch, argv, expected):
    #In the PyInstaller build sys.executable and sys.argv[0] are both the executable
    monkeypatch.setattr(mainWindowModule.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(mainWindowModule.sys, 'executable', 'C:/Luck/Luck.exe')
    monkeypatch.setattr(mainWindowModule.sys, 'argv', argv)

    assert mainWindowModule.restartCommand() == expected


@pytest.mark.parametrize('frozen, argv, expected', [
    (False, ['C:/Luck/src/Luck.py', 'C:/scripts/a.sql', '--debug'], ['C:/Python/python.exe', 'C:/Luck/src/Luck.py', '--debug']),
    (True, ['C:/Luck/Luck.exe', 'C:/scripts/a.sql'], ['C:/Luck/Luck.exe']),
])
def testTheFilesOfTheCommandLineAreNotOpenedAgainAfterARestart(monkeypatch, frozen, argv, expected):
    """Their tabs come back with the session: passing them again would open them twice."""
    monkeypatch.setattr(mainWindowModule.sys, 'frozen', frozen, raising=False)
    monkeypatch.setattr(mainWindowModule.sys, 'executable', expected[0])
    monkeypatch.setattr(mainWindowModule.sys, 'argv', argv)

    assert mainWindowModule.restartCommand() == expected


def testTheRestartStopsListeningBeforeTheNewProcessStarts(qtbot, restart):
    """Otherwise the new process would hand its start to this one, which is ending."""
    steps, popen, exitApp = restart
    window = ClosingWindow(steps)
    window.instanceServer = MagicMock(close=MagicMock(side_effect=lambda: steps.append('server closed')))
    qtbot.addWidget(window)
    window.show()

    window.restartApp()

    assert steps.index('server closed') < steps.index('new process')


def testTheRestartCommandIsAcceptedByLuck(monkeypatch):
    #The arguments of the command (everything after the program) must pass parseArguments
    import Luck
    monkeypatch.setattr(mainWindowModule.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(mainWindowModule.sys, 'executable', 'C:/Luck/Luck.exe')
    monkeypatch.setattr(mainWindowModule.sys, 'argv', ['C:/Luck/Luck.exe', '--debug'])
    command = mainWindowModule.restartCommand()

    monkeypatch.setattr(Luck.sys, 'argv', command)
    assert Luck.parseArguments().debug


def testTheNewProcessUsesTheRestartCommand(qtbot, restart, monkeypatch):
    steps, popen, exitApp = restart
    monkeypatch.setattr(mainWindowModule, 'restartCommand', lambda: ['C:/Luck/Luck.exe'])
    window = ClosingWindow(steps)
    qtbot.addWidget(window)
    window.show()

    window.restartApp()

    popen.assert_called_once_with(['C:/Luck/Luck.exe'])


def testTheLanguageIsSavedThenAppliedWithoutARestart():
    """applySelectedLanguage saves the language, then shows LUCK in it: no restart."""
    steps = []
    window = MagicMock(cfg_session=FakeConfig({'language': 'en-US'}))
    window.cfg_session.save = MagicMock(side_effect=lambda: steps.append(dict(window.cfg_session.index)))
    window.changeLanguage.side_effect = lambda language: steps.append(('change', language))
    window.restartApp.side_effect = lambda: steps.append('restart')

    window_methods.applySelectedLanguage(window, MagicMock(text=lambda: 'es-CO'))

    assert steps == [{'language': 'es-CO', 'system-language': ''}, ('change', 'es-CO')]
