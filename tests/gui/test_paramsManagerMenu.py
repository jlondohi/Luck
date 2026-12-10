"""Context menu of the parameter manager (LUCK-024).

``MyParamsManager`` is built on a real widget that stands in for MainWindow, with the
texts of the bundled languages. Pasting JSON that is not an object is ignored like text
that is not JSON, and the menu shows "Save" next to "Save as".
"""
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import yaml
from PyQt6.QtWidgets import QApplication, QWidget

from MyPackages.MyParamsManager import MyParamsManager
from helpers.fakes import FakeConfig

i18nDir = Path(__file__).resolve().parents[2] / 'src' / 'resources' / 'i18n'


def loadTexts(language: str) -> dict:
    with open(i18nDir / f'{language}.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)


@pytest.fixture
def window(qtbot):
    """Widget standing in for MainWindow, with one tab and its parameters."""
    texts = loadTexts('en-US')
    window = QWidget()
    qtbot.addWidget(window)
    window.i18nNes = lambda *keys: texts[keys[0]] if len(keys) == 1 else texts[keys[0]][keys[1]]
    window.cfg_app = FakeConfig({})
    window.openFileP = MagicMock(name='openFileP')
    window.savingChangesP = MagicMock(name='savingChangesP')
    window.updatePManager = MagicMock(name='updatePManager')
    window.current_paramsEtl = {'{year}': '2024'}
    tab = MagicMock(name='tab')
    tab.objectName.return_value = 'tab1'
    window.tabWidget = MagicMock(name='tabWidget')
    window.tabWidget.currentWidget.return_value = tab
    window.tabInfo = {'tab1': {'dict_paramsEtl': window.current_paramsEtl}}
    return window


@pytest.fixture
def manager(window):
    return MyParamsManager(window)


def paste(text: str, manager):
    QApplication.clipboard().setText(text)
    manager.actionPaste()


@pytest.mark.parametrize('text', ['[1, 2]', '5', '"text"', 'null', 'true', 'not json'])
def testPastingSomethingOtherThanAJsonObjectChangesNothing(text, window, manager):
    paste(text, manager)
    assert window.current_paramsEtl == {'{year}': '2024'}
    assert window.tabInfo['tab1']['dict_paramsEtl'] == {'{year}': '2024'}
    window.updatePManager.assert_not_called()


def testPastingAJsonObjectAddsItsParameters(window, manager):
    paste(json.dumps({'{month}': '05', '{year}': '2025'}), manager)
    expected = {'{year}': '2025', '{month}': '05'}
    assert window.current_paramsEtl == expected
    assert window.tabInfo['tab1']['dict_paramsEtl'] == expected
    window.updatePManager.assert_called_once()


def testTheMenuShowsSaveAndSaveAs(window, manager):
    names = loadTexts('en-US')['tab-paramsManager']
    actions = [action for action in manager.contextMenu.actions() if not action.isSeparator()]
    texts = [action.text() for action in actions]
    assert texts == [names[key] for key in ('copy', 'paste', 'del-all', 'del-bag', 'open', 'save', 'save-ass')]

    actions[texts.index(names['save'])].trigger()
    window.savingChangesP.assert_called_once_with('', 'save', False)
    window.savingChangesP.reset_mock()
    actions[texts.index(names['save-ass'])].trigger()
    window.savingChangesP.assert_called_once_with('', 'saveAs', False)


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testSaveAndSaveAsHaveDifferentTexts(language):
    names = loadTexts(language)['tab-paramsManager']
    assert names['save'] != names['save-ass']
