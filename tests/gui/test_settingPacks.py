# SPDX-License-Identifier: GPL-3.0-or-later
"""The default pack: the items for tables with ingestion dates come with LUCK in a pack that the
user or the administrator can turn off, and that a build can leave out.
"""
import shutil
from pathlib import Path

import pytest
import yaml
from PyQt6.QtWidgets import QMessageBox

from MyPackages.AppPaths import AppPaths
from MyPackages.MainWindow import MainWindow
from MyPackages.core.settingPacks import defaultPackName, layeredFiles, readInherited, syncSettings
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

assistants, templates, words = layeredFiles
packAssistants = ['Count by ingestion']


def readYaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


@pytest.fixture
def start(srcPath, tmp_path):
    """The settings of a new user, and the start of LUCK over them with or without the pack."""
    paths = AppPaths(srcPath)
    settings = tmp_path / 'Settings'
    settings.mkdir()
    for name in layeredFiles:
        shutil.copy2(paths.settingsDir / name, settings / name)

    def run(active=True, bundledDir=paths.settingPacksDir):
        syncSettings(paths.settingsDir, settings, tmp_path / 'packs', None, '1.3.0',
                     bundledDir=bundledDir if active else None)
        return {name: readYaml(settings / name) for name in layeredFiles}
    run.settings, run.source = settings, paths.settingsDir
    return run


#The distributed files
#---------------------
def testTheItemsOfIngestionsAreOnlyInTheDefaultPack(srcPath):
    paths = AppPaths(srcPath)
    for name in layeredFiles:
        assert 'ingestion' not in (paths.settingsDir / name).read_text(encoding='utf-8').lower()
    pack = paths.settingPacksDir / defaultPackName
    assert [item.name for item in paths.settingPacksDir.iterdir()] == [defaultPackName]
    assert list(readYaml(pack / assistants)) == packAssistants
    assert 'Ingestions' in readYaml(pack / templates) and 'ingestion_year' in readYaml(pack / words)['levelOne']
    assert readYaml(paths.settingsDir / 'config_session.yaml')['prede_dsn'] == ''


#With and without it
#-------------------
def testANewUserHasTheDefaultItems(start):
    files = start()
    assert set(packAssistants) <= set(files[assistants])
    assert 'Ingestions' in files[templates]
    assert 'ingestion_year' in files[words]['levelOne'] and 'CREATE TABLE' in files[words]['levelOne']
    state = readInherited(start.settings)
    assert state['date-columns'] == ['ingestion_year', 'ingestion_month', 'ingestion_day']
    #It is of LUCK, not of an organization: the About window names nobody
    assert state['pack'] == ''


def testTurnedOffOnlyWhatTheUserChangedStays(start):
    files = start()
    files[assistants]['Count by ingestion'] = 'MINE'
    (start.settings / assistants).write_text(yaml.safe_dump(files[assistants], sort_keys=False), encoding='utf-8')
    files = start(active=False)
    assert files[assistants] == {**readYaml(start.source / assistants), 'Count by ingestion': 'MINE'}
    assert files[templates] == readYaml(start.source / templates)
    assert files[words] == readYaml(start.source / words)
    #And it can come back
    files = start()
    assert files[assistants]['Count by ingestion'] == 'MINE' and 'Ingestions' in files[templates]


def testAnItemRemovedByTheUserStaysRemoved(start):
    files = start()
    del files[templates]['Ingestions']
    (start.settings / templates).write_text(yaml.safe_dump(files[templates], sort_keys=False), encoding='utf-8')
    assert 'Ingestions' not in start()[templates]


def testADistributionWithoutThePackWorks(start, tmp_path):
    assert start(bundledDir=tmp_path / 'missing')[assistants] == readYaml(start.source / assistants)


#The menu of the real window
#---------------------------
@pytest.fixture
def answers(monkeypatch):
    """The message boxes: their texts are recorded and they answer No."""
    shown = []

    def answer(box):
        shown.append(box.text())
        return QMessageBox.StandardButton.No
    monkeypatch.setattr(window_methods.QMessageBox, 'exec', answer)
    return shown


@pytest.fixture
def policy(monkeypatch, tmp_path):
    path = tmp_path / 'policy.yaml'
    monkeypatch.setattr('MyPackages.AdminPolicy.policyFilePath', lambda: path)
    return path


@pytest.fixture
def openWindow(qtbot, srcPath, userDataDir, connectCalls):
    windows = []

    def build():
        windows.append(MainWindow(srcPath, userDataDir))
        qtbot.waitUntil(lambda: bool(connectCalls) and windows[-1].asyncConnMan.isFinished(), timeout=5000)
        return windows[-1]
    yield build
    for window in windows:
        window.close()


def testTheUserTurnsItOffFromTheMenu(openWindow, policy, userDataDir, answers, monkeypatch):
    window = openWindow()
    action = window.actionDefaultPack
    assert action.text() == 'Default assistants and templates' and action.isChecked() and action.isEnabled()
    assert action in window.menuSettings.actions()

    action.trigger()

    assert answers == [window.i18nNes('packs-msg', 'default-off')]
    assert readYaml(userDataDir / 'Settings' / 'config_app.yaml')['default-pack'] is False
    restarts = []
    monkeypatch.setattr(window, 'restartApp', lambda: restarts.append(True))
    monkeypatch.setattr(window_methods.QMessageBox, 'exec', lambda box: QMessageBox.StandardButton.Yes)
    action.trigger()
    assert restarts == [True] and window.cfg_app.index['default-pack'] is True


def testAChangeThatCannotBeSavedIsUndoneAndSaid(openWindow, policy, answers, monkeypatch):
    window = openWindow()
    monkeypatch.setattr(window_methods, 'saveAppSetting', lambda *args: False)
    window.actionDefaultPack.trigger()
    assert answers == [window.i18nNes('packs-msg', 'failed')] and window.actionDefaultPack.isChecked()


def testTheAdministratorCanFixIt(openWindow, policy):
    policy.write_text('locked:\n  default-pack: false\n', encoding='utf-8')
    action = openWindow().actionDefaultPack
    assert not action.isChecked() and not action.isEnabled()


def testWithoutThePackInTheDistributionThereIsNoOption(openWindow, policy, monkeypatch):
    monkeypatch.setattr(window_methods, 'hasDefaultPack', lambda folder: False)
    assert not openWindow().actionDefaultPack.isVisible()
