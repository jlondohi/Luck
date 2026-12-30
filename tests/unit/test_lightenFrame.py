# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for window_methods.lightenFrame and its profile.

The window is a fake: ``applyProfileFormat`` is recorded and the central widget has
no result tables.
"""
import logging
from unittest.mock import MagicMock

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import window_methods
from helpers.fakes import FakeConfig, makeFakeMain


def makeWindow(profiles):
    window = makeFakeMain(dict_profiles=dict.fromkeys(profiles, {}),
                          cfg_session=FakeConfig({'internal_profile': 'monokai'}),
                          fm_title=MagicMock(name='fm_title'),
                          applyProfileFormat=MagicMock(name='applyProfileFormat'))
    window.centralWidget = lambda: MagicMock(findChildren=lambda cls: [])
    #The copies of results are reached too; there are none here
    window.resultCopyWindows = []
    window.resultTables = lambda: window_methods.resultTables(window)
    return window


def testTheLightProfileIsDistributed(srcPath):
    assert (AppPaths(srcPath).profilesDir / f'{window_methods.lightProfileName}.yaml').is_file()


def testTheLightProfileIsAppliedWhenItExists():
    window = makeWindow(['classic', 'monokai'])

    window_methods.lightenFrame(window, None)

    window.applyProfileFormat.assert_called_once_with('classic', 'result')
    window.fm_title.bt_light.hide.assert_called_once()
    window.fm_title.bt_dark.show.assert_called_once()


def testWithoutTheLightProfileTheSessionProfileIsUsed(caplog):
    window = makeWindow(['monokai'])

    with caplog.at_level(logging.WARNING):
        window_methods.lightenFrame(window, None)

    window.applyProfileFormat.assert_called_once_with('monokai', 'result')
    assert "Profile 'classic' not found" in caplog.text
