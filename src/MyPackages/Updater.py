# SPDX-License-Identifier: GPL-3.0-or-later
"""
The check for a newer version of LUCK on GitHub. Its HTTPS requests validate the
certificates with the certificate store of the operating system
(``SystemTrustAdapter``).
"""
import logging, re, ssl
import requests
import truststore
from requests.adapters import HTTPAdapter
from PyQt6.QtCore import QObject

#==============================================================================
### HTTPS with the certificate store of the operating system
#==============================================================================
class SystemTrustAdapter(HTTPAdapter):
    """
    HTTPS adapter of requests that validates certificates with the certificate store
    of the operating system (through truststore) instead of the certifi bundle of
    requests. An antivirus or a corporate proxy that inspects HTTPS installs its own
    root certificate in that store, so the update check keeps working behind them.
    It is only used by the update check, not by the whole process.
    """
    def __init__(self, *args, **kwargs):
        """
        Creates the SSL context that validates certificates with the certificate store of the
        operating system.
        """
        self.sslContext = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        super().__init__(*args, **kwargs)

    def init_poolmanager(self, *args, **kwargs):
        """Gives the SSL context of the system to the connection pools of requests."""
        kwargs['ssl_context'] = self.sslContext
        return super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, proxy, **proxyKwargs):
        """Gives the SSL context of the system to the requests sent through a proxy too."""
        #Requests sent through a proxy (HTTPS_PROXY) validate the server the same way
        proxyKwargs['ssl_context'] = self.sslContext
        return super().proxy_manager_for(proxy, **proxyKwargs)


def systemTrustSession() -> requests.Session:
    """Session of requests whose HTTPS requests use SystemTrustAdapter."""
    session = requests.Session()
    session.mount('https://', SystemTrustAdapter())
    return session


#==============================================================================
### Creating Updater (Execution in second thread)
#==============================================================================
#A published version: three numbers, with or without a leading v ('v1.3.0')
releaseTagPattern = re.compile(r'[vV]?(\d+)\.(\d+)\.(\d+)')

def releaseVersion(tag) -> tuple | None:
    """
    Return the numbers of the version of a release tag, or None when the tag is not a
    published version (a pre-release such as 'v1.3.0-rc1', or any other form).

    Args:
        tag (str): The tag of the release.

    Returns:
        tuple[int, int, int] | None: (major, minor, patch), or None.
    """
    match = releaseTagPattern.fullmatch(tag) if isinstance(tag, str) else None
    return tuple(map(int, match.groups())) if match else None

def pickLatestRelease(releases: list) -> dict | None:
    """
    Choose the release with the highest version among the published ones. Drafts and
    pre-releases are skipped, and so is a tag that is not a version (with a warning in the
    log). The list of GitHub is ordered by date, not by version: a fix of an older version,
    published after a newer one, must not hide it.

    Args:
        releases (list[dict]): The releases, as the GitHub API gives them.

    Returns:
        dict | None: The chosen release; None when none qualifies.
    """
    latest, latestVersion = None, None
    for release in releases:
        if release.get('draft') or release.get('prerelease'):
            continue
        tag = release.get('tag_name')
        version = releaseVersion(tag)
        if version is None:
            logging.warning(f'The release tag {tag!r} is not a version: it is ignored by the update check')
            continue
        if latestVersion is None or version > latestVersion:
            latest, latestVersion = release, version
    return latest

class Updater(QObject):
    """
    Asks GitHub for the latest release of LUCK.

    ``checkForUpdate`` returns the tag of the latest release and keeps the release in
    ``latest``; ``releasePageUrl`` returns its page.
    """
    def __init__(self, parent):
        """
        Args:
            parent (MainWindow): The main window.
        """
        super().__init__()
        self.parent = parent
        self.version = 'v0.0.0'
        self.latest = None

        self.OWNER = 'jlondohi'
        self.REPO = 'Luck'
        
    #Function to know what is the last release (GITHUB)
    def checkForUpdate(self, *args):
        """
        Return the tag of the latest release of the repository: the highest published
        version (see pickLatestRelease).

        Returns:
            str | None: The tag of the latest release; None when the repository has no
            published version, so there is no newer version; 'error: ...' when
            the check failed (the reason is logged).
        """
        try:
            releases = self.getLatestRelease()
            #The highest published version, not the first of the list (ordered by date)
            self.latest = pickLatestRelease(releases or [])
            if self.latest is None:
                version = None
                logging.info('The repository has no published release: the current version is the latest')
            else:
                version = self.latest['tag_name']

        except Exception as e:
            #The reason is logged: the user only sees a generic connection message
            logging.warning(f'Unable to check for updates: {type(e).__name__}: {e}')
            version = f'error: {e}'
        else:
            self.version = version
        return version    

    #Function to get the page of the latest release
    def releasePageUrl(self, *args) -> str:
        """
        Return the GitHub page of the latest release, opened in the browser so that the
        user downloads the update. LUCK no longer downloads or extracts files itself.
        Only a page of this repository on github.com is accepted; otherwise the page
        of the latest release of the repository is returned.

        Returns:
            str: URL of the release page.
        """
        repoUrl = f'https://github.com/{self.OWNER}/{self.REPO}/'
        url = (self.latest or {}).get('html_url') or ''
        if isinstance(url, str) and url.startswith(repoUrl):
            return url
        return f'{repoUrl}releases/latest'

    #-------------------------------------------------------------------------------
    # Connection functions
    #-------------------------------------------------------------------------------
    def getLatestRelease(self, *args):
        """
        Return the releases of the repository, as the GitHub API gives them (ordered by
        date, the newest first; with pre-releases). The certificates are validated with the certificate store of the operating system.

        Returns:
            list[dict]: The releases; empty when the repository has none.

        Raises:
            requests.RequestException: When the request fails or GitHub answers with an error.
        """
        url = f'https://api.github.com/repos/{self.OWNER}/{self.REPO}/releases'
        headers = {
            'Accept': 'application/vnd.github.v3+json'
        }
        with systemTrustSession() as session:
            r = session.get(url, headers=headers, timeout=10)
            r.raise_for_status()
            releases = r.json()

        return releases