"""The wiki of LUCK, written in docs/wiki (LUCK-123).

The pages are published to the GitHub wiki by .github/workflows/wiki.yml. These
tests check what a reader would find broken: every page exists in English and in
Spanish and links to its other language, it is in the sidebar and the home page in
its group, and its links lead to pages, images and files of the repository that exist.
"""
import re
from pathlib import Path

import pytest
import yaml

repoDir = Path(__file__).resolve().parents[2]
wikiDir = repoDir / 'docs' / 'wiki'
workflowFile = repoDir / '.github' / 'workflows' / 'wiki.yml'
#Files of the wiki that are not pages of the manifest
specialPages = {'Home', '_Sidebar', '_Footer'}
repoAddress = 'https://github.com/jlondohi/Luck/'
audiences = {'users': ('For users', 'Para usuarios'), 'developers': ('For developers', 'Para desarrolladores')}


def readPages():
    with open(wikiDir / 'pages.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)['pages']


pages = readPages()
pageNames = [page[language] for page in pages for language in ('en', 'es')]


def pageText(name):
    return (wikiDir / f'{name}.md').read_text(encoding='utf-8')


def linksOf(text):
    """Targets of the Markdown links and images of `text`, without code spans."""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'`[^`\n]*`', '', text)
    return re.findall(r'\]\(([^)\s]+)\)', text)


def testTheManifestNamesEachPageInBothLanguages():
    assert pages
    for page in pages:
        assert page['en'].startswith('EN-') and page['es'].startswith('ES-')
        assert page['audience'] in audiences
    assert len(set(pageNames)) == len(pageNames)


def testEveryPageOfTheManifestExistsAndNothingElse():
    files = {path.stem for path in wikiDir.glob('*.md')}

    assert files == set(pageNames) | specialPages


@pytest.mark.parametrize('page', pages, ids=[page['en'] for page in pages])
def testEachPageLinksToItsOtherLanguageFirst(page):
    for language, other in (('en', 'es'), ('es', 'en')):
        lines = [line for line in pageText(page[language]).splitlines() if line.strip()]
        assert lines[0].startswith('# '), page[language]
        assert f'({page[other]})' in lines[1], page[language]


@pytest.mark.parametrize('page', pages, ids=[page['en'] for page in pages])
def testBothLanguagesHaveTheSameSectionsAndImages(page):
    english, spanish = pageText(page['en']), pageText(page['es'])

    for pattern in (r'^#{1,6} ', r'!\[[^\]]*\]\((images/[^)]+)\)'):
        assert len(re.findall(pattern, english, re.M)) == len(re.findall(pattern, spanish, re.M)), pattern
    assert re.findall(r'\]\((images/[^)]+)\)', english) == re.findall(r'\]\((images/[^)]+)\)', spanish)


def sidebarGroups():
    """(language, audience) of each link of the sidebar."""
    groups = {}
    language = audience = None
    for line in pageText('_Sidebar').splitlines():
        if line.strip() in ('**English**', '**Español**'):
            language = 'en' if 'English' in line else 'es'
        for key, titles in audiences.items():
            if line.strip() in (f'*{title}*' for title in titles):
                audience = key
        for target in linksOf(line):
            groups[target] = (language, audience)
    return groups


def testEveryPageIsInTheSidebarInItsLanguageAndGroup():
    groups = sidebarGroups()

    for page in pages:
        assert groups.get(page['en']) == ('en', page['audience']), page['en']
        assert groups.get(page['es']) == ('es', page['audience']), page['es']


def testTheHomePagePairsBothLanguagesInTheirGroup():
    audience = None
    rows = {}
    for line in pageText('Home').splitlines():
        for key, (english, spanish) in audiences.items():
            if line.startswith(f'| **{english}** | **{spanish}** |'):
                audience = key
        targets = linksOf(line)
        if line.startswith('|') and len(targets) == 2:
            rows[tuple(targets)] = audience

    for page in pages:
        assert rows.get((page['en'], page['es'])) == page['audience'], page['en']


@pytest.mark.parametrize('name', sorted(set(pageNames) | specialPages))
def testEveryLinkLeadsToSomethingThatExists(name):
    for target in linksOf(pageText(name)):
        address = target.split('#')[0]
        if not address:
            continue
        if address.startswith(repoAddress):
            match = re.match(rf'{re.escape(repoAddress)}(?:blob|tree)/main/(.+)$', address)
            if match:
                assert (repoDir / match.group(1)).exists(), f'{name}: {target}'
            else:
                assert address.rstrip('/') == repoAddress.rstrip('/') or '/issues' in address \
                    or '/releases' in address or '/wiki' in address, f'{name}: {target}'
        elif address.startswith(('http://', 'https://', 'mailto:')):
            continue
        elif address.startswith('images/'):
            assert (wikiDir / address).is_file(), f'{name}: {target}'
        else:
            assert address in pageNames or address in specialPages, f'{name}: {target}'


def testEveryImageIsUsed():
    used = {target for name in set(pageNames) | specialPages for target in linksOf(pageText(name))}

    for image in (wikiDir / 'images').glob('*'):
        assert f'images/{image.name}' in used, image.name


# --- Publishing workflow -------------------------------------------------------------------

@pytest.fixture(scope='module')
def workflowText():
    return workflowFile.read_text(encoding='utf-8')


@pytest.fixture(scope='module')
def workflow(workflowText):
    return yaml.safe_load(workflowText)


def testTheWikiIsPublishedFromTheDefaultBranchOrByHand(workflow):
    #YAML 1.1 reads the key "on" as True
    triggers = workflow.get('on', workflow.get(True))

    assert triggers['push'] == {'branches': ['main'], 'paths': ['docs/wiki/**']}
    assert 'workflow_dispatch' in triggers
    assert 'pull_request' not in triggers


def testTheWorkflowWritesOnlyTheRepositoryWithItsOwnToken(workflow, workflowText):
    assert workflow['permissions'] == {'contents': 'write'}
    assert 'secrets.' not in workflowText
    assert '${{ github.token }}' in workflowText


def testTheWorkflowCopiesTheFolderWithoutTheManifest(workflowText):
    assert 'rsync -a --delete --exclude .git --exclude pages.yaml docs/wiki/' in workflowText
    assert '.wiki.git' in workflowText


def testTheActionsArePinnedToACommit(workflowText):
    actions = re.findall(r'uses:\s*(\S+)', workflowText)

    assert actions
    assert all(re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', action) for action in actions)
