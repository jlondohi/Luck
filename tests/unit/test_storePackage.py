# SPDX-License-Identifier: GPL-3.0-or-later
"""The Microsoft Store package: how LUCK knows that it runs from it, its manifest and its logos.

The package itself is made and tried by hand on Windows (packaging/store.py).
"""
import importlib.util
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import pytest

from MyPackages.core import storePackage

repoDir = Path(__file__).resolve().parents[2]
foundation = '{http://schemas.microsoft.com/appx/manifest/foundation/windows10}'


@pytest.fixture(scope='module')
def store():
    """packaging/store.py, loaded by its path."""
    moduleSpec = importlib.util.spec_from_file_location('luckStore', repoDir / 'packaging' / 'store.py')
    module = importlib.util.module_from_spec(moduleSpec)
    moduleSpec.loader.exec_module(module)
    return module


def testTheTestsDoNotRunFromAPackageOfLuck():
    assert storePackage.isStorePackage() is False


def testOnLinuxThereIsNoPackage(monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'linux')
    assert storePackage.currentPackageFolder() is None


def testOnlyAnExecutableOfThePackageIsTheStoreVersion(monkeypatch, tmp_path):
    package = tmp_path / 'Luck_1.3.0.0_x64'
    package.mkdir()
    monkeypatch.setattr(storePackage, 'currentPackageFolder', lambda: package)

    monkeypatch.setattr(sys, 'executable', str(package / 'Luck.exe'))
    assert storePackage.isStorePackage() is True
    #Started by another packaged program, whose identity it receives
    monkeypatch.setattr(sys, 'executable', str(tmp_path / 'Luck' / 'Luck.exe'))
    assert storePackage.isStorePackage() is False


@pytest.mark.parametrize('name', ['storeIdentity', 'testIdentity'])
def testTheManifestHasTheVersionAndTheIdentity(store, name):
    identity = getattr(store, name)

    text = store.manifestText('1.3.0', identity)

    assert '{' not in text.replace('packaging/store.py fills the values in braces', '')
    root = ElementTree.fromstring(text)
    assert root.find(f'{foundation}Identity').attrib == {
        'Name': identity['identity'], 'Publisher': identity['publisher'], 'Version': '1.3.0.0',
        'ProcessorArchitecture': 'x64'}
    assert root.find(f'{foundation}Properties/{foundation}DisplayName').text == identity['displayName']
    programs = {item.get('Executable') for item in root.iter() if item.get('Executable')}
    assert programs == {f'{store.luckBuild.appName}.exe', f'{store.luckBuild.consoleAppName}.exe'}


def testTheTestPackageNeverReplacesTheOneOfTheStore(store):
    assert not set(store.storeIdentity.values()) & set(store.testIdentity.values())


def testEveryLogoOfTheManifestIsDrawnInItsSize(store, tmp_path, qapp):
    from PyQt6.QtGui import QImage

    store.writeLogos(tmp_path)

    written = {path.name: path for path in tmp_path.iterdir()}
    assert written.keys() == store.logoSizes().keys()
    for name, (side, part) in store.logoSizes().items():
        picture = QImage(str(written[name]))
        assert (picture.width(), picture.height()) == (side, side), name
        assert picture.pixelColor(side // 2, side // 2).alpha() > 0, name
    manifest = store.manifestTemplate.read_text(encoding='utf-8')
    for logo in store.logos:
        assert f'images\\{logo}.png' in manifest
        assert f'{logo}.scale-100.png' in written
