"""The style profiles are shown by a translated name and saved by their file name.

The profile files keep their names, which are the value saved in the session
(``internal_profile``); the menu shows the name of the interface language, and a profile
without a translated name (a custom one) by its file name.
"""
import shutil

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils.window_methods import profileDisplayName
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

bundledNames = {
    'en-US': {'Clasico': 'Classic', 'Clasico duende verde': 'Classic green goblin',
              'Gris duende verde': 'Gray green goblin', 'Gris oscuro': 'Dark gray',
              'Monokai': 'Monokai'},
    'es-CO': {'Clasico': 'Clásico', 'Clasico duende verde': 'Clásico duende verde',
              'Gris duende verde': 'Gris duende verde', 'Gris oscuro': 'Gris oscuro',
              'Monokai': 'Monokai'},
}


@pytest.fixture
def appCopy(tmp_path, srcPath):
    base = tmp_path / 'src'
    shutil.copytree(srcPath, base, ignore=shutil.ignore_patterns('__pycache__', '*.pdf'))
    return base


def sessionFile(userDataDir):
    return YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))


def buildWindow(qtbot, base, userDataDir, connectCalls, language):
    session = sessionFile(userDataDir)
    session.index['language'] = language
    assert session.save()
    window = MainWindow(base, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    return window


def profileActions(window) -> dict:
    """The profile actions of the menu, by the file name they carry."""
    return {action.data(): action for action in window.menuProfile.actions() if not action.isSeparator()}


def testADisplayNameFallsBackToTheFileName():
    texts = {('profiles', 'Clasico'): 'Classic', ('profiles', 'Broken'): {'not': 'a name'}}

    def lookup(*keys):
        return texts.get(keys, '')

    assert profileDisplayName(lookup, 'Clasico') == 'Classic'
    assert profileDisplayName(lookup, 'Mine') == 'Mine'
    assert profileDisplayName(lookup, 'Broken') == 'Broken'


@pytest.mark.parametrize('language', bundledNames)
def testEveryBundledProfileHasANameInEachLanguage(srcPath, language):
    files = {path.stem for path in AppPaths(srcPath).profilesDir.glob('*.yaml')}
    with open(AppPaths(srcPath).i18nDir / f'{language}.yaml', encoding='utf-8') as file:
        names = yaml.safe_load(file)['profiles']

    assert set(names) == files
    assert names == bundledNames[language]


@pytest.mark.parametrize('language', bundledNames)
def testTheMenuShowsTheNamesOfTheLanguage(qtbot, appCopy, userDataDir, connectCalls, language):
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, language)

    actions = profileActions(window)
    assert {name: action.text() for name, action in actions.items()} == bundledNames[language]
    checked = [name for name, action in actions.items() if action.isChecked()]
    assert checked == [sessionFile(userDataDir).index['internal_profile']]
    window.close()


@pytest.mark.parametrize('language', bundledNames)
def testChoosingATranslatedNameSavesTheFileName(qtbot, appCopy, userDataDir, connectCalls, language):
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, language)
    target = 'Gris oscuro' if window.internalProfile != 'Gris oscuro' else 'Monokai'

    profileActions(window)[target].trigger()

    assert sessionFile(userDataDir).index['internal_profile'] == target
    assert window.cfg_session.index['internal_profile'] == target
    window.close()


def testACustomProfileIsShownByItsFileName(qtbot, appCopy, userDataDir, connectCalls):
    profiles = AppPaths(appCopy).profilesDir
    shutil.copy(profiles / 'Monokai.yaml', profiles / 'Mi perfil.yaml')
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, 'en-US')

    action = profileActions(window)['Mi perfil']
    assert action.text() == 'Mi perfil'
    action.trigger()
    assert sessionFile(userDataDir).index['internal_profile'] == 'Mi perfil'
    window.close()
