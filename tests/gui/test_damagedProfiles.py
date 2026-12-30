# SPDX-License-Identifier: GPL-3.0-or-later
"""The real MainWindow starts with damaged or missing style profiles.

Each test builds the window over a temporary copy of src whose profiles are damaged, so
the distributed files are never changed. The user folder and ODBC are the ones of
test_MainWindow.
"""
import shutil
from unittest.mock import MagicMock

import pytest

from MyPackages.AppPaths import AppPaths
from MyPackages import MySplashScreen as splashModule
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils.window_methods import NoValidProfileError, defaultProfileName
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def appCopy(tmp_path, srcPath):
    base = tmp_path / 'src'
    shutil.copytree(srcPath, base, ignore=shutil.ignore_patterns('__pycache__', '*.pdf'))
    return base


def sessionProfile(userDataDir) -> str:
    return YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml')).index['internal_profile']


def buildWindow(qtbot, base, userDataDir, connectCalls):
    window = MainWindow(base, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    return window


def damage(profilePath, how):
    if how == 'missing':
        profilePath.unlink()
    elif how == 'invalidYaml':
        profilePath.write_text('editor-color_text: [unclosed\n  : :', encoding='utf-8')
    elif how == 'empty':
        profilePath.write_text('', encoding='utf-8')
    elif how == 'missingKey':
        profile = YamlHandler(str(profilePath))
        del profile.index['editor-color_text']
        assert profile.save()


@pytest.mark.parametrize('how', ['missing', 'invalidYaml', 'empty', 'missingKey'])
def testADamagedSessionProfileIsReplacedByTheDefaultOne(qtbot, appCopy, userDataDir, connectCalls, how):
    original = sessionProfile(userDataDir)
    assert original != defaultProfileName
    damage(AppPaths(appCopy).profilesDir / f'{original}.yaml', how)

    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls)

    assert original not in window.dict_profiles
    assert window.internalProfile == defaultProfileName
    #The session is corrected, so the next start and the other widgets use it
    assert sessionProfile(userDataDir) == defaultProfileName
    window.close()


def testAnUnknownSessionProfileIsReplaced(qtbot, appCopy, userDataDir, connectCalls):
    session = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
    session.index['internal_profile'] = 'A profile that does not exist'
    assert session.save()

    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls)

    assert window.internalProfile == defaultProfileName
    window.close()


def testAValidSessionProfileIsKept(qtbot, appCopy, userDataDir, connectCalls):
    original = sessionProfile(userDataDir)

    window = buildWindow(qtbot, appCopy, userDataDir, connectCalls)

    assert window.internalProfile == original
    assert sessionProfile(userDataDir) == original
    window.close()


@pytest.mark.parametrize('how', ['noProfiles', 'noFolder', 'allDamaged'])
def testWithoutAnyValidProfileTheWindowIsNotBuilt(appCopy, userDataDir, connectCalls, how):
    profiles = AppPaths(appCopy).profilesDir
    if how == 'noProfiles':
        for path in profiles.glob('*.yaml'):
            path.unlink()
    elif how == 'noFolder':
        shutil.rmtree(profiles)
    elif how == 'allDamaged':
        for path in profiles.glob('*.yaml'):
            damage(path, 'empty')

    with pytest.raises(NoValidProfileError) as raised:
        MainWindow(appCopy, userDataDir)

    #Texts of the language of the session (en-US in the distributed settings)
    assert raised.value.title == 'Oops! Something went wrong'
    assert raised.value.text.startswith('LUCK cannot start: no style profile could be read.')
    #No connection was attempted
    assert connectCalls == []


def testTheSplashScreenTellsTheUserAndClosesLuck(qtbot, monkeypatch):
    critical = MagicMock(name='critical')
    monkeypatch.setattr(splashModule.QMessageBox, 'critical', critical)

    def failingWindow(*args):
        raise NoValidProfileError('Title', 'Text')
    monkeypatch.setattr(splashModule, 'MainWindow', failingWindow)
    splash = MagicMock(name='MySplashScreen')

    splashModule.MySplashScreen.showMainWindow(splash)

    splash.close.assert_called_once()
    critical.assert_called_once_with(None, 'Title', 'Text')
    splash.app.exit.assert_called_once_with(1)
