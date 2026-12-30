# SPDX-License-Identifier: GPL-3.0-or-later
"""PyInstaller build of LUCK.

The build is defined by packaging/pyinstaller/luck.spec and run by packaging/build.py.
These tests check, without building, that the application folder is resolved in the
same place where the build puts ``resources``, the version given to the executable, and
the check of a build folder. The build itself is checked by running packaging/build.py.
"""
import importlib.util
import re
import struct
import sys
from pathlib import Path

import pytest

import Luck
from MyPackages.AppPaths import AppPaths

repoDir = Path(__file__).resolve().parents[2]
#requirements-dev.txt does not install PyInstaller, nor setuptools, which comes with it
withoutBuildTools = 'Needs the build tools of requirements-build.txt'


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
    assert (AppPaths(srcPath).resourcesDir / luckBuild.adminPolicy).is_file()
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


def testTheLibrariesThatLuckDoesNotUseAreLeftOutOfTheBuild(luckBuild):
    #polars can use them, so their hooks would bring them when they are installed
    spec = luckBuild.specFile.read_text(encoding='utf-8')

    assert "unusedLibraries = ['pandas', 'pyarrow', 'numpy']" in spec
    assert 'excludes=developmentPackages + unusedLibraries' in spec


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


@pytest.mark.parametrize('platform, expected', [('win32', 'Luck-cli.exe'), ('linux', None)])
def testOnlyTheWindowsBuildHasAConsoleExecutable(luckBuild, monkeypatch, tmp_path, platform, expected):
    monkeypatch.setattr(luckBuild.sys, 'platform', platform)
    path = luckBuild.consoleExecutablePath(tmp_path)
    assert (path.name if path else None) == expected


def testTheSpecBuildsTheConsoleExecutableOnWindowsInTheSameFolder(luckBuild):
    spec = luckBuild.specFile.read_text(encoding='utf-8')

    assert 'if isWindows:' in spec and 'console=True' in spec and 'console=False' in spec
    assert 'name=luckBuild.consoleAppName' in spec
    assert 'luckBuild.windowsVersionInfo(luckBuild.readVersion(), luckBuild.consoleAppName)' in spec
    #Both executables in one folder, sharing its libraries and resources
    assert 'COLLECT(\n    *executables,' in spec.replace('\r\n', '\n')


@pytest.mark.skipif(sys.platform != 'win32', reason='The version resource is built with the Windows tools of PyInstaller')
def testTheConsoleExecutableHasItsOwnNameInItsVersion(luckBuild):
    pytest.importorskip('PyInstaller', reason=withoutBuildTools)
    text = str(luckBuild.windowsVersionInfo('1.3.0', luckBuild.consoleAppName))
    assert "'OriginalFilename', 'Luck-cli.exe'" in text and "'InternalName', 'Luck-cli'" in text
    assert '(command line)' in text
    assert "'OriginalFilename', 'Luck.exe'" in str(luckBuild.windowsVersionInfo('1.3.0'))


def testTheCheckOfAWindowsBuildWantsBothExecutables(luckBuild, tmp_path, sourceResources, monkeypatch):
    monkeypatch.setattr(luckBuild.sys, 'platform', 'win32')
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    assert luckBuild.checkBuild(appDir, sourceResources) == []
    (appDir / 'Luck-cli.exe').unlink()

    assert luckBuild.checkBuild(appDir, sourceResources) == ['Missing executable: Luck-cli.exe']


def testABuildCanLeaveTheDefaultPackOut(luckBuild, tmp_path, sourceResources):
    pack = sourceResources / luckBuild.defaultPackFolder
    pack.mkdir(parents=True)
    (pack / 'pack.yaml').write_text('id: default', encoding='utf-8')
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    assert luckBuild.checkBuild(appDir, sourceResources) == []
    assert luckBuild.checkBuild(appDir, sourceResources, defaultPack=False) == ['Not wanted in the build: packs/default']
    built = appDir / luckBuild.contentsFolder / sourceResources.name / luckBuild.defaultPackFolder
    (built / 'pack.yaml').unlink()
    built.rmdir()
    assert luckBuild.checkBuild(appDir, sourceResources, defaultPack=False) == []
    assert luckBuild.checkBuild(appDir, sourceResources) == ['Missing resource: packs/default/pack.yaml']


class FakeCompleted:
    """The result of subprocess.run."""

    def __init__(self, returncode, stdout, stderr=b''):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


@pytest.mark.parametrize('result, problem', [
    (FakeCompleted(0, b'usage: Luck [-h] [--silent] ...'), None),
    (FakeCompleted(0, b''), 'did not print its options'),
    (FakeCompleted(1, b'usage: Luck [--silent]', b'boom'), 'did not print its options (code 1)'),
    (OSError('blocked by a policy'), 'did not run: blocked by a policy'),
])
def testTheConsoleExecutableMustPrintItsOptions(luckBuild, tmp_path, monkeypatch, result, problem):
    monkeypatch.setattr(luckBuild.sys, 'platform', 'win32')
    calls = []

    def fakeRun(command, **options):
        calls.append(command)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(luckBuild.subprocess, 'run', fakeRun)
    problems = luckBuild.consoleTest(tmp_path)

    assert calls == [[str(tmp_path / 'Luck-cli.exe'), '--help']]
    assert (problems == []) if problem is None else (len(problems) == 1 and problem in problems[0])


@pytest.mark.parametrize('code', [4551, 1260])
def testAnExecutableThatAPolicyBlocksIsNotAProblemOfTheBuild(luckBuild, tmp_path, monkeypatch, capsys, code):
    monkeypatch.setattr(luckBuild.sys, 'platform', 'win32')
    error = OSError('blocked')
    error.winerror = code

    def fakeRun(command, **options):
        raise error

    monkeypatch.setattr(luckBuild.subprocess, 'run', fakeRun)

    assert luckBuild.consoleTest(tmp_path) == []
    assert 'Luck-cli.exe was not checked' in capsys.readouterr().out


def testTheLinuxBuildHasNoConsoleTest(luckBuild, tmp_path, monkeypatch):
    monkeypatch.setattr(luckBuild.sys, 'platform', 'linux')
    monkeypatch.setattr(luckBuild.subprocess, 'run', lambda *args, **options: pytest.fail('run'))
    assert luckBuild.consoleTest(tmp_path) == []


def makeBuildFolder(luckBuild, appDir, sourceResources):
    """Create a fake build folder with the executable, the resources and the documents."""
    luckBuild.executablePath(appDir).parent.mkdir(parents=True)
    luckBuild.executablePath(appDir).write_bytes(b'')
    if luckBuild.consoleExecutablePath(appDir) is not None:
        luckBuild.consoleExecutablePath(appDir).write_bytes(b'')
    for item in sourceResources.rglob('*'):
        if item.is_file():
            target = appDir / luckBuild.contentsFolder / 'resources' / item.relative_to(sourceResources)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.read_bytes())
    (appDir / luckBuild.contentsFolder / luckBuild.qtTranslations).parent.mkdir(parents=True, exist_ok=True)
    (appDir / luckBuild.contentsFolder / luckBuild.qtTranslations).write_bytes(b'')
    for name in ('Python-LICENSE.txt', 'README.md', *luckBuild.bundledPackages):
        (appDir / luckBuild.licensesFolder / name).mkdir(parents=True)
    (appDir / 'admin').mkdir(parents=True, exist_ok=True)
    for name in (*luckBuild.distributedDocuments, luckBuild.adminPolicy):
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


def testTheLicenseOfEveryBundledPackageIsKnown(luckBuild):
    """The packages of requirements.txt and the ones that they need, on Windows and Linux."""
    import importlib.metadata
    normal = lambda name: re.sub(r'[-_.]+', '-', name).lower()
    declared = re.findall(r'^([A-Za-z0-9_-]+)==', (repoDir / 'requirements.txt').read_text(encoding='utf-8'), re.M)
    waiting, needed = [normal(name) for name in declared], set()
    while waiting:
        name = waiting.pop()
        if name in needed:
            continue
        needed.add(name)
        waiting += [normal(re.match(r'[A-Za-z0-9_.-]+', entry)[0]) for entry in importlib.metadata.requires(name) or ()
                    if 'extra ==' not in entry]

    #PyInstaller adds its bootloader and setuptools
    assert {normal(name) for name in luckBuild.bundledPackages} == needed | {'setuptools', 'pyinstaller'}


def testTheLicensesOfTheLibrariesAreCopied(luckBuild, tmp_path):
    pytest.importorskip('PyInstaller', reason=withoutBuildTools)
    (tmp_path / luckBuild.contentsFolder).mkdir()

    luckBuild.addLibraryLicenses(tmp_path)

    folder = tmp_path / luckBuild.licensesFolder
    text = (folder / 'README.md').read_text(encoding='utf-8')
    assert 'PYTHON SOFTWARE FOUNDATION LICENSE' in (folder / 'Python-LICENSE.txt').read_text(encoding='utf-8').upper()
    for name in luckBuild.bundledPackages:
        assert f'| {name} | ' in text
        assert name == 'PyQt6' or any(item.stat().st_size > 200 for item in (folder / name).iterdir()), name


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



#Executable stack of the Linux libraries

def makeElf(path, is64=True, little=True, stackFlags=0x6, withStack=True):
    """Write a minimal ELF file: its header and two program headers (PT_LOAD, then PT_GNU_STACK
    with ``stackFlags``, or a second PT_LOAD), followed by some content."""
    order = '<' if little else '>'
    headerSize, entrySize = (64, 56) if is64 else (52, 32)
    header = bytearray(headerSize)
    header[:6] = b'\x7fELF' + bytes([2 if is64 else 1, 1 if little else 2])
    if is64:
        struct.pack_into(order + 'Q', header, 0x20, headerSize)
        struct.pack_into(order + 'HH', header, 0x36, entrySize, 2)
    else:
        struct.pack_into(order + 'I', header, 0x1C, headerSize)
        struct.pack_into(order + 'HH', header, 0x2A, entrySize, 2)
    table = bytearray(entrySize * 2)
    flagsField = 4 if is64 else 24
    struct.pack_into(order + 'I', table, 0, 1)
    struct.pack_into(order + 'I', table, flagsField, 0x5)
    struct.pack_into(order + 'I', table, entrySize, 0x6474E551 if withStack else 1)
    struct.pack_into(order + 'I', table, entrySize + flagsField, stackFlags)
    path.write_bytes(bytes(header) + bytes(table) + b'content' * 10)
    return headerSize + entrySize + flagsField


@pytest.mark.parametrize('is64, little', [(True, True), (False, True), (True, False), (False, False)])
def testTheExecutableStackFlagIsRemovedAndNothingElse(luckBuild, tmp_path, is64, little):
    library = tmp_path / 'libpython3.13.so.1.0'
    position = makeElf(library, is64, little, stackFlags=0x7)
    before = library.read_bytes()

    assert luckBuild.executableStackFlags(library) == position
    assert luckBuild.clearExecutableStack(library)

    after = library.read_bytes()
    order = '<' if little else '>'
    assert struct.unpack_from(order + 'I', after, position)[0] == 0x6
    assert [i for i in range(len(before)) if before[i] != after[i]] == [position if little else position + 3]
    assert luckBuild.executableStackFlags(library) is None


def testALibraryWithoutTheFlagIsNotChanged(luckBuild, tmp_path):
    library = tmp_path / 'libother.so'
    makeElf(library, stackFlags=0x6)
    noStack = tmp_path / 'libold.so'
    makeElf(noStack, withStack=False)
    before = library.read_bytes(), noStack.read_bytes()

    assert not luckBuild.clearExecutableStack(library)
    assert not luckBuild.clearExecutableStack(noStack)
    assert (library.read_bytes(), noStack.read_bytes()) == before


@pytest.mark.parametrize('content', [b'', b'\x7fELF', b'MZ' + bytes(100), b'resource: text\n',
                                     b'\x7fELF\x03\x01' + bytes(100)])
def testFilesThatAreNotELFAreIgnored(luckBuild, tmp_path, content):
    other = tmp_path / 'file'
    other.write_bytes(content)

    assert luckBuild.executableStackFlags(other) is None
    assert not luckBuild.clearExecutableStack(other)
    assert other.read_bytes() == content


def testTheCheckReportsALibraryThatAsksForAnExecutableStack(luckBuild, tmp_path, sourceResources):
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    library = appDir / luckBuild.contentsFolder / 'libpython3.13.so.1.0'
    makeElf(library, stackFlags=0x7)

    assert luckBuild.checkBuild(appDir, sourceResources) == [
        'Asks for an executable stack (glibc 2.41 and later refuse it): _internal/libpython3.13.so.1.0']
    assert luckBuild.executableStackFiles(appDir) == [library]

    luckBuild.clearExecutableStack(library)

    assert luckBuild.checkBuild(appDir, sourceResources) == []


@pytest.mark.skipif(sys.platform == 'win32', reason='Symbolic links need privileges on Windows')
def testALinkToALibraryIsNotCheckedTwice(luckBuild, tmp_path):
    library = tmp_path / 'libpython3.13.so.1.0'
    makeElf(library, stackFlags=0x7)
    (tmp_path / 'libpython3.13.so').symlink_to(library.name)

    assert luckBuild.executableStackFiles(tmp_path) == [library]


#Linux package

def desktopEntry(text):
    """Keys of the [Desktop Entry] group of a .desktop file."""
    lines = text.splitlines()
    assert lines[0] == '[Desktop Entry]'
    return dict(line.split('=', 1) for line in lines[1:] if line and not line.startswith('#'))


def testTheMenuEntryTemplateStartsTheExecutableOfTheFolder(luckBuild):
    entry = desktopEntry((luckBuild.linuxFilesDir / luckBuild.desktopTemplateName).read_text(encoding='utf-8'))

    assert entry['Type'] == 'Application'
    assert entry['Exec'] == f'"@APPDIR@/{luckBuild.appName}" %F'
    #The file manager offers LUCK for the SQL files, with the two names of their kind
    assert entry['MimeType'] == 'application/sql;text/x-sql;'
    assert entry['Icon'] == f'@APPDIR@/{luckBuild.linuxIconName}'
    assert entry['Terminal'] == 'false'
    assert entry['Name'] == luckBuild.productName
    assert entry['StartupWMClass'] == luckBuild.appName
    assert 'Database' in entry['Categories'].split(';')


def testTheIconOfThePackageIsTheIconOfTheApplication(luckBuild):
    assert luckBuild.appIconFile.read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'


def testTheLinuxPackageIsNamedByVersionAndMachine(luckBuild):
    path = luckBuild.linuxPackagePath('1.2.0', 'x86_64')

    assert path == luckBuild.distDir / 'Luck-1.2.0-linux-x86_64.tar.gz'


@pytest.fixture
def linuxPackage(luckBuild, tmp_path, sourceResources):
    """A Linux package built from a fake build folder."""
    appDir = tmp_path / 'dist' / 'Luck'
    makeBuildFolder(luckBuild, appDir, sourceResources)
    #The executable of the Linux build has no extension, whatever system runs the test
    (appDir / luckBuild.appName).write_bytes(b'')
    return luckBuild.packageLinux(appDir, tmp_path / 'dist' / 'Luck-1.2.0-linux-x86_64.tar.gz')


def testTheLinuxPackageIsComplete(luckBuild, linuxPackage):
    assert luckBuild.checkLinuxPackage(linuxPackage) == []


def testTheLinuxPackageHasOneFolderWithTheDesktopFiles(luckBuild, linuxPackage):
    import tarfile
    with tarfile.open(linuxPackage, 'r:gz') as tar:
        members = {member.name: member for member in tar.getmembers()}

    assert {Path(name).parts[0] for name in members} == {'Luck'}
    assert members['Luck/install-desktop-entry.sh'].mode == 0o755
    assert members['Luck/Luck'].mode == 0o755
    assert all(member.uid == 0 and member.uname == '' for member in members.values())
    assert 'Luck/_internal/resources/settings/version.yaml' in members


def testTheTextFilesOfThePackageHaveUnixLineEnds(luckBuild, linuxPackage):
    import tarfile
    with tarfile.open(linuxPackage, 'r:gz') as tar:
        for name in (luckBuild.installScriptName, luckBuild.desktopTemplateName):
            content = tar.extractfile(f'Luck/{name}').read()
            assert b'\r' not in content
    assert content.startswith(b'[Desktop Entry]\n')


def testTheCheckReportsWhatThePackageMisses(luckBuild, tmp_path):
    import tarfile
    archive = tmp_path / 'broken.tar.gz'
    script = tmp_path / 'script'
    script.write_bytes(b'')
    with tarfile.open(archive, 'w:gz') as tar:
        info = tar.gettarinfo(script, arcname='Luck/install-desktop-entry.sh')
        info.mode = 0o644
        with open(script, 'rb') as file:
            tar.addfile(info, file)
        tar.add(script, arcname='other/file')

    problems = luckBuild.checkLinuxPackage(archive)

    assert 'Entry outside the Luck folder: other/file' in problems
    assert 'Missing in the package: Luck' in problems
    assert 'Not executable in the package: install-desktop-entry.sh' in problems
    assert 'Missing in the package: luck.png' in problems
    assert 'Missing in the package: LICENSE' in problems


linuxOnly = pytest.mark.skipif(not sys.platform.startswith('linux'), reason='The menu entry script runs on Linux')


def runInstallScript(appDir, dataHome, *args):
    import os
    import subprocess
    env = dict(os.environ, XDG_DATA_HOME=str(dataHome))
    return subprocess.run([str(appDir / 'install-desktop-entry.sh'), *args], env=env,
                          capture_output=True, text=True)


@pytest.fixture
def extractedPackage(linuxPackage, tmp_path):
    import tarfile
    target = tmp_path / 'my apps & tools'
    target.mkdir()
    with tarfile.open(linuxPackage, 'r:gz') as tar:
        tar.extractall(target, filter='data')
    return target / 'Luck'


@linuxOnly
def testTheScriptInstallsTheMenuEntryOfTheExtractedFolder(luckBuild, extractedPackage, tmp_path):
    dataHome = tmp_path / 'data'

    result = runInstallScript(extractedPackage, dataHome)

    assert result.returncode == 0, result.stderr
    entry = desktopEntry((dataHome / 'applications' / 'luck.desktop').read_text(encoding='utf-8'))
    assert entry['Exec'] == f'"{extractedPackage.resolve()}/Luck" %F'
    assert entry['Icon'] == f'{extractedPackage.resolve()}/luck.png'


@linuxOnly
def testTheScriptRemovesTheMenuEntry(luckBuild, extractedPackage, tmp_path):
    dataHome = tmp_path / 'data'
    runInstallScript(extractedPackage, dataHome)

    result = runInstallScript(extractedPackage, dataHome, '--uninstall')

    assert result.returncode == 0, result.stderr
    assert not (dataHome / 'applications' / 'luck.desktop').exists()


@linuxOnly
def testTheScriptRejectsAnUnknownOption(luckBuild, extractedPackage, tmp_path):
    result = runInstallScript(extractedPackage, tmp_path / 'data', '--other')

    assert result.returncode == 2
    assert not (tmp_path / 'data').exists()


@linuxOnly
def testTheScriptRejectsAFolderThatTheMenuEntryCannotQuote(luckBuild, extractedPackage, tmp_path):
    moved = extractedPackage.rename(extractedPackage.parent / 'cost$1')

    result = runInstallScript(moved, tmp_path / 'data')

    assert result.returncode == 1
    assert 'cannot contain' in result.stderr
