# SPDX-License-Identifier: GPL-3.0-or-later
"""The code reference of LUCK, built by Sphinx from docs/source.

The reference documents each module with the name the code imports it with
('Luck', 'MyPackages.*'), so every module is imported once and the type hints link
to the documented objects. The build must end without warnings, and it must not
create the folders of LUCK in the user folder of whoever builds it, because
importing Luck.py creates them. Every module of src has its own page, listed in the
index of the reference, and the functions bound to MainWindow are documented in their
modules, not again as members of the class. The home page presents LUCK, leads to
every area of the reference and links to the rest of the documentation, and the
guides link to the reference. .github/workflows/docs.yml builds it the same way and
publishes it to GitHub Pages from the default branch.

The build needs the packages of requirements-docs.txt: without them the build test
is skipped.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

repoDir = Path(__file__).resolve().parents[2]
docsSourceDir = repoDir / 'docs' / 'source'
referenceDir = docsSourceDir / 'reference'
srcDir = repoDir / 'src'
repoAddress = 'https://github.com/jlondohi/Luck/'
#Documents the home page links to, besides the wiki
linkedDocuments = ['README.md', 'docs/DEVELOPMENT.md', 'docs/ODBC_REQUIREMENTS.md', 'tests/README.md']


def automoduleNames():
    """Names of the modules that the .rst files of the reference document."""
    names = []
    for rstFile in sorted(docsSourceDir.rglob('*.rst')):
        names += re.findall(r'^\.\. automodule:: (\S+)', rstFile.read_text(encoding='utf-8'), flags=re.M)
    return names


def testModulesAreDocumentedWithTheirImportNames():
    names = automoduleNames()
    assert names, 'The reference documents no module'
    wrongNames = [name for name in names if name == 'src' or name.startswith('src.')]
    assert wrongNames == [], f'Modules documented with the repository path instead of their import name: {wrongNames}'


def sourceModules():
    """Import names of the modules of src: 'Luck', 'MyPackages' and 'MyPackages.*'."""
    names = []
    for pyFile in sorted(srcDir.rglob('*.py')):
        parts = pyFile.relative_to(srcDir).with_suffix('').parts
        if parts[-1] == '__init__':
            parts = parts[:-1]
        if parts and '__pycache__' not in parts:
            names.append('.'.join(parts))
    return names


def testEveryModuleIsDocumentedOnce():
    names = automoduleNames()
    modules = sourceModules()
    assert sorted(set(modules) - set(names)) == [], 'Modules of src missing from the reference'
    assert sorted(set(names) - set(modules)) == [], 'The reference documents modules that do not exist'
    assert sorted(name for name in set(names) if names.count(name) > 1) == [], 'Modules documented twice'


def testEveryModuleHasItsOwnPageInTheIndexOfTheReference():
    indexText = (referenceDir / 'index.rst').read_text(encoding='utf-8')
    listedPages = re.findall(r'^   (\S+)$', indexText, flags=re.M)
    pages = sorted(path.stem for path in referenceDir.glob('*.rst') if path.stem != 'index')
    assert sorted(listedPages) == pages
    for page in pages:
        assert automoduleNamesOf(referenceDir / f'{page}.rst') == [page]


def automoduleNamesOf(rstFile):
    return re.findall(r'^\.\. automodule:: (\S+)', rstFile.read_text(encoding='utf-8'), flags=re.M)


def testOnlyTheSrcFolderIsOnThePath():
    confText = (docsSourceDir / 'conf.py').read_text(encoding='utf-8')
    insertedPaths = re.findall(r'sys\.path\.insert\(\s*0\s*,\s*str\((\w+)\)\s*\)', confText)
    assert insertedPaths == ['srcDir']


@pytest.fixture(scope='module')
def docsBuild(tmp_path_factory):
    """Builds the reference with warnings as errors, with a temporary user folder."""
    pytest.importorskip('sphinx', reason='The documentation packages (requirements-docs.txt) are not installed')
    pytest.importorskip('sphinx_rtd_theme', reason='The documentation packages (requirements-docs.txt) are not installed')
    pytest.importorskip('sphinx_autodoc_typehints', reason='The documentation packages (requirements-docs.txt) are not installed')
    userDir = tmp_path_factory.mktemp('user')
    outputDir = tmp_path_factory.mktemp('html')
    environment = dict(os.environ, LOCALAPPDATA=str(userDir), XDG_DATA_HOME=str(userDir), QT_QPA_PLATFORM='offscreen')
    result = subprocess.run(
        [sys.executable, '-m', 'sphinx', '-W', '--keep-going', '-E', '-q', '-b', 'html', str(docsSourceDir), str(outputDir)],
        cwd=str(repoDir), env=environment, capture_output=True, text=True, timeout=600,
    )
    return result, userDir, outputDir


def testTheReferenceBuildsWithoutWarnings(docsBuild):
    result, userDir, outputDir = docsBuild
    assert result.returncode == 0, result.stdout + result.stderr
    assert (outputDir / 'index.html').is_file()


def userFolderContents(userDir):
    """Each file and folder under the user folder, with its size and time, to find what wrote it."""
    found = []
    for path in sorted(userDir.rglob('*')):
        status = path.stat()
        kind = 'folder' if path.is_dir() else f'{status.st_size} bytes'
        found.append(f'{path.relative_to(userDir).as_posix()} ({kind}, modified {status.st_mtime:.3f})')
    return found


def testTheContentsOfTheUserFolderNameEachFile(tmp_path):
    (tmp_path / 'Luck' / 'Logs').mkdir(parents=True)
    (tmp_path / 'Luck' / 'Logs' / 'Luck-Debug.log').write_text('line', encoding='utf-8')

    found = userFolderContents(tmp_path)

    assert [entry.split(' (')[0] for entry in found] == ['Luck', 'Luck/Logs', 'Luck/Logs/Luck-Debug.log']
    assert '4 bytes' in found[2]


def testTheBuildDoesNotTouchTheUserFolder(docsBuild):
    result, userDir, outputDir = docsBuild
    found = userFolderContents(userDir)
    assert found == [], 'The documentation build wrote in the user folder:\n' + '\n'.join(found)


def objectIds(outputDir, page):
    """Ids of the classes, functions and members documented on a page of the reference."""
    text = (outputDir / 'reference' / f'{page}.html').read_text(encoding='utf-8')
    return set(re.findall(r'<dt class="sig sig-object py" id="([^"]+)"', text))


def testMainWindowListsOnlyTheMembersOfItsModule(docsBuild):
    result, userDir, outputDir = docsBuild
    mainWindowIds = objectIds(outputDir, 'MyPackages.MainWindow')
    assert 'MyPackages.MainWindow.MainWindow.restartApp' in mainWindowIds
    assert 'MyPackages.MainWindow.MainWindow.runQueries' not in mainWindowIds
    assert 'MyPackages.utils.execute_methods.runQueries' in objectIds(outputDir, 'MyPackages.utils.execute_methods')


def homeText():
    return (docsSourceDir / 'index.rst').read_text(encoding='utf-8')


def testTheHomePageIsNotTheQuickstartText():
    text = homeText()
    assert 'sphinx-quickstart' not in text
    assert 'Add your content' not in text
    assert 'LUCK' in text.splitlines()[0]


def testTheHomePageLinksToTheRestOfTheDocumentation():
    links = re.findall(r'<(https://[^>]+)>`_', homeText())
    assert repoAddress + 'wiki' in links
    for document in linkedDocuments:
        assert repoAddress + 'blob/main/' + document in links, document
    for link in links:
        if link.startswith(repoAddress + 'blob/main/'):
            assert (repoDir / link.removeprefix(repoAddress + 'blob/main/')).is_file(), link


def testTheHomePageLeadsToEveryArea(docsBuild):
    result, userDir, outputDir = docsBuild
    areas = re.findall(r'^(.+)\n-+\n', (referenceDir / 'index.rst').read_text(encoding='utf-8'), flags=re.M)
    homeLinks = re.findall(r'href="reference/index\.html#[^"]+">([^<]+)<', (outputDir / 'index.html').read_text(encoding='utf-8'))
    assert len(areas) == 7
    assert homeLinks == areas


def testTheGuidesLinkToTheReference():
    wikiDir = repoDir / 'docs' / 'wiki'
    assert '(EN-Development-setup-and-tests#code-reference)' in (wikiDir / 'EN-Architecture.md').read_text(encoding='utf-8')
    assert '(ES-Entorno-de-desarrollo-y-pruebas#referencia-del-código)' in (wikiDir / 'ES-Arquitectura.md').read_text(encoding='utf-8')
    for page in ('EN-Development-setup-and-tests.md', 'ES-Entorno-de-desarrollo-y-pruebas.md'):
        assert 'docs/source/reference' in (wikiDir / page).read_text(encoding='utf-8'), page
    assert 'docs/source/reference' in (repoDir / 'docs' / 'DEVELOPMENT.md').read_text(encoding='utf-8')


# --- Publishing workflow --------------------------------------------------------------------

workflowFile = repoDir / '.github' / 'workflows' / 'docs.yml'


@pytest.fixture(scope='module')
def workflowText():
    return workflowFile.read_text(encoding='utf-8')


@pytest.fixture(scope='module')
def workflow(workflowText):
    return yaml.safe_load(workflowText)


def testTheReferenceIsPublishedFromTheDefaultBranchOrByHand(workflow):
    #YAML 1.1 reads the key "on" as True
    triggers = workflow.get('on', workflow.get(True))
    assert triggers['push']['branches'] == ['main']
    assert {'docs/source/**', 'src/**', 'requirements-docs.txt'} <= set(triggers['push']['paths'])
    assert 'workflow_dispatch' in triggers
    assert 'pull_request' not in triggers


def testTheWorkflowBuildsAsTheTestsDo(workflow):
    steps = workflow['jobs']['build']['steps']
    commands = '\n'.join(step.get('run', '') for step in steps)
    assert 'python -m pip install -r requirements-docs.txt' in commands
    buildStep = next(step for step in steps if 'sphinx' in step.get('run', ''))
    assert buildStep['run'] == 'python -m sphinx -W -b html docs/source docs/build/html'
    assert buildStep['env']['QT_QPA_PLATFORM'] == 'offscreen'
    uploadStep = next(step for step in steps if 'upload-pages-artifact' in step.get('uses', ''))
    assert uploadStep['with']['path'] == 'docs/build/html'


def testOnlyTheDeployJobMayWriteToPages(workflow, workflowText):
    assert workflow['permissions'] == {'contents': 'read'}
    assert 'permissions' not in workflow['jobs']['build']
    deploy = workflow['jobs']['deploy']
    assert deploy['needs'] == 'build'
    assert deploy['permissions'] == {'pages': 'write', 'id-token': 'write'}
    assert deploy['environment']['name'] == 'github-pages'
    assert 'secrets.' not in workflowText


def testTheWorkflowActionsArePinnedToACommit(workflowText):
    actions = re.findall(r'uses:\s*(\S+)', workflowText)
    assert actions
    assert all(re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', action) for action in actions)


def testTheGuidesNameTheWorkflow():
    for path in (repoDir / 'docs' / 'DEVELOPMENT.md', repoDir / 'docs' / 'wiki' / 'EN-Development-setup-and-tests.md',
                 repoDir / 'docs' / 'wiki' / 'ES-Entorno-de-desarrollo-y-pruebas.md'):
        assert '.github/workflows/docs.yml' in path.read_text(encoding='utf-8'), path.name
