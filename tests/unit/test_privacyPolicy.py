# SPDX-License-Identifier: GPL-3.0-or-later
"""Privacy policy of LUCK.

The published policy must describe what LUCK does on every supported system: it
reads the DSN list through the ODBC driver manager of the operating system (the
Windows Registry on Windows, unixODBC on Linux) and that it does not download
updates itself.
"""
from pathlib import Path

import pytest

policyFile = Path(__file__).resolve().parents[2] / 'PRIVACY-POLICY.md'


@pytest.fixture(scope='module')
def policyText():
    return policyFile.read_text(encoding='utf-8')


def testTheDsnAccessIsDescribedForWindowsAndLinux(policyText):
    assert 'ODBC driver manager' in policyText
    assert 'Windows Registry' in policyText
    assert 'unixODBC' in policyText
    assert 'odbc.ini' in policyText


def testTheDsnCredentialsAreNotOnlyWindowsSettings(policyText):
    assert "local Windows DSN settings" not in policyText


def testTheUpdateCheckDoesNotClaimToDownloadUpdates(policyText):
    assert 'download updates' not in policyText
    assert 'does not download or install updates itself' in policyText
