# SPDX-License-Identifier: GPL-3.0-or-later
"""Isolated start and close of the real MainWindow.

The window is built as the splash screen builds it, with the application resources
of src (read-only) and a temporary user data folder that holds a copy of the
distributed settings, as ``prepareEnvironment`` leaves it on a first start. The ODBC
driver manager is mocked: the DSN list has one fake DSN, and the connection attempt
fails with a fake driver error. Nothing is read from or written to the user's real
folders, and no database is contacted.
"""
import shutil

import pyodbc
import pytest

from MyPackages.AppPaths import AppPaths
from MyPackages.YamlHandler import YamlHandler

fakeDsn = 'LUCK_FAKE_DSN'


@pytest.fixture
def userDataDir(tmp_path, srcPath):
    """User data folder of a first start, with the fake DSN as the session DSN."""
    userDir = tmp_path / 'LuckUserData'
    shutil.copytree(AppPaths(srcPath).settingsDir, userDir / 'Settings')
    for name in ('Sessions', 'Logs'):
        (userDir / name).mkdir()
    session = YamlHandler(str(userDir / 'Settings' / 'config_session.yaml'))
    session.index['prede_dsn'] = fakeDsn
    assert session.save()
    return userDir


@pytest.fixture
def connectCalls(monkeypatch):
    """Mocked driver manager: one fake DSN, and every connection fails."""
    calls = []

    def fakeConnect(*args, **kwargs):
        calls.append((args, kwargs))
        raise pyodbc.Error('08001', 'Fake driver: no server in the tests')

    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {fakeDsn: 'Fake ODBC driver'})
    monkeypatch.setattr(pyodbc, 'connect', fakeConnect)
    return calls


@pytest.fixture
def mainWindow(qtbot, srcPath, userDataDir, connectCalls):
    from MyPackages.MainWindow import MainWindow

    window = MainWindow(srcPath, userDataDir)
    #The connection is attempted in a second thread when the window is shown
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    yield window
    #Closed with the method of the class: a test may replace close on the window (a refused
    ##close), and a window left open keeps its threads running until it is garbage collected,
    ##which aborts Python
    if window.isVisible():
        type(window).close(window)


def testMainWindowStartsWithTheGivenFolders(mainWindow, srcPath, userDataDir):
    assert mainWindow.isVisible()
    assert mainWindow.baseDir == srcPath
    assert mainWindow.UserDataDir == userDataDir
    assert mainWindow.lgg == 'en-US'
    #A first start shows the ecosystem tab and opens one empty script tab
    assert mainWindow.tabWidget.count() == 2
    assert mainWindow.tabWidget.tabText(0) == mainWindow.i18nNes('tab-eco', 'eco')
    assert len(mainWindow.tabInfo) == 1


def testTheDsnMenuListsTheMockedDataSources(mainWindow):
    texts = [action.text() for action in mainWindow.findChildren(type(mainWindow.actionAbout))]

    assert fakeDsn in texts


def testTheConnectionAttemptUsesTheMockedDriver(mainWindow, connectCalls):
    """The DSN of the session is used; the failure leaves LUCK without a connection."""
    assert connectCalls == [((f'DSN={fakeDsn}',), {'autocommit': True})]
    assert mainWindow.conn is None


def testClosingStopsTheThreadsAndSavesInTheGivenFolder(mainWindow, userDataDir):
    assert mainWindow.close()

    assert not mainWindow.editorThread.isRunning()
    assert not mainWindow.metadataThread.isRunning()
    assert not mainWindow.asyncConnMan.isRunning()
    assert (userDataDir / 'Sessions' / 'session.json').is_file()


def testNothingIsWrittenOutsideTheGivenFolder(mainWindow, isolatedUserDirs, userDataDir):
    """The real user folders are redirected by conftest; the window must not use them."""
    mainWindow.close()

    written = [path for path in isolatedUserDirs.rglob('*') if path.is_file()]
    assert written == []
    assert userDataDir.parent != isolatedUserDirs


def testTheSessionBackupIsASubmenuOfTheSettingsMenu(mainWindow):
    assert mainWindow.menuSessionBackup.menuAction() in mainWindow.menuSettings.actions()
    assert mainWindow.menuSessionBackup.actions()[0] is mainWindow.actionBackupChoose

    mainWindow.menuSettings.aboutToShow.emit()

    #A first start has no backup folder: there is nothing to stop or restore
    assert not mainWindow.actionBackupStop.isEnabled()
    assert not mainWindow.actionBackupRestore.isEnabled()


def testTheChosenFolderGetsACopyOfTheSessionAtEachSave(mainWindow, userDataDir, tmp_path, monkeypatch):
    from MyPackages.SessionHandler import backupFileName, backupSetting
    from MyPackages.utils import window_methods

    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    monkeypatch.setattr(window_methods.QFileDialog, 'getExistingDirectory',
                        lambda *args, **kwargs: str(backupDir))

    mainWindow.actionBackupChoose.trigger()
    mainWindow.menuSettings.aboutToShow.emit()
    assert mainWindow.actionBackupStop.isEnabled()
    assert mainWindow.close()

    copy = backupDir / backupFileName
    assert copy.read_bytes() == (userDataDir / 'Sessions' / 'session.json').read_bytes()
    stored = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml')).index
    assert stored[backupSetting] == str(backupDir)
    assert 'dataPath' not in stored and 'resourcesPath' not in stored


# --- The Settings menu ---------------------------------------------------------------------

def testTheSettingsAreGatheredInTheSettingsMenu(mainWindow):
    window = mainWindow
    settings = [action for action in window.menuSettings.actions() if not action.isSeparator()]

    assert settings == [window.menuLanguage.menuAction(), window.menuProfile.menuAction(),
                        window.menuFont.menuAction(), window.actionHighContrast, window.actionTabSpace, window.actionResultFetch,
                        window.actionKeepAwake, window.actionMoonChase, window.actionOpenWith,
                        window.actionDefaultPack, window.menuOrganizationPack.menuAction(),
                        window.menuSessionBackup.menuAction(),
                        window.menuEditSettings.menuAction(), window.actionExportPreferences,
                        window.actionImportPreferences, window.actionRestoreDefaults]
    #Only their place changed: they left the menus where they were
    moved = set(settings)
    for menu in (window.menuFile, window.menuView, window.menuSQL):
        assert moved.isdisjoint(menu.actions())
    assert window.actionWordWrap in window.menuView.actions()
    assert window.actionRestoreDefaults.text() == window.i18nNes('settings', 'restore-defaults')


def testTheMovedActionsKeepTheirShortcuts(mainWindow):
    from PyQt6.QtGui import QKeySequence

    assert mainWindow.actionResultFetch.shortcut() == QKeySequence(mainWindow.shc('view', 'result-fetch'))


def testTheTitleBarShowsTheSettingsMenuBetweenSqlAndHelp(mainWindow, monkeypatch):
    from PyQt6.QtWidgets import QMenu

    title = mainWindow.fm_title
    order = [title.layout.indexOf(button) for button in (title.bt_sql, title.bt_settings, title.bt_help)]
    assert order == sorted(order) and title.bt_settings.text().replace('&', '') == mainWindow.i18nNes('header', 'settings')
    shown = []
    monkeypatch.setattr(QMenu, 'exec', lambda menu, *args: shown.append(menu))

    title.bt_settings.click()

    assert shown == [mainWindow.menuSettings]


@pytest.fixture
def restartSteps(monkeypatch):
    """The new process and the exit of a restart, mocked: nothing is started."""
    import importlib
    from PyQt6.QtWidgets import QApplication

    module = importlib.import_module('MyPackages.MainWindow')
    steps = []
    monkeypatch.setattr(module.subprocess, 'Popen', lambda *args, **kwargs: steps.append('new process'))
    monkeypatch.setattr(QApplication, 'exit', lambda *args: steps.append('exit'))
    return steps


def answerRestore(monkeypatch, answer):
    """Answer the confirmation of the restore with `answer`; return the texts shown."""
    from MyPackages.utils import window_methods
    shown = []

    def exec_(box):
        shown.append(box.text())
        return answer
    monkeypatch.setattr(window_methods.QMessageBox, 'exec', exec_)
    return shown


def settingsSnapshot(folder) -> dict:
    return {path.name: path.read_bytes() for path in sorted(folder.iterdir()) if path.is_file()}


def testRestoringReplacesTheSettingsAfterTheCloseAndRestarts(mainWindow, userDataDir, srcPath,
                                                             restartSteps, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    shown = answerRestore(monkeypatch, QMessageBox.StandardButton.Yes)
    userSettings = userDataDir / 'Settings'
    (userSettings / 'config_app.yaml').write_text('changed: true\n', encoding='utf-8')
    (userSettings / 'mine.yaml').write_text('own: true\n', encoding='utf-8')

    mainWindow.actionRestoreDefaults.trigger()

    assert shown == [mainWindow.i18nNes('settings', 'restore-confirm')]
    assert not mainWindow.isVisible() and restartSteps == ['new process', 'exit']
    distributed = settingsSnapshot(AppPaths(srcPath).settingsDir)
    restored = settingsSnapshot(userSettings)
    #The session settings saved by the close (with the DSN of the session) were replaced too
    assert {name: restored[name] for name in distributed} == distributed
    assert (userSettings / 'mine.yaml').read_text(encoding='utf-8') == 'own: true\n'
    assert (userDataDir / 'Sessions' / 'session.json').is_file()


def testARefusedConfirmationChangesNothing(mainWindow, userDataDir, restartSteps, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    answerRestore(monkeypatch, QMessageBox.StandardButton.No)
    before = settingsSnapshot(userDataDir / 'Settings')

    mainWindow.actionRestoreDefaults.trigger()

    assert mainWindow.isVisible() and restartSteps == []
    assert settingsSnapshot(userDataDir / 'Settings') == before


def testARefusedCloseChangesNothing(mainWindow, userDataDir, restartSteps, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    answerRestore(monkeypatch, QMessageBox.StandardButton.Yes)
    (userDataDir / 'Settings' / 'config_app.yaml').write_text('changed: true\n', encoding='utf-8')
    monkeypatch.setattr(mainWindow, 'close', lambda: False)

    mainWindow.actionRestoreDefaults.trigger()

    assert restartSteps == []
    assert (userDataDir / 'Settings' / 'config_app.yaml').read_text(encoding='utf-8') == 'changed: true\n'


def testAFailedCopyIsToldAndLuckRestartsAnyway(mainWindow, restartSteps, monkeypatch, caplog):
    from PyQt6.QtWidgets import QMessageBox
    from MyPackages.utils import window_methods
    shown = answerRestore(monkeypatch, QMessageBox.StandardButton.Yes)

    def failingCopy(source, user):
        raise PermissionError('read-only folder')
    monkeypatch.setattr(window_methods, 'restoreDistributedSettings', failingCopy)

    mainWindow.actionRestoreDefaults.trigger()

    assert shown[-1] == mainWindow.i18nNes('settings', 'restore-failed')
    assert restartSteps == ['new process', 'exit']
    assert 'The distributed settings could not be restored' in caplog.text
