import os, requests
from PyQt6.QtCore import QObject

#==============================================================================
### Creating Updater (Execution in second thread)
#==============================================================================
class Updater(QObject):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.server_url = ''
        self.version = 'v0.0.0'
        self.latest = None

        self.OWNER = 'jlondohi'
        self.REPO = 'Luck'
        
    #Function to know what is the last release (RENDER)
    def checkForUpdate_render(self, *args):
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
        try:
            releases = self.getLatestRelease()

            if not releases:
                self.latest = None
            else:
                self.latest = releases[0] #Github returns the ordered releases (des)
                version = self.latest['tag_name']

        except Exception as e:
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
        url = f'https://api.github.com/repos/{self.OWNER}/{self.REPO}/releases'
        headers = {
            'Accept': 'application/vnd.github.v3+json'
        }
        r = requests.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        releases = r.json()

        return releases