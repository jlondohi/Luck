# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of decomposeVersion and compareVersion, used by the update check."""
import pytest

from MyPackages.utils.window_methods import compareVersion, decomposeVersion


@pytest.mark.parametrize('version, expected', [
    ('1.2.3', (1, 2, 3)),
    ('v1.2.3', (1, 2, 3)),
    ('V10.20.30', (10, 20, 30)),
    ('0.0.0', (0, 0, 0)),
])
def testAVersionIsSplitIntoItsNumbers(version, expected):
    assert decomposeVersion(version) == expected


@pytest.mark.parametrize('version', ['', None])
def testAnEmptyVersionGivesNone(version):
    assert decomposeVersion(version) is None


@pytest.mark.parametrize('version', ['1.3.0-beta', 'v1.3.0rc1', '1.3', '1.3.0.1', 'latest'])
def testAVersionThatIsNotThreeNumbersRaisesValueError(version):
    """Pre-release tags and other forms are not understood: the update check only passes
    on tags that releaseVersion of the updater accepts, and skips the others."""
    with pytest.raises(ValueError):
        decomposeVersion(version)


@pytest.mark.parametrize('web, current, newer', [
    ('v1.3.0', '1.2.0', True),
    ('1.2.1', '1.2.0', True),
    ('2.0.0', '1.99.99', True),
    ('1.10.0', '1.9.0', True),
    ('1.2.0', '1.2.0', False),
    ('v1.2.0', '1.2.0', False),
    ('1.1.9', '1.2.0', False),
    ('1.2.0', '1.10.0', False),
])
def testOnlyANewerPublishedVersionIsReported(web, current, newer):
    assert compareVersion(web, current) is newer
