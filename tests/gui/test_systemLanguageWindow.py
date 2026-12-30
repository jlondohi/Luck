# SPDX-License-Identifier: GPL-3.0-or-later
"""The window starts in the language of the system, and the menu goes back to it."""
import pytest

from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.core import systemLanguage
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def openWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch):
    windows = []

    def build(codes, **session):
        for module in (systemLanguage, window_methods):
            monkeypatch.setattr(module, 'systemLanguageCodes', lambda: codes)
        saved = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
        saved.index.update(session)
        assert saved.save()
        windows.append(MainWindow(srcPath, userDataDir))
        qtbot.waitUntil(lambda: bool(connectCalls) and windows[-1].asyncConnMan.isFinished(), timeout=5000)
        return windows[-1]
    build.saved = lambda: YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml')).index
    yield build
    for window in windows:
        window.close()


def checked(window) -> list:
    return [action.text() for action in window.menuLanguage.actions() if action.isChecked()]


def testANewUserStartsInTheLanguageOfTheSystem(openWindow):
    window = openWindow(['es_ES'])
    assert window.lgg == 'es-CO' and window.i18nNes('file', 'new') == 'Nuevo'
    assert checked(window) == ['Idioma del sistema']
    #A code that an earlier version can read
    assert openWindow.saved()['language'] == 'es-CO'


def testASessionOfAnEarlierVersionKeepsItsLanguage(openWindow):
    window = openWindow(['es_ES'], language='en-US')
    assert window.lgg == 'en-US' and checked(window) == ['en-US']


def testTheUserChoosesOneAndGoesBackToTheSystem(openWindow):
    window = openWindow(['es_ES'])
    [english] = [action for action in window.menuLanguage.actions() if action.text() == 'en-US']
    english.trigger()
    assert window.lgg == 'en-US' and checked(window) == ['en-US']
    assert (openWindow.saved()['language'], openWindow.saved()['system-language']) == ('en-US', '')
    assert window.systemLanguageAction.text() == 'System language'

    window.systemLanguageAction.trigger()
    assert window.lgg == 'es-CO' and checked(window) == ['Idioma del sistema']
    assert (openWindow.saved()['language'], openWindow.saved()['system-language']) == ('es-CO', 'es-CO')
