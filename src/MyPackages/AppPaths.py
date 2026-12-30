# SPDX-License-Identifier: GPL-3.0-or-later
"""
Paths of the files distributed with LUCK (the ``resources`` folder and its folders), the
same from the source code and from the PyInstaller build.
"""
from pathlib import Path


#Folder, inside the application folder, that holds every distributed file that is not code
resourcesFolder = 'resources'


class AppPaths:
    """
    Paths of the files distributed with LUCK, built from the application folder.

    This is the only place that knows the layout of the ``resources`` folder: the rest of
    the application takes a folder from here and only adds a file name to it.
    The user data folders (settings, sessions and logs of each user) are not part of it.

    Attributes:
        baseDir (Path): Application folder.
        resourcesDir (Path): Folder of the distributed files that are not code.
        uiDir (Path): Qt Designer ``.ui`` files and ``About.html``.
        iconsDir (Path): Interface icons.
        appIconsDir (Path): Application icons (``.ico`` and ``icon.png``).
        imagesDir (Path): Other images, such as the splash screen.
        moonChaseDir (Path): Frames of the Moon Chase animation and their ``sprites.yaml``.
        fontsDir (Path): Bundled fonts, one folder per family with its license.
        licensesDir (Path): Licenses of third-party resources.
        stylesDir (Path): Style sheets and style profiles.
        themesDir (Path): Theme style sheets, with the CSS variables of each theme.
        profilesDir (Path): Style profiles.
        widgetsDir (Path): Style sheets of the widgets.
        i18nDir (Path): Translations, one file per language.
        settingsDir (Path): Default settings, copied to the user folder at the start.
        settingPacksDir (Path): Packs distributed with LUCK: the default one.
    """

    def __init__(self, baseDir):
        """
        Builds every path from the application folder.

        Args:
            baseDir (str | Path): Application folder (the folder of ``Luck.py``, or the
                folder of the executable in the packaged build).
        """
        self.baseDir      = Path(baseDir)
        self.resourcesDir = self.baseDir / resourcesFolder
        self.uiDir        = self.resourcesDir / 'ui'
        self.iconsDir     = self.resourcesDir / 'icons'
        self.appIconsDir  = self.iconsDir / 'app'
        self.imagesDir    = self.resourcesDir / 'images'
        self.moonChaseDir = self.imagesDir / 'moon-chase'
        self.fontsDir     = self.resourcesDir / 'fonts'
        self.licensesDir  = self.resourcesDir / 'licenses'
        self.stylesDir    = self.resourcesDir / 'styles'
        self.themesDir    = self.stylesDir / 'themes'
        self.profilesDir  = self.stylesDir / 'profiles'
        self.widgetsDir   = self.stylesDir / 'widgets'
        self.i18nDir      = self.resourcesDir / 'i18n'
        self.settingsDir  = self.resourcesDir / 'settings'
        self.settingPacksDir = self.resourcesDir / 'packs'
