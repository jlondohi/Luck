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
    if window.isVisible():
        window.close()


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


def testTheSessionBackupIsASubmenuOfTheFileMenu(mainWindow):
    assert mainWindow.menuSessionBackup.menuAction() in mainWindow.menuFile.actions()
    assert mainWindow.menuSessionBackup.actions()[0] is mainWindow.actionBackupChoose

    mainWindow.menuFile.aboutToShow.emit()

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
    mainWindow.menuFile.aboutToShow.emit()
    assert mainWindow.actionBackupStop.isEnabled()
    assert mainWindow.close()

    copy = backupDir / backupFileName
    assert copy.read_bytes() == (userDataDir / 'Sessions' / 'session.json').read_bytes()
    stored = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml')).index
    assert stored[backupSetting] == str(backupDir)
    assert 'dataPath' not in stored and 'resourcesPath' not in stored
