# SPDX-License-Identifier: GPL-3.0-or-later
"""The user manual that ``packaging/manual.py`` writes from the pages of the wiki."""
import importlib.util
import re
from pathlib import Path

import pytest

repoDir = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def manual():
    """``packaging/manual.py`` as a module."""
    spec = importlib.util.spec_from_file_location('luckManual', repoDir / 'packaging' / 'manual.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('language, title', [('en', 'Installation'), ('es', 'Instalación')])
def testTheManualHasEveryPageForUsersWithItsPicturesAndLinks(qapp, manual, language, title):
    html = manual.manualHtml(language)
    pages = manual.userPages(language)
    anchors = re.findall(r'<a name="([^"]+)">', html)

    assert len(pages) >= 14 and title in html
    assert set(pages) <= set(anchors)
    #Every link inside the manual leads to a heading, and none to a page of the wiki that it has
    assert set(re.findall(r'href="#([^"]+)"', html)) <= set(anchors)
    assert not [page for page in pages if f'{manual.wikiAddress}{page}' in html]
    pictures = re.findall(r'<img src="file://[^"]*?/([\w-]+\.png)"', html)
    assert set(pictures) - {'start.png'} == {item.name for item in (manual.wikiDir / 'images' / language).iterdir()}
    assert manual.pageText(pages[0], pages).startswith(f'# {title}')
    #The links to the home page and to the neighbors are only for the wiki
    assert not any('](Home)' in manual.pageText(page, pages) for page in pages)


def testTheManualIsWrittenAsPdf(qapp, manual, tmp_path):
    path = manual.writeManual('es', tmp_path)

    assert path.name == f'Luck-{manual.readVersion()}-manual-es.pdf'
    assert path.read_bytes().startswith(b'%PDF-') and path.stat().st_size > 500_000
