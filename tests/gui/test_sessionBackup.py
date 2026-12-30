# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the menu of the session backup (File > Session backup) in window_methods.

The folder dialog and the message boxes are replaced by mocks, the settings file is a
temporary copy, and the session handler is a mock: nothing is restarted, and only
temporary folders are written.
"""
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from MyPackages.SessionHandler import backupSetting
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import window_methods
from helpers.fakes import makeFakeMain


@pytest.fixture
def dialogs(monkeypatch):
    """The folder dialog and the message boxes, as mocks."""
    fileDialog = MagicMock(name='QFileDialog')
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(window_methods, 'QFileDialog', fileDialog)
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    return fileDialog, messageBox


@pytest.fixture
def settingsFile(tmp_path) -> Path:
    path = tmp_path / 'Settings' / 'config_app.yaml'
    path.parent.mkdir()
    path.write_text('tree-update-in: 7\nlog-max-mb: 5\n', encoding='utf-8')
    return path


def makeWindow(settingsFile, **attributes):
    """A fake MainWindow with the settings of `settingsFile` and the values of a running LUCK."""
    cfg_app = YamlHandler(str(settingsFile))
    cfg_app.index['dataPath'] = 'C:/runtime/only'
    window = makeFakeMain(cfg_app=cfg_app, actualSession=MagicMock(name='actualSession'),
                          lbl_status=MagicMock(name='lbl_status'), sessionBackupWarned=False,
                          restartApp=MagicMock(name='restartApp'),
                          isVisible=MagicMock(return_value=False))
    window.actualSession.backupFolder.return_value = ''
    for name, value in attributes.items():
        setattr(window, name, value)
    return window


def storedSettings(settingsFile) -> dict:
    return YamlHandler(str(settingsFile)).index


def testChoosingAFolderSavesItAndCopiesTheSession(dialogs, settingsFile, tmp_path):
    fileDialog, messageBox = dialogs
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    fileDialog.getExistingDirectory.return_value = str(backupDir)
    window = makeWindow(settingsFile, sessionBackupWarned=True)

    window_methods.chooseSessionBackupFolder(window)

    stored = storedSettings(settingsFile)
    assert stored[backupSetting] == str(backupDir)
    #Only that key is written: the values of the running LUCK stay out of the file
    assert stored == {'tree-update-in': 7, 'log-max-mb': 5, backupSetting: str(backupDir)}
    assert window.cfg_app.index[backupSetting] == str(backupDir)
    window.actualSession.saveSession.assert_called_once_with(window.tabInfo)
    window.lbl_status.setText.assert_called_once_with('status-bar.backup-started')
    assert window.sessionBackupWarned is False
    messageBox.return_value.exec.assert_not_called()


def folderWithCopy(tmp_path) -> Path:
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    (backupDir / 'luck_session_backup.json').write_text('{"tabs": []}', encoding='utf-8')
    return backupDir


def answerExisting(messageBox, answer: str | None):
    """The button clicked in the question about the copy already in the folder."""
    buttons = {'restore': MagicMock(name='restore'), 'replace': MagicMock(name='replace')}
    shown = messageBox.return_value
    shown.addButton.side_effect = [buttons['restore'], buttons['replace'], MagicMock(name='cancel')]
    shown.clickedButton.return_value = buttons.get(answer, MagicMock(name='closed'))


def testACopyInTheChosenFolderIsNotReplacedWithoutAsking(dialogs, settingsFile, tmp_path):
    fileDialog, messageBox = dialogs
    backupDir = folderWithCopy(tmp_path)
    fileDialog.getExistingDirectory.return_value = str(backupDir)
    answerExisting(messageBox, None)
    window = makeWindow(settingsFile)

    window_methods.chooseSessionBackupFolder(window)

    messageBox.return_value.setText.assert_called_once()
    assert messageBox.return_value.setText.call_args.args[0].startswith('session-backup.existing')
    assert backupSetting not in storedSettings(settingsFile)
    window.actualSession.saveSession.assert_not_called()
    window.restartApp.assert_not_called()


def testACopyInTheChosenFolderCanBeReplaced(dialogs, settingsFile, tmp_path):
    fileDialog, messageBox = dialogs
    backupDir = folderWithCopy(tmp_path)
    fileDialog.getExistingDirectory.return_value = str(backupDir)
    answerExisting(messageBox, 'replace')
    window = makeWindow(settingsFile)

    window_methods.chooseSessionBackupFolder(window)

    assert storedSettings(settingsFile)[backupSetting] == str(backupDir)
    window.actualSession.saveSession.assert_called_once_with(window.tabInfo)
    window.restartApp.assert_not_called()


def testACopyInTheChosenFolderCanBeRestored(dialogs, settingsFile, tmp_path):
    fileDialog, messageBox = dialogs
    backupDir = folderWithCopy(tmp_path)
    fileDialog.getExistingDirectory.return_value = str(backupDir)
    answerExisting(messageBox, 'restore')
    window = makeWindow(settingsFile)

    window_methods.chooseSessionBackupFolder(window)

    assert storedSettings(settingsFile)[backupSetting] == str(backupDir)
    window.actualSession.saveSession.assert_not_called()
    window.actualSession.prepareRestore.assert_called_once()
    window.restartApp.assert_called_once()


def testAFolderWhereLuckCannotWriteIsRefused(dialogs, settingsFile, tmp_path):
    fileDialog, messageBox = dialogs
    fileDialog.getExistingDirectory.return_value = str(tmp_path / 'missing')
    window = makeWindow(settingsFile)

    window_methods.chooseSessionBackupFolder(window)

    assert backupSetting not in storedSettings(settingsFile)
    assert backupSetting not in window.cfg_app.index
    window.actualSession.saveSession.assert_not_called()
    messageBox.return_value.setText.assert_called_once_with('session-backup.invalid')
    messageBox.return_value.exec.assert_called_once()


def testACancelledDialogChangesNothing(dialogs, settingsFile):
    fileDialog, messageBox = dialogs
    fileDialog.getExistingDirectory.return_value = ''
    window = makeWindow(settingsFile)

    window_methods.chooseSessionBackupFolder(window)

    assert backupSetting not in storedSettings(settingsFile)
    window.actualSession.saveSession.assert_not_called()
    messageBox.return_value.exec.assert_not_called()


def testStoppingTheBackupEmptiesTheSetting(dialogs, settingsFile, tmp_path):
    settingsFile.write_text(f'log-max-mb: 5\n{backupSetting}: {tmp_path}\n', encoding='utf-8')
    window = makeWindow(settingsFile)

    window_methods.stopSessionBackup(window)

    assert storedSettings(settingsFile)[backupSetting] == ''
    assert window.cfg_app.index[backupSetting] == ''
    window.lbl_status.setText.assert_called_once_with('status-bar.backup-stopped')


def testASettingThatCannotBeWrittenIsReported(dialogs, settingsFile, monkeypatch):
    _, messageBox = dialogs
    monkeypatch.setattr(YamlHandler, 'save', lambda self, *args: False)
    window = makeWindow(settingsFile)

    window_methods.stopSessionBackup(window)

    assert backupSetting not in window.cfg_app.index
    messageBox.return_value.setText.assert_called_once_with('session-backup.not-saved')


def confirm(messageBox, answer: str):
    """The answer of the confirmation of the restore."""
    messageBox.return_value.exec.return_value = getattr(messageBox.StandardButton, answer)


def testARestoreConfirmedRestartsLuck(dialogs, settingsFile):
    _, messageBox = dialogs
    confirm(messageBox, 'Yes')
    window = makeWindow(settingsFile)
    window.actualSession.readBackup.return_value = (b'{}', 1765000000.0)

    window_methods.restoreSessionBackup(window)

    messageBox.return_value.setDefaultButton.assert_called_once_with(messageBox.StandardButton.No)
    window.actualSession.prepareRestore.assert_called_once()
    window.restartApp.assert_called_once()
    window.actualSession.cancelRestore.assert_not_called()


def testARestoreNotConfirmedDoesNothing(dialogs, settingsFile):
    _, messageBox = dialogs
    confirm(messageBox, 'No')
    window = makeWindow(settingsFile)
    window.actualSession.readBackup.return_value = (b'{}', 1765000000.0)

    window_methods.restoreSessionBackup(window)

    window.actualSession.prepareRestore.assert_not_called()
    window.restartApp.assert_not_called()


def testARefusedCloseCancelsTheRestore(dialogs, settingsFile):
    _, messageBox = dialogs
    confirm(messageBox, 'Yes')
    window = makeWindow(settingsFile, isVisible=MagicMock(return_value=True))
    window.actualSession.readBackup.return_value = (b'{}', 1765000000.0)

    window_methods.restoreSessionBackup(window)

    window.restartApp.assert_called_once()
    window.actualSession.cancelRestore.assert_called_once()


def testABackupThatCannotBeRestoredIsReported(dialogs, settingsFile):
    _, messageBox = dialogs
    window = makeWindow(settingsFile)
    window.actualSession.readBackup.side_effect = ValueError('the tabs are not a list')

    window_methods.restoreSessionBackup(window)

    messageBox.return_value.setText.assert_called_once_with('session-backup.restore-invalid')
    messageBox.return_value.setInformativeText.assert_called_once_with('the tabs are not a list')
    window.actualSession.prepareRestore.assert_not_called()
    window.restartApp.assert_not_called()


@pytest.mark.parametrize('folder, copy, stop, restore', [
    (False, False, False, False),
    (True, False, True, False),
    (True, True, True, True),
])
def testTheActionsAreEnabledByTheFolderAndItsCopy(settingsFile, tmp_path, folder, copy, stop, restore):
    copyPath = tmp_path / 'luck_session_backup.json'
    if copy:
        copyPath.write_text('{}', encoding='utf-8')
    window = makeWindow(settingsFile, actionBackupStop=MagicMock(), actionBackupRestore=MagicMock())
    window.actualSession.backupPath.return_value = copyPath if folder else None

    window_methods.updateSessionBackupActions(window)

    window.actionBackupStop.setEnabled.assert_called_once_with(stop)
    window.actionBackupRestore.setEnabled.assert_called_once_with(restore)


def testAFailedCopyIsReportedOncePerSession(settingsFile):
    window = makeWindow(settingsFile)

    window_methods.reportSessionBackupFailure(window, 'X:/backup: not found')
    window_methods.reportSessionBackupFailure(window, 'X:/backup: not found')

    window.lbl_status.setText.assert_called_once_with('status-bar.backup-failed')
    window.lbl_status.setToolTip.assert_called_once_with('X:/backup: not found')
    assert window.sessionBackupWarned is True
