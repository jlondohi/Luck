"""PyInstaller build of LUCK (LUCK-100).

The build is defined by packaging/pyinstaller/luck.spec and run by packaging/build.py.
These tests check, without building, that the application folder is resolved in the
same place where the build puts ``resources``, the version given to the executable, and
the check of a build folder. The build itself is checked by running packaging/build.py.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

import Luck
from MyPackages.AppPaths import AppPaths

repoDir = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def luckBuild():
    """packaging/build.py, loaded by its path as luck.spec does."""
    moduleSpec = importlib.util.spec_from_file_location('luckBuild', repoDir / 'packaging' / 'build.py')
    module = importlib.util.module_from_spec(moduleSpec)
    moduleSpec.loader.exec_module(module)
    return module


def testFromTheSourceTheApplicationFolderIsTheFolderOfLuckPy(srcPath, monkeypatch):
    monkeypatch.delattr(sys, 'frozen', raising=False)

    assert Luck.resolveBaseDir() == srcPath
    assert AppPaths(Luck.resolveBaseDir()).settingsDir.is_dir()


def testInTheBuildTheApplicationFolderIsWherePyInstallerPutsTheData(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, '_MEIPASS', str(tmp_path / 'Luck' / '_internal'), raising=False)

    assert Luck.resolveBaseDir() == (tmp_path / 'Luck' / '_internal').resolve()


def testTheBuildPutsResourcesWhereTheApplicationLooksForIt(luckBuild, tmp_path, monkeypatch):
    #The spec copies resources into the contents folder, which is sys._MEIPASS at run time
    appDir = tmp_path / 'Luck'
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, '_MEIPASS', str(appDir / luckBuild.contentsFolder), raising=False)

    expected = appDir / luckBuild.contentsFolder / luckBuild.resourcesDir.name
    assert AppPaths(Luck.resolveBaseDir()).resourcesDir == expected.resolve()


def testTheBuildUsesTheDistributedResourcesAndVersion(luckBuild, srcPath):
    assert luckBuild.srcDir == srcPath
    assert luckBuild.resourcesDir == AppPaths(srcPath).resourcesDir
    assert luckBuild.versionFile == AppPaths(srcPath).settingsDir / 'version.yaml'
    assert luckBuild.specFile.is_file()
    for name in luckBuild.distributedDocuments:
        assert (repoDir / name).is_file(), name


def testTheVersionIsReadFromVersionYaml(luckBuild, tmp_path):
    versionFile = tmp_path / 'version.yaml'
    versionFile.write_text('version: 1.2.3\nrelease_date: 2026-12-09\n', encoding='utf-8')

    assert luckBuild.readVersion(versionFile) == '1.2.3'
    assert luckBuild.versionTuple(luckBuild.readVersion()) == tuple(
        int(part) for part in luckBuild.readVersion().split('.')) + (0,)


def testAVersionYamlWithoutVersionIsAnError(luckBuild, tmp_path):
    versionFile = tmp_path / 'version.yaml'
    versionFile.write_text('release_date: 2026-12-09\n', encoding='utf-8')

    with pytest.raises(ValueError):
        luckBuild.readVersion(versionFile)


@pytest.mark.parametrize('optimize', [0, 1, 2])
def testTheInterpreterRunsWithTheOptimizationOfTheBytecode(luckBuild, optimize):
    #As PyInstaller does for --optimize on its command line: one 'O' option per level
    assert luckBuild.interpreterOptions(optimize) == [('O', None, 'OPTION')] * optimize


@pytest.mark.parametrize('optimize', [-1, 3])
def testAnInvalidOptimizationLevelIsAnError(luckBuild, optimize):
    with pytest.raises(ValueError):
        luckBuild.interpreterOptions(optimize)


def testTheSpecPassesTheInterpreterOptionsToTheExecutable(luckBuild):
    spec = luckBuild.specFile.read_text(encoding='utf-8')

    assert 'luckBuild.interpreterOptions(specArgs.optimize)' in spec
    assert 'optimize=specArgs.optimize' in spec


@pytest.mark.parametrize('version, expected', [
    ('1.1.0', (1, 1, 0, 0)),
    ('1.2.0', (1, 2, 0, 0)),
    ('10.0.65535', (10, 0, 65535, 0)),
])
def testTheWindowsVersionHasAFourthNumberZero(luckBuild, version, expected):
    assert luckBuild.versionTuple(version) == expected


@pytest.mark.parametrize('version', ['1.1', '1.1.0.2', '1.1.x', 'v1.1.0', '1.1.65536', ''])
def testAnInvalidVersionIsAnError(luckBuild, version):
    with pytest.raises(ValueError):
        luckBuild.versionTuple(version)


def makeBuildFolder(luckBuild, appDir, sourceResources):
    """Create a fake build folder with the executable, the resources and the documents."""
    luckBuild.executablePath(appDir).parent.mkdir(parents=True)
    luckBuild.executablePath(appDir).write_bytes(b'')
    for item in sourceResources.rglob('*'):
        if item.is_file():
            target = appDir / luckBuild.contentsFolder / 'resources' / item.relative_to(sourceResources)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.read_bytes())
    for name in luckBuild.distributedDocuments:
        (appDir / name).write_text(name, encoding='utf-8')


@pytest.fixture
def sourceResources(tmp_path):
    folder = tmp_path / 'src' / 'resources'
    (folder / 'settings').mkdir(parents=True)
    (folder / 'settings' / 'version.yaml').write_text('version: 1.1.0\n', encoding='utf-8')
    (folder / 'icons').mkdir()
    (folder / 'icons' / 'icon.png').write_bytes(b'png')
    return folder


def testACompleteBuildHasNoProblems(luckBuild, tmp_path, sourceResources):
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)

    assert luckBuild.checkBuild(appDir, sourceResources) == []


def testTheCheckReportsEachMissingPart(luckBuild, tmp_path, sourceResources):
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    luckBuild.executablePath(appDir).unlink()
    (appDir / luckBuild.contentsFolder / 'resources' / 'icons' / 'icon.png').unlink()
    (appDir / 'LICENSE').unlink()

    problems = luckBuild.checkBuild(appDir, sourceResources)

    assert problems == [f'Missing executable: {luckBuild.executablePath(appDir).name}',
                        'Missing resource: icons/icon.png',
                        'Missing document: LICENSE']


def testResourcesNextToTheExecutableAreNotEnough(luckBuild, tmp_path, sourceResources):
    #The layout of the old build scripts: the application looks in _internal
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    (appDir / luckBuild.contentsFolder / 'resources').rename(appDir / 'resources')

    assert 'Missing resource: settings/version.yaml' in luckBuild.checkBuild(appDir, sourceResources)


def testTheRealResourcesAreCheckedFileByFile(luckBuild):
    #Every distributed file is listed by the check of an empty folder
    problems = luckBuild.checkBuild(Path('missing-build-folder'))
    resourceFiles = [item for item in luckBuild.resourcesDir.rglob('*') if item.is_file()]

    assert len([problem for problem in problems if problem.startswith('Missing resource:')]) == len(resourceFiles)
    assert 'Missing resource: settings/version.yaml' in problems
