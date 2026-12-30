# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the Microsoft Store package (MSIX) of LUCK, on Windows.

Usage, from the repository root and with the development environment active::

    python packaging/build.py --smoke-test
    python packaging/store.py [--app FOLDER]       # dist/Luck-<version>-store.msix
    python packaging/store.py --install-test       # LUCK as an installed package, to try it
    python packaging/store.py --remove-test

It takes the build of ``packaging/build.py``, adds the manifest (``packaging/windows``) and the
logos, drawn from the icon of LUCK in the sizes that Windows asks for, and packs them. The package
is not signed: the Store signs it. The tools of the Windows SDK come from its NuGet package, whose
version and SHA-256 are fixed here, and stay in ``build``.

``--install-test`` registers the folder of the package with another identity, next to the version
of the Store if it is installed. Windows only allows it in the developer mode, and no certificate
is needed. Like any LUCK of the same user, it uses the settings of ``%LOCALAPPDATA%\\Luck`` when
that folder exists.
"""
import argparse
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

moduleSpec = importlib.util.spec_from_file_location('luckBuild', Path(__file__).resolve().parent / 'build.py')
luckBuild = importlib.util.module_from_spec(moduleSpec)
moduleSpec.loader.exec_module(luckBuild)

manifestTemplate = luckBuild.repoDir / 'packaging' / 'windows' / 'AppxManifest.xml'
layoutDir = luckBuild.workDir / 'store'
sdkVersion = '10.0.28000.3231'
sdkSha256 = '8a4264ae5b6294fbe74718f954fe276a5ee88c0df2b2483a6e5f53ce2be963d0'
sdkAddress = ('https://api.nuget.org/v3-flatcontainer/microsoft.windows.sdk.buildtools/'
              f'{sdkVersion}/microsoft.windows.sdk.buildtools.{sdkVersion}.nupkg')
#The identity that Partner Center gives to LUCK; it is public in every package
storeIdentity = {'identity': 'JulianDLondono.Luck-SQLStudio', 'publisher': 'CN=D2E1EB02-6BC4-4B88-9F1F-CC67F0975F75',
                 'displayName': 'Luck - SQL Studio', 'commandLine': 'Luck-cli.exe'}
testIdentity = {'identity': 'Luck.LocalTest', 'publisher': 'CN=Luck.LocalTest',
                'displayName': 'Luck (package test)', 'commandLine': 'Luck-cli-test.exe'}
#Side of each logo and the part of it that the icon takes: the tile leaves a margin around it
logos = {'StoreLogo': (50, 1.0), 'Square150x150Logo': (150, 0.66), 'Square44x44Logo': (44, 1.0)}
scales = (100, 125, 150, 200, 400)
#Sizes of the icon in the taskbar and the lists, without a background plate
targetSizes = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)


def logoSizes() -> dict[str, tuple[int, float]]:
    """Return the name of each picture of the package, with its side in pixels and the part that the icon takes."""
    sizes = {f'{name}.scale-{scale}.png': ((side * scale + 50) // 100, part)
             for name, (side, part) in logos.items() for scale in scales}
    for size in targetSizes:
        for form in ('', '_altform-unplated', '_altform-lightunplated'):
            sizes[f'Square44x44Logo.targetsize-{size}{form}.png'] = (size, 1.0)
    return sizes


def writeLogos(folder: Path) -> None:
    """Draw in ``folder`` every logo of the package, from the icon of LUCK."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter
    icon = QImage(str(luckBuild.appIconFile))
    folder.mkdir(parents=True, exist_ok=True)
    for name, (side, part) in logoSizes().items():
        picture = QImage(side, side, QImage.Format.Format_ARGB32)
        picture.fill(Qt.GlobalColor.transparent)
        drawn = icon.scaled(round(side * part), round(side * part), Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
        painter = QPainter(picture)
        painter.drawImage((side - drawn.width()) // 2, (side - drawn.height()) // 2, drawn)
        painter.end()
        if not picture.save(str(folder / name)):
            raise OSError(f'{folder / name} could not be written')


def manifestText(version: str, identity: dict[str, str]) -> str:
    """Return the manifest of the package of ``version`` with ``identity`` (the one of the Store or the test one)."""
    text = manifestTemplate.read_text(encoding='utf-8')
    for key, value in {**identity, 'version': '.'.join(map(str, luckBuild.versionTuple(version)))}.items():
        text = text.replace('{' + key + '}', value)
    return text


def sdkTools() -> Path:
    """Return the folder of the tools of the Windows SDK; the first time they are downloaded and checked."""
    folder = luckBuild.workDir / f'windows-sdk-{sdkVersion}'
    if not folder.is_dir():
        print(f'Downloading the tools of the Windows SDK {sdkVersion}')
        with urllib.request.urlopen(sdkAddress, timeout=120) as answer:
            data = answer.read()
        if hashlib.sha256(data).hexdigest() != sdkSha256:
            raise ValueError('The tools of the Windows SDK are not the expected ones (SHA-256)')
        package = luckBuild.workDir / 'windows-sdk.zip'
        package.parent.mkdir(parents=True, exist_ok=True)
        package.write_bytes(data)
        partial = folder.with_suffix('.partial')
        with zipfile.ZipFile(package) as content:
            content.extractall(partial, [name for name in content.namelist() if '/x64/' in name])
        package.unlink()
        partial.rename(folder)
    return next(folder.rglob('makeappx.exe')).parent


def run(*command) -> None:
    """Run a tool; its output is only shown when it fails."""
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, errors='replace')
    if done.returncode:
        raise RuntimeError(f'{Path(command[0]).name} failed:\n{done.stdout[-2000:]}{done.stderr[-2000:]}')


def makeLayout(appDir: Path, identity: dict[str, str]) -> Path:
    """Copy the build ``appDir`` to the folder of the package, with its manifest, its logos and their index."""
    problems = luckBuild.checkBuild(appDir)
    if problems:
        raise ValueError(f'{appDir} is not a complete build: ' + '; '.join(problems[:5]))
    version = luckBuild.readVersion(appDir / luckBuild.contentsFolder / 'resources' / 'settings' / 'version.yaml')
    if layoutDir.exists():
        shutil.rmtree(layoutDir)
    shutil.copytree(appDir, layoutDir)
    (layoutDir / 'AppxManifest.xml').write_text(manifestText(version, identity), encoding='utf-8')
    writeLogos(layoutDir / 'images')
    #The index of the pictures (resources.pri) is made from a folder that only has them
    index = layoutDir.with_name('store-index')
    if index.exists():
        shutil.rmtree(index)
    shutil.copytree(layoutDir / 'images', index / 'images')
    makepri, settings = sdkTools() / 'makepri.exe', index.with_name('store-index.xml')
    run(makepri, 'createconfig', '/cf', settings, '/dq', 'en-US', '/o')
    run(makepri, 'new', '/pr', index, '/cf', settings, '/mn', layoutDir / 'AppxManifest.xml',
        '/of', layoutDir / 'resources.pri', '/o')
    return layoutDir


def powershell(command: str) -> None:
    """Run a command of Windows PowerShell that stops at its first error."""
    run('powershell.exe', '-NoProfile', '-Command', f"$ErrorActionPreference='Stop'; {command}")


def removeTest() -> None:
    """Uninstall the test package, if it is installed."""
    powershell(f"Get-AppxPackage '{testIdentity['identity']}' | Remove-AppxPackage")


def main() -> int:
    """Make the package, or install or remove the test one; return 0, or 1 when it cannot be done."""
    parser = argparse.ArgumentParser(description='Make the Microsoft Store package of LUCK.')
    parser.add_argument('--app', type=Path, default=luckBuild.distDir / luckBuild.appName, metavar='FOLDER',
                        help='the build to pack (dist/Luck by default)')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--install-test', action='store_true',
                        help='install it with a test identity, in the developer mode of Windows')
    action.add_argument('--remove-test', action='store_true', help='uninstall the test package')
    options = parser.parse_args()
    if sys.platform != 'win32':
        print('The Microsoft Store package is made on Windows.')
        return 1
    try:
        if options.remove_test or options.install_test:
            removeTest()
        if options.remove_test:
            print('The test package is not installed.')
        elif options.install_test:
            folder = makeLayout(options.app, testIdentity)
            powershell(f"Add-AppxPackage -Register '{folder / 'AppxManifest.xml'}'")
            print(f"Installed from {folder}: '{testIdentity['displayName']}' in the Start menu.")
        else:
            folder = makeLayout(options.app, storeIdentity)
            version = luckBuild.readVersion(folder / luckBuild.contentsFolder / 'resources' / 'settings' / 'version.yaml')
            package = luckBuild.distDir / f'{luckBuild.appName}-{version}-store.msix'
            package.parent.mkdir(exist_ok=True)
            run(sdkTools() / 'makeappx.exe', 'pack', '/o', '/d', folder, '/p', package)
            print(f'{package} ({package.stat().st_size / 2**20:.1f} MiB), not signed: the Store signs it.')
    except (OSError, ValueError, RuntimeError) as error:
        print(f'ERROR: {error}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
