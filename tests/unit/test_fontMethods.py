"""Bundled fonts and the fonts offered by the font menus (LUCK-047).

The real fonts of src/resources/fonts are registered with Qt (offscreen); the damaged
and missing fonts are built in temporary folders. Which fonts are installed is replaced
by a fake font database where the test needs a fixed answer.
"""
import logging
import re
import shutil

import pytest
import yaml
from PyQt6.QtGui import QFontDatabase

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import font_methods

bundledFamilies = ['Cascadia Mono', 'IBM Plex Mono', 'IBM Plex Sans', 'Inter', 'JetBrains Mono NL', 'Noto Sans']
monospacedFamilies = ['Cascadia Mono', 'IBM Plex Mono', 'JetBrains Mono NL']


@pytest.fixture(autouse=True)
def noLoadedFonts(monkeypatch):
    """Each test starts as if no fonts folder had been loaded yet."""
    monkeypatch.setattr(font_methods, 'loadedFontFamilies', {})


@pytest.fixture
def fontsDir(srcPath):
    return AppPaths(srcPath).fontsDir


class FakeFontDatabase:
    """Font database whose installed families are fixed by the test."""

    def __init__(self, families):
        self.installed = families

    def families(self):
        return list(self.installed)


def testTheBundledFontsAreRegistered(qapp, fontsDir):
    families = font_methods.loadBundledFonts(fontsDir)

    assert families == bundledFamilies
    for family in bundledFamilies:
        assert family in QFontDatabase.families()


def testTheEditorFontsAreMonospaced(qapp, fontsDir):
    font_methods.loadBundledFonts(fontsDir)

    for family in monospacedFamilies:
        assert QFontDatabase.isFixedPitch(family, 'Regular'), family
    for family in set(bundledFamilies) - set(monospacedFamilies):
        assert not QFontDatabase.isFixedPitch(family, 'Regular'), family


def testEachFolderIsLoadedOnlyOnce(qapp, fontsDir, monkeypatch):
    calls = []
    original = QFontDatabase.addApplicationFont

    def countingAdd(path):
        calls.append(path)
        return original(path)

    monkeypatch.setattr(font_methods.QFontDatabase, 'addApplicationFont', countingAdd)
    first = font_methods.loadBundledFonts(fontsDir)
    second = font_methods.loadBundledFonts(str(fontsDir))

    assert first == second == bundledFamilies
    assert len(calls) == 12


def testADamagedFontIsLoggedAndTheOthersAreLoaded(qapp, fontsDir, tmp_path, caplog):
    folder = tmp_path / 'fonts'
    (folder / 'damaged').mkdir(parents=True)
    (folder / 'damaged' / 'Damaged-Regular.ttf').write_bytes(b'not a font')
    shutil.copytree(fontsDir / 'inter', folder / 'inter')

    with caplog.at_level(logging.WARNING):
        families = font_methods.loadBundledFonts(folder)

    assert families == ['Inter']
    assert 'Damaged-Regular.ttf could not be loaded' in caplog.text


@pytest.mark.parametrize('exists', [True, False])
def testAnEmptyOrMissingFontsFolderIsLogged(qapp, tmp_path, caplog, exists):
    folder = tmp_path / 'fonts'
    if exists:
        folder.mkdir()

    with caplog.at_level(logging.WARNING):
        families = font_methods.loadBundledFonts(folder)

    assert families == []
    assert 'No bundled fonts were found' in caplog.text


def testTheMenuShowsTheBundledFontsFirstAndOnlyInstalledFonts(monkeypatch):
    monkeypatch.setattr(font_methods, 'QFontDatabase',
                        FakeFontDatabase(['Noto Sans', 'Inter', 'Consolas', 'Verdana', 'DejaVu Sans Mono']))
    listFonts = ['Verdana', 'Fira Code', 'Consolas', 'consolas', 'noto sans', 'Roboto Mono', 'DejaVu Sans Mono']

    bundled, others = font_methods.fontMenuFamilies(listFonts, ['Noto Sans', 'Inter', 'Noto Sans'])

    assert bundled == ['Inter', 'Noto Sans']
    #Not installed (Fira Code, Roboto Mono), repeated (consolas) and bundled (noto sans) fonts are not offered
    assert others == ['Consolas', 'DejaVu Sans Mono', 'Verdana']


def testTheMenuWorksWithoutAListOrBundledFonts(monkeypatch):
    monkeypatch.setattr(font_methods, 'QFontDatabase', FakeFontDatabase(['Arial']))

    assert font_methods.fontMenuFamilies(None, []) == ([], [])
    assert font_methods.fontMenuFamilies(['Arial'], []) == ([], ['Arial'])


def testTheDefaultFontsAreBundled(srcPath):
    paths = AppPaths(srcPath)
    app = yaml.safe_load((paths.settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))
    session = yaml.safe_load((paths.settingsDir / 'config_session.yaml').read_text(encoding='utf-8'))

    for key in ('1st-font', '2nd-font'):
        assert re.fullmatch(r"\d+pt '(.+)'", app[key]).group(1) == 'Noto Sans'
    assert session['prede_font']['editor-font'] == 'Cascadia Mono'
    assert session['prede_font']['result-font'] == 'Noto Sans'
    for uiFile in paths.uiDir.glob('*.ui'):
        for family in re.findall(r'<family>([^<]+)</family>', uiFile.read_text(encoding='utf-8')):
            assert family in bundledFamilies, f'{uiFile.name}: {family}'
    #The parameters use the editor font when the session has none
    source = (srcPath / 'MyPackages' / 'utils' / 'plain_text_edit_methods.py').read_text(encoding='utf-8')
    assert re.findall(r"fonts\.get\('editor-font', '([^']+)'\)", source) == ['Cascadia Mono']


def testEachFontFolderHasItsLicenseAndIsInTheNotices(srcPath):
    paths = AppPaths(srcPath)
    notices = (paths.licensesDir / 'THIRD_PARTY_NOTICES.md').read_text(encoding='utf-8')
    folders = sorted(folder for folder in paths.fontsDir.iterdir() if folder.is_dir())

    assert len(folders) == 6
    for folder in folders:
        assert (folder / 'OFL.txt').is_file(), folder.name
        assert 'SIL OPEN FONT LICENSE Version 1.1' in (folder / 'OFL.txt').read_text(encoding='utf-8')
        assert len(list(folder.glob('*-Regular.ttf'))) == 1, folder.name
        assert len(list(folder.glob('*-Bold.ttf'))) == 1, folder.name
        assert f'`{folder.name}`' in notices, folder.name
