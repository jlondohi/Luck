# SPDX-License-Identifier: GPL-3.0-or-later
"""The wiki of LUCK, written in docs/wiki.

The pages are published to the GitHub wiki by .github/workflows/wiki.yml. These
tests check what a reader would find broken: every page exists in English and in
Spanish and links to its other language, it is in the sidebar and the home page in
its group, and its links lead to pages, images and files of the repository that exist.
"""
import importlib.util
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
def testEachPageGoesToTheHomePageAndToItsNeighbors(page):
    """Under the title and at the end. ``tests/manual/wikiNavigation.py`` writes the lines again."""
    path = repoDir / 'tests' / 'manual' / 'wikiNavigation.py'
    spec = importlib.util.spec_from_file_location('wikiNavigation', path)
    navigation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(navigation)

    for language in ('en', 'es'):
        text = pageText(page[language])
        lines = [line for line in text.splitlines() if line.strip()]
        assert lines[1] == navigation.topLine(page, language)
        assert lines[-2:] == ['---', navigation.endLine(page, language, pages)]
        assert navigation.withNavigation(text, page, language, pages) == text


@pytest.mark.parametrize('page', pages, ids=[page['en'] for page in pages])
def testBothLanguagesHaveTheSameSectionsAndImages(page):
    english, spanish = pageText(page['en']), pageText(page['es'])

    for pattern in (r'^#{1,6} ', r'!\[[^\]]*\]\((images/[^)]+)\)'):
        assert len(re.findall(pattern, english, re.M)) == len(re.findall(pattern, spanish, re.M)), pattern
    #Each language has its own set of captures, with the same names
    images = {language: re.findall(r'\]\((images/[^)]+)\)', text) for language, text in (('en', english), ('es', spanish))}
    for language, paths in images.items():
        assert all(path.startswith(f'images/{language}/') for path in paths), paths
    assert [path.split('/', 2)[2] for path in images['en']] == [path.split('/', 2)[2] for path in images['es']]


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

    for image in (wikiDir / 'images').rglob('*'):
        if image.is_file():
            assert image.relative_to(wikiDir).as_posix() in used, image.name


def testBothLanguagesHaveTheSameCaptures():
    names = {language: sorted(path.name for path in (wikiDir / 'images' / language).glob('*'))
             for language in ('en', 'es')}

    assert names['en'] == names['es']
    assert {path.name for path in (wikiDir / 'images').iterdir()} <= {'en', 'es'}


def headingAnchor(heading):
    """The anchor GitHub gives to a heading: lowercase, without punctuation, spaces as '-'."""
    return re.sub(r'[^\w\- ]', '', heading.strip().lower()).replace(' ', '-')


@pytest.mark.parametrize('name', sorted(set(pageNames) | specialPages))
def testEveryAnchorLeadsToAHeading(name):
    for target in linksOf(pageText(name)):
        if '#' not in target or target.startswith(('http://', 'https://')):
            continue
        address, anchor = target.split('#', 1)
        headings = re.findall(r'^#{1,6} (.+)$', pageText(address or name), re.M)
        assert anchor in {headingAnchor(heading) for heading in headings}, f'{name}: {target}'


# --- User guide ----------------------------------------------------------------------------
#The user pages name the interface in bold, exactly as LUCK shows it (a menu path is
##**File** > **Open**), and the keys and the command-line options in code spans. These
##tests check those names against the code, so the guide follows LUCK when it changes.

srcDir = repoDir / 'src'
userPages = [(page[language], language) for page in pages if page['audience'] == 'users'
             for language in ('en', 'es')]
languageFiles = {'en': 'en-US.yaml', 'es': 'es-CO.yaml'}
keyPattern = r'(?:Ctrl|Alt|Shift)\+\S+|F\d{1,2}'
menuPathPattern = r'\*\*[^*\n]+\*\*(?: > \*\*[^*\n]+\*\*)+'


def readYaml(path):
    with open(path, encoding='utf-8') as file:
        return yaml.safe_load(file)


def leafTexts(node):
    """Every text of a nested dictionary of a language file."""
    if isinstance(node, dict):
        return {text for value in node.values() for text in leafTexts(value)}
    return {node} if isinstance(node, str) else set()


def boldTexts(text):
    return re.findall(r'\*\*([^*\n]+)\*\*', text)


def codeSpans(text):
    return re.findall(r'`([^`\n]+)`', text)


@pytest.fixture(scope='module')
def labels():
    return {language: readYaml(srcDir / 'resources' / 'i18n' / fileName)
            for language, fileName in languageFiles.items()}


@pytest.fixture(scope='module')
def shortcutSettings():
    return readYaml(srcDir / 'resources' / 'settings' / 'config_shortcut.yaml')


@pytest.fixture(scope='module')
def knownKeys(shortcutSettings):
    """The shortcuts of LUCK and the keys reserved for the editor (listed in comments)."""
    configured = {value for section in shortcutSettings.values() if isinstance(section, dict)
                  for value in section.values() if value}
    settingsText = (srcDir / 'resources' / 'settings' / 'config_shortcut.yaml').read_text(encoding='utf-8')
    reserved = set(re.findall(r'^# \d+\. (\S+)\s*$', settingsText, re.M))
    return configured | reserved


@pytest.fixture(scope='module')
def menuShortcut(labels, shortcutSettings):
    """Function from a menu path, as written in a page, to its shortcut ('' for none), or
    None when the path is not an action of the menus."""
    menusCode = (srcDir / 'MyPackages' / 'utils' / 'create_menus.py').read_text(encoding='utf-8')
    shortcutsCode = (srcDir / 'MyPackages' / 'utils' / 'set_shortcuts.py').read_text(encoding='utf-8')
    #The label and the shortcut of an action may come from different keys
    labelOf = {action: (section, key) for action, section, key in re.findall(
        r"self\.(\w+)\s*=\s*Q(?:Action|Menu)\(self\.i18nNes\('([\w-]+)', '([\w-]+)'\)", menusCode)}
    shortcutOf = {action: (section, key) for action, section, key in re.findall(
        r"self\.(\w+)\.setShortcut\(self\.shc\('([\w-]+)', '([\w/-]+)'\)\)", shortcutsCode)}
    byLabel = {labelOf[action]: shortcutOf[action] for action in labelOf if action in shortcutOf}

    def find(language, path):
        names = labels[language]
        header, *rest = path
        sections = [key for key, value in names['header'].items() if value == header]
        if len(sections) != 1 or len(rest) != 1:
            return None
        section = sections[0]
        keys = [key for key, value in names[section].items() if value == rest[0]]
        if len(keys) != 1:
            return None
        shortcutSection, shortcutKey = byLabel.get((section, keys[0]), (section, keys[0]))
        if shortcutKey not in (shortcutSettings.get(shortcutSection) or {}):
            return None
        return shortcutSettings[shortcutSection][shortcutKey] or ''
    return find


@pytest.mark.parametrize('name, language', userPages)
def testTheInterfaceIsNamedAsLuckShowsIt(name, language, labels):
    texts = leafTexts(labels[language])

    for bold in boldTexts(pageText(name)):
        assert bold in texts, f'{name}: **{bold}**'


@pytest.mark.parametrize('name, language', userPages)
def testEveryKeyIsAShortcutOfLuckOrOfTheEditor(name, language, knownKeys):
    for span in codeSpans(pageText(name)):
        if re.fullmatch(keyPattern, span):
            assert span in knownKeys, f'{name}: `{span}`'


@pytest.mark.parametrize('name, language', userPages)
def testEveryMenuShowsItsOwnShortcut(name, language, menuShortcut):
    checked = 0
    for line in pageText(name).splitlines():
        if line.startswith('|'):
            #A table row: its menu path and the keys of its other cells
            cells = [cell.strip() for cell in line.strip('|').split('|')]
            if not re.fullmatch(menuPathPattern, cells[0]):
                continue
            pairs = [(cells[0], {span for cell in cells[1:] for span in codeSpans(cell)
                                 if re.fullmatch(keyPattern, span)})]
        else:
            #Prose: **Menu** > **Action** (`Key`)
            pairs = [(match.group(1), {match.group(2)}) for match in
                     re.finditer(rf'({menuPathPattern}) \(`({keyPattern})`\)', line)]
        for path, keys in pairs:
            expected = menuShortcut(language, boldTexts(path))
            if expected is None:
                #Not an action with a shortcut (such as a submenu): it shows none
                assert not keys, f'{name}: {path}'
                continue
            assert keys == ({expected} if expected else set()), f'{name}: {path}'
            checked += 1
    if name in ('EN-Editor-and-queries', 'ES-Editor-y-consultas'):
        assert checked > 20


@pytest.fixture(scope='module')
def commandLineOptions():
    code = (srcDir / 'Luck.py').read_text(encoding='utf-8')
    return {option for names in re.findall(r"add_argument\(\s*((?:'-[^']+',\s*)+)", code)
            for option in re.findall(r"'(-[^']+)'", names)}


@pytest.mark.parametrize('name, language', userPages)
def testEveryCommandLineOptionExists(name, language, commandLineOptions):
    #Without the SQL examples, where '--' starts a comment
    text = re.sub(r'```sql.*?```', '', pageText(name), flags=re.S)
    options = set(re.findall(r'(?<![\w-])--[a-z][a-z0-9-]*', text))
    options |= {span for span in codeSpans(text) if re.fullmatch(r'-[a-z]', span)}
    #The guide of the packs also names the option of the build
    build = set(re.findall(r"add_argument\('(--[a-z0-9-]+)'", (repoDir / 'packaging' / 'build.py').read_text(encoding='utf-8')))
    options -= build if 'packaging/build.py' in text else set()

    assert options <= commandLineOptions, f'{name}: {sorted(options - commandLineOptions)}'


def testTheSilentModePageListsEveryOption(commandLineOptions):
    for name in ('EN-Silent-mode', 'ES-Modo-silencioso'):
        text = pageText(name)
        assert all(f'`{option}`' in text for option in commandLineOptions), name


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


# --- Developer guide -----------------------------------------------------------------------
#The pages name files of the repository in code spans; a file that is moved or renamed
##must take its pages with it. Spans with a pattern (* or <...>) name no single file.

repositoryFolders = ('src/', 'tests/', 'docs/', 'packaging/', '.github/')


@pytest.mark.parametrize('name', sorted(pageNames))
def testEveryRepositoryPathOfAPageExists(name):
    for span in codeSpans(pageText(name)):
        if not span.startswith(repositoryFolders) or re.search(r'[*<>{} ]', span):
            continue
        assert (repoDir / span).exists(), f'{name}: `{span}`'
    for span in codeSpans(pageText(name)):
        #A text file without a folder is one of the root, such as requirements.txt
        if re.fullmatch(r'[\w-]+\.txt', span):
            assert (repoDir / span).is_file(), f'{name}: `{span}`'


@pytest.fixture(scope='module')
def codeNames():
    """Modules, classes and functions of src."""
    names = set()
    for path in srcDir.rglob('*.py'):
        names.add(path.stem)
        names |= set(re.findall(r'^\s*(?:class|def) (\w+)', path.read_text(encoding='utf-8'), re.M))
    return names


@pytest.mark.parametrize('name', sorted(page[language] for page in pages if page['audience'] == 'developers'
                                         for language in ('en', 'es')))
def testEveryClassNamedByTheDeveloperGuideExists(name, codeNames):
    #A code span in PascalCase, such as `AsyncExecute`, names a class or a module of the code
    classes = {span for span in codeSpans(pageText(name)) if re.fullmatch(r'(?:[A-Z][a-z]+){2,}\w*', span)}

    assert classes <= codeNames, f'{name}: {sorted(classes - codeNames)}'


# --- Screenshots ---------------------------------------------------------------------------

def testEveryCaptureIsMadeByTheScript():
    """The images can be generated again for each version: tests/manual/wikiScreenshots.py makes them all."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('wikiScreenshots', repoDir / 'tests' / 'manual' / 'wikiScreenshots.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert set(module.languages) == {'en', 'es'}
    for language in module.languages:
        assert sorted(path.name for path in (wikiDir / 'images' / language).glob('*')) == sorted(module.captureNames)
