# SPDX-License-Identifier: GPL-3.0-or-later
"""
Settings > High contrast: the look for screens with little contrast, chosen by the user and
applied at once. It is a theme (``high-contrast.css``) that changes some variables of the
original one, its own icons (``icon_methods``) and the colors of the style profiles that are
hard to read (``core.contrast``). Its functions are bound to ``MainWindow`` as methods, so they
take the window as ``self``.
"""
import logging
import os

from PyQt6 import sip
from PyQt6.QtGui import QIcon

from MyPackages.CssHandler import CssHandler
from MyPackages.MySearchWidget import MySearchWidget
from MyPackages.MyTooltip import MyTooltip
from MyPackages.core.contrast import readableProfile
from MyPackages.utils.icon_methods import highContrastTheme, iconPath, isHighContrast, refreshIcons

originalTheme = 'dark'


def loadThemes(self, *args):
    """
    Loads the themes (``dict_themeSheets``). The one of the high contrast has the rules of the
    original one, with its own variables over them. A theme of the session that does not exist
    is replaced by the original one.
    """
    folder = self.paths.themesDir
    for file in sorted(folder.glob('*.css')):
        self.dict_themeSheets[file.stem] = CssHandler(str(file), **self.cfg_app.index)
    own = self.dict_themeSheets[highContrastTheme].variables
    theme = CssHandler(str(folder / f'{originalTheme}.css'), **self.cfg_app.index)
    theme.variables.update(own)
    theme.render()
    self.dict_themeSheets[highContrastTheme] = theme
    if self.cfg_session.index.get('global_theme') not in self.dict_themeSheets:
        self.cfg_session.index['global_theme'] = originalTheme


def applyThemeVariables(self, *args):
    """
    Takes the theme of the session: the style sheets of the widgets (``dict_styleSheets``) with
    its variables, the icons of the window and the colors of the style profiles.
    """
    self.globalTheme = self.cfg_session.index['global_theme']
    variables = self.dict_themeSheets[self.globalTheme].variables
    for filename in os.listdir(str(self.paths.widgetsDir)):
        if filename.endswith('.css'):
            css = CssHandler(str(self.paths.widgetsDir / filename))
            css.variables = variables
            css.render()
            self.dict_styleSheets[os.path.splitext(filename)[0]] = css.rendered
    for attribute, name in (('keepAwakeIconOn', 'keepAwake1'), ('keepAwakeIconOff', 'keepAwake2'),
                            ('baseSetterIcon', 'baseSetter'), ('baseUnSetterIcon', 'baseUnSetter')):
        setattr(self, attribute, QIcon(iconPath(self, name)))
    #The widgets keep this dictionary: its profiles are changed, not the dictionary
    for name, profile in self.originalProfiles.items():
        self.dict_profiles[name] = readableProfile(profile) if isHighContrast(self) else profile


def changeHighContrast(self, checked: bool, *args):
    """
    Turns the high contrast on or off, keeps the choice in the session settings and applies it
    at once to every window of LUCK.

    Args:
        checked (bool): Whether the high contrast is used.
    """
    self.cfg_session.index['global_theme'] = highContrastTheme if checked else originalTheme
    self.cfg_session.save()
    logging.info(f"High contrast {'on' if checked else 'off'}")
    applyThemeVariables(self)
    rendered = self.dict_themeSheets[self.globalTheme].rendered
    self.setStyleSheet(rendered)
    #The windows of their own: the copies of results and the About window
    others = [*self.resultCopyWindows, getattr(self, 'aboutOfWindow', None)]
    for window in others:
        if window is not None and not sip.isdeleted(window):
            window.setStyleSheet(rendered)
            refreshIcons(window, self.appContext)
    refreshIcons(self, self.appContext)
    baseSetter = self.fm_title.bt_baseSetter
    baseSetter.setIcon(self.baseUnSetterIcon if baseSetter.property('baseSetter') else self.baseSetterIcon)
    self.syncKeepAwakeButton()
    #The profile again, with its colors; the lit results stay lit
    self.applyProfileFormat(self.cfg_session.index.get('internal_profile'))
    if not self.fm_title.bt_dark.isHidden():
        self.lightenFrame(None)
    for kind in (MySearchWidget, MyTooltip):
        for widget in self.findChildren(kind):
            widget.setStyleSheet(self.dict_styledSheets[kind.__name__])
    if self.unlinkedWindow is not None:
        self.unlinkedWindow.syncTitleButtons()
