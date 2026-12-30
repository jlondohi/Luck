# SPDX-License-Identifier: GPL-3.0-or-later
"""The saved session is never lost in silence.

The scripts that were never saved to a file live only in the session. A session that LUCK
cannot use (damaged, or of another version) is copied before the next save replaces it, a tab
without some of its data does not stop the start, and LUCK asks before it closes when the
session could not be saved. The window is the real one, with simulated connections.
"""
import json

import pytest
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import userDataDir  # noqa: F401  (fixture)
from test_dsnPerTab import closeWindow, driver, keptConnections, openWindow, window  # noqa: F401  (fixtures)

otherVersion = '{"format": 1, "version": "9.9.0", "tabs": [{"text_editor": "my work"}]}'
damaged = '{"format": 1, "tabs": [{"text_editor": "my work"'
notAText = '{"format": 1, "version": "1.2.0", "tabs": [{"text_editor": ["my work"]}]}'


@pytest.fixture
def sessionsDir(userDataDir):
    folder = userDataDir / 'Sessions'
    folder.mkdir(exist_ok=True)
    return folder


@pytest.fixture
def answer(monkeypatch):
    """The answer of every message box, and the texts shown."""
    state = {'button': QMessageBox.StandardButton.No, 'texts': []}

    def show(box):
        state['texts'].append(box.text())
        return state['button']

    monkeypatch.setattr(QMessageBox, 'exec', show)
    return state


@pytest.mark.parametrize('content', [otherVersion, damaged, notAText])
def testASessionThatCannotBeUsedIsKept(qtbot, srcPath, userDataDir, driver, sessionsDir, content):
    (sessionsDir / 'session.json').write_text(content, encoding='utf-8')

    window = openWindow(qtbot, srcPath, userDataDir)
    window.autosaveSession()

    kept = window.actualSession.unusableSession
    assert kept.parent == sessionsDir and kept.read_text(encoding='utf-8') == content
    assert 'my work' not in (sessionsDir / 'session.json').read_text(encoding='utf-8')
    closeWindow(window)


def testItsBackupCopyIsKeptToo(qtbot, srcPath, userDataDir, driver, sessionsDir, tmp_path):
    from MyPackages.SessionHandler import backupFileName, backupSetting
    from MyPackages.YamlHandler import YamlHandler
    settings = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml'))
    settings.index[backupSetting] = str(tmp_path)
    assert settings.save()
    (tmp_path / backupFileName).write_text('the good copy', encoding='utf-8')
    (sessionsDir / 'session.json').write_text(damaged, encoding='utf-8')

    window = openWindow(qtbot, srcPath, userDataDir)

    [backup] = sessionsDir.glob('session-unusable-*-backup.json')
    assert backup.read_text(encoding='utf-8') == 'the good copy'
    closeWindow(window)


def testAUsableSessionIsNotCopied(window, sessionsDir):
    assert window.actualSession.unusableSession is None
    assert not list(sessionsDir.glob('session-unusable-*'))


@pytest.mark.parametrize('tab, text', [({}, ''), ({'text_editor': 'SELECT 1'}, 'SELECT 1')])
def testATabWithoutSomeOfItsDataIsRestored(qtbot, srcPath, userDataDir, driver, sessionsDir, tab, text):
    content = {'format': 1, 'version': '1.2.0', 'tabs': [tab]}
    (sessionsDir / 'session.json').write_text(json.dumps(content), encoding='utf-8')

    window = openWindow(qtbot, srcPath, userDataDir)

    [data] = window.tabInfo.values()
    assert data['text_editor'].toPlainText() == text
    closeWindow(window)


def failToWrite(*args):
    raise OSError(28, 'No space left on device')


def testLuckAsksBeforeClosingWithoutTheSession(window, answer, monkeypatch):
    monkeypatch.setattr(window.actualSession, 'writeAtomically', failToWrite)
    window.current_etlEditor.setPlainText('SELECT 1')

    assert type(window).close(window) is False
    assert answer['texts'] == [window.i18nNes('close-app', 'session-not-saved')]
    assert not getattr(window, 'windowClosing', False)      #LUCK goes on working

    answer['button'] = QMessageBox.StandardButton.Yes
    assert type(window).close(window) is True


def testLuckClosesWithoutAskingWhenTheSessionIsSaved(window, answer):
    window.current_etlEditor.setPlainText('SELECT 1')

    assert type(window).close(window) is True
    assert answer['texts'] == []


def testACharacterThatCannotBeStoredDoesNotStopTheSave(window, sessionsDir):
    window.current_etlEditor.setPlainText('SELECT 1 \ud83d')

    assert window.actualSession.saveSession(window.tabInfo) is True
    assert 'SELECT 1 ?' in (sessionsDir / 'session.json').read_text(encoding='utf-8')
