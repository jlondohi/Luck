"""Build LUCK with PyInstaller.

Usage, from the repository root and with the development environment active::

    python packaging/build.py [--optimize {0,1,2}] [--smoke-test] [--package]

The build is defined by ``packaging/pyinstaller/luck.spec``. This script cleans the
previous build, runs PyInstaller with that file, copies the license and the documents
that are distributed with the program, and checks the result. The application is left
in ``dist/Luck``: the executable, its ``_internal`` folder (Python, the libraries and
``resources``) and the documents. The same script works on Windows and Linux.

On Linux, ``--package`` also builds the distributed package: ``dist/Luck``,
with a menu entry template, the icon and the script that installs the entry, in
``dist/Luck-<version>-linux-<machine>.tar.gz``.

The functions are also used by ``luck.spec``, which loads this file by its path.
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import yaml

repoDir      = Path(__file__).resolve().parent.parent
srcDir       = repoDir / 'src'
resourcesDir = srcDir / 'resources'
versionFile  = resourcesDir / 'settings' / 'version.yaml'
specFile     = repoDir / 'packaging' / 'pyinstaller' / 'luck.spec'
distDir      = repoDir / 'dist'
workDir      = repoDir / 'build'

#Name of the executable and of its folder in dist
appName = 'Luck'
#Product name shown by Windows in the properties of the executable
productName = 'Luck - SQL Studio'
#Folder, next to the executable, where PyInstaller puts everything else (its default)
contentsFolder = '_internal'
#Documents of the repository root distributed next to the executable
distributedDocuments = ('LICENSE', 'README.md', 'TRADEMARK.md', 'PRIVACY-POLICY.md')
#Optimization level of the Python bytecode of the build: level 2 makes the build smaller,
#and LUCK and its exports run without errors under python -OO
defaultOptimize = 2
#Files of the Linux package added next to the executable: the menu entry
##template, the script that installs it for the user and the icon it shows
linuxFilesDir        = repoDir / 'packaging' / 'linux'
desktopTemplateName  = 'luck.desktop.in'
installScriptName    = 'install-desktop-entry.sh'
linuxIconName        = 'luck.png'
appIconFile          = resourcesDir / 'icons' / 'app' / 'icon.png'


def readVersion(path: Path = versionFile) -> str:
    """
    Return the version of LUCK, the ``version`` key of ``version.yaml``.

    Raises:
        ValueError: The file has no ``version`` key.
    """
    with open(path, 'r', encoding='utf-8') as file:
        data = yaml.safe_load(file) or {}
    version = data.get('version') if isinstance(data, dict) else None
    if not version:
        raise ValueError(f'{path} has no version key')
    return str(version)


def versionTuple(version: str) -> tuple[int, int, int, int]:
    """
    Return the four numbers of a Windows file version from a ``major.minor.patch``
    version: ``'1.1.0'`` gives ``(1, 1, 0, 0)``. The fourth number is always 0, as the
    Microsoft Store requires for the package version.

    Raises:
        ValueError: The version is not three numbers between 0 and 65535.
    """
    parts = version.strip().split('.')
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError(f'The version must be major.minor.patch, not {version!r}')
    numbers = tuple(int(part) for part in parts)
    if any(number > 65535 for number in numbers):
        raise ValueError(f'Each number of the version must be at most 65535: {version!r}')
    return (*numbers, 0)


def interpreterOptions(optimize: int) -> list[tuple[str, None, str]]:
    """
    Return the options of the interpreter of the build for the optimization level
    ``optimize``: one ``O`` per level, as ``python -O`` or ``python -OO``. Without them
    the bytecode is optimized but the interpreter runs as if it were not
    (``sys.flags.optimize`` is 0). PyInstaller adds them itself only for ``--optimize``
    given on its command line, not for the ``optimize`` of a spec file.
    """
    if optimize not in (0, 1, 2):
        raise ValueError(f'The optimization level must be 0, 1 or 2, not {optimize!r}')
    return [('O', None, 'OPTION')] * optimize


def windowsVersionInfo(version: str):
    """Return the version resource of the Windows executable for ``version``."""
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                     StringTable, VarFileInfo, VarStruct,
                                                     VSVersionInfo)
    numbers = versionTuple(version)
    text = '.'.join(str(number) for number in numbers)
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo([StringTable('040904B0', [
                StringStruct('CompanyName', 'Julian D. Londono H.'),
                StringStruct('FileDescription', productName),
                StringStruct('FileVersion', text),
                StringStruct('InternalName', appName),
                StringStruct('LegalCopyright', 'Copyright (C) 2024 Julian D. Londono H. Released under the GNU GPLv3.'),
                StringStruct('OriginalFilename', f'{appName}.exe'),
                StringStruct('ProductName', productName),
                StringStruct('ProductVersion', text),
            ])]),
            VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
        ])


def executablePath(appDir: Path) -> Path:
    """Return the path of the executable in the build folder ``appDir``."""
    return appDir / (f'{appName}.exe' if sys.platform == 'win32' else appName)


def checkBuild(appDir: Path, sourceResources: Path = resourcesDir) -> list[str]:
    """
    Check the build folder ``appDir``: the executable, every file of ``resources`` in
    the place where the application looks for it, and the distributed documents.

    Returns:
        list[str]: The problems found; empty when the build is complete.
    """
    problems = []
    if not executablePath(appDir).is_file():
        problems.append(f'Missing executable: {executablePath(appDir).name}')
    builtResources = appDir / contentsFolder / sourceResources.name
    for item in sorted(sourceResources.rglob('*')):
        if item.is_file() and not (builtResources / item.relative_to(sourceResources)).is_file():
            problems.append(f'Missing resource: {item.relative_to(sourceResources).as_posix()}')
    for name in distributedDocuments:
        if not (appDir / name).is_file():
            problems.append(f'Missing document: {name}')
    return problems


def folderSize(folder: Path) -> int:
    """Return the size in bytes of the files of ``folder``. Symbolic links, which the Linux
    build uses for some libraries, are not counted twice."""
    return sum(item.stat().st_size for item in folder.rglob('*') if item.is_file() and not item.is_symlink())


def smokeTest(appDir: Path, seconds: int = 20) -> list[str]:
    """
    Start the built application with an empty, temporary user folder and without a
    visible window (Qt ``offscreen`` platform), and check that it is still running
    after ``seconds`` and that its debug log has no error. The user's own settings are
    never touched.

    Returns:
        list[str]: The problems found; empty when the application started.
    """
    problems = []
    with tempfile.TemporaryDirectory(prefix='luck-smoke-') as userDir:
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', LOCALAPPDATA=userDir, XDG_DATA_HOME=userDir)
        process = subprocess.Popen([str(executablePath(appDir))], env=env, cwd=userDir,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            process.wait(timeout=seconds)
            output = process.stdout.read().decode(errors='replace')
            problems.append(f'The application ended with code {process.returncode}: {output.strip()}')
        except subprocess.TimeoutExpired:
            pass
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdout.close()
        logFile = Path(userDir) / 'Luck' / 'Logs' / 'Luck-Debug.log'
        if not logFile.is_file():
            problems.append('The application did not write its debug log')
        else:
            for line in logFile.read_text(encoding='utf-8', errors='replace').splitlines():
                if '[ERROR]' in line or '[CRITICAL]' in line:
                    problems.append(f'Debug log: {line}')
        #Windows releases the files of the folder a moment after the process ends
        time.sleep(1)
    return problems


def linuxPackagePath(version: str, machine: str | None = None) -> Path:
    """Return the path of the Linux package of ``version``: ``dist/Luck-<version>-linux-<machine>.tar.gz``."""
    return distDir / f'{appName}-{version}-linux-{machine or platform.machine()}.tar.gz'


def addLinuxDesktopFiles(appDir: Path) -> None:
    """
    Copy next to the executable of ``appDir`` the menu entry template, the script that
    installs it and the icon. The text files are written with Unix line ends,
    whatever the checkout of the repository uses, and the script is made executable.
    """
    for name in (desktopTemplateName, installScriptName):
        text = (linuxFilesDir / name).read_text(encoding='utf-8').replace('\r\n', '\n')
        (appDir / name).write_bytes(text.encode('utf-8'))
    (appDir / installScriptName).chmod(0o755)
    shutil.copy2(appIconFile, appDir / linuxIconName)


def packageLinux(appDir: Path, archive: Path) -> Path:
    """
    Add the desktop files to the build folder ``appDir`` and compress it into
    ``archive``, a ``.tar.gz`` whose only top folder is ``Luck``. The owner of every
    file is left empty and the executable and the script are executable whatever the
    system that builds the archive; symbolic links are kept as links.

    Returns:
        Path: ``archive``.
    """
    addLinuxDesktopFiles(appDir)
    #The executable of the Linux build has no extension
    executables = {f'{appName}/{appName}', f'{appName}/{installScriptName}'}

    def normalize(member: tarfile.TarInfo) -> tarfile.TarInfo:
        member.uid = member.gid = 0
        member.uname = member.gname = ''
        if member.name in executables:
            member.mode = 0o755
        return member

    archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, 'w:gz') as tar:
        tar.add(appDir, arcname=appName, filter=normalize)
    return archive


def checkLinuxPackage(archive: Path) -> list[str]:
    """
    Check the Linux package ``archive``: every entry inside the ``Luck`` folder, and
    the executable, the menu entry files, the icon and the documents present, with the
    executable and the script executable.

    Returns:
        list[str]: The problems found; empty when the package is complete.
    """
    problems = []
    with tarfile.open(archive, 'r:gz') as tar:
        members = {member.name: member for member in tar.getmembers()}
    for name in members:
        parts = Path(name).parts
        if name.startswith('/') or '..' in parts or parts[0] != appName:
            problems.append(f'Entry outside the {appName} folder: {name}')
    for name in (appName, installScriptName, desktopTemplateName, linuxIconName, *distributedDocuments):
        member = members.get(f'{appName}/{name}')
        if member is None or not member.isfile():
            problems.append(f'Missing in the package: {name}')
        elif name in (appName, installScriptName) and not member.mode & 0o111:
            problems.append(f'Not executable in the package: {name}')
    return problems


def build(optimize: int) -> Path:
    """Clean the previous build, run PyInstaller and copy the documents. Return the build folder."""
    appDir = distDir / appName
    for folder in (appDir, workDir / 'luck'):
        if folder.exists():
            shutil.rmtree(folder)
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--distpath', str(distDir), '--workpath', str(workDir),
                    str(specFile), '--', '--optimize', str(optimize)],
                   cwd=repoDir, check=True)
    for name in distributedDocuments:
        shutil.copy2(repoDir / name, appDir / name)
    return appDir


def main() -> int:
    parser = argparse.ArgumentParser(description='Build LUCK with PyInstaller.')
    parser.add_argument('--optimize', type=int, choices=(0, 1, 2), default=defaultOptimize,
                        help=f'Optimization level of the Python bytecode (default {defaultOptimize}).')
    parser.add_argument('--smoke-test', action='store_true',
                        help='Start the built application with a temporary user folder and check it runs.')
    parser.add_argument('--package', action='store_true',
                        help='Linux only: also build the .tar.gz package with the menu entry.')
    args = parser.parse_args()
    if args.package and not sys.platform.startswith('linux'):
        parser.error('--package builds the Linux package; the Windows package is not available yet.')

    start = time.perf_counter()
    appDir = build(args.optimize)
    print(f'Build of LUCK {readVersion()} in {appDir} '
          f'({folderSize(appDir) / 2**20:.1f} MiB, {time.perf_counter() - start:.0f} s, optimize={args.optimize})')

    problems = checkBuild(appDir)
    if args.smoke_test and not problems:
        problems = smokeTest(appDir)
    if args.package and not problems:
        archive = packageLinux(appDir, linuxPackagePath(readVersion()))
        problems = checkLinuxPackage(archive)
        if not problems:
            print(f'Package: {archive} ({archive.stat().st_size / 2**20:.1f} MiB)')
    for problem in problems:
        print(f'ERROR: {problem}', file=sys.stderr)
    if problems:
        return 1
    print('The build is complete' + (' and the application starts.' if args.smoke_test else '.'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
