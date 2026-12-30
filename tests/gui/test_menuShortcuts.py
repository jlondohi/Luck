# SPDX-License-Identifier: GPL-3.0-or-later
"""The menus of the title bar open with Alt and their letter, underlined in their name.

The letter of each menu is in ``header-keys`` of each language file; the shortcut file holds the
pattern (``Alt+{}``). The window is the real one, in English.
"""
import re
from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtTest import QTest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.MyTitleBar import menuButtons, menuMnemonic
from MyPackages.YamlHandler import YamlHandler

srcDir = Path(__file__).resolve().parents[2] / 'src'
languageFiles = ('en-US', 'es-CO')
#The menus shown in the title bar (the AI menu is hidden until its features exist)
shownMenus = [name for name, _ in menuButtons if name != 'ai']


def texts(language):
    return YamlHandler(str(srcDir / 'resources' / 'i18n' / f'{language}.yaml')).index


def otherAltLetters():
    """The letters of the other shortcuts with Alt and a letter, also the first key of a chord."""
    settings = YamlHandler(str(srcDir / 'resources' / 'settings' / 'config_shortcut.yaml')).index
    values = [value for section, items in settings.items() if section != 'header' and isinstance(items, dict)
              for value in items.values() if value]
    menusCode = (srcDir / 'MyPackages' / 'utils' / 'create_menus.py').read_text(encoding='utf-8')
    values += re.findall(r"'(Alt\+[A-Z]),", menusCode)
    return {match.group(1) for value in values if (match := re.fullmatch(r'Alt\+([A-Z])(?:,.*)?', value))}


@pytest.mark.parametrize('language', languageFiles)
def testEveryMenuHasItsOwnLetterInItsName(language):
    names = texts(language)
    letters = {name: names['header-keys'][name] for name, _ in menuButtons}

    assert len(set(letters.values())) == len(letters), letters
    for name, letter in letters.items():
        assert re.fullmatch('[A-Z]', letter), (name, letter)
        assert letter.lower() in names['header'][name].lower(), (name, letter)


@pytest.mark.parametrize('language', languageFiles)
def testNoMenuLetterIsTakenByAnotherAltShortcut(language):
    taken = otherAltLetters()

    assert {'A', 'P', 'Z'} <= taken
    assert not taken & set(texts(language)['header-keys'].values())


def testEveryMenuHasAPatternInTheShortcutFile():
    header = YamlHandler(str(srcDir / 'resources' / 'settings' / 'config_shortcut.yaml')).index['header']

    assert {name: header.get(name) for name, _ in menuButtons} == {name: 'Alt+{}' for name, _ in menuButtons}


@pytest.mark.parametrize('title, letter, expected', [
    ('File', 'F', '&File'),
    ('Settings', 'T', 'Se&ttings'),
    ('Configuración', 'G', 'Confi&guración'),
    ('SQL', 'Q', 'S&QL'),
    ('Ir', 'r', 'I&r'),
    ('A & B', 'B', 'A && &B'),
    ('Help', 'X', 'Help'),
    ('Help', '', 'Help'),
])
def testTheLetterIsMarkedInTheTitle(title, letter, expected):
    assert menuMnemonic(title, letter) == expected


def testTheButtonsShowTheirLetterAndShortcut(mainWindow):
    bar = mainWindow.fm_title
    letters = texts('en-US')['header-keys']

    for name, attribute in menuButtons:
        button = getattr(bar, attribute)
        title = mainWindow.i18nNes('header', name)
        assert button.text() == menuMnemonic(title, letters[name])
        assert button.shortcut() == QKeySequence(f'Alt+{letters[name]}')
        assert button.toolTip() == f'{title} (Alt+{letters[name]})'


@pytest.mark.parametrize('name', shownMenus)
def testAltAndTheLetterOpensTheMenu(mainWindow, monkeypatch, qtbot, name):
    menus = {'file': 'menuFile', 'edit': 'menuEdit', 'select': 'menuSelect', 'view': 'menuView', 'go': 'menuGo',
             'sql': 'menuSQL', 'settings': 'menuSettings', 'help': 'menuHelp'}
    opened = []
    menu = getattr(mainWindow, menus[name])
    monkeypatch.setattr(menu, 'exec', lambda *args: opened.append(name))
    mainWindow.activateWindow()
    editor = mainWindow.current_etlEditor
    editor.setFocus()
    letter = texts('en-US')['header-keys'][name]

    QTest.keyClick(editor, getattr(Qt.Key, f'Key_{letter}'), Qt.KeyboardModifier.AltModifier)

    qtbot.waitUntil(lambda: opened == [name], timeout=10000)
    assert editor.toPlainText() == ''


def testAnEmptyPatternGivesNoShortcutAndNoMark(mainWindow):
    bar = mainWindow.fm_title
    mainWindow.cfg_shortcut.index['header']['go'] = ''

    bar.updateShortcutTooltips()

    assert bar.bt_go.shortcut().isEmpty()
    assert bar.bt_go.text() == 'Go' and bar.bt_go.toolTip() == ''


def testAnotherPatternIsAppliedWithoutTheMark(mainWindow):
    bar = mainWindow.fm_title
    mainWindow.cfg_shortcut.index['header']['file'] = 'Ctrl+Alt+{}'

    bar.updateShortcutTooltips()

    assert bar.bt_file.shortcut() == QKeySequence('Ctrl+Alt+F')
    assert bar.bt_file.text() == 'File'
    assert bar.bt_file.toolTip() == 'File (Ctrl+Alt+F)'
