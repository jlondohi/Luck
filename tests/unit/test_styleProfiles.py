# SPDX-License-Identifier: GPL-3.0-or-later
"""Loading and choosing the style profiles.

The profiles are written in temporary folders; the distributed ones of src/resources/styles/profiles
are only read.
"""
import logging

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import window_methods


def distributedProfiles(srcPath) -> dict:
    profiles = {}
    for path in sorted(AppPaths(srcPath).profilesDir.glob('*.yaml')):
        profiles[path.stem] = yaml.safe_load(path.read_text(encoding='utf-8'))
    return profiles


@pytest.fixture
def validProfile(srcPath) -> dict:
    return distributedProfiles(srcPath)[window_methods.defaultProfileName]


def writeProfile(folder, name, text):
    (folder / f'{name}.yaml').write_text(text, encoding='utf-8')


def testEveryDistributedProfileIsValidAndHasExactlyTheKnownKeys(srcPath):
    profiles = distributedProfiles(srcPath)

    assert window_methods.defaultProfileName in profiles
    for name, profile in profiles.items():
        assert window_methods.isValidProfile(profile), name
        #The distributed profiles also have the optional keys, with their own colors
        assert set(profile) == set(window_methods.requiredProfileKeys) | set(window_methods.optionalProfileKeys), name
        assert set(profile['other_colors']) == set(window_methods.requiredOtherColors), name


@pytest.mark.parametrize('damage', ['notADict', 'none', 'missingKey', 'emptyKey', 'missingOtherColor',
                                    'otherColorsNotADict', 'shortTrafficLight'])
def testDamagedProfilesAreNotValid(validProfile, damage):
    profile = dict(validProfile, other_colors=dict(validProfile['other_colors']))
    if damage == 'notADict':
        profile = ['a', 'list']
    elif damage == 'none':
        profile = None
    elif damage == 'missingKey':
        del profile['editor-color_text']
    elif damage == 'emptyKey':
        profile['result-highlight'] = None
    elif damage == 'missingOtherColor':
        del profile['other_colors']['error']
    elif damage == 'otherColorsNotADict':
        profile['other_colors'] = '#FFFFFF'
    elif damage == 'shortTrafficLight':
        profile['result-trafficlight'] = ['#4c9141']

    assert not window_methods.isValidProfile(profile)


def testLoadProfilesSkipsTheDamagedFiles(tmp_path, validProfile, caplog):
    writeProfile(tmp_path, 'Good', yaml.safe_dump(validProfile))
    writeProfile(tmp_path, 'Invalid', 'editor-color_text: [unclosed\n  : :')
    writeProfile(tmp_path, 'Empty', '')
    writeProfile(tmp_path, 'Incomplete', 'editor-color_text: "#D4D4D4"\n')
    (tmp_path / 'Binary.yaml').write_bytes(b'\xff\xfe\x00garbage\x9c')
    (tmp_path / 'notes.txt').write_text('not a profile', encoding='utf-8')

    with caplog.at_level(logging.WARNING):
        profiles = window_methods.loadProfiles(str(tmp_path))

    assert list(profiles) == ['Good']
    for name in ('Invalid', 'Empty', 'Incomplete', 'Binary'):
        assert f"Style profile '{name}' skipped" in caplog.text


def testAMissingFolderGivesNoProfiles(tmp_path, caplog):
    with caplog.at_level(logging.WARNING):
        profiles = window_methods.loadProfiles(str(tmp_path / 'missing'))

    assert profiles == {}
    assert 'Unable to read the style profiles folder' in caplog.text


@pytest.mark.parametrize('available, session, chosen', [
    (['classic', 'monokai'], 'monokai', 'monokai'),
    (['classic', 'monokai'], 'Deleted', 'classic'),
    (['classic', 'monokai'], None, 'classic'),
    (['classic', 'monokai'], ['not', 'a', 'name'], 'classic'),
    (['monokai', 'dark-gray'], 'Deleted', 'dark-gray'),
    ([], 'monokai', None),
])
def testChooseProfile(available, session, chosen):
    assert window_methods.chooseProfile(dict.fromkeys(available, {}), session) == chosen


def testTheOptionalKeysAreNotRequired(validProfile):
    #A profile without them is still used: a default value takes their place
    for key in window_methods.optionalProfileKeys:
        assert key not in window_methods.requiredProfileKeys
        profile = dict(validProfile)
        profile.pop(key, None)
        assert window_methods.isValidProfile(profile)


@pytest.mark.parametrize('names', ['Mine', {'en-US': 3}, {'en-US': ' '}])
def testWrongNamesDoNotMakeAProfileUseless(tmp_path, validProfile, names, caplog):
    writeProfile(tmp_path, 'mine', yaml.safe_dump({**validProfile, 'names': names}))
    assert list(window_methods.loadProfiles(str(tmp_path))) == ['mine']
    assert "names of the style profile 'mine' are not valid" in caplog.text
