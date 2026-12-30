# SPDX-License-Identifier: GPL-3.0-or-later
"""Build LUCK with PyInstaller.

Usage, from the repository root and with the development environment active::

    python packaging/build.py [--optimize {0,1,2}] [--smoke-test] [--package]

The build is defined by ``packaging/pyinstaller/luck.spec``. This script cleans the
previous build, runs PyInstaller with that file, copies the license and the documents
that are distributed with the program, and checks the result. The application is left
in ``dist/Luck``: the executable, its ``_internal`` folder (Python, the libraries and
``resources``) and the documents. The same script works on Windows and Linux.

On Windows the folder has a second executable, ``Luck-cli.exe``: the same program with a
console, for the command line, whose messages the windowed ``Luck.exe`` cannot show. The
check runs it with ``--help``.

On Linux, the libraries of the build that ask for an executable stack lose that flag:
glibc 2.41 and later refuse to load them, and LUCK would not start (the Python library
of some interpreters has it, though Python never needs it). The check of the build
fails if a library still asks for it.

On Linux, ``--package`` also builds the distributed package: ``dist/Luck``,
with a menu entry template, the icon and the script that installs the entry, in
``dist/Luck-<version>-linux-<machine>.tar.gz``.

The functions are also used by ``luck.spec``, which loads this file by its path.
"""
import argparse
import importlib.metadata
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import time
from pathlib import Path

import yaml

repoDir      = Path(__file__).resolve().parent.parent
srcDir       = repoDir / 'src'
resourcesDir = srcDir / 'resources'
versionFile  = resourcesDir / 'settings' / 'version.yaml'
#Default pack of LUCK, in the resources: a build can leave it out
defaultPackFolder = Path('packs') / 'default'
specFile     = repoDir / 'packaging' / 'pyinstaller' / 'luck.spec'
distDir      = repoDir / 'dist'
workDir      = repoDir / 'build'

#Name of the executable and of its folder in dist
appName = 'Luck'
#Product name shown by Windows in the properties of the executable
productName = 'Luck - SQL Client'
#Second executable of the Windows build: the same program with a console, for the command
##line (silent mode, DSN commands), whose messages the windowed executable cannot show.
##The Linux executable already writes to the terminal it is started from
consoleAppName = f'{appName}-cli'
#Folder, next to the executable, where PyInstaller puts everything else (its default)
contentsFolder = '_internal'
#Documents of the repository root distributed next to the executable
distributedDocuments = ('LICENSE', 'README.md', 'TRADEMARK.md', 'PRIVACY-POLICY.md')
#Folder with the licenses of the libraries that the build brings, and the file that lists them
licensesFolder = 'licenses'
licensesList = f'{licensesFolder}/README.md'
#The Python packages that the build brings, with their license: the ones of requirements.txt and
##their own dependencies. PyQt6 has no license file: its license is the one of LUCK, in LICENSE
bundledPackages = {
    'PyQt6': 'GPL-3.0-only', 'PyQt6-Qt6': 'LGPL-3.0-only', 'PyQt6-sip': 'BSD-2-Clause', 'polars': 'MIT',
    'polars-runtime-32': 'MIT', 'XlsxWriter': 'BSD-2-Clause', 'tzdata': 'Apache-2.0', 'pyodbc': 'MIT-0',
    'PyYAML': 'MIT', 'pycryptodome': 'BSD-2-Clause and public domain', 'requests': 'Apache-2.0',
    'truststore': 'MIT', 'certifi': 'MPL-2.0', 'charset-normalizer': 'MIT', 'idna': 'BSD-3-Clause',
    'urllib3': 'MIT', 'setuptools': 'MIT', 'pyinstaller': 'GPL-2.0-or-later with the exception of its bootloader'}
#Names of the license files of a package
licenseFileName = re.compile(r'(LICEN[CS]E|COPYING|NOTICE|AUTHORS)[^/]*', re.IGNORECASE)
#The policy file with every setting, in a folder for the administrators
adminPolicy = 'admin/policy.yaml'
#Texts of Qt in the languages of LUCK: without them its buttons and dialogs would be in English
qtTranslations = 'PyQt6/Qt6/translations/qtbase_es.qm'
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
#Windows errors of a program that a policy does not let run (Smart App Control blocks the
##unsigned builds on some computers): 4551, an Application Control policy, and 1260, a
##group policy
policyBlockedErrors = (4551, 1260)
#ELF: the program header that says whether the stack must be executable, and its
##flag of execution
elfMagic    = b'\x7fELF'
ptGnuStack  = 0x6474E551
pfExecute   = 0x1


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


def windowsVersionInfo(version: str, name: str = appName):
    """
    Return the version resource of the Windows executable ``name`` (``appName`` or
    ``consoleAppName``) for ``version``.
    """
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
                StringStruct('FileDescription', productName if name == appName else f'{productName} (command line)'),
                StringStruct('FileVersion', text),
                StringStruct('InternalName', name),
                StringStruct('LegalCopyright', 'Copyright (C) 2024-2026 Julian D. Londono H. Released under the GNU GPL, version 3 or later.'),
                StringStruct('OriginalFilename', f'{name}.exe'),
                StringStruct('ProductName', productName),
                StringStruct('ProductVersion', text),
            ])]),
            VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
        ])


def executablePath(appDir: Path) -> Path:
    """Return the path of the executable in the build folder ``appDir``."""
    return appDir / (f'{appName}.exe' if sys.platform == 'win32' else appName)


def consoleExecutablePath(appDir: Path) -> Path | None:
    """Return the path of the console executable in ``appDir`` (Windows), or None (Linux)."""
    return appDir / f'{consoleAppName}.exe' if sys.platform == 'win32' else None


def checkBuild(appDir: Path, sourceResources: Path = resourcesDir, defaultPack: bool = True) -> list[str]:
    """
    Check the build folder ``appDir``: the executables, every file of ``resources`` in
    the place where the application looks for it, the distributed documents, and that no
    library asks for an executable stack. Without ``defaultPack``, the default pack must
    not be in the build.

    Returns:
        list[str]: The problems found; empty when the build is complete.
    """
    problems = []
    for path in (executablePath(appDir), consoleExecutablePath(appDir)):
        if path is not None and not path.is_file():
            problems.append(f'Missing executable: {path.name}')
    builtResources = appDir / contentsFolder / sourceResources.name
    if not defaultPack and (builtResources / defaultPackFolder).exists():
        problems.append(f'Not wanted in the build: {defaultPackFolder.as_posix()}')
    for item in sorted(sourceResources.rglob('*')):
        if not defaultPack and item.is_relative_to(sourceResources / defaultPackFolder):
            continue
        if item.is_file() and not (builtResources / item.relative_to(sourceResources)).is_file():
            problems.append(f'Missing resource: {item.relative_to(sourceResources).as_posix()}')
    if not (appDir / contentsFolder / qtTranslations).is_file():
        problems.append(f'Missing texts of Qt: {qtTranslations}')
    for name in (*distributedDocuments, adminPolicy):
        if not (appDir / name).is_file():
            problems.append(f'Missing document: {name}')
    #PyQt6 has no license file of its own
    for name in ('Python-LICENSE.txt', 'README.md', *(name for name in bundledPackages if name != 'PyQt6')):
        if not (appDir / licensesFolder / name).exists():
            problems.append(f'Missing license: {name}')
    for item in executableStackFiles(appDir) if appDir.is_dir() else ():
        problems.append(f'Asks for an executable stack (glibc 2.41 and later refuse it): '
                        f'{item.relative_to(appDir).as_posix()}')
    return problems


def executableStackFlags(path: Path) -> int | None:
    """
    Return the position in ``path`` of the flags of its ``PT_GNU_STACK`` program header
    when they ask for an executable stack, or None: when they do not, when the file has
    no such header, or when it is not an ELF file (a Windows build has none).
    """
    try:
        with open(path, 'rb') as file:
            header = file.read(64)
            if len(header) < 52 or header[:4] != elfMagic or header[4] not in (1, 2) or header[5] not in (1, 2):
                return None
            is64 = header[4] == 2
            order = '<' if header[5] == 1 else '>'
            if is64:
                tableOffset, = struct.unpack_from(order + 'Q', header, 0x20)
                entrySize, entries = struct.unpack_from(order + 'HH', header, 0x36)
            else:
                tableOffset, = struct.unpack_from(order + 'I', header, 0x1C)
                entrySize, entries = struct.unpack_from(order + 'HH', header, 0x2A)
            #p_flags follows p_type in a 64-bit header, and is the seventh field in a 32-bit one
            flagsField = 4 if is64 else 24
            if entrySize < flagsField + 4:
                return None
            file.seek(tableOffset)
            table = file.read(entrySize * entries)
    except OSError:
        return None
    for index in range(len(table) // entrySize):
        entry = index * entrySize
        kind, = struct.unpack_from(order + 'I', table, entry)
        if kind == ptGnuStack:
            flags, = struct.unpack_from(order + 'I', table, entry + flagsField)
            return tableOffset + entry + flagsField if flags & pfExecute else None
    return None


def executableStackFiles(appDir: Path) -> list[Path]:
    """Return the files of ``appDir`` that ask for an executable stack, not following links."""
    return sorted(item for item in appDir.rglob('*')
                  if item.is_file() and not item.is_symlink() and executableStackFlags(item) is not None)


def clearExecutableStack(path: Path) -> bool:
    """
    Remove the request of an executable stack from the ELF file ``path``, changing only the
    flag of execution of its ``PT_GNU_STACK`` header, as ``patchelf --clear-execstack`` does.

    Returns:
        bool: True when the file asked for it and was changed.
    """
    position = executableStackFlags(path)
    if position is None:
        return False
    with open(path, 'r+b') as file:
        order = '<' if file.read(6)[5] == 1 else '>'
        file.seek(position)
        flags, = struct.unpack(order + 'I', file.read(4))
        file.seek(position)
        file.write(struct.pack(order + 'I', flags & ~pfExecute))
    return True


def copyPackageLicenses(folder: Path) -> list[str]:
    """
    Copy to ``folder`` the license files of ``bundledPackages`` as they are installed where LUCK is
    built, in a folder for each one.

    Returns:
        list[str]: The rows of the list: the name, version, license and source of each package.
    """
    rows = []
    for name, license in bundledPackages.items():
        distribution = importlib.metadata.distribution(name)
        #Only its own files: setuptools also brings copies of other packages, in _vendor
        files = [file for file in distribution.files or ()
                 if licenseFileName.fullmatch(file.name) and '.dist-info' in file.parts[0]]
        for file in files:
            target = folder / name / file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(distribution.locate_file(file), target)
        rows.append(f'| {name} | {distribution.version} | {license} | '
                    f'https://pypi.org/project/{name}/{distribution.version}/ |')
    return rows


def copySystemLicenses(appDir: Path, folder: Path) -> list[str]:
    """
    Copy to ``folder`` the ``copyright`` file of each package of Debian or Ubuntu whose libraries the
    Linux build brings.

    Returns:
        list[str]: The names of the packages; empty on Windows, whose build has no library of the
        system, and on a distribution without dpkg.
    """
    if sys.platform == 'win32' or shutil.which('dpkg-query') is None:
        return []
    packages = set()
    for library in sorted((appDir / contentsFolder).glob('*.so*')):
        found = subprocess.run(['dpkg-query', '-S', f'*/{library.name}'], capture_output=True, text=True).stdout
        packages |= {line.split(':')[0] for line in found.splitlines()[:1]}
    copied = []
    for package in sorted(packages):
        source = Path('/usr/share/doc') / package / 'copyright'
        if source.is_file():
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, folder / f'{package}.txt')
            copied.append(package)
    return copied


def addLibraryLicenses(appDir: Path) -> None:
    """
    Write in ``appDir`` the licenses of what the build brings that is not of LUCK: Python, its
    packages and, on Linux, the libraries of the system. Their terms ask to distribute them together.
    """
    folder = appDir / licensesFolder
    folder.mkdir(exist_ok=True)
    for source in (Path(sys.base_prefix) / 'LICENSE.txt', Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'):
        if source.is_file():
            shutil.copyfile(source, folder / 'Python-LICENSE.txt')
            break
    rows = copyPackageLicenses(folder)
    system = copySystemLicenses(appDir, folder / 'system')
    lines = ['# Licenses of the libraries', '',
             'LUCK is under the GNU General Public License, version 3 or later (`LICENSE`). Its packages also bring',
             'these libraries, each one under its own license, whose files are in its folder. They are not modified, but for',
             'a flag of execution that the Linux build removes from some of them.', '',
             '| Library | Version | License | Source |', '|---|---|---|---|',
             f'| Python | {platform.python_version()} | PSF-2.0 (`Python-LICENSE.txt`, with the ones of the libraries of '
             f'Python) | https://www.python.org/downloads/release/python-{platform.python_version().replace(".", "")}/ |',
             *rows, '',
             'PyQt6 is under the GPL, version 3, whose text is the one of `LICENSE`. The source code of Qt is in',
             'https://download.qt.io/archive/qt/, and the licenses of what Qt brings in',
             'https://doc.qt.io/qt-6/licenses-used-in-qt.html. The icons and the fonts of LUCK have their notices in',
             f'`{contentsFolder}/resources/licenses/THIRD_PARTY_NOTICES.md`.']
    if system:
        lines += ['', 'The Linux package also brings libraries of the system where it is built, whose notices are in',
                  f'`system`: {", ".join(system)}. Their source code is in https://packages.ubuntu.com/.']
    (appDir / licensesList).write_text('\n'.join(lines) + '\n', encoding='utf-8')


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
    for name in (appName, installScriptName, desktopTemplateName, linuxIconName, *distributedDocuments, adminPolicy):
        member = members.get(f'{appName}/{name}')
        if member is None or not member.isfile():
            problems.append(f'Missing in the package: {name}')
        elif name in (appName, installScriptName) and not member.mode & 0o111:
            problems.append(f'Not executable in the package: {name}')
    return problems


def consoleTest(appDir: Path, seconds: int = 60) -> list[str]:
    """
    Run the console executable of the Windows build with ``--help`` and check that it prints
    the options of the command line and ends with code 0: its messages reach the console.
    Nothing is checked on Linux, which has no second executable. No user folder is used:
    the options are read before anything else. When a policy of the computer does not let
    the unsigned executable run, the check is left out with a note: the build is not at fault.

    Returns:
        list[str]: The problems found; empty when the console shows the messages.
    """
    path = consoleExecutablePath(appDir)
    if path is None:
        return []
    try:
        result = subprocess.run([str(path), '--help'], capture_output=True, timeout=seconds)
    except OSError as error:
        if getattr(error, 'winerror', None) in policyBlockedErrors:
            print(f'Note: {path.name} was not checked: a policy of this computer does not let it run ({error})')
            return []
        return [f'The console executable did not run: {error}']
    except subprocess.TimeoutExpired as error:
        return [f'The console executable did not run: {error}']
    output = result.stdout.decode(errors='replace')
    if result.returncode != 0 or '--silent' not in output:
        return [f'The console executable did not print its options (code {result.returncode}): '
                f'{(output + result.stderr.decode(errors="replace")).strip()[:300]}']
    return []


def build(optimize: int) -> Path:
    """
    Clean the previous build, run PyInstaller, copy the documents and remove the request of
    an executable stack from the libraries that have it. Return the build folder.
    """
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
    (appDir / adminPolicy).parent.mkdir(exist_ok=True)
    shutil.copy2(repoDir / 'src' / 'resources' / adminPolicy, appDir / adminPolicy)
    addLibraryLicenses(appDir)
    for item in executableStackFiles(appDir):
        clearExecutableStack(item)
        print(f'Executable stack flag removed: {item.relative_to(appDir).as_posix()}')
    return appDir


def packProblems(folders: list[Path]) -> list[str]:
    """
    Check the packs of a build, all of them together, as LUCK will read them.

    Returns:
        list[str]: The problems; empty when LUCK can use the packs.
    """
    if not folders:
        return []
    sys.path.insert(0, str(srcDir))
    from MyPackages.core.packCheck import checkPack
    from MyPackages.core.settingPacks import defaultPackName, readPackManifest
    problems = [f'{folder}: {problem}' for folder in folders if folder.is_dir()
                for problem in checkPack(folder, readVersion())[0]]
    problems += [f'{folder}: it is not a folder' for folder in folders if not folder.is_dir()]
    names = [folder.resolve().name for folder in folders]
    if len(set(names)) != len(names) or defaultPackName in names:
        problems.append(f"The packs need different names, and '{defaultPackName}' is the one of LUCK")
    if not problems:
        #Its organization must be in the build too, not only next to it in this computer
        extends = readPackManifest(folders[-1].resolve(), names[-1], readVersion()).get('extends')
        if extends and extends not in names:
            problems.append(f"'{names[-1]}' needs the pack '{extends}': add it with another --pack before it")
    return problems


def includePacks(folders: list[Path], packsDir: Path) -> None:
    """Copy the packs to the resources of the build and name the last one as the one to use."""
    if not folders:
        return
    from MyPackages.core.packCheck import bundledPackText, packFiles
    from MyPackages.core.settingPacks import bundledFileName
    for folder in folders:
        target = packsDir / folder.resolve().name
        target.mkdir(parents=True)
        #Only what LUCK reads: a folder in use can have other things
        for name in packFiles:
            if (folder / name).is_file():
                shutil.copy2(folder / name, target / name)
        print(f'Pack included: {target.name}')
    (packsDir / bundledFileName).write_text(bundledPackText(folders[-1].resolve().name), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser(description='Build LUCK with PyInstaller.')
    parser.add_argument('--optimize', type=int, choices=(0, 1, 2), default=defaultOptimize,
                        help=f'Optimization level of the Python bytecode (default {defaultOptimize}).')
    parser.add_argument('--smoke-test', action='store_true',
                        help='Start the built application with a temporary user folder and check it runs.')
    parser.add_argument('--package', action='store_true',
                        help='Linux only: also build the .tar.gz package with the menu entry.')
    parser.add_argument('--pack', action='append', type=Path, default=[], metavar='FOLDER',
                        help='Include the pack of an organization, which LUCK uses at once. It can be repeated: '
                             'the organization first and its area last, the one that is used.')
    parser.add_argument('--without-default-pack', action='store_true',
                        help='Leave the default pack of assistants, templates and words out of the build.')
    args = parser.parse_args()
    if args.package and not sys.platform.startswith('linux'):
        parser.error('--package builds the Linux package; the Windows package is not available yet.')

    #Before the build, which takes minutes
    problems = packProblems(args.pack)
    if problems:
        parser.error('\n'.join(problems))

    start = time.perf_counter()
    appDir = build(args.optimize)
    includePacks(args.pack, appDir / contentsFolder / resourcesDir.name / 'packs')
    if args.without_default_pack:
        shutil.rmtree(appDir / contentsFolder / resourcesDir.name / defaultPackFolder)
    print(f'Build of LUCK {readVersion()} in {appDir} '
          f'({folderSize(appDir) / 2**20:.1f} MiB, {time.perf_counter() - start:.0f} s, optimize={args.optimize})')

    problems = checkBuild(appDir, defaultPack=not args.without_default_pack)
    if not problems:
        problems = consoleTest(appDir)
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
