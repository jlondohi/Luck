# SPDX-License-Identifier: GPL-3.0-or-later
"""Context menu of the parameter manager.

``MyParamsManager`` is built from a context with the texts of the bundled languages,
without a window: it emits what the window must do. Pasting JSON that is not an object is
ignored like text that is not JSON, and the menu shows "Save" next to "Save as".
"""
import json
from pathlib import Path
from types import SimpleNamespace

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
def manager(qtbot):
    """A parameter bar built from a context, in a plain widget, showing one parameter."""
    texts = loadTexts('en-US')
    context = SimpleNamespace(
        i18nNes=lambda *keys: texts[keys[0]] if len(keys) == 1 else texts[keys[0]][keys[1]],
        cfg_app=FakeConfig({}))
    holder = QWidget()
    qtbot.addWidget(holder)
    manager = MyParamsManager(context, holder)
    manager.params = {'{year}': '2024'}
    manager.emitted = []
    manager.paramsChanged.connect(lambda params: manager.emitted.append(('paramsChanged', params)))
    manager.saveRequested.connect(lambda mode: manager.emitted.append(('saveRequested', mode)))
    manager.openRequested.connect(lambda: manager.emitted.append(('openRequested',)))
    yield manager
    holder.deleteLater()


def paste(text: str, manager):
    QApplication.clipboard().setText(text)
    manager.actionPaste()


@pytest.mark.parametrize('text', ['[1, 2]', '5', '"text"', 'null', 'true', 'not json'])
def testPastingSomethingOtherThanAJsonObjectChangesNothing(text, manager):
    paste(text, manager)
    assert manager.params == {'{year}': '2024'}
    assert manager.emitted == []


def testPastingAJsonObjectAddsItsParameters(manager):
    paste(json.dumps({'{month}': '05', '{year}': '2025'}), manager)
    assert manager.emitted == [('paramsChanged', {'{year}': '2025', '{month}': '05'})]
    #The bar changes nothing by itself: the window stores and draws the new parameters
    assert manager.params == {'{year}': '2024'}


def testCopyingPutsTheParametersOfTheBarInTheClipboard(manager):
    manager.actionCopy()
    assert json.loads(QApplication.clipboard().text()) == {'{year}': '2024'}


def testDeletingAllEmptiesTheValuesAndTheMemory(manager):
    manager.parameterBag['{year}'] = '2024'
    manager.actionDelAll()
    assert manager.emitted == [('paramsChanged', {'{year}': ''})]
    assert not manager.parameterBag


def testTheMenuShowsSaveAndSaveAs(manager):
    names = loadTexts('en-US')['tab-paramsManager']
    actions = [action for action in manager.contextMenu.actions() if not action.isSeparator()]
    texts = [action.text() for action in actions]
    assert texts == [names[key] for key in ('copy', 'paste', 'del-all', 'del-bag', 'open', 'save', 'save-ass')]

    actions[texts.index(names['save'])].trigger()
    actions[texts.index(names['save-ass'])].trigger()
    actions[texts.index(names['open'])].trigger()
    assert manager.emitted == [('saveRequested', 'save'), ('saveRequested', 'saveAs'), ('openRequested',)]


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testSaveAndSaveAsHaveDifferentTexts(language):
    names = loadTexts(language)['tab-paramsManager']
    assert names['save'] != names['save-ass']
