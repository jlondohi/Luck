"""Update check without downloading or extracting files (LUCK-034).

LUCK used to download the first asset of the latest GitHub release, without
checking its integrity, and to extract it with ``cmd /k python Update.py``.
Now it only checks the latest version (with a timeout) and opens the release
page in the browser. ``requests`` and the browser are mocked: no network is used.
"""
import importlib
from unittest.mock import MagicMock

import pytest
import requests
from PyQt6.QtWidgets import QMessageBox

from MyPackages.utils import window_methods
from helpers.fakes import FakeConfig, makeFakeMain

#The package re-exports the class under the module name, so the module is loaded by path
updaterModule = importlib.import_module('MyPackages.Updater')
releaseUrl = 'https://github.com/jlondohi/Luck/releases/tag/v9.9.9'


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


@pytest.fixture
def githubReleases(monkeypatch):
    """Replace requests.get with a fake GitHub API and record the calls."""
    calls = []

    def fakeGet(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse([{'tag_name': 'v9.9.9', 'html_url': releaseUrl,
                              'assets': [{'browser_download_url': 'https://example.com/luck.zip'}]}])
    monkeypatch.setattr(requests, 'get', fakeGet)
    return calls


def makeUpdater(latest=None):
    updater = updaterModule.Updater(makeFakeMain())
    updater.latest = latest
    return updater


def testTheLatestReleaseIsRequestedWithATimeout(githubReleases):
    updater = makeUpdater()

    assert updater.checkForUpdate() == 'v9.9.9'
    assert githubReleases[0][1].get('timeout')


def testTheReleasePageOfTheRepositoryIsUsed():
    assert makeUpdater({'html_url': releaseUrl}).releasePageUrl() == releaseUrl


@pytest.mark.parametrize('latest', [None, {}, {'html_url': None},
                                    {'html_url': 'https://evil.example.com/jlondohi/Luck/'},
                                    {'html_url': 'https://github.com/someone/Luck/releases'}])
def testAnUnexpectedReleasePageFallsBackToTheLatestRelease(latest):
    assert makeUpdater(latest).releasePageUrl() == 'https://github.com/jlondohi/Luck/releases/latest'


def testTheUpdaterNoLongerDownloadsOrRunsUpdateScripts(srcPath):
    assert not hasattr(updaterModule.Updater, 'downloadUpdate')
    assert not hasattr(updaterModule.Updater, 'UpdateAndExit')
    assert not hasattr(updaterModule, 'subprocess')
    assert not (srcPath / 'Update.py').exists()


@pytest.fixture
def updateWindow(monkeypatch):
    """Fake MainWindow of version 1.1.0, outside MSIX, whose dialogs answer `answer`."""
    monkeypatch.delenv('APPX_PACKAGE_FAMILY_NAME', raising=False)
    messageBox = MagicMock()
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    browser = MagicMock()
    monkeypatch.setattr(window_methods, 'QDesktopServices', browser)
    window = makeFakeMain(version=FakeConfig({'version': '1.1.0', 'github_url': 'https://github.com/jlondohi/Luck/tags'}))

    def run(answer):
        messageBox.return_value.exec.return_value = answer
        window_methods.startUpdate(window)
        return browser.openUrl.call_args_list
    return run


def testAcceptingTheUpdateOpensTheReleasePage(githubReleases, updateWindow, monkeypatch):
    popen = MagicMock()
    monkeypatch.setattr('subprocess.Popen', popen)

    opened = updateWindow(QMessageBox.StandardButton.Yes)

    assert [call.args[0].toString() for call in opened] == [releaseUrl]
    popen.assert_not_called()


def testDecliningTheUpdateOpensNothing(githubReleases, updateWindow):
    assert updateWindow(QMessageBox.StandardButton.No) == []
