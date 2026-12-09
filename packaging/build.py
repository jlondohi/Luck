"""Build LUCK with PyInstaller (LUCK-100).

Usage, from the repository root and with the development environment active::

    python packaging/build.py [--optimize {0,1,2}] [--smoke-test]

The build is defined by ``packaging/pyinstaller/luck.spec``. This script cleans the
previous build, runs PyInstaller with that file, copies the license and the documents
that are distributed with the program, and checks the result. The application is left
in ``dist/Luck``: the executable, its ``_internal`` folder (Python, the libraries and
``resources``) and the documents. The same script works on Windows and Linux.

The functions are also used by ``luck.spec``, which loads this file by its path.
"""
import argparse
import os
import shutil
import subprocess
import sys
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
#Optimization level of the Python bytecode of the build (see the LUCK-100 log entry)
defaultOptimize = 2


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
    args = parser.parse_args()

    start = time.perf_counter()
    appDir = build(args.optimize)
    print(f'Build of LUCK {readVersion()} in {appDir} '
          f'({folderSize(appDir) / 2**20:.1f} MiB, {time.perf_counter() - start:.0f} s, optimize={args.optimize})')

    problems = checkBuild(appDir)
    if args.smoke_test and not problems:
        problems = smokeTest(appDir)
    for problem in problems:
        print(f'ERROR: {problem}', file=sys.stderr)
    if problems:
        return 1
    print('The build is complete' + (' and the application starts.' if args.smoke_test else '.'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
