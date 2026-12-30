# SPDX-License-Identifier: GPL-3.0-or-later
"""With the high contrast, the texts, icons and borders of LUCK are seen on any screen.

The colors are read from the theme, the style profiles and the icons themselves.
"""
import re

import pytest
import yaml
from PyQt6.QtGui import QColor, QImage

from MyPackages.AppPaths import AppPaths
from MyPackages.core.contrast import contrast, isDark, readableColor, readableProfile, shapeContrast, textContrast

titleBar, statusBar, body = '--2nd-bg-color', '--4th-bg-color', '--1st-bg-color'


@pytest.fixture
def paths(srcPath):
    return AppPaths(srcPath)


@pytest.fixture
def theme(paths):
    text = ''.join((paths.themesDir / f'{name}.css').read_text(encoding='utf-8') for name in ('dark', 'high-contrast'))
    return dict(re.findall(r'^\s*(--[\w-]+):\s*(#[0-9A-Fa-f]{6});', text, re.M))


def icon(paths, name):
    """The file of an icon in the high contrast."""
    own = paths.iconsDir / 'high-contrast' / f'{name}.png'
    return own if own.is_file() else paths.iconsDir / f'{name}.png'


def testTheContrastIsTheOneOfWcag():
    assert contrast('#000000', '#ffffff') == pytest.approx(21)
    assert contrast('#777777', '#ffffff') == pytest.approx(4.48, abs=0.01)


@pytest.mark.parametrize('text, background', [
    ('--1st-txt-color', body), ('--1st-txt-color', titleBar), ('--over-accent-color', statusBar),
    ('--over-accent-color', '--1st-hover-color'), ('--1st-txt-color', '--1st-border-color'),
    ('--2nd-txt-color', body), ('--disabled-txt-color', body)])
def testTheTextsOfTheThemeAreRead(theme, text, background):
    assert contrast(theme[text], theme[background]) >= textContrast


@pytest.mark.parametrize('shape, background', [
    ('--field-border-color', body), ('--separator-color', body), ('--3rd-bg-color', body), ('--3rd-hover-color', body), ('--4th-bg-color', body)])
def testTheBordersAndTheScrollBarsAreSeen(theme, shape, background):
    assert contrast(theme[shape], theme[background]) >= shapeContrast


def shapeColor(path) -> str:
    """The color that most of the drawn pixels of an icon have."""
    image = QImage(str(path))
    counts = {}
    for y in range(0, image.height(), max(1, image.height() // 64)):
        for x in range(0, image.width(), max(1, image.width() // 64)):
            color = image.pixelColor(x, y)
            if color.alpha() > 200:
                counts[color.name()] = counts.get(color.name(), 0) + 1
    return max(counts, key=counts.get)


#Where each icon is seen; the drop of the styled mode and the moon have several colors
iconPlaces = {
    titleBar: ('folder', 'baseSetter', 'baseUnSetter', 'light', 'dark', 'export', 'panelize', 'expand', 'unlink',
               'minimize', 'normal', 'maximize', 'close', 'pin'),
    '--title-icon-hover-color': ('folder', 'export', 'panelize', 'expand', 'unlink', 'minimize', 'maximize', 'pin'),
    statusBar: ('link', 'working-1', 'working-2', 'log1', 'log2'),
    '--connected-bg-color': ('link',),
    '--unconnected-bg-color': ('link',),
    body: ('close-tab1', 'close-tab2', 'close-tab3', 'close-tab5')}


@pytest.mark.parametrize('background, name', [(place, name) for place, names in iconPlaces.items() for name in names])
def testTheIconsAreSeenWhereTheyAre(theme, paths, background, name):
    assert contrast(shapeColor(icon(paths, name)), theme[background]) >= shapeContrast


def profiles(srcPath):
    for file in sorted(AppPaths(srcPath).profilesDir.glob('*.yaml')):
        yield file.stem, readableProfile(yaml.safe_load(file.read_text(encoding='utf-8')))


def testEveryColorOfTheProfilesIsRead(srcPath):
    low = []
    for name, profile in profiles(srcPath):
        editor = [profile['editor-background-color'], profile['editor-line-highlight']]
        results = [profile['result-background-color'], profile['result-alternate-background-color']]
        #The color of the matches of a search is a background
        colors = [(key, value[0], editor) for key, value in profile['other_colors'].items() if key != 'searching']
        colors += [(key, profile[key], editor) for key in ('editor-color_text',)]
        colors += [(key, value, results) for key, value in profile.items() if key.startswith('result-color')]
        colors += [('header', profile['result-color_text'], [profile['result-header-color']])]
        low += [f'{name}: {key} {color}' for key, color, backgrounds in colors
                if min(contrast(color, background) for background in backgrounds) < textContrast]
    assert low == []


def testTheIconsOfTheTreeAndOfTheSearchAreSeenInEveryProfile(srcPath, paths):
    for name, profile in profiles(srcPath):
        background = profile['result-background-color']
        for number in (0, 1, 3):
            file = icon(paths, f'database{number}') if isDark(background) else paths.iconsDir / f'database{number}.png'
            assert contrast(shapeColor(file), background) >= shapeContrast, (name, number)
        for other in ('close-search', 'expand-d', 'down', 'up', 'replace', 'replace-all', 'copy', 'pin', 'close'):
            assert contrast(shapeColor(icon(paths, other)), profile['editor-background-color']) >= shapeContrast, (name, other)


def testAColorThatIsReadDoesNotChangeAndTheOthersKeepTheirTone():
    assert readableColor('#D4D4D4', ['#1E1E1E']) == '#D4D4D4'
    lighter, darker = readableColor('#7c368f', ['#202020']), readableColor('#ff1100', ['#FFFFFF', '#E0E0E0'])
    assert QColor(lighter).hslHue() == pytest.approx(QColor('#7c368f').hslHue(), abs=2)
    assert QColor(lighter).lightness() > QColor('#7c368f').lightness()
    assert QColor(darker).lightness() < QColor('#ff1100').lightness()
    #A profile of the user can name a color: it stays
    assert readableColor('red', ['#202020']) == 'red' and readableColor('#7c368f', ['black']) == '#7c368f'


def testTheProfileOfTheFileIsNotChanged(srcPath):
    file = AppPaths(srcPath).profilesDir / 'monokai.yaml'
    profile = yaml.safe_load(file.read_text(encoding='utf-8'))
    before = yaml.safe_dump(profile)

    assert readableProfile(profile) != profile
    assert yaml.safe_dump(profile) == before


def testEveryIconOfTheHighContrastHasItsOriginal(paths):
    names = [file.name for file in (paths.iconsDir / 'high-contrast').glob('*.png')]

    assert len(names) > 20
    assert all((paths.iconsDir / name).is_file() for name in names)


def testTheHighContrastOnlyChangesVariablesOfTheOriginalTheme(paths):
    own, original = ((paths.themesDir / f'{name}.css').read_text(encoding='utf-8') for name in ('high-contrast', 'dark'))
    names = lambda text: set(re.findall(r'^\s*(--[\w-]+)\s*:', text, re.M))

    assert names(own) and names(own) <= names(original)
    assert re.sub(r'/\*.*?\*/', '', own, flags=re.S).strip().startswith(':root') and own.count('{') == 1


def testNoVariableOfAThemeIsDefinedTwice(paths):
    for file in paths.themesDir.glob('*.css'):
        names = re.findall(r'^\s*(--[\w-]+)\s*:', file.read_text(encoding='utf-8'), re.M)
        assert sorted(names) == sorted(set(names)), file.name
