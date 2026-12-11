"""
The check for a newer version of LUCK on GitHub. Its HTTPS requests validate the
certificates with the certificate store of the operating system
(``SystemTrustAdapter``).
"""
import logging, os, ssl
import requests
import truststore
from requests.adapters import HTTPAdapter
from PyQt6.QtCore import QObject

#==============================================================================
### HTTPS with the certificate store of the operating system (LUCK-073)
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
        self.server_url = ''
        self.version = 'v0.0.0'
        self.latest = None

        self.OWNER = 'jlondohi'
        self.REPO = 'Luck'
        
    #Function to know what is the last release (RENDER)
    def checkForUpdate_render(self, *args):
        """
        Not called anywhere (LUCK-135): asks a server that answers ``<server_url>/api/latest``
        for the latest version, a check older than the one of GitHub (``checkForUpdate``).

        Returns:
            str: The version, or 'error: ...' when the request failed.
        """
        nested = self.parent.i18nNes
        version = 'v0.0.0'
        try:
            path = os.path.join(self.server_url, 'api/latest')
            r = requests.get(path, timeout=10)
            r.raise_for_status()
            data = r.json()
            web_version = data['version']
            version = web_version
        except Exception as e:
            version = f'error: {e}'
        else:
            self.version = version
        return version
    
    #Function to know what is the last release (GITHUB)
    def checkForUpdate(self, *args):
        """
        Return the tag of the latest release of the repository.

        Returns:
            str | None: The tag of the latest release; None when the repository has no
            published release, so there is no newer version (LUCK-108); 'error: ...' when
            the check failed (the reason is logged).
        """
        try:
            releases = self.getLatestRelease()

            if not releases:
                self.latest = None
                version = None
                logging.info('The repository has no published release: the current version is the latest')
            else:
                self.latest = releases[0] #Github returns the ordered releases (des)
                version = self.latest['tag_name']

        except Exception as e:
            #The reason is logged: the user only sees a generic connection message (LUCK-073)
            logging.warning(f'Unable to check for updates: {type(e).__name__}: {e}')
            version = f'error: {e}'
        else:
            self.version = version
        return version    

    #Function to get the page of the latest release (LUCK-034)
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
        Return the published releases of the repository, as the GitHub API gives them (the newest
        first). The certificates are validated with the certificate store of the operating system.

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