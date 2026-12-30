# SPDX-License-Identifier: GPL-3.0-or-later
"""The headings that "Open in block" writes before each file.

The heading follows the language of LUCK, and keeps the '--#- ' prefix that "Previous
block" and "Next block" look for. The files are joined in a temporary folder that
stands for the Downloads folder; the new tab is not opened.
"""
import pytest

from helpers.fakes import FakeConfig, makeFakeMain
from MyPackages.AppPaths import AppPaths
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import window_methods


def openInBlock(tmp_path, srcPath, language):
    """Join two .sql files with LUCK in `language`; return the text of the joined script."""
    sources = tmp_path / 'sources'
    sources.mkdir()
    fileNames = []
    for name, text in (('sales.sql', 'SELECT 1;'), ('stock.sql', 'SELECT 2;')):
        path = sources / name
        path.write_text(text, encoding='utf-8')
        #As the Qt file dialog gives them, with '/' on every system
        fileNames.append(path.as_posix())
    downloads = tmp_path / 'downloads'
    downloads.mkdir()
    opened = []
    labels = YamlHandler(str(AppPaths(srcPath).i18nDir / f'{language}.yaml'))
    fake = makeFakeMain(i18nNes=labels.getNested, cfg_app=FakeConfig({'dataPath': str(downloads)}),
                        newScriptTab=opened.append)

    window_methods.openBlockFiles(fake, False, fileNames)

    assert opened == [str(downloads / 'combined_script.sql')]
    return (downloads / 'combined_script.sql').read_text(encoding='utf-8')


def blockHeadings(text):
    return [line for line in text.splitlines() if line.startswith('--#-')]


@pytest.mark.parametrize('language, word', [('en-US', 'Block'), ('es-CO', 'Bloque')])
def testTheHeadingsFollowTheLanguageOfLuck(tmp_path, srcPath, language, word):
    text = openInBlock(tmp_path, srcPath, language)

    assert blockHeadings(text) == [f'--#- {word} 1: sales.sql', f'--#- {word} 2: stock.sql']
    assert 'SELECT 1;' in text and 'SELECT 2;' in text


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testTheBlockNavigationFindsEveryHeading(tmp_path, srcPath, language):
    """"Previous block" and "Next block" look for '--#-' (specialFind); each file has one."""
    text = openInBlock(tmp_path, srcPath, language)

    assert text.count('--#-') == 2
    assert all(heading.startswith('--#- ') for heading in blockHeadings(text))
