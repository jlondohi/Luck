# SPDX-License-Identifier: GPL-3.0-or-later
"""The style profiles are shown by the name they bring for the language and saved by their file name.

The file name is the value saved in the session (``internal_profile``). Up to LUCK 1.2.0 the
files had Spanish names, which are still in the sessions of the users.
"""
import re
import shutil

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.core.profileNames import currentProfileName, formerProfileNames, profileDisplayName
from MyPackages.core.settingPacks import syncSessionOptions, writeInherited
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

bundledNames = {
    'en-US': {'classic': 'Classic', 'classic-green-goblin': 'Classic green goblin',
              'gray-green-goblin': 'Gray green goblin', 'dark-gray': 'Dark gray', 'monokai': 'Monokai'},
    'es-CO': {'classic': 'Clásico', 'classic-green-goblin': 'Clásico duende verde',
              'gray-green-goblin': 'Gris duende verde', 'dark-gray': 'Gris oscuro', 'monokai': 'Monokai'},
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


def testADisplayNameFallsBackToEnglishAndThenToTheFileName():
    names = {'names': {'en-US': 'Classic', 'es-CO': 'Clásico'}}
    assert [profileDisplayName(names, 'classic', code) for code in ('es-CO', 'en-US', 'pt-BR')] == [
        'Clásico', 'Classic', 'Classic']
    for profile in ({}, {'names': None}, {'names': 'Mine'}, {'names': {'es-CO': 'Mío'}}, {'names': {'en-US': 3}}):
        assert profileDisplayName(profile, 'mine', 'en-US') == 'mine'


def testEveryBundledProfileHasANameInEachLanguage(srcPath):
    paths = AppPaths(srcPath)
    languages = {path.stem for path in paths.i18nDir.glob('*.yaml')}
    for path in paths.profilesDir.glob('*.yaml'):
        names = yaml.safe_load(path.read_text(encoding='utf-8'))['names']
        assert names == {language: bundledNames[language][path.stem] for language in languages}, path.name
        assert re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', path.stem), path.name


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
    target = 'dark-gray' if window.internalProfile != 'dark-gray' else 'monokai'

    profileActions(window)[target].trigger()

    assert sessionFile(userDataDir).index['internal_profile'] == target
    assert window.cfg_session.index['internal_profile'] == target
    window.close()


def testACustomProfileIsShownByItsFileName(qtbot, appCopy, userDataDir, connectCalls):
    profiles = AppPaths(appCopy).profilesDir
    content = yaml.safe_load((profiles / 'monokai.yaml').read_text(encoding='utf-8'))
    del content['names']
    (profiles / 'Mi perfil.yaml').write_text(yaml.safe_dump(content), encoding='utf-8')
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, 'en-US')

    action = profileActions(window)['Mi perfil']
    assert action.text() == 'Mi perfil'
    action.trigger()
    assert sessionFile(userDataDir).index['internal_profile'] == 'Mi perfil'
    window.close()


def testTheMenuIsSortedByTheNamesShownAndFollowsTheLanguage(qtbot, appCopy, userDataDir, connectCalls):
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, 'en-US')
    before = window.cfg_session.index['internal_profile']
    window.changeLanguage('es-CO')

    shown = [action.text() for action in window.menuProfile.actions() if not action.isSeparator()]
    assert shown == sorted(bundledNames['es-CO'].values(), key=str.casefold)
    assert [name for name, action in profileActions(window).items() if action.isChecked()] == [before]
    profileActions(window)['monokai'].trigger()
    assert sessionFile(userDataDir).index['internal_profile'] == 'monokai'
    window.close()


#The names of the files up to LUCK 1.2.0
#---------------------------------------
def testEachFormerNameIsAProfileOfNow(srcPath):
    files = {path.stem for path in AppPaths(srcPath).profilesDir.glob('*.yaml')}
    assert set(formerProfileNames.values()) == files and not files & set(formerProfileNames)
    #One of the user with a former name is still theirs, and an unknown one is not changed
    assert currentProfileName('Clasico', files | {'Clasico'}) == 'Clasico'
    assert currentProfileName('Mine', files) == 'Mine' and currentProfileName(None, files) is None


@pytest.mark.parametrize('former', formerProfileNames)
def testAnUpdateKeepsTheProfileOfTheUser(qtbot, appCopy, userDataDir, connectCalls, former, caplog):
    session = sessionFile(userDataDir)
    session.index['internal_profile'] = former
    assert session.save()
    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls, 'es-CO')

    assert window.internalProfile == formerProfileNames[former] == sessionFile(userDataDir).index['internal_profile']
    assert profileActions(window)[formerProfileNames[former]].isChecked()
    assert 'cannot be used' not in caplog.text
    window.close()


@pytest.mark.parametrize('current, applied, option, expected', [
    ('Gris oscuro', {}, 'Monokai', 'monokai'),
    ('Gris oscuro', {'style-profile': 'Gris oscuro'}, None, 'dark-gray'),
    ('Clasico', {'style-profile': 'Gris oscuro'}, 'monokai', 'classic'),
    ('Monokai', {'style-profile': 'Monokai'}, 'classic', 'classic')])
def testThePackAndTheFormerNamesGoTogether(srcPath, userDataDir, current, applied, option, expected):
    session = sessionFile(userDataDir)
    session.index['internal_profile'] = current
    assert session.save()
    settings = userDataDir / 'Settings'
    writeInherited(settings, {'files': {}, 'applied-session': applied,
                              'options': {'style-profile': option} if option else {}})
    syncSessionOptions(AppPaths(srcPath).settingsDir, settings, AppPaths(srcPath).profilesDir)
    assert sessionFile(userDataDir).index['internal_profile'] == expected
