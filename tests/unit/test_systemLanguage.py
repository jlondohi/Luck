# SPDX-License-Identifier: GPL-3.0-or-later
"""The language of LUCK is the one of the system until the user chooses one."""
import sys

import pytest
import yaml

from MyPackages import SilentRun
from MyPackages.AppPaths import AppPaths
from MyPackages.core import systemLanguage
from MyPackages.core.systemLanguage import matchLanguage, sessionLanguage

available = ['en-US', 'es-CO']
#Kept before the fixture of every test replaces it
readFromTheSystem = systemLanguage.systemLanguageCodes


@pytest.mark.parametrize('codes, expected', [
    (['es_CO'], 'es-CO'), (['es_ES'], 'es-CO'), (['es_MX.UTF-8'], 'es-CO'), (['es'], 'es-CO'), (['es_ES@euro'], 'es-CO'),
    (['en_US'], 'en-US'), (['en_GB.UTF-8'], 'en-US'), (['fr_FR'], 'en-US'), ([], 'en-US'), (['not a language'], 'en-US'),
    (['fr_FR', 'es_ES'], 'es-CO')])
def testTheClosestLanguageIsUsedOrEnglish(codes, expected):
    assert matchLanguage(codes, available) == expected


def testANewLanguageOfLuckNeedsNoCode():
    more = available + ['pt-BR', 'pt-PT', 'en-GB', 'es-ES']
    assert [matchLanguage([code], more) for code in ('pt_PT', 'pt_AO', 'en_GB', 'en_AU', 'es_ES')] == [
        'pt-PT', 'pt-BR', 'en-GB', 'en-US', 'es-ES']


@pytest.mark.parametrize('session, expected', [
    ({'language': 'system'}, ('es-CO', True)), ({}, ('es-CO', True)), (None, ('es-CO', True)),
    #The system changed since the last time
    ({'language': 'en-US', 'system-language': 'en-US'}, ('es-CO', True)),
    #Chosen by the user, and a session of an earlier version
    ({'language': 'en-US', 'system-language': ''}, ('en-US', False)), ({'language': 'en-US'}, ('en-US', False)),
    #A language that is not in LUCK any more
    ({'language': 'pt-BR'}, ('en-US', False))])
def testTheChoiceOfTheUserIsOverTheSystem(monkeypatch, session, expected):
    monkeypatch.setattr(systemLanguage, 'systemLanguageCodes', lambda: ['es_ES'])
    assert sessionLanguage(session, available) == expected


def testAFollowedLanguageIsKeptWhenTheSystemDoesNotSayIt():
    assert sessionLanguage({'language': 'es-CO', 'system-language': 'es-CO'}, available) == ('es-CO', True)
    assert sessionLanguage({'language': 'system'}, available) == ('en-US', True)


@pytest.mark.parametrize('variables, expected', [
    ({'LANG': 'es_CO.UTF-8'}, ['es_CO.UTF-8']), ({'LANG': 'en_US.UTF-8', 'LC_ALL': 'es_ES'}, ['es_ES']),
    ({'LANG': 'en_US', 'LC_MESSAGES': 'es_ES'}, ['es_ES']), ({'LANG': 'fr_FR', 'LANGUAGE': 'es:en'}, ['es', 'en', 'fr_FR']),
    ({'LANG': 'C.UTF-8'}, []), ({'LANG': 'POSIX'}, []), ({'LANG': 'C', 'LANGUAGE': 'es'}, []), ({}, [])])
def testLinuxSaysItInTheEnvironment(monkeypatch, variables, expected):
    monkeypatch.setattr(systemLanguage.sys, 'platform', 'linux')
    for name in ('LC_ALL', 'LC_MESSAGES', 'LANG', 'LANGUAGE'):
        monkeypatch.delenv(name, raising=False)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    assert readFromTheSystem() == expected


@pytest.mark.skipif(sys.platform != 'win32', reason='The language of the interface of Windows')
@pytest.mark.parametrize('identifier, expected', [(0x0C0A, ['es_ES']), (0x240A, ['es_CO']), (0x0409, ['en_US']), (0xFFFF, [])])
def testWindowsSaysItInItsSettings(monkeypatch, identifier, expected):
    import ctypes
    monkeypatch.setattr(ctypes.windll.kernel32, 'GetUserDefaultUILanguage', lambda: identifier)
    assert readFromTheSystem() == expected


def testTheSilentModeUsesTheSameLanguage(monkeypatch, srcPath, tmp_path):
    i18nDir = AppPaths(srcPath).i18nDir
    spanish = yaml.safe_load((i18nDir / 'es-CO.yaml').read_text(encoding='utf-8'))['execution']['header']['query']
    monkeypatch.setattr(systemLanguage, 'systemLanguageCodes', lambda: ['es_MX'])
    for language, expected in (('system', spanish), ('en-US', 'Query')):
        (tmp_path / 'config_session.yaml').write_text(f'language: {language}\n', encoding='utf-8')
        assert SilentRun.readLabels(tmp_path, i18nDir)['query'] == expected
