# SPDX-License-Identifier: GPL-3.0-or-later
"""LUCK starts with damaged user settings files and tells the user.

``prepareEnvironment`` restores the damaged files of a temporary user folder (a copy of
the distributed settings), and then the real MainWindow is built over it, as the splash
screen does. The user folder and ODBC are the ones of test_MainWindow: nothing is read
from or written to the user's real folders, and no database is contacted.
"""
import importlib
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from MyPackages import MySplashScreen as splashModule
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, fakeDsn, mainWindow, userDataDir  # noqa: F401  (fixtures)

settingsFiles = ['config_app.yaml', 'config_session.yaml', 'config_autocomplete_list.yaml',
                 'config_assistant.yaml', 'config_syntax_list.yaml', 'config_templates.yaml',
                 'config_shortcut.yaml', 'version.yaml']
damagedContents = {'invalidYaml': 'key: [unclosed\n  : :', 'empty': ''}


@pytest.mark.parametrize('fileName', settingsFiles)
@pytest.mark.parametrize('how', damagedContents)
def testTheMainWindowStartsAfterADamagedFileIsRestored(qtbot, monkeypatch, srcPath, userDataDir, connectCalls,
                                                       fileName, how):
    """Before damaged files were restored, every empty file except config_shortcut.yaml and version.yaml, and
    invalid YAML in config_app, config_session and config_autocomplete_list, raised an
    exception while the main window was built."""
    Luck = importlib.import_module('Luck')
    settings = userDataDir / 'Settings'
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', settings)
    (settings / fileName).write_text(damagedContents[how], encoding='utf-8')

    restored = Luck.prepareEnvironment()

    assert [name for name, damagedCopy in restored] == [fileName]
    #A restored session has the distributed DSN: the fake one is set again
    session = YamlHandler(str(settings / 'config_session.yaml'))
    session.index['prede_dsn'] = fakeDsn
    assert session.save()
    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    assert window.isVisible()
    window.close()


def testTheSplashScreenReportsTheRestoredFiles(monkeypatch):
    report = MagicMock(name='reportRestoredSettings')
    monkeypatch.setattr(splashModule, 'reportRestoredSettings', report)
    window = MagicMock(name='MainWindow')
    window.actualSession.unusableSession = None
    monkeypatch.setattr(splashModule, 'MainWindow', MagicMock(return_value=window))
    restored = [('config_app.yaml', Path('damaged/config_app.20261207-120000.yaml'))]
    splash = MagicMock(name='MySplashScreen', restoredSettings=restored)

    splashModule.MySplashScreen.showMainWindow(splash)

    window.show.assert_called_once()
    report.assert_called_once_with(window, restored)


def testTheSplashScreenSaysNothingWithoutRestoredFiles(monkeypatch):
    report = MagicMock(name='reportRestoredSettings')
    monkeypatch.setattr(splashModule, 'reportRestoredSettings', report)
    window = MagicMock(name='MainWindow')
    window.actualSession.unusableSession = None
    monkeypatch.setattr(splashModule, 'MainWindow', MagicMock(return_value=window))
    splash = MagicMock(name='MySplashScreen', restoredSettings=[])

    splashModule.MySplashScreen.showMainWindow(splash)

    report.assert_not_called()


def testTheSplashScreenReportsASessionThatCouldNotBeUsed(monkeypatch):
    report = MagicMock(name='reportUnusableSession')
    monkeypatch.setattr(splashModule, 'reportUnusableSession', report)
    window = MagicMock(name='MainWindow')
    window.actualSession.unusableSession = Path('Sessions/session-unusable-20261225-120000.json')
    monkeypatch.setattr(splashModule, 'MainWindow', MagicMock(return_value=window))
    splash = MagicMock(name='MySplashScreen', restoredSettings=[])

    splashModule.MySplashScreen.showMainWindow(splash)

    report.assert_called_once_with(window, window.actualSession.unusableSession)


def testTheMessageListsTheRestoredFilesAndTheirCopies(mainWindow, monkeypatch):
    shown = []
    monkeypatch.setattr(window_methods.QMessageBox, 'exec', lambda msg: shown.append(msg))
    restored = [('config_app.yaml', Path('/x/damaged/config_app.20261207-120000.yaml')),
                ('config_session.yaml', Path('/x/damaged/config_session.20261207-120000.yaml'))]

    window_methods.reportRestoredSettings(mainWindow, restored)

    [msg] = shown
    assert msg.icon() == window_methods.QMessageBox.Icon.Warning
    assert msg.text() == mainWindow.i18nNes('msgs', 'settings-restored')
    for name, damagedCopy in restored:
        assert f'{name}: {damagedCopy}' in msg.informativeText()
