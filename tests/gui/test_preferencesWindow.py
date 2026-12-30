# SPDX-License-Identifier: GPL-3.0-or-later
"""Exporting and importing the preferences from the menu of the window."""
import pytest
import yaml
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from MyPackages.MyTreeView import MyTreeView
from MyPackages.core.settingPacks import onlyReads
from MyPackages.utils import preferences_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def dialogs(monkeypatch):
    """The message boxes: their texts are kept, and the button with the text `answer` is pressed."""
    class Dialogs(list):
        answer = ''
    shown = Dialogs()

    def execute(box):
        shown.append((box.text(), box.informativeText(), box.detailedText()))
        [chosen] = [button for button in box.buttons() if button.text() == shown.answer] or [None]
        box.clickedButton = lambda: chosen
        return 0
    monkeypatch.setattr(QMessageBox, 'exec', execute)
    return shown


def addAssistant(window, name='Mine', text='SELECT 1'):
    window.list_assist.index[name] = text
    assert window.list_assist.save()


@pytest.fixture
def exported(mainWindow, dialogs, monkeypatch, tmp_path):
    """The file exported by a user with one assistant."""
    path = tmp_path / 'mine.yaml'
    monkeypatch.setattr(preferences_methods, 'askSaveFileName', lambda *args: (str(path), ''))
    addAssistant(mainWindow)
    mainWindow.actionExportPreferences.trigger()
    assert dialogs.pop()[0].startswith('Your preferences are in mine.yaml')
    del mainWindow.list_assist.index['Mine']
    assert mainWindow.list_assist.save()
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *args: (str(path), ''))
    return path


def testWithoutChangesNoFileIsAsked(mainWindow, dialogs, monkeypatch):
    monkeypatch.setattr(preferences_methods, 'askSaveFileName', lambda *args: pytest.fail('asked'))
    mainWindow.actionExportPreferences.trigger()
    assert dialogs[0][0] == mainWindow.i18nNes('preferences', 'nothing')


def testAFileThatCannotBeWrittenIsSaid(mainWindow, dialogs, monkeypatch, tmp_path):
    monkeypatch.setattr(preferences_methods, 'askSaveFileName', lambda *args: (str(tmp_path / 'missing' / 'x.yaml'), ''))
    addAssistant(mainWindow)
    mainWindow.actionExportPreferences.trigger()
    assert dialogs[0][0] == mainWindow.i18nNes('preferences', 'export-failed')


@pytest.mark.parametrize('answer', ['Complete', 'Replace', 'Cancel'])
def testTheUserSeesTheFileAndChoosesHowToImportIt(mainWindow, dialogs, monkeypatch, exported, userDataDir, answer):
    starts = []
    monkeypatch.setattr(mainWindow, 'restartApp', lambda beforeStart: (beforeStart(), starts.append(True)))
    dialogs.answer = answer
    mainWindow.actionImportPreferences.trigger()

    text, summary, details = dialogs[0]
    assert summary == 'Assistants: 1' and 'Mine: SELECT 1' in details
    saved = yaml.safe_load((userDataDir / 'Settings' / 'config_assistant.yaml').read_text(encoding='utf-8'))
    assert ('Mine' in saved, len(starts)) == ((False, 0) if answer == 'Cancel' else (True, 1))


def testAWrongFileChangesNothingAndIsSaid(mainWindow, dialogs, monkeypatch, exported):
    monkeypatch.setattr(mainWindow, 'restartApp', lambda **options: pytest.fail('restarted'))
    exported.write_text('a: 1', encoding='utf-8')
    mainWindow.actionImportPreferences.trigger()
    assert dialogs[0][0] == mainWindow.i18nNes('preferences', 'problem-other')


def testTheTreeOnlyRunsAnAssistantThatReads(mainWindow):
    """An imported file could give another query to an assistant that the tree runs at once."""
    assert [onlyReads(text) for text in ('SELECT 1;', 'describe t', 'DROP TABLE t', 'SELECT 1; DROP TABLE t', '', None)] == [
        True, True, False, False, False, False]
    [tree] = mainWindow.findChildren(MyTreeView)
    mainWindow.list_assist.index['Count'] = 'TRUNCATE TABLE {table}'
    tree.fillAssistMenu('sales.orders')
    assert 'Count' not in [action.text() for action in tree.menuAssist.actions()]
    assert 'Describe' in [action.text() for action in tree.menuAssist.actions()]
