# SPDX-License-Identifier: GPL-3.0-or-later
"""Development guide of LUCK.

``docs/DEVELOPMENT.md`` names files, folders and command-line options of the
repository. These tests read the guide and check that what it names still exists,
so the guide does not silently go out of date.
"""
import re
from pathlib import Path

import pytest

repoDir = Path(__file__).resolve().parents[2]
guideFile = repoDir / 'docs' / 'DEVELOPMENT.md'


@pytest.fixture(scope='module')
def guideText():
    return guideFile.read_text(encoding='utf-8')


def optionsOf(path):
    """Long options declared with add_argument in a Python file."""
    return set(re.findall(r"add_argument\([^)]*?'(--[a-z0-9-]+)'", path.read_text(encoding='utf-8'), re.S))


def testTheReadmeLinksToTheGuide():
    assert '(docs/DEVELOPMENT.md)' in (repoDir / 'README.md').read_text(encoding='utf-8')


def testEveryRelativeLinkOfTheGuideExists(guideText):
    links = [link for link in re.findall(r'\]\(([^)#]+)\)', guideText) if not link.startswith('http')]

    assert links
    assert [link for link in links if not (guideFile.parent / link).exists()] == []


@pytest.mark.parametrize('name', ['requirements.txt', 'requirements-dev.txt', 'requirements-docs.txt',
                                  'requirements-build.txt', 'constraints.txt'])
def testTheGuideNamesEveryRequirementFile(guideText, name):
    assert (repoDir / name).is_file()
    assert f'`{name}`' in guideText


@pytest.mark.parametrize('path', ['src/Luck.py', 'src/resources/ui', 'docs/source', 'tests/README.md',
                                  'packaging/build.py', 'packaging/pyinstaller/luck.spec'])
def testThePathsNamedByTheGuideExist(guideText, path):
    assert path in guideText
    assert (repoDir / path).exists()


def testTheDocumentedBuildOptionsExist(guideText):
    documented = set(re.findall(r'`(--[a-z0-9-]+)', guideText.split('## 8.')[1]))

    assert documented == optionsOf(repoDir / 'packaging' / 'build.py')


def testTheDocumentedRunOptionsExist(guideText):
    #First column of the options table: `-x`, `--option` or only `--option`
    section = guideText.split('## 4.')[1].split('## 5.')[0]
    documented = set(re.findall(r'^\| (?:`-\w`, )?`(--[a-z0-9-]+)', section, re.M))

    assert documented == optionsOf(repoDir / 'src' / 'Luck.py')


def testTheGuideDoesNotUseSphinxApidoc(guideText):
    #sphinx-apidoc would overwrite the .rst files kept in docs/source
    commands = [line for line in guideText.splitlines() if line.strip().startswith('python')]

    assert not [line for line in commands if 'apidoc' in line]
