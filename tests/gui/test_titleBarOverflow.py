# SPDX-License-Identifier: GPL-3.0-or-later
"""The menus of the title bar in a narrow window.

Each menu of the title bar is shown whole or not at all: when the window is too narrow for
every menu, the menus that do not fit leave the bar from the right, and the overflow button
(``bt_overflow``), shown after the last visible menu, holds them as submenus. A hidden menu
keeps its ``Alt`` shortcut, which opens its menu below the overflow button. The real
MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import pytest
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from test_titleBarState import windowOf

#The names of the menus in Spanish, longer than in English
spanishNames = {'file': 'Archivo', 'edit': 'Editar', 'select': 'Seleccionar', 'view': 'Vista', 'go': 'Ir',
                'sql': 'SQL', 'settings': 'Configuración', 'help': 'Ayuda'}


def resized(window, width):
    """The window with the given width, laid out."""
    window.resize(width, 600)
    QApplication.processEvents()
    return window.fm_title


def useSpanishNames(titleBar):
    """Gives the menu buttons their Spanish names, as LUCK in Spanish does."""
    for name, button in titleBar.overflowCandidates:
        shortcut = button.shortcut()
        button.setText(spanishNames[name])
        button.setShortcut(shortcut)
    titleBar.fitMenus()


def hiddenNames(titleBar):
    """The names of the menus in the overflow button."""
    return [name for name, button in titleBar.overflowCandidates if button.isHidden()]


def testAWideWindowShowsEveryMenu(mainWindow):
    titleBar = resized(windowOf('main', mainWindow), 1400)
    useSpanishNames(titleBar)
    assert [name for name, button in titleBar.overflowCandidates] == list(spanishNames)
    assert hiddenNames(titleBar) == []
    assert titleBar.bt_overflow.isHidden()
    assert titleBar.bt_ai.isHidden()        #the menu of the AI stays hidden until it exists


@pytest.mark.parametrize('spanish', [False, True])
def testANarrowWindowHidesTheMenusThatDoNotFitFromTheRight(mainWindow, spanish):
    window = windowOf('main', mainWindow)
    titleBar = resized(window, 1400)
    if spanish:
        useSpanishNames(titleBar)
    for width in (1100, 960, 900, 840):
        titleBar = resized(window, width)
        hidden = hiddenNames(titleBar)
        names = [name for name, button in titleBar.overflowCandidates]
        #The hidden menus are the last ones, in their order
        assert hidden == names[len(names) - len(hidden):]
        assert titleBar.bt_overflow.isHidden() == (not hidden)
        #No visible menu is narrower than its name
        for name, button in titleBar.overflowCandidates:
            if not button.isHidden():
                assert button.width() >= button.sizeHint().width(), (width, name)
        if not titleBar.bt_overflow.isHidden():
            assert titleBar.bt_overflow.width() >= titleBar.bt_overflow.sizeHint().width()
    if spanish:
        assert hiddenNames(titleBar)        #at 840 px the Spanish names do not fit
    #The bar is whole again when the window grows
    titleBar = resized(window, 1400)
    assert hiddenNames(titleBar) == []
    assert titleBar.bt_overflow.isHidden()


def testTheOverflowButtonHoldsTheHiddenMenus(mainWindow):
    window = windowOf('main', mainWindow)
    titleBar = resized(window, 1400)
    useSpanishNames(titleBar)
    titleBar = resized(window, 840)
    hidden = hiddenNames(titleBar)
    assert hidden
    menu = titleBar.overflowMenu()
    actions = menu.actions()
    assert [action.text() for action in actions] == [spanishNames[name] for name in hidden]
    assert [action.menu() for action in actions] == [titleBar.overflowMenus[name] for name in hidden]
    assert titleBar.overflowMenus['help'] is window.menuHelp
    menu.deleteLater()


def testAHiddenMenuKeepsItsShortcutAndOpensBelowTheOverflowButton(mainWindow, monkeypatch):
    window = windowOf('main', mainWindow)
    titleBar = resized(window, 1400)
    useSpanishNames(titleBar)
    helpShortcut = titleBar.overflowShortcuts['help']
    #Visible: the button has the shortcut; the action of the bar would make it ambiguous
    assert not helpShortcut.isEnabled()
    assert helpShortcut.shortcut() == titleBar.bt_help.shortcut()
    titleBar = resized(window, 840)
    assert titleBar.bt_help.isHidden()
    assert helpShortcut.isEnabled()
    assert not helpShortcut.shortcut().isEmpty()
    opened = []
    monkeypatch.setattr(window.menuHelp, 'exec', lambda position: opened.append(position))
    helpShortcut.trigger()
    overflow = titleBar.bt_overflow
    assert opened == [overflow.mapToGlobal(overflow.rect().bottomLeft())]
    #A visible menu opens below its own button
    monkeypatch.setattr(window.menuFile, 'exec', lambda position: opened.append(position))
    titleBar.bt_file.click()
    assert opened[-1] == titleBar.bt_file.mapToGlobal(titleBar.bt_file.rect().bottomLeft())


@pytest.mark.parametrize('kind', ['unlinked', 'copy'])
def testTheWindowsWithoutMenusHaveNoOverflowButton(mainWindow, kind):
    window = windowOf(kind, mainWindow)
    titleBar = resized(window, 600)
    assert titleBar.bt_overflow is None
    assert titleBar.overflowCandidates == []
    window.close()
