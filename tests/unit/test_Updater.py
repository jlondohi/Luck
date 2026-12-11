"""Update check without downloading or extracting files (LUCK-034, LUCK-073).

LUCK used to download the first asset of the latest GitHub release, without
checking its integrity, and to extract it with ``cmd /k python Update.py``.
Now it only checks the latest version (with a timeout) and opens the release
page in the browser. The request validates certificates with the certificate
store of the operating system (``truststore``), so it works when an antivirus or
a proxy inspects HTTPS, and a failed check is logged with its reason.
``requests`` and the browser are mocked: no network is used.
"""
import importlib
import logging
from unittest.mock import MagicMock

import pytest
import requests
import truststore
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
    """Replace the GET of requests sessions with a fake GitHub API and record the calls
    (URL, arguments and the adapter the session would use for the URL)."""
    calls = []

    def fakeGet(session, url, **kwargs):
        calls.append((url, kwargs, session.get_adapter(url)))
        return FakeResponse([{'tag_name': 'v9.9.9', 'html_url': releaseUrl,
                              'assets': [{'browser_download_url': 'https://example.com/luck.zip'}]}])
    monkeypatch.setattr(requests.Session, 'get', fakeGet)
    return calls


def makeUpdater(latest=None):
    updater = updaterModule.Updater(makeFakeMain())
    updater.latest = latest
    return updater


def testTheLatestReleaseIsRequestedWithATimeout(githubReleases):
    updater = makeUpdater()

    assert updater.checkForUpdate() == 'v9.9.9'
    assert githubReleases[0][1].get('timeout')


def testTheUpdateRequestUsesTheCertificateStoreOfTheSystem(githubReleases):
    makeUpdater().checkForUpdate()
    adapter = githubReleases[0][2]

    assert isinstance(adapter, updaterModule.SystemTrustAdapter)
    assert isinstance(adapter.sslContext, truststore.SSLContext)
    assert adapter.poolmanager.connection_pool_kw['ssl_context'] is adapter.sslContext


def testAProxyAlsoUsesTheCertificateStoreOfTheSystem():
    adapter = updaterModule.SystemTrustAdapter()

    manager = adapter.proxy_manager_for('http://proxy.example.com:8080')

    assert manager.connection_pool_kw['ssl_context'] is adapter.sslContext


def testTheOtherRequestsOfTheProcessKeepTheirDefaultCertificates():
    #truststore is applied to the update session only, not injected into ssl
    assert not isinstance(requests.Session().get_adapter('https://example.com'), updaterModule.SystemTrustAdapter)


def testAFailedCheckIsLoggedWithItsReason(monkeypatch, caplog):
    def failingGet(session, url, **kwargs):
        raise requests.exceptions.SSLError('certificate verify failed: unable to get local issuer certificate')
    monkeypatch.setattr(requests.Session, 'get', failingGet)

    with caplog.at_level(logging.WARNING):
        version = makeUpdater().checkForUpdate()

    assert version.startswith('error')
    assert 'Unable to check for updates: SSLError: certificate verify failed' in caplog.text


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


def testTheOnlyUpdateCheckIsTheOneOfGitHub(srcPath):
    #The check against a server of its own was never called, and requested without the
    ##certificate store of the system (LUCK-135)
    assert not hasattr(updaterModule.Updater, 'checkForUpdate_render')
    assert not hasattr(updaterModule.Updater(MagicMock()), 'server_url')
    for path in srcPath.rglob('*.py'):
        assert 'server_url' not in path.read_text(encoding='utf-8'), path.name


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


#A repository without published releases (LUCK-108)
#--------------------------------------------------
@pytest.fixture
def noReleases(monkeypatch):
    """The GitHub API answers with an empty list of releases."""
    monkeypatch.setattr(requests.Session, 'get', lambda session, url, **kwargs: FakeResponse([]))


@pytest.fixture
def updateDialogs(monkeypatch):
    """Run startUpdate on a fake MainWindow of version 1.1.0, outside MSIX; return the
    mocked QMessageBox and browser."""
    monkeypatch.delenv('APPX_PACKAGE_FAMILY_NAME', raising=False)
    messageBox = MagicMock()
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    browser = MagicMock()
    monkeypatch.setattr(window_methods, 'QDesktopServices', browser)
    window = makeFakeMain(version=FakeConfig({'version': '1.1.0', 'github_url': 'https://github.com/jlondohi/Luck/tags'}))

    def run(silent=False):
        window_methods.startUpdate(window, silent)
        return messageBox, browser
    return run


def shownTexts(messageBox) -> list:
    return [call.args[0] for call in messageBox.return_value.setText.call_args_list]


def testARepositoryWithoutReleasesHasNoNewerVersion(noReleases, caplog):
    updater = makeUpdater(latest={'tag_name': 'v0.0.1'})
    with caplog.at_level(logging.INFO):
        assert updater.checkForUpdate() is None
    assert updater.latest is None
    assert 'The repository has no published release' in caplog.text


def testWithoutReleasesTheUserIsToldTheirVersionIsTheLatest(noReleases, updateDialogs):
    messageBox, browser = updateDialogs()
    texts = shownTexts(messageBox)
    assert texts[-1] == 'update-app.update: 1.1.0'
    assert 'update-app.connection-error' not in texts
    browser.openUrl.assert_not_called()


def testWithoutReleasesASilentCheckShowsNothing(noReleases, updateDialogs):
    messageBox, browser = updateDialogs(silent=True)
    messageBox.return_value.exec.assert_not_called()
    browser.openUrl.assert_not_called()


def testAnUnexpectedErrorOfTheCheckIsLoggedAndReported(monkeypatch, updateDialogs, caplog):
    def failingCheck(self, *args):
        raise KeyError('tag_name')
    monkeypatch.setattr(updaterModule.Updater, 'checkForUpdate', failingCheck)
    with caplog.at_level(logging.WARNING):
        messageBox, browser = updateDialogs()
    assert shownTexts(messageBox) == ['update-app.connection-error']
    assert "Unable to check for updates: KeyError: 'tag_name'" in caplog.text
