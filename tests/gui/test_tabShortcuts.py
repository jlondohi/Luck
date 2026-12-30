# SPDX-License-Identifier: GPL-3.0-or-later
"""Ctrl+PgUp goes to the previous tab and Ctrl+PgDown to the next one.

The keys of config_shortcut.yaml look reversed: 'go.pt' (whose text is "Next tab") is
Ctrl+PgUp. But set_shortcuts.py gives the shortcut of 'pt' to actionNextTab, whose
text is the one of 'nt' ("Previous tab") and which calls goPreviousTab, and the other
way round. The two crossings cancel out, so the window follows the convention of
browsers and editors. These tests check what the user gets, in the real window, so a
change to only one of the crossings is caught.
"""
import pytest
from PyQt6.QtGui import QAction, QKeySequence

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def actionWithShortcut(window, key):
    actions = [action for action in window.findChildren(QAction) if action.shortcut() == QKeySequence(key)]
    assert len(actions) == 1, key
    return actions[0]


@pytest.mark.parametrize('key, text, index', [('Ctrl+PgUp', ('go', 'nt'), 0), ('Ctrl+PgDown', ('go', 'pt'), 2)])
def testEachShortcutMovesToTheTabItsMenuNames(mainWindow, key, text, index):
    while mainWindow.tabWidget.count() < 3:
        mainWindow.newScriptTab()
    mainWindow.tabWidget.setCurrentIndex(1)
    action = actionWithShortcut(mainWindow, key)

    action.trigger()

    assert mainWindow.tabWidget.currentIndex() == index
    assert action.text() == mainWindow.i18nNes(*text)


def testTheMenuTextsSayWhereEachShortcutGoes(mainWindow):
    #English texts: Ctrl+PgUp is "Previous tab" and Ctrl+PgDown is "Next tab"
    if mainWindow.lgg != 'en-US':
        pytest.skip('The texts are checked in English')
    assert actionWithShortcut(mainWindow, 'Ctrl+PgUp').text() == 'Previous tab'
    assert actionWithShortcut(mainWindow, 'Ctrl+PgDown').text() == 'Next tab'
