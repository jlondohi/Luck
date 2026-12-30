# SPDX-License-Identifier: GPL-3.0-or-later
"""Bundled fonts, the only fonts of the font menus, and the fonts of the session.

The real fonts of src/resources/fonts are registered with Qt (offscreen); the damaged
and missing fonts are built in temporary folders.
"""
import logging
import re
import shutil

import pytest
import yaml
from PyQt6.QtGui import QFont, QFontDatabase, QFontMetricsF

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import font_methods

bundledFamilies = ['Cascadia Mono', 'DejaVu Sans Mono', 'IBM Plex Mono', 'IBM Plex Sans', 'Inter',
                   'JetBrains Mono NL', 'Noto Sans', 'Roboto Mono']
monospacedFamilies = ['Cascadia Mono', 'DejaVu Sans Mono', 'IBM Plex Mono', 'JetBrains Mono NL', 'Roboto Mono']


@pytest.fixture(autouse=True)
def noLoadedFonts(monkeypatch):
    """Each test starts as if no fonts folder had been loaded yet."""
    monkeypatch.setattr(font_methods, 'loadedFontFamilies', {})


@pytest.fixture
def fontsDir(srcPath):
    return AppPaths(srcPath).fontsDir


def testTheBundledFontsAreRegistered(qapp, fontsDir):
    families = font_methods.loadBundledFonts(fontsDir)

    assert families == bundledFamilies
    for family in bundledFamilies:
        assert family in QFontDatabase.families()


def testTheEditorFontsAreMonospaced(qapp, fontsDir):
    font_methods.loadBundledFonts(fontsDir)

    #Measured on the glyphs: Roboto Mono does not declare itself fixed pitch, but every
    ##character has the same width
    def advances(family):
        """The widths of characters that differ in a proportional font."""
        metrics = QFontMetricsF(QFont(family, 11))
        return {round(metrics.horizontalAdvance(char), 3) for char in 'iWm0.l_|M ,;'}

    for family in monospacedFamilies:
        assert len(advances(family)) == 1, family
    for family in set(bundledFamilies) - set(monospacedFamilies):
        assert len(advances(family)) > 1, family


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
    assert len(calls) == 16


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


@pytest.mark.parametrize('saved, expected, replaced', [
    ({'editor-font': 'Roboto Mono', 'result-font': 'Inter'}, {'editor-font': 'Roboto Mono', 'result-font': 'Inter'}, []),
    ({'editor-font': 'Consolas', 'result-font': 'Segoe UI'}, {'editor-font': 'Cascadia Mono', 'result-font': 'Noto Sans'},
     ['editor-font', 'result-font']),
    ({'editor-font': 'dejavu sans mono', 'result-font': 'Arial'},
     {'editor-font': 'DejaVu Sans Mono', 'result-font': 'Noto Sans'}, ['editor-font', 'result-font']),
    ({'editor-font': None}, {'editor-font': 'Cascadia Mono', 'result-font': 'Noto Sans'}, ['editor-font', 'result-font']),
])
def testASessionFontThatIsNotOfferedTakesTheDefaultFont(saved, expected, replaced):
    fonts = dict(saved, **{'editor-size': 11})

    assert font_methods.keepOfferedFonts(fonts, bundledFamilies) == replaced
    assert fonts == dict(expected, **{'editor-size': 11})


def testWithoutBundledFontsTheSessionFontsAreKept():
    fonts = {'editor-font': 'Consolas', 'result-font': 'Segoe UI'}

    assert font_methods.keepOfferedFonts(fonts, []) == []
    assert fonts == {'editor-font': 'Consolas', 'result-font': 'Segoe UI'}


def testTheSettingsHaveNoListOfOtherFonts(srcPath):
    app = yaml.safe_load((AppPaths(srcPath).settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))

    assert 'list_fonts' not in app


def testTheDefaultFontsAreBundled(srcPath):
    paths = AppPaths(srcPath)
    app = yaml.safe_load((paths.settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))
    session = yaml.safe_load((paths.settingsDir / 'config_session.yaml').read_text(encoding='utf-8'))

    for key in ('1st-font', '2nd-font'):
        assert re.fullmatch(r"\d+pt '(.+)'", app[key]).group(1) == 'Noto Sans'
    assert session['prede_font']['editor-font'] == 'Cascadia Mono'
    assert session['prede_font']['result-font'] == 'Noto Sans'
    assert font_methods.defaultFonts == {key: session['prede_font'][key] for key in ('editor-font', 'result-font')}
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

    assert len(folders) == 8
    for folder in folders:
        if folder.name == 'dejavu-sans-mono':
            #DejaVu keeps its own license and the names of its files
            assert 'Bitstream Vera Fonts Copyright' in (folder / 'LICENSE').read_text(encoding='utf-8')
            assert sorted(path.name for path in folder.glob('*.ttf')) == ['DejaVuSansMono-Bold.ttf', 'DejaVuSansMono.ttf']
        else:
            assert (folder / 'OFL.txt').is_file(), folder.name
            assert 'SIL OPEN FONT LICENSE Version 1.1' in (folder / 'OFL.txt').read_text(encoding='utf-8')
            assert len(list(folder.glob('*-Regular.ttf'))) == 1, folder.name
            assert len(list(folder.glob('*-Bold.ttf'))) == 1, folder.name
        assert len(list(folder.glob('*.ttf'))) == 2, folder.name
        assert f'`{folder.name}`' in notices, folder.name
