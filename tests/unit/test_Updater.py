# SPDX-License-Identifier: GPL-3.0-or-later
"""Update check without downloading or extracting files.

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
    ##certificate store of the system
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


#A repository without published releases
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


#Choosing the release among those of GitHub (ordered by date, with pre-releases)
#--------------------------------------------------------------------------------
def release(tag, **flags):
    return {'tag_name': tag, 'html_url': f'https://github.com/jlondohi/Luck/releases/tag/{tag}', **flags}


@pytest.fixture
def releaseList(monkeypatch):
    """Make the GitHub API answer with the given list of releases."""
    def answer(releases):
        monkeypatch.setattr(requests.Session, 'get', lambda session, url, **kwargs: FakeResponse(releases))
    return answer


def testAFixOfAnOlderVersionDoesNotHideTheNewestOne(releaseList):
    #GitHub lists the newest by date first: the fix of 1.2 was published after 1.3.0
    releaseList([release('v1.2.1'), release('v1.3.0'), release('v1.2.0')])
    updater = makeUpdater()
    assert updater.checkForUpdate() == 'v1.3.0'
    assert updater.latest['tag_name'] == 'v1.3.0'
    assert updater.releasePageUrl().endswith('/tag/v1.3.0')


def testPreReleasesAndDraftsAreNotAnnounced(releaseList):
    releaseList([release('v1.4.0', prerelease=True), release('v1.5.0', draft=True), release('v1.3.0')])
    assert makeUpdater().checkForUpdate() == 'v1.3.0'


def testATagThatIsNotAVersionIsIgnoredWithAWarning(releaseList, caplog):
    releaseList([release('v1.4.0-rc1'), release('nightly'), release(None), release('v1.3.0')])
    with caplog.at_level(logging.WARNING):
        assert makeUpdater().checkForUpdate() == 'v1.3.0'
    assert "The release tag 'v1.4.0-rc1' is not a version" in caplog.text
    assert "The release tag 'nightly' is not a version" in caplog.text


def testOnlyPreReleasesMeanNoPublishedVersion(releaseList, caplog):
    releaseList([release('v1.4.0-rc1', prerelease=True), release('v1.4.0-beta')])
    updater = makeUpdater()
    with caplog.at_level(logging.INFO):
        assert updater.checkForUpdate() is None
    assert updater.latest is None
    assert 'The repository has no published release' in caplog.text


@pytest.mark.parametrize('tag, expected', [
    ('v1.3.0', (1, 3, 0)), ('1.10.2', (1, 10, 2)), ('V2.0.0', (2, 0, 0)),
    ('v1.3.0-rc1', None), ('v1.3', None), ('1.3.0.1', None), ('', None), (None, None), (130, None),
])
def testOnlyAVersionOfThreeNumbersIsATaggedRelease(tag, expected):
    assert updaterModule.releaseVersion(tag) == expected


def testAPreReleaseTagDoesNotBreakTheManualCheck(releaseList, updateDialogs):
    #Before, the newest tag by date (a pre-release) reached compareVersion and raised ValueError
    releaseList([release('v1.4.0-rc1'), release('v1.0.0')])
    messageBox, browser = updateDialogs()
    assert shownTexts(messageBox)[-1] == 'update-app.update: 1.1.0'
    browser.openUrl.assert_not_called()


def testTheAutomaticCheckAnnouncesTheHighestVersion(releaseList, monkeypatch):
    releaseList([release('v1.1.5'), release('v1.2.0'), release('v1.3.0-rc1')])
    window = makeFakeMain(version=FakeConfig({'version': '1.1.0'}))
    asked = []
    monkeypatch.setattr(window_methods, 'askOpenReleasePage', lambda self, updater, version: asked.append(version))
    updater = updaterModule.Updater(window)
    window_methods.endAutomaticUpdateCheck(window, updater, updater.checkForUpdate())
    assert asked == ['v1.2.0']
