# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for window_methods.openReleasePage (release page of an update).

The browser opener and the message box are mocks: no page or dialog is opened.
"""
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtWidgets import QMessageBox

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import window_methods
from helpers.fakes import FakeConfig, makeFakeMain

releaseUrl = 'https://github.com/jlondohi/Luck/releases/tag/v1.2.0'


@pytest.fixture
def opener(monkeypatch):
    services = MagicMock(name='QDesktopServices')
    services.openUrl.return_value = True
    messageBox = MagicMock(name='QMessageBox')
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QDesktopServices', services)
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    return services, messageBox


def testTheReleasePageIsOpenedInTheBrowser(opener):
    services, messageBox = opener

    window_methods.openReleasePage(makeFakeMain(), releaseUrl)

    services.openUrl.assert_called_once_with(QUrl(releaseUrl))
    messageBox.assert_not_called()


def testWithoutABrowserAWarningShowsTheSelectableAddress(opener):
    services, messageBox = opener
    services.openUrl.return_value = False

    window_methods.openReleasePage(makeFakeMain(), releaseUrl)

    shown = messageBox.return_value
    shown.setIcon.assert_called_once_with(QMessageBox.Icon.Warning)
    shown.setText.assert_called_once_with('update-app.browser-error')
    shown.setInformativeText.assert_called_once_with(releaseUrl)
    shown.setTextInteractionFlags.assert_called_once_with(Qt.TextInteractionFlag.TextSelectableByMouse)
    shown.exec.assert_called_once()


def testTheMsixPageAlsoShowsTheWarning(opener, monkeypatch):
    services, messageBox = opener
    services.openUrl.return_value = False
    monkeypatch.setattr(window_methods, 'isStorePackage', lambda: True)
    msixUrl = 'ms-windows-store://pdp/?productid=TEST'
    shown = messageBox.return_value
    shown.exec.return_value = QMessageBox.StandardButton.Ok
    window = makeFakeMain(version=FakeConfig({'msix_url': msixUrl}))

    window_methods.startUpdate(window)

    services.openUrl.assert_called_once_with(QUrl(msixUrl))
    shown.setInformativeText.assert_called_once_with(msixUrl)


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testTheWarningHasATextInBothLanguages(srcPath, language):
    from MyPackages.YamlHandler import YamlHandler

    text = YamlHandler(str(AppPaths(srcPath).i18nDir / f'{language}.yaml')).getNested('update-app', 'browser-error')

    assert isinstance(text, str) and text.strip()
