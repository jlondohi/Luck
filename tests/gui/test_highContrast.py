# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings > High contrast changes the look of every window at once, and it is off by default."""
import pytest
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QMenu

from MyPackages.core.contrast import readableProfile
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def drawn(button) -> QImage:
    return button.icon().pixmap(32, 32).toImage()


def look(window) -> dict:
    """What the option changes, to compare it."""
    window.searchText()
    search = window.MySearchWidget
    return {'theme': window.styleSheet(), 'folder': drawn(window.fm_title.bt_downloads), 'close': drawn(window.fm_title.bt_close),
            'baseSetter': drawn(window.fm_title.bt_baseSetter), 'moon': drawn(window.bt_keepAwake), 'search': drawn(search.bt_down),
            'searchStyle': search.styleSheet(), 'profile': window.profile, 'tree': window.dataBaseTree.icon0.pixmap(32, 32).toImage()}


def testTheOriginalLookIsTheDefault(mainWindow):
    assert mainWindow.globalTheme == 'dark'
    assert not mainWindow.actionHighContrast.isChecked()
    assert mainWindow.dict_profiles == mainWindow.originalProfiles
    assert mainWindow.actionHighContrast in mainWindow.menuSettings.actions()


def testTheHighContrastIsAppliedAtOnceAndGoesBack(mainWindow):
    before = look(mainWindow)

    mainWindow.actionHighContrast.trigger()
    during = look(mainWindow)
    mainWindow.actionHighContrast.trigger()
    after = look(mainWindow)

    for part in before:
        assert during[part] != before[part], part
        assert after[part] == before[part], part


def testTheChoiceIsKeptForTheNextStart(mainWindow, qtbot, srcPath, userDataDir):
    from MyPackages.MainWindow import MainWindow
    mainWindow.actionHighContrast.trigger()
    title = drawn(mainWindow.fm_title.bt_downloads)
    mainWindow.close()

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: window.asyncConnMan.isFinished(), timeout=5000)

    assert window.globalTheme == 'high-contrast' and window.actionHighContrast.isChecked()
    assert drawn(window.fm_title.bt_downloads) == title
    assert window.profile == readableProfile(window.originalProfiles[window.internalProfile])
    window.close()


def testAThemeThatDoesNotExistIsTheOriginalOne(mainWindow):
    mainWindow.cfg_session.index['global_theme'] = 'other'

    mainWindow.loadThemes()
    mainWindow.applyThemeVariables()

    assert mainWindow.globalTheme == 'dark'


def testTheIconsOfTheTreeFollowTheBackgroundOfTheProfile(mainWindow):
    """The tree has the background of the results, which is white in the Classic profile."""
    tree, seen = mainWindow.dataBaseTree, {}
    mainWindow.actionHighContrast.trigger()
    for name in ('dark-gray', 'classic', 'monokai'):
        mainWindow.applyProfileFormat(name)
        seen[name] = tree.lightIcons

    assert seen == {'dark-gray': True, 'classic': False, 'monokai': True}


def testTheOtherWindowsChangeToo(mainWindow):
    import polars as pl
    mainWindow.tabWidget.setCurrentIndex(1)
    mainWindow.current_result.loadData(pl.DataFrame({'id': [1]}), 'result')
    mainWindow.copyResultsToWindow()
    copyWindow, unlinked = mainWindow.resultCopyWindows[-1], mainWindow.unlinkResults()
    mainWindow.showAbout()
    buttons = [copyWindow.bt_pin, copyWindow.fm_title.bt_close, unlinked.fm_title.bt_export, unlinked.fm_title.bt_close]
    before = [drawn(button) for button in buttons]

    mainWindow.actionHighContrast.trigger()

    assert all(drawn(button) != image for button, image in zip(buttons, before))
    assert copyWindow.styleSheet() == mainWindow.styleSheet() == mainWindow.aboutOfWindow.styleSheet()
    mainWindow.aboutOfWindow.close()
    mainWindow.actionHighContrast.trigger()
    mainWindow.relinkResults()


@pytest.mark.parametrize('value, valid', [('dark', True), ('high-contrast', True), ('other', False), (1, False)])
def testTheChoiceIsAPreference(value, valid):
    from MyPackages.core.preferences import sessionPreferences
    assert sessionPreferences['global_theme'](value) is valid


@pytest.mark.parametrize('highContrast', [False, True])
def testAnEntryThatCannotBeChosenIsGrayInEveryMenu(mainWindow, highContrast):
    """It looked like the others, so a click on it seemed to fail."""
    if highContrast:
        mainWindow.actionHighContrast.trigger()
    variables = mainWindow.dict_themeSheets[mainWindow.globalTheme].variables
    menu = QMenu(mainWindow)
    for text, enabled in (('MMMM', True), ('WWWW', False)):
        menu.addAction(text).setEnabled(enabled)
    menu.popup(mainWindow.mapToGlobal(mainWindow.rect().center()))
    image = menu.grab().toImage()
    lightest = []
    for action in menu.actions():
        area = menu.actionGeometry(action)
        lightest.append(max(image.pixelColor(x, y).lightness() for x in range(area.left() + 4, area.right() - 4)
                            for y in range(area.top() + 2, area.bottom() - 2)))
    menu.close()

    text, disabled = (QColor(variables[name]).lightness() for name in ('--1st-txt-color', '--disabled-txt-color'))
    assert disabled < text - 40
    assert lightest[0] == pytest.approx(text, abs=12) and lightest[1] == pytest.approx(disabled, abs=12)
