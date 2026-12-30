# SPDX-License-Identifier: GPL-3.0-or-later
"""Every action and submenu of the main menus can be given a keyboard shortcut.

The shortcut file has a key, empty by default, for each one. The keys written here, in the
settings of the temporary user folder, are applied as a change of the file is (``setShortcuts``
runs again), and each one is pressed in the real window. The slots of the actions are replaced
by a spy, so no action does its work (restoring the settings, opening a dialog).
"""
import re
from pathlib import Path

import pytest
from PyQt6.QtGui import QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QMenu

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.YamlHandler import YamlHandler

srcDir = Path(__file__).resolve().parents[2] / 'src'
menusCode = (srcDir / 'MyPackages' / 'utils' / 'create_menus.py').read_text(encoding='utf-8')
shortcutsCode = (srcDir / 'MyPackages' / 'utils' / 'set_shortcuts.py').read_text(encoding='utf-8')

#The menus of the title bar, opened with Alt and their letter (header of the shortcut file)
titleBarMenus = {'menuFile', 'menuEdit', 'menuSelect', 'menuView', 'menuGo', 'menuSQL', 'menuSettings',
                 'menuAI', 'menuHelp'}
#Submenus reached otherwise: the fonts through the Font submenu, the assistants and the
##templates through their own actions (F8 and F7)
submenusWithoutKey = {'menuFontEditor', 'menuFontResult', 'menuAssistant', 'menuTemplates'}

#The actions given a key by this change, and the run actions whose key had no effect
actionKeys = {
    'actionDefaultPack': ('sql', 'packs'),
    'actionBackupChoose': ('file', 'backup-choose'),
    'actionBackupStop': ('file', 'backup-stop'),
    'actionBackupRestore': ('file', 'backup-restore'),
    'actionUppercase': ('edit', 'uppercase'),
    'actionAbandonRun': ('sql', 'abandon-run'),
    'actionRunSelected': ('sql', 'run-selected'),
    'actionRunAbove': ('sql', 'run-above'),
    'actionRunBelow': ('sql', 'run-below'),
    'actionQueryResults': ('sql', 'query-results'),
    'actionQueryPlan': ('sql', 'query-plan'),
    'actionAnalyze': ('ai', 'analyze-query1'),
    'actionLintAnalyze': ('ai', 'analyze-query2'),
    'actionKeepAwake': ('settings', 'keep-awake'),
    'actionMoonChase': ('settings', 'moon-chase'),
    'actionOpenWith': ('settings', 'open-with'),
    'actionHighContrast': ('settings', 'high-contrast'),
    'actionRestoreDefaults': ('settings', 'restore-defaults'),
    'actionExportPreferences': ('settings', 'export-preferences'),
    'actionImportPreferences': ('settings', 'import-preferences'),
}
submenuKeys = {
    'menuSessionBackup': ('file', 'session-backup'),
    'menuLanguage': ('view', 'language'),
    'menuEditSettings': ('settings', 'edit'),
    'menuOrganizationPack': ('settings', 'organization-pack'),
}
#Keys that LUCK and the editor do not use
freeKeys = [f'Ctrl+Alt+Shift+F{number}' for number in range(1, 13)] + \
           [f'Ctrl+Alt+Shift+{letter}' for letter in 'BCDEFGHJK']


def shortcutSettings():
    return YamlHandler(str(srcDir / 'resources' / 'settings' / 'config_shortcut.yaml')).index


def testEveryActionOfTheMenusLooksUpItsKey():
    actions = set(re.findall(r'self\.(action\w+)\s*=\s*QAction\(', menusCode))
    withKey = set(re.findall(r'self\.(action\w+)\.setShortcut\(', shortcutsCode))

    assert actions and actions <= withKey, sorted(actions - withKey)


def testEverySubmenuOfTheMenusLooksUpItsKey():
    menus = set(re.findall(r'self\.(menu\w+)\s*=\s*QMenu\(', menusCode))
    withKey = set(re.findall(r"setPointerShortcut\(self, '[\w-]+', self\.shc\('[\w-]+', '[\w-]+'\), "
                             r"lambda: self\.(menu\w+)\)", shortcutsCode))

    assert menus - titleBarMenus - submenusWithoutKey == withKey


def testEveryKeyLookedUpIsInTheShortcutFile():
    settings = shortcutSettings()
    lookedUp = re.findall(r"self\.shc\('([\w-]+)', '([\w/-]+)'\)", shortcutsCode)

    assert lookedUp
    for section, key in lookedUp:
        assert key in (settings.get(section) or {}), (section, key)


def testTheNewKeysAreEmptyByDefault():
    settings = shortcutSettings()
    newKeys = [value for name, value in {**actionKeys, **submenuKeys}.items()
               if name not in ('actionRunSelected', 'actionRunAbove', 'actionRunBelow')]

    for section, key in newKeys:
        assert settings[section][key] is None, (section, key)


def writeKeys(window, keys):
    """Write the keys in the shortcut settings and apply them, as after saving the file."""
    for (section, key), value in keys.items():
        window.cfg_shortcut.index.setdefault(section, {})[key] = value
    window.setShortcuts()


def testAKeyWrittenForEachActionTriggersIt(mainWindow, qtbot):
    keys = dict(zip(actionKeys.values(), freeKeys))
    writeKeys(mainWindow, keys)
    triggered = []
    for name in actionKeys:
        action = getattr(mainWindow, name)
        action.triggered.disconnect()
        action.triggered.connect(lambda checked=False, name=name: triggered.append(name))
        #Shown and enabled as when a query runs and the policy offers the option
        action.setVisible(True)
        action.setEnabled(True)
    mainWindow.activateWindow()
    editor = mainWindow.current_etlEditor
    editor.setFocus()

    for name, key in zip(actionKeys, freeKeys):
        assert getattr(mainWindow, name).shortcut() == QKeySequence(key), name
        sequence = QKeySequence(key)[0]
        QTest.keyClick(editor, sequence.key(), sequence.keyboardModifiers())
        qtbot.waitUntil(lambda: name in triggered, timeout=10000)

    assert triggered == list(actionKeys)
    assert editor.toPlainText() == ''


def testAKeyWrittenForEachSubmenuOpensItAtThePointer(mainWindow, monkeypatch, qtbot):
    keys = dict(zip(submenuKeys.values(), freeKeys))
    writeKeys(mainWindow, keys)
    opened = []
    monkeypatch.setattr(QMenu, 'popup', lambda menu, *args: opened.append(menu))
    mainWindow.activateWindow()
    editor = mainWindow.current_etlEditor
    editor.setFocus()

    for name, key in zip(submenuKeys, freeKeys):
        sequence = QKeySequence(key)[0]
        QTest.keyClick(editor, sequence.key(), sequence.keyboardModifiers())
        qtbot.waitUntil(lambda: getattr(mainWindow, name) in opened, timeout=10000)

    assert opened == [getattr(mainWindow, name) for name in submenuKeys]


def testWritingTheKeysAgainDoesNotCreateShortcutsTwice(mainWindow):
    writeKeys(mainWindow, dict(zip(submenuKeys.values(), freeKeys)))
    shortcuts = dict(mainWindow.pointerShortcuts)

    writeKeys(mainWindow, dict(zip(submenuKeys.values(), reversed(freeKeys))))

    assert mainWindow.pointerShortcuts == shortcuts
    assert mainWindow.pointerShortcuts['language'].key() == QKeySequence(freeKeys[-2])
