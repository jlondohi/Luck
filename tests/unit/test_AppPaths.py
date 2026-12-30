# SPDX-License-Identifier: GPL-3.0-or-later
"""Layout of the distributed resources and the paths that point to them.

Every distributed file that is not code lives under src/resources, and only
MyPackages.AppPaths knows the layout. These tests check that each folder of AppPaths
exists, that every file named by the code, the .ui files and the theme style sheets
exists in it, and that no code builds a path to a distributed folder by hand.
"""
import re
from pathlib import Path

import pytest

from MyPackages.AppPaths import AppPaths, resourcesFolder


def folderAttributes(paths):
    return {name: value for name, value in vars(paths).items() if name.endswith('Dir')}


def sourceFiles(srcPath):
    return [path for path in srcPath.rglob('*.py') if '__pycache__' not in path.parts]


def testThePathsAreBuiltFromTheApplicationFolder(tmp_path):
    paths = AppPaths(str(tmp_path))

    assert paths.baseDir == tmp_path
    assert paths.resourcesDir == tmp_path / resourcesFolder
    assert paths.settingsDir == tmp_path / 'resources' / 'settings'
    assert paths.profilesDir == tmp_path / 'resources' / 'styles' / 'profiles'
    assert paths.appIconsDir == tmp_path / 'resources' / 'icons' / 'app'
    assert paths.moonChaseDir == tmp_path / 'resources' / 'images' / 'moon-chase'
    #Every folder of the layout is inside the resources folder
    for name, folder in folderAttributes(paths).items():
        if name != 'baseDir':
            assert folder.is_relative_to(paths.resourcesDir), name


def testEveryFolderOfTheLayoutExists(srcPath):
    paths = AppPaths(srcPath)
    for name, folder in folderAttributes(paths).items():
        assert folder.is_dir(), f'{name}: {folder}'


def testEveryFolderNameIsLowercase(srcPath):
    paths = AppPaths(srcPath)
    for name, folder in folderAttributes(paths).items():
        if name != 'baseDir':
            relative = folder.relative_to(srcPath)
            assert str(relative) == str(relative).lower(), name


@pytest.mark.parametrize('oldFolder', ['Guis', 'Styles', 'i18n', 'Settings', 'Examples.sql'])
def testTheOldFoldersAreGone(srcPath, oldFolder):
    #Compared by name, because Windows paths are not case-sensitive
    assert oldFolder not in [child.name for child in srcPath.iterdir()]


def testEveryIconOfTheUiFilesExists(srcPath):
    uiDir = AppPaths(srcPath).uiDir
    checked = 0
    for uiFile in uiDir.glob('*.ui'):
        text = uiFile.read_text(encoding='utf-8')
        for fileName in re.findall(r'<(?:normaloff|normalon|iconset)[^>]*>([^<]+\.(?:png|ico|svg))<', text):
            #uic reads the icons relative to the folder of the .ui file
            assert (uiDir / fileName).resolve().is_file(), f'{uiFile.name}: {fileName}'
            checked += 1
    #12 since the upload window and its 4 icons were retired
    assert checked >= 12


def testEveryImageOfTheThemesExists(srcPath):
    paths = AppPaths(srcPath)
    checked = 0
    for cssFile in paths.themesDir.glob('*.css'):
        for fileName in re.findall(r"--app:resourcesPath/([^'\")]+)", cssFile.read_text(encoding='utf-8')):
            assert (paths.iconsDir / fileName).is_file(), f'{cssFile.name}: {fileName}'
            checked += 1
    assert checked >= 4


def testEveryResourceNamedByTheCodeExists(srcPath):
    paths = AppPaths(srcPath)
    #MyTitleBar keeps the icons folder in a local variable
    aliases = {'_ResourcesPath': 'iconsDir'}
    pattern = re.compile(r"\b(\w+)\s*/\s*['\"]([^'\"{}]+\.\w+)['\"]")
    checked = 0
    for sourceFile in sourceFiles(srcPath):
        for attribute, fileName in pattern.findall(sourceFile.read_text(encoding='utf-8')):
            attribute = aliases.get(attribute, attribute)
            if attribute in folderAttributes(paths) and attribute != 'baseDir':
                assert (getattr(paths, attribute) / fileName).is_file(), f'{sourceFile.name}: {attribute} / {fileName}'
                checked += 1
    assert checked >= 30


def testNoCodeBuildsAPathToADistributedFolderByHand(srcPath):
    folders = 'Guis|Resources|Styles|i18n|resources|ui|icons|app|images|licenses|styles|themes|profiles|widgets|settings|examples'
    pattern = re.compile(rf"/\s*['\"]({folders})['\"]")
    found = []
    for sourceFile in sourceFiles(srcPath):
        if sourceFile.name == 'AppPaths.py':
            continue
        for number, line in enumerate(sourceFile.read_text(encoding='utf-8').splitlines(), start=1):
            if pattern.search(line):
                found.append(f'{sourceFile.relative_to(srcPath)}:{number}: {line.strip()}')
    assert found == []


def testTheThirdPartyNoticesNameEveryLicenseFile(srcPath):
    licensesDir = AppPaths(srcPath).licensesDir
    notices = (licensesDir / 'THIRD_PARTY_NOTICES.md').read_text(encoding='utf-8')
    licenseFiles = [path.name for path in licensesDir.iterdir() if path.name != 'THIRD_PARTY_NOTICES.md']
    assert licenseFiles
    for name in licenseFiles:
        assert name in notices, name
