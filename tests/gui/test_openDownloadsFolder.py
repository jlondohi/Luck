# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for window_methods.openDownloadsFolder (downloads button of the title bar).

The system opener is replaced by a mock: no folder is really opened.
"""
import os
import subprocess
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QUrl

from MyPackages.utils import window_methods
from helpers.fakes import FakeConfig, makeFakeMain


@pytest.fixture
def opener(monkeypatch):
    """Replace QDesktopServices and QMessageBox; the old openers fail as without xdg-utils."""
    def missingOpener(*args, **kwargs):
        raise FileNotFoundError(2, 'No such file or directory', 'xdg-open')
    services = MagicMock(name='QDesktopServices')
    services.openUrl.return_value = True
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(window_methods, 'QDesktopServices', services)
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    monkeypatch.setattr(subprocess, 'run', missingOpener)
    monkeypatch.setattr(os, 'startfile', missingOpener, raising=False)
    return services, messageBox.return_value


def makeWindow(dataPath) -> object:
    return makeFakeMain(cfg_app=FakeConfig({'dataPath': str(dataPath)}))


def testOpensTheFolderWithTheSystemOpener(opener, tmp_path):
    services, shownMessage = opener

    window_methods.openDownloadsFolder(makeWindow(tmp_path))

    services.openUrl.assert_called_once_with(QUrl.fromLocalFile(str(tmp_path)))
    shownMessage.exec.assert_not_called()


def testFailingOpenerShowsAWarningInsteadOfClosing(opener, tmp_path):
    services, shownMessage = opener
    services.openUrl.return_value = False

    window_methods.openDownloadsFolder(makeWindow(tmp_path))

    shownMessage.setText.assert_called_once_with('open-file.folder-error')
    shownMessage.setInformativeText.assert_called_once_with(str(tmp_path))
    shownMessage.exec.assert_called_once()


def testMissingFolderShowsAWarning(opener, tmp_path):
    services, shownMessage = opener
    missing = tmp_path / 'missing'

    window_methods.openDownloadsFolder(makeWindow(missing))

    services.openUrl.assert_not_called()
    shownMessage.setInformativeText.assert_called_once_with(str(missing))
    shownMessage.exec.assert_called_once()
