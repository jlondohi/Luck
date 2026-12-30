# SPDX-License-Identifier: GPL-3.0-or-later
"""Changing the language of LUCK without restarting it.

The real main window is built as in ``test_MainWindow.py`` (temporary user folder, mocked
driver manager). After a change of language no text of the former language is left in the
windows: every text of a widget is compared with both language files.
"""
import logging

import polars as pl
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QComboBox, QTabWidget, QWidget

from MyPackages.MyTitleBar import menuMnemonic
from MyPackages.MyTreeView import treeAssistants
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import create_menus, window_methods
from MyPackages.utils.window_methods import languageTextMap, textLeaves
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401 (fixtures)


def languageTexts(srcPath, language):
    return YamlHandler(str(srcPath / 'resources' / 'i18n' / f'{language}.yaml')).index


def shownTexts():
    """Every text of the windows: of the widgets, their actions, tabs, lists and headers."""
    found = []

    def add(value):
        if isinstance(value, str) and value.strip():
            found.append(value)

    for window in QApplication.topLevelWidgets():
        for obj in [window] + window.findChildren(QWidget) + window.findChildren(QAction):
            for name in ('text', 'toolTip', 'windowTitle', 'placeholderText', 'statusTip', 'title'):
                getter = getattr(obj, name, None)
                if callable(getter):
                    try:
                        add(getter())
                    except TypeError:
                        pass
            if isinstance(obj, QTabWidget):
                for index in range(obj.count()):
                    add(obj.tabText(index))
                    add(obj.tabToolTip(index))
            if isinstance(obj, QComboBox):
                for index in range(obj.count()):
                    add(obj.itemText(index))
            if isinstance(obj, QAbstractItemView) and QAbstractItemView.model(obj) is not None:
                model = QAbstractItemView.model(obj)
                for column in range(model.columnCount()):
                    add(model.headerData(column, Qt.Orientation.Horizontal))
    return found


def leftovers(srcPath, former, current, before=()):
    """
    The texts shown that only the former language has, except the ones in `before`: shown
    before any change (a fixed text of a designer file that happens to be one of them).
    """
    currentTexts = {text for _, text in textLeaves(languageTexts(srcPath, current))}
    formerTexts = {text for _, text in textLeaves(languageTexts(srcPath, former))} - currentTexts
    return sorted({text for text in shownTexts() if text in formerTexts} - set(before))


def statusFrame(status):
    """The tasks of an execution, with the internal columns, as the executor reports them."""
    return pl.DataFrame({'status': status, 'query': ['SELECT 1'] * len(status), 'params': [''] * len(status),
                         'shape': [''] * len(status), 'time': [''] * len(status),
                         'resources': [''] * len(status), 'error': ['boom' if s != 'Executed' else '' for s in status],
                         'cls': [''] * len(status), 'saveAs': [False] * len(status)})


@pytest.fixture
def noRestart(monkeypatch, mainWindow):
    """Fails the test if LUCK tries to restart."""
    def restart(*args, **kwargs):
        raise AssertionError('LUCK restarted')
    monkeypatch.setattr(mainWindow, 'restartApp', restart)
    return mainWindow


@pytest.fixture
def spanishWindow(qtbot, srcPath, userDataDir, connectCalls):
    """The main window of a session in Spanish."""
    from MyPackages.MainWindow import MainWindow

    session = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
    session.index['language'] = 'es-CO'
    assert session.save()
    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    yield window
    if window.isVisible():
        type(window).close(window)


def testATextTranslatedInTwoWaysIsLeftToItsKeys():
    old = {'header': {'select': 'Selection'}, 'select': {'all': 'Selection'}, 'file': {'new': 'New', 'id': 'ID'}}
    new = {'header': {'select': 'Selección'}, 'select': {'all': 'Seleccionar'}, 'file': {'new': 'Nuevo', 'id': 'ID'}}
    #Only the texts that change, and only the ones with one translation
    assert languageTextMap(old, new) == {'New': 'Nuevo'}


def testChangingTheLanguageWritesEveryTextAgainAndKeepsTheTabs(noRestart, srcPath):
    window = noRestart
    window.reportData(statusFrame(['Executed', 'Failed']), next(iter(window.tabInfo)), 'status')
    tabs = [window.tabWidget.tabText(index) for index in range(window.tabWidget.count())]
    tabInfo = dict(window.tabInfo)
    seen = []
    window.languageChanged.connect(lambda: seen.append(window.lgg))
    before = shownTexts()

    window.changeLanguage('es-CO')

    assert seen == ['es-CO'] and window.lgg == 'es-CO'
    assert window.i18nNes('file', 'new') == languageTexts(srcPath, 'es-CO')['file']['new']
    assert leftovers(srcPath, 'en-US', 'es-CO', before) == []
    #The tabs and their data are the same objects: nothing was built again
    assert window.tabWidget.tabText(0) == languageTexts(srcPath, 'es-CO')['tab-eco']['eco']
    assert [window.tabWidget.tabText(index) for index in range(1, window.tabWidget.count())] == tabs[1:]
    assert all(window.tabInfo[name] is data for name, data in tabInfo.items())

    window.changeLanguage('en-US')

    assert leftovers(srcPath, 'es-CO', 'en-US', before) == []
    assert seen == ['es-CO', 'en-US']


def testTheMenusOfTheTitleBarTakeTheLetterOfTheNewLanguage(noRestart, srcPath):
    window = noRestart
    window.changeLanguage('es-CO')
    texts = languageTexts(srcPath, 'es-CO')
    button = window.fm_title.bt_file
    assert button.text() == menuMnemonic(texts['header']['file'], texts['header-keys']['file'])
    assert button.toolTip().startswith(texts['header']['file'])
    assert button.shortcut().toString() == f"Alt+{texts['header-keys']['file'].upper()}"


def testTheStatusTableIsShownInTheNewLanguage(noRestart, srcPath):
    window = noRestart
    tabName = next(iter(window.tabInfo))
    window.reportData(statusFrame(['Executed', 'Failed']), tabName, 'status')
    window.changeLanguage('es-CO')
    texts = languageTexts(srcPath, 'es-CO')['execution']
    table = window.tabInfo[tabName]['result']
    shown = table.model.ResultDF
    assert texts['header']['status'] in shown.columns and 'Status' not in shown.columns
    assert shown[texts['header']['status']].to_list() == [texts['status']['executed'], texts['status']['failed']]
    #The colors of the states are found by their new texts
    assert set(table.delegate.statusBrushes) == {texts['status'][key] for key in ('executed', 'running', 'failed')}
    #An execution started before the change reports its states in the former language
    window.reportData(statusFrame(['Executed']), tabName, 'status')
    assert table.model.ResultDF[texts['header']['status']].to_list() == [texts['status']['executed']]


def testTheNamesOfTheUserAreNotTranslated(noRestart, srcPath):
    window = noRestart
    #An assistant named as a text of LUCK that changes in Spanish
    name = languageTexts(srcPath, 'en-US')['file']['close']
    window.list_assist.index[name] = 'SELECT 1'
    create_menus.fillAssistantMenus(window)
    assert name in window_methods.userNames(window)
    window.changeLanguage('es-CO')
    assert name in [action.text() for action in window.menuAssistant.actions()]
    #The assistants of the tree of the Ecosystem tab are found by their names
    textMap = languageTextMap(languageTexts(srcPath, 'en-US'), languageTexts(srcPath, 'es-CO'))
    assert not set(treeAssistants) & set(textMap)


def testTheSameLanguageOrAFileThatCannotBeReadChangesNothing(noRestart, monkeypatch, caplog):
    window = noRestart
    seen = []
    window.languageChanged.connect(lambda: seen.append(True))
    window.changeLanguage('en-US')
    with caplog.at_level(logging.ERROR):
        window.changeLanguage('xx-XX')
    assert seen == [] and window.lgg == 'en-US'
    assert 'could not be read' in caplog.text
    assert window.i18nNes('file', 'new') == 'New'


def testASessionInSpanishChangesToEnglishWithNothingLeftInSpanish(spanishWindow, srcPath, monkeypatch):
    window = spanishWindow
    monkeypatch.setattr(window, 'restartApp', lambda *args, **kwargs: pytest.fail('LUCK restarted'))
    assert window.lgg == 'es-CO'
    before = shownTexts()

    window.changeLanguage('en-US')

    assert leftovers(srcPath, 'es-CO', 'en-US', before) == []
    #The texts that two keys share in Spanish took the one of their own key
    assert window.actionSaveAs.text() == languageTexts(srcPath, 'en-US')['file']['save-as']
    assert window.actionKeepAwake.text() == languageTexts(srcPath, 'en-US')['settings']['keep-awake']
