"""The real MainWindow uses the bundled fonts and its font menus (LUCK-047).

The window is built over src (read-only) with the user folder and the mocked ODBC of
test_MainWindow. The font list of the settings is changed in the temporary user folder.
"""
import pytest
from PyQt6.QtGui import QFontDatabase, QFontInfo
from PyQt6.QtWidgets import QWidget

from MyPackages.YamlHandler import YamlHandler
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

bundledFamilies = ['Cascadia Mono', 'IBM Plex Mono', 'IBM Plex Sans', 'Inter', 'JetBrains Mono NL', 'Noto Sans']
missingFont = 'No Such Font LUCK-047'


def installedFontNotBundled():
    """A font installed on this system that is not bundled, or None.

    It differs between systems; with the offscreen platform on Windows Qt sees no system
    font at all, only the fonts registered by the application.
    """
    for family in ('Consolas', 'Courier New', 'DejaVu Sans Mono', 'DejaVu Sans', 'Arial'):
        if family in QFontDatabase.families():
            return family
    return None


@pytest.fixture
def window(qtbot, qapp, srcPath, userDataDir, connectCalls):
    from MyPackages.MainWindow import MainWindow

    installed = installedFontNotBundled()
    cfgApp = YamlHandler(str(userDataDir / 'Settings' / 'config_app.yaml'))
    cfgApp.index['list_fonts'] = {'font': [missingFont, 'noto sans'] + ([installed, installed] if installed else [])}
    assert cfgApp.save()

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    window.installedFont = installed
    yield window
    if window.isVisible():
        window.close()


def menuEntries(menu):
    return ['---' if action.isSeparator() else action.text() for action in menu.actions()]


@pytest.mark.parametrize('menuName', ['menuFontEditor', 'menuFontResult'])
def testTheFontMenusShowTheBundledFontsFirstAndOnlyInstalledFonts(window, menuName):
    entries = menuEntries(getattr(window, menuName))

    installed = ['---', window.installedFont] if window.installedFont else []
    assert entries == bundledFamilies + installed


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
