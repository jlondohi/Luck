# SPDX-License-Identifier: GPL-3.0-or-later
"""The real MainWindow uses the bundled fonts and its font menus.

The window is built over src (read-only) with the user folder and the mocked ODBC of
test_MainWindow. The settings of an earlier version, with a list of other fonts and fonts
of the computer in the session, are written in the temporary user folder.
"""
import pytest
from PyQt6.QtGui import QFontDatabase, QFontInfo
from PyQt6.QtWidgets import QWidget

from MyPackages.YamlHandler import YamlHandler
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

bundledFamilies = ['Cascadia Mono', 'DejaVu Sans Mono', 'IBM Plex Mono', 'IBM Plex Sans', 'Inter',
                   'JetBrains Mono NL', 'Noto Sans', 'Roboto Mono']
missingFont = 'No Such Font For Luck Tests'


def installedFontNotBundled():
    """A font installed on this system that is not bundled, or None.

    It differs between systems; with the offscreen platform on Windows Qt sees no system
    font at all, only the fonts registered by the application.
    """
    for family in ('Consolas', 'Courier New', 'DejaVu Sans', 'Arial'):
        if family in QFontDatabase.families():
            return family
    return None


@pytest.fixture
def window(request, qtbot, qapp, srcPath, userDataDir, connectCalls):
    from MyPackages.MainWindow import MainWindow

    installed = installedFontNotBundled()
    cfgApp = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml'))
    cfgApp.index['list_fonts'] = {'font': [missingFont, 'noto sans'] + ([installed, installed] if installed else [])}
    assert cfgApp.save()
    cfgSession = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
    sessionFonts = request.param if hasattr(request, 'param') else None
    if sessionFonts:
        cfgSession.index['prede_font'].update(sessionFonts)
        assert cfgSession.save()

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    window.installedFont = installed
    yield window
    if window.isVisible():
        window.close()


def menuEntries(menu):
    return ['---' if action.isSeparator() else action.text() for action in menu.actions()]


@pytest.mark.parametrize('menuName', ['menuFontEditor', 'menuFontResult'])
def testTheFontMenusShowOnlyTheBundledFonts(window, menuName):
    #The list of other fonts that an earlier version kept in the settings is not offered
    assert menuEntries(getattr(window, menuName)) == bundledFamilies


def testTheBundledFontsAreLoadedByTheWindow(window):
    assert window.bundledFonts == bundledFamilies


def testAFirstStartUsesTheBundledFonts(window):
    editor = window.current_etlEditor
    #MyPlainTextEdit keeps its font settings in a 'font' attribute, which hides QWidget.font
    editorFont = QFontInfo(QWidget.font(editor))

    assert editorFont.family() == 'Cascadia Mono'
    assert editorFont.fixedPitch()
    assert QFontInfo(window.centralwidget.font()).family() == 'Noto Sans'
    checked = {menu: [a.text() for a in getattr(window, menu).actions() if a.isChecked()]
               for menu in ('menuFontEditor', 'menuFontResult')}
    assert checked == {'menuFontEditor': ['Cascadia Mono'], 'menuFontResult': ['Noto Sans']}


@pytest.mark.parametrize('window', [{'editor-font': 'Consolas', 'result-font': missingFont}], indirect=True)
def testASessionWithFontsThatAreNotOfferedStartsWithTheDefaultFonts(window):
    editorFont = QFontInfo(QWidget.font(window.current_etlEditor))

    assert window.cfg_session.index['prede_font']['editor-font'] == 'Cascadia Mono'
    assert window.cfg_session.index['prede_font']['result-font'] == 'Noto Sans'
    assert editorFont.family() == 'Cascadia Mono'
    checked = {menu: [a.text() for a in getattr(window, menu).actions() if a.isChecked()]
               for menu in ('menuFontEditor', 'menuFontResult')}
    assert checked == {'menuFontEditor': ['Cascadia Mono'], 'menuFontResult': ['Noto Sans']}


@pytest.mark.parametrize('window', [{'editor-font': 'Roboto Mono', 'result-font': 'DejaVu Sans Mono'}], indirect=True)
def testANewBundledFontChosenInTheSessionIsKept(window):
    assert QFontInfo(QWidget.font(window.current_etlEditor)).family() == 'Roboto Mono'
    checked = {menu: [a.text() for a in getattr(window, menu).actions() if a.isChecked()]
               for menu in ('menuFontEditor', 'menuFontResult')}
    assert checked == {'menuFontEditor': ['Roboto Mono'], 'menuFontResult': ['DejaVu Sans Mono']}
