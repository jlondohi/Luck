"""The About window is built from an AppContext, without the main window.

The context of the first test is made by hand from the distributed settings: no
``MainWindow`` exists, which is the point of giving widgets a context.
"""
import dataclasses

import pytest

from MyPackages.AboutWidget import AboutWidget
from MyPackages.AppContext import AppContext
from MyPackages.AppPaths import AppPaths
from MyPackages.YamlHandler import YamlHandler
from helpers.fakes import fakeI18n
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def context(srcPath):
    paths = AppPaths(srcPath)
    version = YamlHandler(str(paths.settingsDir / 'version.yaml'))
    version.index['version'] = '9.8.7'
    return AppContext(i18nNes=fakeI18n, paths=paths,
                      cfg_shortcut=YamlHandler(str(paths.settingsDir / 'config_shortcut.yaml')), version=version)


def testTheAboutWindowNeedsOnlyAContext(qtbot, context):
    about = AboutWidget(context)
    qtbot.addWidget(about)

    assert about.context is context
    assert about.parent is None
    assert about.lbl_status.text() == '<b>Version:</b> 9.8.7'
    assert about.windowTitle() == 'Luck'
    assert about.qtb_description.toPlainText().strip()
    #The title bar reads the services from the About window, which takes them from the context
    assert (about.i18nNes, about.paths, about.cfg_shortcut) == (context.i18nNes, context.paths, context.cfg_shortcut)


def testTheFieldsOfAContextCannotBeReplaced(context):
    with pytest.raises(dataclasses.FrozenInstanceError):
        context.version = None


def testTheMainWindowGivesItsServicesToTheContext(mainWindow):
    context = mainWindow.appContext

    assert (context.i18nNes, context.paths, context.cfg_shortcut, context.version) == (
        mainWindow.i18nNes, mainWindow.paths, mainWindow.cfg_shortcut, mainWindow.version)


def testShowAboutOpensItFromTheMainWindow(mainWindow):
    mainWindow.showAbout()
    about = mainWindow.aboutOfWindow

    assert about.isVisible()
    assert about.context is mainWindow.appContext
    assert about.parent is mainWindow
    assert mainWindow.version.index.get('version') in about.lbl_status.text()
    about.close()
