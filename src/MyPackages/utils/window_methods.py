# SPDX-License-Identifier: GPL-3.0-or-later
"""
The window functions of the main window: the window and its frames, the icons and
tooltips of the tabs, styles and profiles, languages, opening and saving files, drag and
drop, the copies of the results, closing LUCK and the update check. Its functions are
bound to ``MainWindow`` as methods, so they take the window as ``self``.
"""

#Importing native packages
import os, platform, tempfile \
    , string, random, base64 \
    , logging, threading, time, copy
from datetime import date
from pathlib import Path
import polars as pl
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from functools import partial
#Importing PyQt6 packages
from PyQt6.QtWidgets import (QApplication
    , QFileDialog, QInputDialog, QMessageBox, QTabBar, QToolButton, QWidget, QMenu, QAbstractButton
    , QLabel, QGroupBox, QLineEdit, QTabWidget, QComboBox)
from PyQt6.QtGui import (QCursor, QAction
    , QDragEnterEvent, QDragMoveEvent, QDropEvent, QDesktopServices, QFontDatabase)
from PyQt6.QtCore import (Qt, QUrl, QMetaObject, QDateTime, QLibraryInfo, QLocale
    , QProcess, QProcessEnvironment, QTranslator)
#Importing custom classes and methods
from MyPackages.AboutWidget import AboutWidget
from MyPackages.Updater import Updater
from MyPackages.YamlHandler import YamlHandler
from MyPackages.MyResultTable import MyResultTable
from MyPackages.MyTreeView import MyTreeView
from MyPackages.MyPlainTextEdit import MyPlainTextEdit, multiCursorKey
from MyPackages.MyParamsManager import MyParamsManager
from MyPackages.MyTooltip import MyTooltip
from MyPackages.MySearchWidget import MySearchWidget
from MyPackages.MyTooltip import errorPointerKey
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.utils.file_methods import (readParameterFile, readScript, restoreDistributedSettings, bundledOnLinux,
                                          externalProgramEnvironment)
from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.core.resultProfile import profileColumns, profileFrame
from MyPackages.core.resultCompare import (CompareError, changeColumn, columnColumn, compareFrames,
    firstColumn, secondColumn)
from MyPackages.core.localSql import LocalSqlError, localTables, runLocalSql
from MyPackages.core.queryPlan import PlanError, planQuery, planWarnings
from MyPackages.core.profileNames import currentProfileName, hasValidNames, namesKey
from MyPackages.core.settingPacks import (dataSourceLabel, defaultPackSetting, hasDefaultPack, inheritedFileName
    , inheritedSettings, markProblemTold)
from MyPackages.core.sqlText import sameText, textFingerprint
from MyPackages.core.storePackage import isStorePackage
from MyPackages.core.systemLanguage import followSystem, matchLanguage, systemLanguageCodes, systemLanguageSetting
from MyPackages.UnlinkedResultsWindow import UnlinkedResultsWindow
from MyPackages.utils.screen_placement import (fractionsOfArea, geometryFromFractions, keepInsideScreen,
                                               screenNamed)
from MyPackages.SessionHandler import backupSetting, backupFileName, checkBackupFolder

#==================================================================
#Creating functions related to the main window
#==================================================================
#Function to create custom buttons for tabs
def createCustomCloseButton(self, tabIndex):
    """
    Puts the close button on the right of a tab. The button closes the tab by its name, so it
    keeps working after the tabs are moved.

    Args:
        tabIndex (int): The index of the tab.
    """
    tabWidget = self.tabWidget
    tabBar = tabWidget.tabBar()
    tab_name = tabWidget.widget(tabIndex).objectName()
    btn = QToolButton(tabBar)
    btn.setObjectName("tabCloser")
    btn.setAutoRaise(True)
    btn.setCursor(Qt.CursorShape.ArrowCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    #Setting button
    tabBar.setTabButton(
        tabIndex,
        QTabBar.ButtonPosition.RightSide,
        btn
    )
    #Connecting the new button with the custom close
    btn.clicked.connect(partial(self.onTabCloseClicked, tab_name))

#Function to close the tab to which the close button belongs
def onTabCloseClicked(self, tab_name):
    """
    Closes the tab with a name, wherever it is now.

    Args:
        tab_name (str): The object name of the tab's widget.
    """
    #Searching among all the tabs which index corresponds to the name
    for i in range(self.tabWidget.count()):
        w = self.tabWidget.widget(i)
        if w and w.objectName() == tab_name:
            self.closeTab(i)

#Function to update the tabBar toolTips
def updateTabTooltips(self):
    """
    Gives every tab the tooltip built from its data (``buildTabTooltip``); a settings tab gets
    the path of its file, and a tab without data an empty one.
    """
    tabBar = self.tabWidget.tabBar()
    for tab_index in range(self.tabWidget.count()):
        tab_name = self.tabWidget.widget(tab_index).objectName()
        tab_data = self.tabInfo.get(tab_name)
        settingsData = self.settingsTabs.get(tab_name)
        if settingsData is not None:
            tabBar.setTabToolTip(tab_index, str(settingsData['path']))
            continue
        if not tab_data:
            tabBar.setTabToolTip(tab_index, '')
            continue

        tooltip = self.buildTabTooltip(tab_data)
        tabBar.setTabToolTip(tab_index, tooltip)

#Function to update the tabBar icons
def updateTabIcons(self):
    """
    Updates the state of the close button of every tab: unsaved, active (the current tab) or
    saved. A button is only repainted when its state changes. The window of the unlinked
    results follows the tabs.
    """
    tabBar = self.tabWidget.tabBar()
    currentIndex = self.tabWidget.currentIndex()
    #Going through each of the tabs
    for tab_index in range(self.tabWidget.count()):
        tab_name = self.tabWidget.widget(tab_index).objectName()
        #A settings tab has a saved state as a script tab
        tab_data = self.tabInfo.get(tab_name) or self.settingsTabs.get(tab_name)
        #Early release condition
        if not tab_data:
            continue
        #Early release condition
        btn = tabBar.tabButton(tab_index, QTabBar.ButtonPosition.RightSide)
        if not btn:
            continue

        #Setting final state ONCE
        if tab_data['saved']==False:
            newType = 'unsaved'
        elif tab_index == currentIndex:
            newType = 'active'
        elif tab_data['saved']==True:
            newType = 'saved'

        #Avoid unnecessary repainting
        if btn.property('type') == newType:
            continue

        btn.setProperty('type', newType)
        btn.style().unpolish(btn)
        btn.style().polish(btn)

    #The tabs changed (current tab, new tab, name or state): the second window follows
    if self.unlinkedWindow is not None:
        self.syncUnlinkedWindow()

#Function to build the toolTips
def buildTabTooltip(self, tab_data: dict) -> str:
    """
    Builds the tooltip of a tab: its data source, the name, path and saved state of its file,
    when it has one, and, for a result, whether it is partial (cut at the fetch limit) or full.
    The translated text says it by itself, without a label.

    Args:
        tab_data (dict): The data of the tab in ``tabInfo``.

    Returns:
        str: The lines of the tooltip.
    """
    #Pre-loading i18nNes
    _name       = self.i18nNes('tab-tooltips', 'name')
    _path       = self.i18nNes('tab-tooltips', 'path')
    _saved       = self.i18nNes('tab-tooltips', 'saved')
    _fetched    = self.i18nNes('tab-tooltips', 'fetched')
    _no_fetched = self.i18nNes('tab-tooltips', 'no-fetched')
    #Creating list of lines
    lines = []
    #Creating lines
    dsn = tab_data.get('dsn')
    if dsn:
        label = dataSourceLabel(inheritedSettings(self), dsn)
        lines.append(f"{self.i18nNes('tab-tooltips', 'dsn')}: {label}")
    origin = tab_data['origin']
    origin = origin.replace('\\', '/')
    name = origin.rsplit('/', 1)[-1]
    if name:
        lines.append(f'{_name}: {name}')
        lines.append(f'{_path}: {origin}')
        lines.append(f"{_saved}: {tab_data['saved']}")
    #The type of a result is 'result': comparing with 'results' never showed the line,
    ##and its label was Spanish text in the code
    if tab_data['rType'] == 'result':
        lines.append(_fetched if tab_data['fetched'] else _no_fetched)
    return '\n'.join(lines)


#Function to establish language
def applySelectedLanguage(self, action, *args):
    """
    Changes the language to the one of the menu action `action`, saves it in the
    session settings and shows every text of LUCK in it, without restarting: the connections,
    the tabs and the results are kept.

    Args:
        action (QAction): The action of the menu.
    """
    #With "System language", LUCK follows it again
    follow = action.data() == followSystem
    language = matchLanguage(systemLanguageCodes(), self.dict_languages) if follow else action.text()
    self.cfg_session.index['language'] = language
    self.cfg_session.index[systemLanguageSetting] = language if follow else ''
    #Saving the session
    self.cfg_session.save()
    self.changeLanguage(language)

def textLeaves(texts: dict, path: tuple = ()):
    """
    The texts of a language file with the path of their keys.

    Args:
        texts (dict): The content of a language file, or one of its sections.
        path (tuple): The keys of `texts` in the file.

    Yields:
        tuple[tuple, str]: The keys of a text and the text.
    """
    for key, value in texts.items():
        if isinstance(value, dict):
            yield from textLeaves(value, path + (key,))
        elif isinstance(value, str):
            yield path + (key,), value

def languageTextMap(oldTexts: dict, newTexts: dict) -> dict:
    """
    The texts of one language that change in another one, each with its translation: a text
    that two keys translate in different ways (``Selection``: the menu and the action) is left
    out, as it cannot be told apart in a widget; the widgets that show one refresh it by its key.

    Args:
        oldTexts (dict): The content of the language file shown until now.
        newTexts (dict): The content of the language file chosen.

    Returns:
        dict[str, str]: The old text and its new one.
    """
    newByPath = dict(textLeaves(newTexts))
    translations = {}
    for path, old in textLeaves(oldTexts):
        new = newByPath.get(path)
        if isinstance(new, str) and new:
            translations.setdefault(old, set()).add(new)
    return {old: news.pop() for old, news in translations.items() if len(news) == 1 and old not in news}

def retranslateWidgets(widgets, textMap: dict, keepTab=None) -> int:
    """
    Writes again, in the new language, the texts that the widgets and their actions took when
    they were built: their text, tooltip, title, window title, placeholder, the texts of the
    tabs and the items of the lists. A text that is not a text of the old language (a file
    name, a value) is left as it is.

    Args:
        widgets (iterable[QWidget]): The windows to translate, with their children.
        textMap (dict[str, str]): The old texts and their new ones (``languageTextMap``).
        keepTab (callable | None): Tells, for the page of a tab, whether its text is a name of
            the user (a script or a settings file), never translated.

    Returns:
        int: How many texts changed.
    """
    changed = 0

    def translate(getter, setter):
        """Writes the new text with `setter` when `getter` gives a text of the old language."""
        nonlocal changed
        value = getter()
        if isinstance(value, str) and value in textMap:
            setter(textMap[value])
            changed += 1

    objects = []
    for widget in widgets:
        objects.append(widget)
        objects.extend(widget.findChildren(QWidget))
        objects.extend(widget.findChildren(QAction))
    for obj in dict.fromkeys(objects):
        if isinstance(obj, QAction):
            translate(obj.text, obj.setText)
            translate(obj.toolTip, obj.setToolTip)
            translate(obj.statusTip, obj.setStatusTip)
            continue
        translate(obj.toolTip, obj.setToolTip)
        if obj.isWindow():
            translate(obj.windowTitle, obj.setWindowTitle)
        if isinstance(obj, QMenu):
            translate(obj.title, obj.setTitle)
        elif isinstance(obj, (QAbstractButton, QLabel)):
            translate(obj.text, obj.setText)
        elif isinstance(obj, QGroupBox):
            translate(obj.title, obj.setTitle)
        elif isinstance(obj, QLineEdit):
            translate(obj.placeholderText, obj.setPlaceholderText)
        elif isinstance(obj, QComboBox):
            for index in range(obj.count()):
                translate(partial(obj.itemText, index), partial(obj.setItemText, index))
        if isinstance(obj, QTabWidget):
            for index in range(obj.count()):
                if keepTab is None or not keepTab(obj.widget(index)):
                    translate(partial(obj.tabText, index), partial(obj.setTabText, index))
                translate(partial(obj.tabToolTip, index), partial(obj.setTabToolTip, index))
    return changed

#Actions whose text another key shares in a language (Save as: the action and a header of the
##status table), written again by their keys
keyedActionTexts = (('actionSaveAs', ('file', 'save-as')), ('actionKeepAwake', ('settings', 'keep-awake')),
                    ('systemLanguageAction', ('view', 'system-language')))

#Menus whose entries are names of the system (languages, fonts, data sources) or of the profiles
userNameMenus = ('menuLanguage', 'menuProfile', 'menuOrganizationPack', 'menuFontEditor', 'menuFontResult', 'menuSelectDSN')

def userNames(self) -> set:
    """
    The names that the menus show as they are, never translated even when one equals a text of
    LUCK: the languages, fonts and data sources of their menus, and the names of the
    assistants and the templates of the user (the actions are found by these names).

    Returns:
        set[str]: The names.
    """
    names = set()
    for name in userNameMenus:
        menu = getattr(self, name, None)
        if menu is not None:
            names |= {action.text() for action in menu.actions() if action.menu() is None}

    def keys(section):
        """The keys of a section and of the sections inside it."""
        for key, value in section.items():
            yield str(key)
            if isinstance(value, dict):
                yield from keys(value)

    for handler in (getattr(self, 'list_assist', None), getattr(self, 'list_tmplts', None)):
        if handler is not None and isinstance(handler.index, dict):
            names |= set(keys(handler.index))
    return names

def statusTextMap(self) -> dict:
    """
    The text of each state of the status table (running, executed, failed, waiting) in every
    language of LUCK, with its text in the current language: the states of an execution
    started before the language changed are shown in the new one.

    Returns:
        dict[str, str]: A state in any language and the state in the current language.
    """
    states = {}
    for key in ('running', 'executed', 'failed', 'waiting'):
        current = self.i18nNes('execution', 'status', key)
        for texts in (getattr(self, 'dict_languages', None) or {}).values():
            text = texts.get('execution', {}).get('status', {}).get(key)
            if isinstance(text, str) and text and text != current:
                states[text] = current
    return states

def currentStatusTexts(self, frame):
    """
    The status frame of an execution (internal column names) with its states in the current
    language (``statusTextMap``); any other frame unchanged.

    Args:
        frame (pl.DataFrame): The tasks of an execution, or another frame.

    Returns:
        pl.DataFrame: The frame with the states of the current language.
    """
    if not isinstance(frame, pl.DataFrame) or 'status' not in frame.columns:
        return frame
    states = statusTextMap(self)
    return frame.with_columns(pl.col('status').replace(states)) if states else frame

class QtTexts(QTranslator):
    """
    The translation of the texts of Qt, except the names of the keys: the settings, the menus and
    the documentation write ``Ctrl+Shift+F`` in every language.
    """
    def translate(self, context, sourceText, disambiguation=None, n=-1):
        """Text of Qt in the language of LUCK, or the original one when it has no translation."""
        #The texts of Qt are ASCII, and PyQt fails with any other: those are already of LUCK
        if context == 'QShortcut' or not sourceText.isascii():
            return sourceText
        return super().translate(context, sourceText, disambiguation, n) or sourceText

def applyQtLanguage(self):
    """
    Gives Qt the language of LUCK (``lgg``), for the texts that Qt writes: the buttons of the
    messages (Yes, Cancel, Save), its dialogs and the menu of the text fields. Qt has its own
    translations; without the one of the language, its texts stay in English.
    """
    former = getattr(self, 'qtTranslator', None)
    if former is not None:
        QApplication.removeTranslator(former)
    self.qtTranslator = QtTexts(self)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if self.qtTranslator.load(QLocale(self.lgg.replace('-', '_')), 'qtbase', '_', folder):
        QApplication.installTranslator(self.qtTranslator)
    else:
        logging.warning(f'Qt has no texts in {self.lgg}: its buttons and dialogs are shown in English')

def changeLanguage(self, language: str):
    """
    Shows LUCK in another language without restarting it.

    The texts of the new language file are put into the one that ``i18nNes`` reads, so every
    text read from now on is in the new language. The texts that the widgets took when they
    were built are written again (``retranslateWidgets``); the ones that join a text with a
    shortcut or a number (the menus and buttons of the title bar, the status bar) and the ones
    kept by the tables and the tree are read again by their keys; the status tables and the
    history are shown again in the new language. Then ``languageChanged`` is emitted.

    Args:
        language (str): The code of the language, the name of its file (``es-CO``).
    """
    if language == self.lgg:
        return
    path = self.paths.i18nDir / f'{language}.yaml'
    newTexts = YamlHandler(str(path)).index
    if not newTexts:
        logging.error(f'The language file {path} could not be read: the language does not change')
        return
    adopted = adoptRenamedLanguageKeys(newTexts)
    if adopted:
        logging.info(f"The language file {language} uses former keys, still read: {', '.join(adopted)}")
    i18n = self.i18nNes.__self__
    oldTexts = copy.deepcopy(i18n.index)
    i18n.index.clear()
    i18n.index.update(newTexts)
    self.lgg = language
    applyQtLanguage(self)
    #The texts the widgets took when they were built, also in the windows hidden to be shown
    ##again (the search, the unlinked results)
    windows = QApplication.topLevelWidgets()
    keepTab = lambda page: page is not None and (page.objectName() in self.tabInfo
                                                 or page.objectName() in self.settingsTabs)
    textMap = languageTextMap(oldTexts, newTexts)
    for name in userNames(self):
        textMap.pop(name, None)
    count = retranslateWidgets(windows, textMap, keepTab)
    #The texts shared by two keys, the ones joined with a shortcut or a number and the ones kept
    ##by the tables and the tree
    for attribute, keys in keyedActionTexts:
        getattr(self, attribute).setText(self.i18nNes(*keys))
    self.syncKeepAwakeButton()
    self.showDsnMarks()
    self.fillProfileMenu()
    self.fillPackMenu()
    self.fillPackHelp()
    self.fm_title.updateShortcutTooltips()
    for widget in windows:
        for table in widget.findChildren(MyResultTable):
            table.loadTexts()
            table.delegate.loadTexts()
            table.model.loadTexts()
        for tree in widget.findChildren(MyTreeView):
            tree.loadTexts()
    #The status tables of the tabs and the history, shown again in the new language
    for tabData in self.tabInfo.values():
        if tabData.get('rType') == 'status' and isinstance(tabData.get('result_data'), pl.DataFrame):
            tabData['result_data'] = currentStatusTexts(self, tabData['result_data'])
            tabData['result'].loadData(tabData['result_data'], 'status')
    self.showHistory()
    self.tabChanged()
    self.updateTabTooltips()
    logging.info(f'Language changed to {language} without restarting ({count} texts written again)')
    self.languageChanged.emit()

#Function that captures user topic selection
def captureProfileFormat(self, action, *args):
    """
    Applies the style profile of the menu action `action` and keeps it as the
    profile of the session.

    Args:
        action (QAction): The action of the menu.
    """
    #Modifying default profile in cfg
    profileName = action.data() or action.text()
    self.cfg_session.index['internal_profile'] = profileName
    self.cfg_session.save()
    self.applyProfileFormat(profileName)

#Default pack of assistants, templates and words
#-------------------------

def showDefaultPackState(self, *args):
    """
    Shows in the menu whether the default pack of LUCK is active (``default-pack``): hidden
    when the distribution does not have it, and disabled when the administrator fixed it.
    """
    policy = AdminPolicy()
    active, source = policy.resolveBool(defaultPackSetting, self.cfg_app.index, True)
    self.actionDefaultPack.setVisible(hasDefaultPack(self.paths.settingPacksDir))
    self.actionDefaultPack.setEnabled(source != 'administrator (locked)')
    self.actionDefaultPack.setChecked(active)

def changeDefaultPack(self, checked=False, *args):
    """
    Turns the default pack of LUCK on or off and offers a restart, which applies it: without
    it, the items that the user left as they were go away (``core.settingPacks``).

    Args:
        checked (bool): Whether the pack is active from now on.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setWindowTitle(self.i18nNes('packs-msg', 'title'))
    if not saveAppSetting(self, defaultPackSetting, bool(checked)):
        showDefaultPackState(self)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setText(self.i18nNes('packs-msg', 'failed'))
        msg.exec()
        return
    logging.info(f"Default pack {'on' if checked else 'off'} from the next start")
    msg.setText(self.i18nNes('packs-msg', 'default-on' if checked else 'default-off'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    if msg.exec() == QMessageBox.StandardButton.Yes:
        self.restartApp()

#Style profiles
#-------------------------
#Keys that the code reads from every style profile, and the editor colors
##(other_colors) that the syntax highlighter and the editor read
requiredProfileKeys = (
    'editor-background-color', 'editor-color_num', 'editor-color_text', 'editor-line-highlight',
    'editor-selection-bg-color', 'other_colors', 'result-alternate-background-color',
    'result-background-color', 'result-color_bolean', 'result-color_cat', 'result-color_date',
    'result-color_float', 'result-color_number', 'result-color_string', 'result-color_text',
    'result-gridline-color', 'result-header-color', 'result-highlight', 'result-trafficlight')
requiredOtherColors = (
    'block_format', 'command_format', 'comment_format', 'numbers', 'operator_format',
    'parameter_format', 'parenthesis', 'searching', 'semicolon', 'strings', 'error')
#Keys that a style profile may have: without them, a default value is used
optionalProfileKeys = (errorPointerKey, multiCursorKey, namesKey)
#Profile used when the one of the session cannot be used
defaultProfileName = 'classic'

class NoValidProfileError(Exception):
    """
    Raised while the main window is built when no style profile can be used.

    Attributes:
        title (str): Title of the message for the user.
        text (str): Text of the message for the user.
    """
    def __init__(self, title='', text=''):
        """
        Initializes the error with the message for the user.

        Args:
            title (str, optional): The title of the message; 'LUCK' when empty.
            text (str, optional): The text of the message; a default text when empty.
        """
        self.title = title or 'LUCK'
        self.text = text or 'LUCK cannot start: no style profile could be read. Please reinstall LUCK.'
        super().__init__(self.text)

def isValidProfile(profile) -> bool:
    """
    Tells whether a loaded style profile has everything the code reads from it.

    Args:
        profile: The content of the profile file (None for an empty file).

    Returns:
        bool: True when the profile can be used.
    """
    if not isinstance(profile, dict):
        return False
    if any(profile.get(key) is None for key in requiredProfileKeys):
        return False
    otherColors = profile['other_colors']
    if not isinstance(otherColors, dict) or any(otherColors.get(key) is None for key in requiredOtherColors):
        return False
    trafficLight = profile['result-trafficlight']
    return isinstance(trafficLight, list) and len(trafficLight) == 3

#Keys of the language files that were renamed: (new path, former path). A language file
##written before (for example a custom one) still has the former key
renamedLanguageKeys = (
    (('execution', 'status', 'waiting'), ('execution', 'status', 'wating')),
    (('ai', 'analyze-query1'), ('ai', 'analize-query1')),
    (('ai', 'analyze-query2'), ('ai', 'analize-query2')),
)

def adoptRenamedLanguageKeys(texts: dict) -> list:
    """
    Give each renamed key of a language file the text of its former key, when the file has
    only the former one, so that a language file written before the rename still shows its
    texts. The file itself is not changed.

    Args:
        texts (dict): The content of a language file, changed in place.

    Returns:
        list[str]: The keys that took the text of their former key, as 'a.b.c'.
    """
    adopted = []
    for newPath, oldPath in renamedLanguageKeys:
        oldSection = texts
        for key in oldPath[:-1]:
            oldSection = oldSection.get(key) if isinstance(oldSection, dict) else None
        if not isinstance(oldSection, dict) or oldSection.get(oldPath[-1]) in (None, ''):
            continue
        newSection = texts
        for key in newPath[:-1]:
            if not isinstance(newSection.get(key), dict):
                newSection[key] = {}
            newSection = newSection[key]
        if newSection.get(newPath[-1]) in (None, ''):
            newSection[newPath[-1]] = oldSection[oldPath[-1]]
            adopted.append('.'.join(newPath))
    return adopted

def loadProfiles(profilesDir) -> dict:
    """
    Loads the style profiles of a folder, skipping the ones that cannot be used.

    A file that cannot be read, is not valid YAML, is empty or lacks a key is skipped
    with a warning in the debug log; a missing folder gives no profiles. Before, any of
    them stopped the main window from being built.

    Args:
        profilesDir (str): Folder of the profiles (resources/styles/profiles).

    Returns:
        dict: The valid profiles, by name (the file name without extension).
    """
    profiles = {}
    try:
        fileNames = sorted(os.listdir(profilesDir))
    except OSError as exc:
        logging.warning(f'Unable to read the style profiles folder {profilesDir}: {exc}')
        return profiles
    for fileName in fileNames:
        if not fileName.endswith('.yaml'):
            continue
        name = os.path.splitext(fileName)[0]
        try:
            profile = YamlHandler(os.path.join(profilesDir, fileName)).index
        except (OSError, UnicodeError) as exc:
            logging.warning(f"Style profile '{name}' skipped: {exc}")
            continue
        if isValidProfile(profile):
            profiles[name] = profile
            if not hasValidNames(profile):
                logging.warning(f"The names of the style profile '{name}' are not valid: a name for each language is expected")
        else:
            logging.warning(f"Style profile '{name}' skipped: the file is empty, not valid or incomplete")
    return profiles

def chooseProfile(profiles: dict, sessionProfile):
    """
    Chooses the profile to use: the one of the session when it is valid (also by the name
    that its file had before, ``core.profileNames``), otherwise the default profile, otherwise the first valid one by name.

    Args:
        profiles (dict): The valid profiles (loadProfiles).
        sessionProfile (str): The profile saved in the session (internal_profile).

    Returns:
        str | None: The name of the profile, or None when there is no valid profile.
    """
    sessionProfile = currentProfileName(sessionProfile, profiles)
    if isinstance(sessionProfile, str) and sessionProfile in profiles:
        return sessionProfile
    if defaultProfileName in profiles:
        return defaultProfileName
    return next(iter(sorted(profiles)), None)

#Creating a function that is responsible for filling the styledSheets
def styler(self, profileName, *args):
    """
    Fills the style sheets of the widgets (``dict_styledSheets``) with the colors of a
    profile, which becomes the current profile.

    Args:
        profileName (str): The name of the profile.
    """
    #Bringing all the information on the selected topic
    self.profile = self.dict_profiles[profileName]
    color1  = self.profile['editor-color_text']
    color2  = self.profile['editor-background-color']
    
    color3  = self.profile['editor-selection-bg-color']
    
    color5  = self.profile['result-color_text']
    color6  = self.profile['result-background-color']
    color7  = self.profile['result-alternate-background-color']
    color8  = self.profile['result-gridline-color']
    color9  = self.profile['result-highlight']
    color10 = self.profile['result-header-color']

    temp = self.profile['other_colors']
    color11 = temp['parameter_format'][0]

    color12 = self.profile['result-trafficlight'][2]

    #Modifying styleSheets templates
    format_args = {
        'QTabWidget':       [color10, color1, color2],
        'MyPlainTextEdit':  [color1, color2, color3],
        'MyParamsManager':  [color1, color2, color11, color12],
        'MyResultTable':    [color5, color6, color7, color8, color9, color10],
        'MyTooltip':        [color1, color2, color5, color6],
        'MyTreeView':       [color5, color6, color9],
        'QMessageBox':      [color1, color2, color3, color10],
        'MySearchWidget':   [color1, color2, color5, color6]
    }
    for key, args in format_args.items():
        self.dict_styledSheets[key] = self.dict_styleSheets[key].format(*args)
    return None
                    
#Function that applies profile as needed
def applyProfileFormat(self, profileName, cls = 'all', *args):
    """
    Applies the colors of a profile.

    With 'all', to the tabs, editors and their highlighters, parameter bars, result tables,
    tooltips, database tree, message boxes and search widgets. With 'result', only to the
    tabs, result tables, tooltips and database tree. Nothing is done without tabs.

    Args:
        profileName (str): The name of the profile.
        cls (str, optional): 'all' or 'result'.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    self.styler(profileName)
    if cls == 'all':
        #Applying format to the widget
        self.tabWidget.setStyleSheet( self.dict_styledSheets['QTabWidget'] )
        
        #Applying changes to each plain text widget
        for editor in self.centralWidget().findChildren(MyPlainTextEdit):
            #Applying change to window
            editor.setStyleSheet( self.dict_styledSheets['MyPlainTextEdit'] )
            editor.updateSettings()
            #Applying change to each highlighter
            editor.highlighter.updateSettings(profileName)
            editor.highlighter.rehighlight()
            editor.highlightCurrentLine(True)
        
        #Applying changes to each param manager
        for manager in self.centralWidget().findChildren(MyParamsManager):
            #Applying change to window
            manager.setStyleSheet( self.dict_styledSheets['MyParamsManager'] )
            
        #Applying change to each result widget
        for result in self.resultTables():
            result.setStyleSheet( self.dict_styledSheets['MyResultTable'] )
            result.delegate.updatePaint(profileName)
        
        #Applying changes to all MyTooltip
        for tootip in self.centralWidget().findChildren(MyTooltip):
            tootip.setStyleSheet( self.dict_styledSheets['MyTooltip'] )

        #Applying changes to the single tree
        self.dataBaseTree.setStyleSheet( self.dict_styledSheets['MyTreeView'] )
        self.dataBaseTree.applyBackground(self.profile['result-background-color'])

        #Applying changes to all QMessageBox
        for msg in self.centralWidget().findChildren(QMessageBox):
            msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )

        #Applying changes to all MySearchWidget
        for searcher in self.centralWidget().findChildren(MySearchWidget):
            searcher.setStyleSheet( self.dict_styledSheets['MySearchWidget'] )

    elif cls == 'result':
        #Applying format to the widget
        self.tabWidget.setStyleSheet( self.dict_styledSheets['QTabWidget'] )
        #Applying change to each result widget
        for result in self.resultTables():
            result.setStyleSheet( self.dict_styledSheets['MyResultTable'] )
            result.delegate.updatePaint(profileName)
        
        #Applying changes to all MyTooltip
        for tootip in self.centralWidget().findChildren(MyTooltip):
            tootip.setStyleSheet( self.dict_styledSheets['MyTooltip'] )
        
        #Applying changes to the single tree
        self.dataBaseTree.setStyleSheet( self.dict_styledSheets['MyTreeView'] )
        self.dataBaseTree.applyBackground(self.profile['result-background-color'])

#Function to update the system icon V2
def updateTrayIcon(self, status=None, *args):
    """
    Shows the state of the execution in the tray icon, the window icon and the working button,
    with the traffic light colors of the profile. The executed state lasts until ``iconTimer``
    ends.

    Args:
        status (str, optional): The translated state: executed, running or failed. Any other
            value, or None, shows the normal icon.
    """
    #Status
    _running = self.i18nNes('execution', 'status', 'running')
    _executed = self.i18nNes('execution', 'status', 'executed')
    _failed = self.i18nNes('execution', 'status', 'failed')
    #Default value
    tl_1, tl_2, tl_3 = self.profile['result-trafficlight']
    #Defining the icon to display
    if status == _executed:
        #The value of executed is temporary
        icono = self.icon1
        self.iconTimer.start()
        self.bt_working.setStyleSheet(f'QPushButton{{ background-color: {tl_1};}}')
    elif status == _running:
        icono = self.icon2
        self.bt_working.setStyleSheet(f'QPushButton{{ background-color: {tl_2}; }}')
    elif status == _failed:
        icono = self.icon3
        self.bt_working.setStyleSheet(f'QPushButton{{ background-color: {tl_3}; }}')
    else:
        icono = self.icon
        #No color of its own: the style of the theme, as the other buttons
        self.bt_working.setStyleSheet('')
    #Updating the system icon
    self.trayIcon.setIcon(icono)
    self.setWindowIcon(icono)

#Function linked to QTimer iconTimer
def stopIconTimer(self, *args):
    """
    Ends the executed state of the icons: stops ``iconTimer`` and shows the normal icon.
    """
    self.iconTimer.stop()
    self.updateTrayIcon(None)

#Preparing frameworks
def prepareFramework(self, *args):
    """
    Sets the folder where LUCK saves its files (``dataPath`` of the application settings): the
    user's Downloads folder, created when it does not exist. When it cannot be used, the
    working folder is used and a warning is logged.
    """
    #On most modern operating systems (Win, macOS, Linux),
    ##expanduser('~') is the safest and most standardized way to obtain the user profile.
    try:
        #This works on Windows, macOS and Linux without accessing the registry
        download_folder = os.path.join(os.path.expanduser('~'), 'Downloads')
        
        #Additional validation for Windows: sometimes the folder is called 'Downloads' in the file system
        ##although internally 'Downloads' is usually a valid alias.
        if not os.path.exists(download_folder) and platform.system() == 'Windows':
            #Try to get it via environment variable if expanduser fails
            user_profile = os.getenv('USERPROFILE')
            if user_profile:
                download_folder = os.path.join(user_profile, 'Downloads')

        #If for some reason it does not exist (the custom system), it creates it
        if not os.path.exists(download_folder):
            os.makedirs(download_folder)
            
    except Exception as e:
        #Universal fallback in case of permissions or route error
        download_folder = os.getcwd() 
        logging.warning(f'Unable to use the Downloads folder ({type(e).__name__}: {e}); '
                        f'using the working folder instead: {download_folder}')

    self.cfg_app.index['dataPath'] = download_folder


#Function to initialize the window harmoniously with the monitor
def initWindow(self, *args):
    """
    Sets the title and the first geometry of the window, as fractions of the free area of
    the screen saved in the session settings (``prede_geo``).

    The window opens on the screen where it was closed (``prede_screen``), or on the main
    screen when that screen is no longer connected. The free area leaves out the taskbar,
    and the window is kept inside it: its title bar and its status bar stay visible.
    """
    self.setWindowTitle('Luck')
    geometria = self.cfg_session.index.get('prede_geo')
    screen = screenNamed(self.cfg_session.index.get('prede_screen') or '')
    area = screen.availableGeometry()
    #The size of the free area of the screen, also used by the editor splitters
    self.screen_width = area.width()
    self.screen_height = area.height()
    self.setScreen(screen)
    keepInsideScreen(self, geometryFromFractions(geometria, area), screen)

#Function linked to dragEvent of the QTabWidget
#Determines if the dragged file is valid
def dragEnterEvent(self, event: QDragEnterEvent, *args):
    """
    Accepts a drag that carries files or links.

    Args:
        event (QDragEnterEvent): The drag event.
    """
    if event.mimeData().hasUrls():
        event.acceptProposedAction()
    else:
        event.ignore()

#Function linked to dragMoveEvent of the editors
def dragMoveEvent(self, event: QDragMoveEvent, *args):
    """
    Accepts a drag of files or links over an editor, as ``dragEnterEvent`` does, without
    the handling of Qt. Qt drew a drop indicator (a caret that does not blink) and stopped
    drawing the text cursor until its own drop handling removed it; the drop is handled by
    LUCK, so the indicator stayed and the cursor was no longer drawn.

    Args:
        event (QDragMoveEvent): The drag event.
    """
    if event.mimeData().hasUrls():
        event.acceptProposedAction()
    else:
        event.ignore()

#Function linked to dropEvent of the QTabWidget
def dropEvent(self, event:QDropEvent, *args):
    """
    Opens the SQL files dropped on the tabs.

    One file opens in a new tab. With several, the user chooses to open them in a single
    block (``openBlockFiles``) or each in its own tab. A file that cannot be opened shows an
    error.

    Args:
        event (QDropEvent): The drop event.
    """
    data = event.mimeData()
    final_list = self.prepareUrlsDrop(data, '.sql')

    #Checking opening flow
    if len(final_list) == 1:
        try:
            self.newScriptTab(final_list[0])
            event.acceptProposedAction()
        except ValueError:
            msg = QMessageBox()
            msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Critical)  
            msg.setWindowTitle(self.i18nNes('msgs', 'msg2'))
            msg.setText(self.i18nNes('msgs', 'msg3'))
            msg.exec()
        return None
    elif len(final_list) > 1:
        msg = QMessageBox(self)
        msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        msg.setWindowIcon(self.icon)
        msg.setWindowTitle(self.i18nNes('open-file', 'open1'))
        msg.setText(self.i18nNes('open-file', 'open3'))
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.Yes)
        answer = msg.exec()
        #Dilemma according to answer from the previous message
        if answer == QMessageBox.StandardButton.Yes:
            self.openBlockFiles(False, final_list)
        else:
            self.openFile(False, final_list)
        event.acceptProposedAction()
    else:
        event.ignore()

#Function linked to dropEvent of the parameters
def dropEventParam(self, event:QDropEvent, *args):
    """
    Loads the parameter files (.sqlp or .txt) dropped on the parameter bar.

    One file is loaded into the current tab. Several are always combined into a single file
    (``openBlockFilesP``), without asking: a tab has one parameter file. A file
    that cannot be loaded shows an error.

    Args:
        event (QDropEvent): The drop event.
    """
    data = event.mimeData()
    final_list = self.prepareUrlsDrop(data, ('.sqlp', '.txt'))

    #Checking opening flow
    if len(final_list)==1:
        try:
            self.addParmScriptTab(final_list[0])
            event.acceptProposedAction()
        except ValueError:
            msg = QMessageBox()
            msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Critical)  
            msg.setWindowTitle(self.i18nNes('msgs', 'msg2'))  
            msg.setText(self.i18nNes('msgs', 'msg3'))
            msg.exec()
        return None
    elif len(final_list)>1:
        #A tab has one parameter file, so several are always combined into one. Asking
        ##offered not combining them, which loaded the list as one file and failed
        self.openBlockFilesP(False, final_list)
        event.acceptProposedAction()
    else:
        event.ignore()

#Function to prepare the list of urls contributed in the drag and drop event
def prepareUrlsDrop(self, data, types:str, *args):
    """
    Paths of the dropped files that end with the given extensions. The links of the file
    explorer are used first; otherwise the text dropped, keeping only existing files.

    Args:
        data (QMimeData): The dropped data.
        types (str or tuple): The extension, or extensions, accepted.

    Returns:
        list: The paths of the files.
    """
    #Creating a valid list of URLS
    urls = data.urls()
    other_urls = data.text().split('file:///')
    ##File explorer URLS have priority
    if len(urls)>0:
        final_list = []
        for url in list( data.urls() ):
            file_path = url.toLocalFile()
            if file_path.endswith(types):
                final_list += [file_path]
    elif len(other_urls)>0:
        final_list = []
        for _list in other_urls:
            full_url = _list.split('\n')
            for url in full_url:
                if url.lower().endswith(types) and os.path.exists(url):
                    final_list += [url]
    return final_list

#Functions to save the splitter sizes from ecosystem tab
def saveEcoSplittersSizes(self, pos, index, *args):
    """
    Saves the sizes of the panels of the ecosystem tab in the session settings, as fractions
    of their total.

    Args:
        pos (int): The new position of the handle.
        index (int): The handle moved.
    """
    sizes = self.splitter_eco.sizes()
    total = sum(sizes)
    if total == 0:
        return
    geo = [round(s / total, 4) for s in sizes]
    self.cfg_session.index['splitter_geo_eco'] = geo

#Functions to apply the new sizes within the ETL editors tab
##Horizontal
def syncSplitterH(self, pos, *args):      
    """
    Moves the horizontal split between code and results in every tab (``splitHChanged``) and
    saves it in the session settings as a fraction of the width. A split below 0.2 (the results
    almost full width) is not saved.

    Args:
        pos (int): The new position of the split.
    """
    #Avoiding recursion
    if self.updating_splits:
        return
    #Raising flag to avoid recursion
    self.updating_splits = True
    #Emiting signal to update the splitter
    self.splitHChanged.emit(pos)
    #Calculating the new geometry
    ref = self.size().width() - 39
    geo = round(pos / ref, 4)
    #Avoiding save full screens results
    if geo >= 0.2:
        self.cfg_session.index['splitter_geo'][0] = abs(geo)  
    #Going down the recursion flag
    self.updating_splits = False

#Functions to apply the new sizes within the ETL editors tab  
##Vertical
def syncSplitterV(self, pos, *args):
    """
    Moves the vertical split in every tab (``splitVChanged``) and saves it in the session
    settings as a fraction of the height.

    Args:
        pos (int): The new position of the split.
    """
    if self.updating_splits:
        return
    #Raising flag to avoid recursion
    self.updating_splits = True
    #Emiting signal to update the splitter
    self.splitVChanged.emit(pos)
    #Calculating the new geometry
    ref = self.size().height() - 131
    geo = round(pos / ref, 4)
    self.cfg_session.index.get('splitter_geo')[1] = abs(geo)
    #Going down the recursion flag
    self.updating_splits = False

#Function to restore etl and result panels
def panelizeFrame(self, event, *args):
    """
    Puts code and results side by side again, with the split saved in the session settings.
    With the results unlinked, it links them again instead.

    Args:
        event: The click event (not used).
    """
    #With the results unlinked, it links them again
    if self.unlinkedWindow is not None:
        self.relinkResults()
        return
    self.fm_title.bt_panelize.hide()
    self.fm_title.bt_expand.show()
    #Returning to default values
    ref = self.size().width()-39
    geo = self.cfg_session.index.get('splitter_geo')[0]
    pos = int(geo*ref)
    self.syncSplitterH(pos)

#Function to expand results to 100% of the window
def expandFrame(self, event, *args):
    """
    Expands the results to the whole width of the window. With the results unlinked, it links
    them again instead.

    Args:
        event: The click event (not used).
    """
    #With the results unlinked, it links them again
    if self.unlinkedWindow is not None:
        self.relinkResults()
        return
    self.fm_title.bt_panelize.show()
    self.fm_title.bt_expand.hide()
    self.syncSplitterH(0)

#Function to restore user default profile
def darkenFrame(self, event, *args):
    """
    Ends the light mode of the results: applies the profile of the session to them again.

    Args:
        event: The click event (not used).
    """
    self.fm_title.bt_light.show()
    self.fm_title.bt_dark.hide()
    #Applying default profile
    profileName = self.cfg_session.index.get('internal_profile')
    self.applyProfileFormat(profileName, 'result')
    #Applying other changes to each result widget
    for result in self.resultTables():
        result.delegate.rType = result.rType
    
#Profile applied to the results while they are lit (bt_light)
lightProfileName = 'classic'

#Function to momentarily illuminate the frames
def lightenFrame(self, event, *args):
    """
    Shows the results with the light profile, without the colors of the data types, until
    ``darkenFrame``. When that profile is missing, the profile of the session is used.

    Args:
        event: The click event (not used).
    """
    self.fm_title.bt_light.hide()
    self.fm_title.bt_dark.show()
    #Applying classic profile. Without it (renamed or deleted), the profile of the
    ##session is used instead of failing with KeyError
    profileName = lightProfileName
    if profileName not in self.dict_profiles:
        fallback = self.cfg_session.index.get('internal_profile')
        logging.warning("Profile '%s' not found for lighting the results; using '%s'", profileName, fallback)
        profileName = fallback
    self.applyProfileFormat(profileName, 'result')
    #Applying other changes to each result widget
    for result in self.resultTables():
        result.delegate.rType = 'base'

#Function to set the base setter
def baseSetter(self, event, *args):
    """
    Switches the base colors of the results on or off: with them, the values are not colored by
    data type. The choice is saved in the session settings, and the button changes its icon
    and tooltip.

    Args:
        event: The click event (not used).
    """
    if self.fm_title.bt_baseSetter.property('baseSetter') == False:
        #Changing the icon and name to set
        self.fm_title.bt_baseSetter.setIcon(self.baseUnSetterIcon)
        #Changin the object name to set
        self.fm_title.bt_baseSetter.setProperty('baseSetter', True)
        self.cfg_session.index['baseSetter'] = True
        self.cfg_session.save()
        #Tooltip
        self.fm_title.setShortcutTooltip(self.fm_title.bt_baseSetter, 'tb8', 'styler')
        self.current_result.viewport().update()

    elif self.fm_title.bt_baseSetter.property('baseSetter') == True:
        #Changing the icon and name to unset
        self.fm_title.bt_baseSetter.setIcon(self.baseSetterIcon)
        #Changin the object name to unset
        self.fm_title.bt_baseSetter.setProperty('baseSetter', False)
        self.cfg_session.index['baseSetter'] = False
        self.cfg_session.save()
        #Tooltip
        self.fm_title.setShortcutTooltip(self.fm_title.bt_baseSetter, 'tb7', 'styler')
        self.current_result.viewport().update()

#Function to open a folder or an address with the application of the system
def openWithSystem(target, isUrl=False, *args) -> bool:
    """
    Opens a folder or an address with the application of the system: the file manager or
    the browser. ``QDesktopServices`` does it, except in the Linux package: there
    ``xdg-open`` is started detached with the environment of the system
    (``externalProgramEnvironment``), so that the file manager does not load the libraries
    of LUCK.

    Args:
        target (str): The folder, or the address when ``isUrl`` is True.
        isUrl (bool, optional): Whether ``target`` is an address. Defaults to False.

    Returns:
        bool: Whether the opener could be started; False also when ``xdg-open`` is missing.
    """
    if not bundledOnLinux():
        return QDesktopServices.openUrl(QUrl(target) if isUrl else QUrl.fromLocalFile(target))
    environment = QProcessEnvironment()
    for name, value in externalProgramEnvironment().items():
        environment.insert(name, value)
    process = QProcess()
    process.setProgram('xdg-open')
    process.setArguments([target])
    process.setProcessEnvironment(environment)
    started, _pid = process.startDetached()
    return started

#Function to open the downloads folder
def openDownloadsFolder(self, *args):
    """
    Opens the folder where LUCK saves its files with the system file manager. When it cannot be
    opened, a warning shows its path.
    """
    path = str(self.cfg_app.index['dataPath'])
    #The system opener (Explorer, Finder, xdg-open or the desktop portal) returns False on
    #failure instead of raising (e.g. without xdg-utils)
    if os.path.isdir(path) and openWithSystem(path):
        return
    logging.warning(f'Unable to open the downloads folder: {path}')
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('msgs', 'msg3'))
    msg.setText(self.i18nNes('open-file', 'folder-error'))
    msg.setInformativeText(path)
    msg.exec()

#Function to show menus
def showMenu(self, cls, *args):
    """
    Shows a menu of the title bar below its button, or below the button of the menus that do
    not fit while its button is hidden there. The assistant and templates menus are shown
    at the mouse position.

    Args:
        cls (str): The menu: 'file', 'edit', 'select', 'view', 'go', 'sql', 'settings', 'help',
            'assistant', 'tmplts' or 'ai'.
    """
    if cls == 'file':
        self.menuFile.exec(self.fm_title.menuPosition(self.fm_title.bt_file))
    elif cls == 'edit':
        self.menuEdit.exec(self.fm_title.menuPosition(self.fm_title.bt_edit))
    elif cls == 'select':
        self.menuSelect.exec(self.fm_title.menuPosition(self.fm_title.bt_select))
    elif cls == 'view':
        self.menuView.exec(self.fm_title.menuPosition(self.fm_title.bt_view))
    elif cls == 'go':
        self.menuGo.exec(self.fm_title.menuPosition(self.fm_title.bt_go))
    elif cls == 'sql':
        self.menuSQL.exec(self.fm_title.menuPosition(self.fm_title.bt_sql))
    elif cls == 'settings':
        self.menuSettings.exec(self.fm_title.menuPosition(self.fm_title.bt_settings))
    elif cls == 'help':
        self.menuHelp.exec(self.fm_title.menuPosition(self.fm_title.bt_help))
    elif cls == 'assistant':
        cursor_pos = self.mapFromGlobal(QCursor.pos())
        self.menuAssistant.exec(self.mapToGlobal(cursor_pos))
    elif cls == 'tmplts':
        cursor_pos = self.mapFromGlobal(QCursor.pos())
        self.menuTemplates.exec(self.mapToGlobal(cursor_pos))
    elif cls == 'ai':
        self.menuAI.exec(self.fm_title.menuPosition(self.fm_title.bt_ai))

#Functions of the backup copy of the session, in a folder chosen by the user
def saveAppSetting(self, key: str, value, *args) -> bool:
    """
    Saves one setting in ``config_app.yaml`` and in the settings in use. The file is read
    again and only that key changes: the settings in use also hold values of the running
    LUCK (such as ``dataPath``) that are not written to the file.

    Args:
        key (str): The setting.
        value: Its value.

    Returns:
        bool: True when the file was written.
    """
    stored = YamlHandler(self.cfg_app.yaml_path)
    if not isinstance(stored.index, dict):
        stored.index = {}
    stored.index[key] = value
    if not stored.save():
        return False
    self.cfg_app.index[key] = value
    return True

def showSessionBackupMessage(self, key: str, details: str = '', icon=QMessageBox.Icon.Warning, *args):
    """
    Shows a message of the session backup, with the details selectable to copy them.

    Args:
        key (str): The text in the ``session-backup`` texts.
        details (str): The details, such as the folder or the error.
        icon (QMessageBox.Icon): The icon of the message.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('session-backup', 'title'))
    msg.setText(self.i18nNes('session-backup', key))
    if details:
        msg.setInformativeText(details)
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()

def backupCopyTime(modified: float, *args) -> str:
    """
    The time a backup copy of the session was written, in the format of the system.

    Args:
        modified (float): The time of the copy, in seconds since the epoch.

    Returns:
        str: The date and time.
    """
    return QDateTime.fromSecsSinceEpoch(int(modified)).toString(
        QLocale().dateTimeFormat(QLocale.FormatType.ShortFormat))

def askExistingBackup(self, path, *args) -> str | None:
    """
    Asks what to do with the backup copy already in a chosen folder: restore it, or replace
    it with the current session. Nothing is decided by default.

    Args:
        path (str): The copy in the chosen folder.

    Returns:
        str | None: 'restore', 'replace', or None when the user cancels.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setWindowTitle(self.i18nNes('session-backup', 'title'))
    msg.setText(self.i18nNes('session-backup', 'existing').format(backupCopyTime(os.path.getmtime(path))))
    restoreButton = msg.addButton(self.i18nNes('session-backup', 'existing-restore'),
                                  QMessageBox.ButtonRole.AcceptRole)
    replaceButton = msg.addButton(self.i18nNes('session-backup', 'existing-replace'),
                                  QMessageBox.ButtonRole.DestructiveRole)
    cancelButton = msg.addButton(QMessageBox.StandardButton.Cancel)
    msg.setDefaultButton(cancelButton)
    msg.exec()
    clicked = msg.clickedButton()
    if clicked is restoreButton:
        return 'restore'
    if clicked is replaceButton:
        return 'replace'
    return None

def chooseSessionBackupFolder(self, *args):
    """
    Lets the user choose the backup folder of the session. A folder where LUCK cannot write
    is refused; a valid one is kept in ``config_app.yaml`` and the session is saved, so its
    first copy is written at once. When the folder already has a copy (for example, to
    recover it on another computer), the user chooses first whether to restore it or to
    replace it, so it is never overwritten without asking.
    """
    current = self.actualSession.backupFolder() or os.path.expanduser('~')
    folder = QFileDialog.getExistingDirectory(self, self.i18nNes('session-backup', 'choose-title'), current)
    if not folder:
        return None
    reason = checkBackupFolder(folder)
    if reason is not None:
        logging.warning(f'Session backup folder refused: {reason}')
        showSessionBackupMessage(self, 'invalid', reason)
        return None
    existing = os.path.join(folder, backupFileName)
    action = askExistingBackup(self, existing) if os.path.isfile(existing) else 'replace'
    if action is None:
        return None
    if not saveAppSetting(self, backupSetting, folder):
        showSessionBackupMessage(self, 'not-saved', folder)
        return None
    logging.info(f'Session backup folder: {folder}')
    self.sessionBackupWarned = False
    if action == 'restore':
        restartWithSessionBackup(self)
        return folder
    self.lbl_status.setText(self.i18nNes('status-bar', 'backup-started'))
    self.actualSession.saveSession(self.tabInfo)
    return folder

def stopSessionBackup(self, *args):
    """Stops the backup copies of the session. The last copy is kept in its folder."""
    if not saveAppSetting(self, backupSetting, ''):
        showSessionBackupMessage(self, 'not-saved')
        return None
    logging.info('Session backup stopped')
    self.lbl_status.setText(self.i18nNes('status-bar', 'backup-stopped'))

def restoreSessionBackup(self, *args):
    """
    Restores the session from its backup copy, with a restart: the copy is checked, the user
    confirms it (with the time of the copy), and it waits to replace the session at the next
    start, which keeps the current session as the previous one. A copy that cannot be
    restored is refused with a message; nothing is restored if the close is refused.
    """
    try:
        _, modified = self.actualSession.readBackup()
    except ValueError as exc:
        logging.warning(f'The session backup cannot be restored: {exc}')
        showSessionBackupMessage(self, 'restore-invalid', str(exc))
        return None
    copyTime = backupCopyTime(modified)
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setWindowTitle(self.i18nNes('session-backup', 'title'))
    msg.setText(self.i18nNes('session-backup', 'restore-confirm').format(copyTime))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    if msg.exec() != QMessageBox.StandardButton.Yes:
        return None
    restartWithSessionBackup(self)

def restartWithSessionBackup(self, *args):
    """
    Leaves the backup copy of the session waiting for the next start and restarts LUCK. A
    copy that cannot be restored is refused with a message; nothing is restored if the close
    is refused.
    """
    try:
        self.actualSession.prepareRestore()
    except (ValueError, OSError) as exc:
        logging.warning(f'The session backup was not prepared for the restore: {exc}')
        showSessionBackupMessage(self, 'restore-invalid', str(exc))
        return None
    logging.info('Restarting LUCK to restore the session from its backup copy')
    self.restartApp()
    #The window is still open: the close was refused and nothing is restored
    if self.isVisible():
        self.actualSession.cancelRestore()

def updateSessionBackupActions(self, *args):
    """
    Enables the actions of the session backup when the Settings menu opens: stopping it needs a
    backup folder, and restoring needs a copy in it.
    """
    path = self.actualSession.backupPath()
    self.actionBackupStop.setEnabled(path is not None)
    self.actionBackupRestore.setEnabled(path is not None and path.is_file())

def reportSessionBackupFailure(self, message, *args):
    """
    Tells the user, once per session and without blocking, that a backup copy of the session
    could not be written; the local session is saved anyway and the copy is tried again at
    the next save. The error is already in the debug log.

    Args:
        message (str): The folder and the error.
    """
    if self.sessionBackupWarned:
        return
    self.sessionBackupWarned = True
    self.lbl_status.setText(self.i18nNes('status-bar', 'backup-failed'))
    self.lbl_status.setToolTip(message)

#Functions of the session autosave
def startAutosave(self, *args):
    """
    Starts the session autosave, once the previous session is restored: the periodic save,
    and a save when LUCK stops being the active application or when the system ends the
    user's session or shuts down. The editors restart ``autosaveTimer`` as the text changes.
    """
    self.autosaveEnabled = True
    self.autosavePeriodicTimer.start()
    self.app.applicationStateChanged.connect(self.autosaveOnStateChange)
    self.app.commitDataRequest.connect(self.autosaveSession)

def stopAutosave(self, *args):
    """Stops the session autosave, when the window closes after its last save."""
    if not self.autosaveEnabled:
        return
    self.autosaveEnabled = False
    self.autosaveTimer.stop()
    self.autosavePeriodicTimer.stop()
    self.app.applicationStateChanged.disconnect(self.autosaveOnStateChange)
    self.app.commitDataRequest.disconnect(self.autosaveSession)

def autosaveSession(self, *args):
    """
    Saves the session when the autosave is enabled. Cheap when nothing changed: the results
    already saved keep their files, and a session equal to the last one is not written.
    """
    if not self.autosaveEnabled:
        return
    self.actualSession.saveSession(self.tabInfo)

def autosaveOnStateChange(self, state, *args):
    """
    Saves the session when LUCK stops being the active application.

    Args:
        state (Qt.ApplicationState): The new state of the application.
    """
    if state != Qt.ApplicationState.ApplicationActive:
        self.autosaveSession()

#Defining what to do when closing the window
def waitForExports(self, *args):
    """
    Waits, with the wait cursor, for the export threads still writing a file (``startExport``),
    so that closing LUCK does not leave a file incomplete.
    """
    running = [worker for worker in list(self.exportWorkers) if worker.isRunning()]
    if not running:
        return
    logging.info(f'Waiting for {len(running)} export(s) to finish before closing LUCK')
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        for worker in running:
            worker.wait()
    finally:
        QApplication.restoreOverrideCursor()

def closeEvent(self, event, *args):
    """
    Closes LUCK.

    The settings tabs with unsaved changes ask first (``confirmSettingsTabsClose``), and so
    do the scheduled runs that did not start (``confirmScheduledRunsClose``). With a
    query running, the user chooses to keep LUCK open, cancel the query or close without
    waiting. The logs of the scheduled runs that did not end say that LUCK closed. The unlinked
    results go back to their tabs and the copies of results close. The request to keep the computer awake is given back. The settings, the session and
    the recorded log are saved; then the threads are
    stopped with a time limit, the connections closed, and the process ends without waiting for
    a query that did not stop or for the abandoned queries. An export still writing its file is
    waited for (``waitForExports``). When the session cannot be saved, the user is asked first
    (``confirmCloseWithoutSession``).

    Args:
        event (QCloseEvent): The close event.
    """
    #The settings tabs are not in the session: their changes are saved or discarded first
    if not self.confirmSettingsTabsClose():
        event.ignore()
        return
    #The scheduled runs live in LUCK: closing loses them
    if not self.confirmScheduledRunsClose():
        event.ignore()
        return
    #A query is running: the user chooses what to do
    closeMode = 'cancel'
    if self.asyncExecute.isRunning():
        closeMode = self.askCloseWithRunningQuery()
        if closeMode == 'keep':
            event.ignore()
            return
    #Saving session, while the close can still be refused: the scripts without a file are only
    ##there, so the user decides when it cannot be saved
    if self.actualSession.saveSession(self.tabInfo) is False and not confirmCloseWithoutSession(self):
        event.ignore()
        return
    #From here LUCK closes: no connection nor tree reading starts any more (the signals of
    ##the threads that end meanwhile are still delivered)
    self.windowClosing = True
    self.connectionQueue = []
    self.treeQueue = []
    #The logs of the scheduled runs say that LUCK closed
    self.closeScheduledRunLogs()

    #The unlinked results go back to their tabs before the second window closes
    self.relinkResults()
    #The copies of results are independent windows: they close with LUCK
    for copyWindow in list(self.resultCopyWindows):
        copyWindow.close()

    #The computer sleeps again as its settings say: LUCK no longer asks to keep it awake
    self.releaseKeepAwake()
    #Saving settings when closing the window
    self.cfg_session.save()
    #The last save is done: no autosave after it
    self.stopAutosave()
    #The last backup copy of the session, with a time limit: a slow folder does not hold
    ##the close, and the local session is already saved
    if not self.actualSession.waitForBackup():
        logging.warning('The backup copy of the session was still being written when LUCK closed')
    #Saving log
    if self.recordingLog:
        self.recLog()
    #An export still writing its file is waited for: the file would be left incomplete
    waitForExports(self)
    #Closing
    logging.info(f"Luck ended well")

    #Closing without waiting for the running query: everything is saved, so
    ##the process ends when the event loop ends, before Python would destroy the
    ##QThread that is still running (Qt aborts in that case)
    if closeMode == 'exit':
        logging.info("LUCK was closed without waiting for the running query")
        self.trayIcon.hide()
        QApplication.instance().aboutToQuit.connect(exitWithoutWaiting)
        event.accept()
        return

    #Closing second threads
    #---------------------------------
    #quit() does not stop the QThreads that override run(): a running query is
    ##cancelled and every thread is waited for, with a time limit. The cancel request
    ##is sent from a helper thread, because some drivers block it until the query
    ##ends (Impala), which would freeze the interface beyond the time limit
    executeStopped = True
    if self.asyncExecute.isRunning():
        logging.info("Cancelling the running query to close LUCK")
        cancelStart = time.monotonic()
        threading.Thread(target=cancelRunningQuery, args=(self.asyncExecute,), daemon=True).start()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            executeStopped = waitForThread(self.asyncExecute, 'query execution')
        finally:
            QApplication.restoreOverrideCursor()
        if executeStopped:
            logging.info(f"The running query stopped {time.monotonic() - cancelStart:.1f} s after the cancel request")
    connManStopped = waitForThread(self.asyncConnMan, 'connection')
    waitForThread(self.asyncTree, 'tree')
    self.editorThread.quit()
    editorStopped = waitForThread(self.editorThread, 'editor')
    for thread, stopped in ((self.asyncExecute, executeStopped), (self.asyncConnMan, connManStopped)
                            , (self.editorThread, editorStopped)):
        if stopped:
            thread.deleteLater()
    #Connections of the DSNs: closed once no query can be using them. The query
    ##thread has stopped, but endAsyncExecute is not run anymore while closing
    if executeStopped:
        self.cursorIsWorking = False
        #Imported here: execute_methods imports this module
        from MyPackages.utils.execute_methods import closeAllConnections
        closeAllConnections(self)
        self.closeRetiredConnections()
    #Metadata worker: the requests still queued are dropped, and its connection is closed in
    ##its own thread, with a time limit: a statement running on the server is not waited for
    metadataStopped = True
    if self.metadataThread.isRunning():
        self.asyncMetadata.stopRequests()
        QMetaObject.invokeMethod(self.asyncMetadata, 'shutdown', Qt.ConnectionType.QueuedConnection)
        metadataStopped = waitForThread(self.metadataThread, 'metadata', metadataStopTimeout)

    #Abandoned queries: the connections of the ended ones are closed; the
    ##ones still running are not waited for
    self.endAbandonedQueries()
    abandonedRunning = bool(self.abandonedExecutions)
    if abandonedRunning:
        logging.info("LUCK ends without waiting for the abandoned queries still running")

    #The engine did not stop the query within the time limit: everything is saved, so
    ##the process ends as with "close without waiting" instead of letting Qt abort
    ##while destroying the running QThread
    if not executeStopped or abandonedRunning or not metadataStopped:
        if not executeStopped:
            logging.info("LUCK ends without waiting for the query that did not stop")
        if not metadataStopped:
            logging.info("LUCK ends without waiting for the metadata request still running")
        self.trayIcon.hide()
        QApplication.instance().aboutToQuit.connect(exitWithoutWaiting)

    #Closing
    event.accept()

#Function to put back the settings distributed with the running version
def restoreDefaultSettings(self, *args):
    """
    Replaces every settings file of the user by the one distributed with the running version,
    after a confirmation, and restarts LUCK so the settings are read again. The files are
    copied once the window is closed, after its closing tasks saved the session settings,
    which would otherwise write back the current values; nothing changes if the close is
    refused. The administrator policy, the session and the other files of the user are not
    touched.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('settings', 'restore-title'))
    msg.setText(self.i18nNes('settings', 'restore-confirm'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    if msg.exec() != QMessageBox.StandardButton.Yes:
        return
    logging.info('Restarting LUCK to restore the distributed settings')
    self.restartApp(beforeStart=partial(copyDistributedSettings, self))

def copyDistributedSettings(self, *args):
    """
    Copies the distributed settings over the settings of the user (``restoreDefaultSettings``),
    once the window is closed. A failure is logged and told to the user; LUCK restarts anyway,
    with the files that could be copied.
    """
    userDir = Path(self.UserDataDir) / 'Settings'
    try:
        copied = restoreDistributedSettings(self.paths.settingsDir, userDir)
        #Nothing is of the user now: the next start brings again what the packs have
        (userDir / inheritedFileName).unlink(missing_ok=True)
    except OSError as exc:
        logging.error(f'The distributed settings could not be restored in {userDir}: {exc}')
        msg = QMessageBox()
        msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('settings', 'restore-title'))
        msg.setText(self.i18nNes('settings', 'restore-failed'))
        msg.setInformativeText(str(exc))
        msg.exec()
        return
    logging.info(f'Distributed settings restored in {userDir}: {", ".join(copied)}')

#Function to ask what to do when LUCK is closed while a query is running
def askCloseWithRunningQuery(self, *args) -> str:
    """
    Asks the user what to do with the running query when LUCK is closed. The query
    runs on the server: depending on the database engine, it may keep running there.

    Returns:
        str: 'keep' (do not close, the default and the Escape key), 'cancel' (cancel
        the query and close) or 'exit' (close without waiting for the query).
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('close-app', 'title'))
    msg.setText(self.i18nNes('close-app', 'running-query'))
    keepButton = msg.addButton(self.i18nNes('close-app', 'keep'), QMessageBox.ButtonRole.RejectRole)
    cancelButton = msg.addButton(self.i18nNes('close-app', 'cancel'), QMessageBox.ButtonRole.DestructiveRole)
    exitButton = msg.addButton(self.i18nNes('close-app', 'exit'), QMessageBox.ButtonRole.DestructiveRole)
    msg.setDefaultButton(keepButton)
    msg.setEscapeButton(keepButton)
    msg.exec()
    clicked = msg.clickedButton()
    if clicked is cancelButton:
        return 'cancel'
    if clicked is exitButton:
        return 'exit'
    return 'keep'

#Function to ask before LUCK closes with a session that cannot be saved
def confirmCloseWithoutSession(self, *args) -> bool:
    """
    Asks, when the session could not be saved, whether to close LUCK anyway: the scripts
    that are not saved in a file would be lost.

    Returns:
        bool: True to close. No is the default.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('msgs', 'msg3'))
    msg.setText(self.i18nNes('close-app', 'session-not-saved'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes

#Function to cancel the running query from a helper thread when LUCK is closed
def cancelRunningQuery(asyncExecute, *args):
    """
    Asks the database to cancel the running query. Run in a helper thread: some
    drivers do not return until the query ends. A failure is only logged.

    Args:
        asyncExecute (AsyncExecute): The query execution thread.
    """
    try:
        asyncExecute.killProcess()
    except Exception as e:
        logging.warning(f"Unable to cancel the running query while closing LUCK: {e}")

#Function to end the process without waiting for the running query
def exitWithoutWaiting(*args):
    """
    Ends the process at once, after flushing the debug log. Used when the user closes
    LUCK without waiting for a running query: the settings, the session and the
    recorded log were already saved, and the connections end with the process.
    """
    logging.shutdown()
    os._exit(0)

#Time limit to wait for each second thread when LUCK is closed
threadStopTimeout = 10000
#Time limit to wait for the metadata worker when LUCK is closed: its queued requests are
##dropped, so only a statement already running on the server can take longer
metadataStopTimeout = 3000

#Function to wait for a second thread when LUCK is closed
def waitForThread(thread, name: str, timeout: int | None = None) -> bool:
    """
    Waits until `thread` stops, at most `timeout` milliseconds.

    Args:
        thread (QThread): Thread to wait for.
        name (str): Name of the thread for the log.
        timeout (int | None): Time limit in milliseconds; None uses threadStopTimeout.

    Returns:
        bool: True if the thread is not running; False if it was still running after
        the time limit (a warning is logged).
    """
    if timeout is None:
        timeout = threadStopTimeout
    if not thread.isRunning() or thread.wait(timeout):
        return True
    logging.warning(f"The {name} thread did not stop within {timeout} ms while closing LUCK")
    return False

#Function to open SQL files
def openFile(self, dialog=True, fileNames=[], *args):
    """
    Opens SQL files, each in its own tab.

    Args:
        dialog (bool, optional): True to choose the files in a dialog.
        fileNames (list, optional): The files, when there is no dialog.
    """
    if dialog:
        fileNames, _ = QFileDialog.getOpenFileNames(
            self, self.i18nNes('open-file', 'open2')
            , '', f"{self.i18nNes('open-file', 'openSQL')} (*.sql)")
    if fileNames:
        for fileName in fileNames:
            self.newScriptTab(fileName)

#Showing why a file could not be written
def showWriteError(self, path, exc, *args):
    """
    Logs and shows the reason a file could not be written.

    Args:
        path (str): The file.
        exc (Exception): The error.
    """
    logging.warning(f'Unable to write {path}: {type(exc).__name__}: {exc}')
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Critical)
    msg.setWindowTitle(self.i18nNes('save-files', 'error2'))
    msg.setText(f"{self.i18nNes('save-files', 'error4')}:")
    msg.setInformativeText(str(exc))
    msg.exec()

#Showing why a file could not be opened
def showOpenError(self, path, exc, *args):
    """
    Logs and shows the reason a file could not be opened. LUCK reads UTF-8: for a file with
    another encoding, the message says how to solve it.

    Args:
        path (str): The file.
        exc (Exception): The error.
    """
    logging.warning(f'Unable to open {path}: {type(exc).__name__}: {exc}')
    reason = self.i18nNes('open-file', 'not-utf8') if isinstance(exc, UnicodeDecodeError) else str(exc)
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Critical)
    msg.setWindowTitle(self.i18nNes('open-file', 'open2'))
    msg.setText(self.i18nNes('open-file', 'read-error').format(path))
    msg.setInformativeText(reason)
    msg.exec()

#Opening the files of the command line or of another start of LUCK
def openReceivedFiles(self, files, *args) -> list:
    """
    Opens `files` (from the command line, or handed by another start of LUCK), each in its
    own tab, and brings the window to the front. A file that no longer exists is logged and
    skipped.

    Args:
        files (list[str]): Paths of SQL files.

    Returns:
        list[str]: The files opened.
    """
    opened = []
    for fileName in files:
        if not os.path.isfile(fileName):
            logging.warning(f'A file handed to LUCK does not exist and was not opened: {fileName}')
            continue
        if self.newScriptTab(fileName) is not False:
            opened.append(fileName)
    logging.info(f'{len(opened)} files opened from the command line or another start of LUCK')
    #The window comes to the front, also when it was minimized
    if self.isMinimized():
        self.showNormal()
    self.raise_()
    self.activateWindow()
    return opened

#Function to open parameter files
def openFileP(self, dialog=True, fileName='', *args):
    """
    Loads a parameter file into the current tab.

    Args:
        dialog (bool, optional): True to choose the file in a dialog.
        fileName (str, optional): The file, when there is no dialog.
    """
    if dialog:
        fileName, _ = QFileDialog.getOpenFileName(
            self, self.i18nNes('open-file', 'open2')
            , '', f"{self.i18nNes('open-file', 'openP3')} (*.sqlp)")
    if fileName:
        self.addParmScriptTab(fileName)

#Function to open files in SQL blocks
def openBlockFiles(self, dialog=True, fileNames=[], *args):
    """
    Opens several SQL files as a single script.

    The files are joined in order, each after a heading with its number and name, in the
    language of LUCK; the script is saved in the folder of LUCK's files with a name
    that does not exist yet and opened in a new tab. When one of the files cannot be read, the user
    is told and nothing is opened.

    Args:
        dialog (bool, optional): True to choose the files in a dialog.
        fileNames (list, optional): The files, when there is no dialog.
    """
    if dialog:
        fileNames, _ = QFileDialog.getOpenFileNames(
            self, self.i18nNes('open-file', 'open2')
            , '', f"{self.i18nNes('open-file', 'openSQL')} (*.sql)")
    if fileNames:
        #Every file is read first, so that nothing is left half done
        contents = []
        for fileName in fileNames:
            try:
                contents.append(readScript(fileName))
            except (OSError, UnicodeDecodeError) as exc:
                showOpenError(self, fileName, exc)
                return None
        #Changing mouse pointer to standby state
        self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)
        combined_content = ''
        #Heading of each file, in the language of LUCK; the '--#- ' prefix is
        ##what "Previous block" and "Next block" look for, so it is not translated
        heading = self.i18nNes('open-file', 'block-heading')
        #Opening files in order
        count = 0
        for fileName, content in zip(fileNames, contents):
            count += 1
            combined_content += \
                '--'+'#'*40 + '\n' \
                + '--#- ' + heading.format(count, str(fileName).rsplit('/', 1)[-1]) \
                + '\n' + '--'+'#'*40 + '\n'*2 \
                + content \
                + '\n'*2
        
        #Saving combined content to a file in downloads
        temp_file = os.path.join(self.cfg_app.index.get('dataPath'), 'combined_script.sql')
        #Checking which file does not exist
        count = 1
        while os.path.exists(temp_file):
            temp_file = os.path.join(self.cfg_app.index.get('dataPath'), f'combined_script ({count}).sql')
            count += 1
        #Saving file
        with open(temp_file, 'w', encoding='utf-8') as temp:
            temp.write(combined_content)
        #Changing mouse pointer to default state
        self.app.restoreOverrideCursor()
        #Concatenated loading
        self.newScriptTab(temp_file)

#Function to open bulk SQL parameter files
def openBlockFilesP(self, dialog=True, fileNames=[], *args):
    """
    Combines several parameter files into one, saved in the folder of LUCK's files with a name
    that does not exist yet, and loads it into the current tab. When a parameter is in several
    files, the last one wins. When one of the files cannot be read, the user is told and nothing
    changes.

    Args:
        dialog (bool, optional): True to choose the files in a dialog.
        fileNames (list, optional): The files, when there is no dialog.
    """
    if dialog:
        fileNames, _ = QFileDialog.getOpenFileNames(
            self, self.i18nNes('open-file', 'open2')
            , '', f"{self.i18nNes('open-file', 'openSQL')} (*.sqlp *.txt)")
    if fileNames:
        combined_params = {}
        #Opening files in order
        for fileName in fileNames:
            try:
                combined_params = {**combined_params, **readParameterFile(fileName)}
            except (OSError, ValueError) as exc:
                showOpenError(self, fileName, exc)
                return None
        #Changing mouse pointer to standby state
        self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)

        #Checking that the target file does not exist
        count = 1
        temp_file = os.path.join(self.cfg_app.index.get('dataPath'), 'combined_params.sqlp')
        while os.path.exists(temp_file):
            temp_file = os.path.join(self.cfg_app.index.get('dataPath'), f'combined_params ({count}).sqlp')
            count += 1
        #Saving the parameters combined in a file in downloads
        final_params = YamlHandler(temp_file)
        final_params.index = combined_params
        final_params.save()
        
        #Changing mouse pointer to default state
        self.app.restoreOverrideCursor()
        #Concatenated loading
        self.addParmScriptTab(temp_file)
        self.updatePManager()

#Function to reload the ETL
def reloadETL(self, *args):
    """
    Loads again the file of the current tab into its editor, replacing the text, marks the
    tab as saved and saves the session. A tab without a file is left as it is. When the text has
    changes that were not saved, the user confirms first that they are lost; a file that cannot
    be read changes nothing and the user is told.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    #Getting the name of the tab
    tab_name = self.tabWidget.currentWidget().objectName()
    tab_data = self.tabInfo.get(tab_name)
    #The Ecosystem tab has no file
    if tab_data is None:
        return None
    if tab_data['origin'] != '':
        #Loading the ETL again
        origin = tab_data['origin'] 
        textEditor = tab_data['text_editor']
        try:
            text = readScript(origin)
        except (OSError, UnicodeDecodeError) as exc:
            showOpenError(self, origin, exc)
            return None
        #An unknown saved text (None) counts as changed
        currentText = textEditor.toPlainText()
        if (currentText != text and not sameText(tab_data['savedFingerprint'], currentText)
                and not confirmReload(self, origin)):
            return None
        textEditor.setPlainText(text)
        #The text of the file is the saved text again
        tab_data['saved'] = True
        tab_data['savedFingerprint'] = textFingerprint(text)
        self.updateTabTooltips()
        self.updateTabIcons()
        #Save session
        self.actualSession.saveSession(self.tabInfo)

#Function to ask before the changes of a script are lost
def confirmReload(self, origin, *args) -> bool:
    """
    Asks whether to read the file `origin` again and lose the changes that were not saved.

    Returns:
        bool: True to read it. No is the default.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('file', 'reload'))
    msg.setText(self.i18nNes('open-file', 'reload-changes').format(os.path.basename(origin)))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes

#Function to complete a file name chosen in a save dialog
def ensureFileExtension(fileName: str, selectedFilter: str) -> str:
    """Append the extension of the selected filter when the file name has none.

    The native Windows dialog already appends it, but the Qt dialog used on Linux
    does not. A name that already has an extension is returned unchanged.
    """
    if not fileName or os.path.splitext(fileName)[1]:
        return fileName
    #The filter looks like 'Label (*.ext)'
    for token in (selectedFilter or '').replace('(', ' ').replace(')', ' ').split():
        if token.startswith('*.') and len(token) > 2:
            return fileName + token[1:]
    return fileName

#Function to confirm the replacement of an existing file
def confirmFileReplace(self, fileName: str) -> bool:
    """Ask whether an existing file may be replaced. The default answer is No."""
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('save-files', 'save2'))
    msg.setText(self.i18nNes('save-files', 'overwrite').format(os.path.basename(fileName)))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes

#Function to ask for the name of a file to save
def askSaveFileName(self, caption: str, directory: str, fileFilter: str) -> tuple[str, str]:
    """Open the save dialog and return the chosen name and the selected filter.

    The name is completed with the extension of the selected filter.
    The dialog only asks before replacing the typed name, so when the completed
    name already exists the replacement is confirmed here; declining reopens the
    dialog with the completed name. A cancelled dialog returns ('', '').
    """
    selectedFilter = ''
    while True:
        fileName, selectedFilter = QFileDialog.getSaveFileName(
            self, caption, directory, fileFilter, selectedFilter)
        if not fileName:
            return '', ''
        completedName = ensureFileExtension(fileName, selectedFilter)
        if (completedName == fileName or not os.path.exists(completedName)
                or confirmFileReplace(self, completedName)):
            return completedName, selectedFilter
        directory = completedName

#Function to save SQL files
def saveFileAs(self, *args):
    """
    Asks where to save a SQL file.

    Returns:
        str: The chosen path, or an empty text when cancelled.
    """
    fileName, _ = askSaveFileName(
        self, self.i18nNes('save-files', 'save2')
        , '', f"{self.i18nNes('save-files', 'toFile6')} (*.sql)")
    return fileName

#Function to save parameter files
def saveFilePAs(self, *args):
    """
    Asks where to save a parameter file.

    Returns:
        str: The chosen path, or an empty text when cancelled.
    """
    fileName, _ = askSaveFileName(
        self, self.i18nNes('save-files', 'save2')
        , '', f"{self.i18nNes('save-files', 'toFile7')} (*.sqlp)")
    return fileName

#About window
def showAbout(self, *args):
    """
    Shows the About window, built from the services of the application (``appContext``).
    """
    self.aboutOfWindow = AboutWidget(self.appContext, self)
    self.aboutOfWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    self.aboutOfWindow.show()

#Copying the results of the current tab to an independent window
def copyResultsToWindow(self, *args):
    """
    Copies the results of the current tab, with their filters and order, to an independent
    window. Without results (a status table or an empty tab), a message says so.

    Returns:
        ResultCopyWindow or None: The new window.
    """
    tabWidget = self.tabWidget.currentWidget()
    tabData = self.tabInfo.get(tabWidget.objectName()) if tabWidget is not None else None
    result = tabData.get('result') if tabData else None
    #Only results are copied: not the status table of an execution nor an empty tab
    if result is None or result.rType not in ('result', 'base') or result.model.ResultDF.width == 0:
        msg = QMessageBox(self)
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(self.i18nNes('tab-result', 'copy-window', 'title'))
        msg.setText(self.i18nNes('tab-result', 'copy-window', 'no-results'))
        msg.exec()
        return None

    #The copy shows the results as they are shown in the tab (filters and order)
    tabName = self.tabWidget.tabText(self.tabWidget.currentIndex()).strip()
    copyWindow = ResultCopyWindow(self, result.model.ResultDF, result.rType, tabName,
                                  textNumbers=result.textNumbers)
    copyWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    #Kept until it is destroyed, and closed with LUCK
    self.resultCopyWindows.append(copyWindow)
    copyWindow.destroyed.connect(partial(forgetResultCopyWindow, self, copyWindow))
    copyWindow.show()
    #Smaller when the results need less space
    copyWindow.fitToResults()
    return copyWindow

#Profiling the results of a table in an independent window
def profileResults(self, table, *args):
    """
    Shows the profile of the results of `table` (as they are shown: filters and order) in an
    independent window: per column, its type, nulls, distinct values, range, most frequent
    values and a histogram of the numbers. A partial result (more rows than the fetch
    limit) is profiled on its fetched rows, and the title says so. Without results (a
    status table or an empty table), a message says so.

    Args:
        table (MyResultTable): The table whose results are profiled.

    Returns:
        ResultCopyWindow or None: The new window.
    """
    if table is None or table.rType not in ('result', 'base') or table.model.ResultDF.width == 0:
        msg = QMessageBox(self)
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(self.i18nNes('tab-result', 'profile', 'title'))
        msg.setText(self.i18nNes('tab-result', 'profile', 'no-results'))
        msg.exec()
        return None

    data = table.model.ResultDF
    profile = profileFrame(data)
    headers = {column: self.i18nNes('tab-result', 'profile', 'header', column) for column in profileColumns}
    profile = profile.rename(headers)
    #The tab of the table, if it is the result of a tab, tells whether the result is partial
    tabName, isPartial = '', False
    for index in range(self.tabWidget.count()):
        widget = self.tabWidget.widget(index)
        tabData = self.tabInfo.get(widget.objectName()) if widget is not None else None
        if tabData and tabData.get('result') is table:
            tabName = self.tabWidget.tabText(index).strip()
            isPartial = bool(tabData.get('fetched'))
            break
    titleText = self.i18nNes('tab-result', 'profile', 'title')
    if isPartial:
        titleText += ' ' + self.i18nNes('tab-result', 'profile', 'partial').format(data.height)
    profileWindow = ResultCopyWindow(self, profile, 'base', tabName or table.window().windowTitle(), titleText)
    profileWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    #Kept until it is destroyed, and closed with LUCK, like a copy of results
    self.resultCopyWindows.append(profileWindow)
    profileWindow.destroyed.connect(partial(forgetResultCopyWindow, self, profileWindow))
    profileWindow.show()
    profileWindow.fitToResults()
    return profileWindow

#Telling the user something about a comparison of results
def informCompare(self, text, icon=QMessageBox.Icon.Information, *args):
    """Shows `text` in a message box titled as the comparison of results."""
    msg = QMessageBox(self)
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('tab-result', 'compare', 'title'))
    msg.setText(text)
    msg.exec()

#Listing the results that a table can be compared with
def comparableResults(self, table, *args) -> list:
    """
    Returns the results that `table` can be compared with: those of the tabs and of the
    copy windows, as they are shown, except `table` itself.

    Args:
        table (MyResultTable): The table being compared.

    Returns:
        list[tuple]: (name (str), table (MyResultTable), partial (bool)) of each result.
    """
    def hasResults(other):
        """Returns True when `other` is another table that shows results."""
        return (other is not None and other is not table and other.rType in ('result', 'base')
                and other.model.ResultDF.width > 0)
    found = []
    for index in range(self.tabWidget.count()):
        widget = self.tabWidget.widget(index)
        tabData = self.tabInfo.get(widget.objectName()) if widget is not None else None
        other = tabData.get('result') if tabData else None
        if hasResults(other):
            found.append((self.tabWidget.tabText(index).strip(), other, bool(tabData.get('fetched'))))
    for copyWindow in self.resultCopyWindows:
        other = getattr(copyWindow, 'result', None)
        if hasResults(other):
            found.append((copyWindow.windowTitle(), other, False))
    return found

#Comparing the results of a table with another result
def compareResults(self, table, *args):
    """
    Compares the results of `table` with another result chosen by the user (a tab or a copy
    window), on key columns that the user writes, and shows the differences in an
    independent window: added, removed and changed rows, one line per changed column. The
    other result is taken as the earlier one: a row only in `table` is added. Both
    results are compared as they are shown (filters and order); a partial result is compared
    on its fetched rows, and the title says so.

    Args:
        table (MyResultTable): The table whose results are compared.

    Returns:
        ResultCopyWindow or None: The window with the differences.
    """
    if table is None or table.rType not in ('result', 'base') or table.model.ResultDF.width == 0:
        self.informCompare(self.i18nNes('tab-result', 'compare', 'no-results'))
        return None
    others = self.comparableResults(table)
    if not others:
        self.informCompare(self.i18nNes('tab-result', 'compare', 'no-other'))
        return None
    #The other result
    names = [name for name, _, _ in others]
    name, ok = QInputDialog.getItem(self, self.i18nNes('tab-result', 'compare', 'title'),
                                    self.i18nNes('tab-result', 'compare', 'source'), names, 0, False)
    if not ok or name not in names:
        return None
    otherName, otherTable, otherPartial = others[names.index(name)]
    #The other result is the earlier one: a row only in `table` is added
    first, second = otherTable.model.ResultDF, table.model.ResultDF
    #The key columns: the first common column is proposed
    common = [column for column in second.columns if column in first.columns]
    keysText, ok = QInputDialog.getText(self, self.i18nNes('tab-result', 'compare', 'title'),
                                        self.i18nNes('tab-result', 'compare', 'keys').format(', '.join(common)),
                                        text=common[0] if common else '')
    if not ok:
        return None
    keys = [key.strip() for key in keysText.split(',') if key.strip()]
    try:
        comparison = compareFrames(first, second, keys)
    except CompareError as exc:
        self.informCompare(f"{self.i18nNes('tab-result', 'compare', 'failed')}: {exc}", QMessageBox.Icon.Warning)
        return None

    #The differences, with translated headers and kinds of change
    kinds = {kind: self.i18nNes('tab-result', 'compare', 'kind', kind) for kind in ('added', 'removed', 'changed')}
    headers = {column: self.i18nNes('tab-result', 'compare', 'header', key) for column, key in
               ((changeColumn, 'change'), (columnColumn, 'column'), (firstColumn, 'first'), (secondColumn, 'second'))}
    differences = comparison.differences.with_columns(pl.col(changeColumn).replace_strict(kinds))
    differences = differences.rename({column: header for column, header in headers.items()
                                      if header not in keys})
    #The title: the summary, whether a result is partial and the columns not compared
    titleText = (self.i18nNes('tab-result', 'compare', 'title') + ': ' +
                 self.i18nNes('tab-result', 'compare', 'summary').format(
                     comparison.added, comparison.removed, comparison.changed, comparison.unchanged))
    tabName, isPartial = '', False
    for index in range(self.tabWidget.count()):
        widget = self.tabWidget.widget(index)
        tabData = self.tabInfo.get(widget.objectName()) if widget is not None else None
        if tabData and tabData.get('result') is table:
            tabName = self.tabWidget.tabText(index).strip()
            isPartial = bool(tabData.get('fetched'))
            break
    if isPartial or otherPartial:
        titleText += ' ' + self.i18nNes('tab-result', 'compare', 'partial')
    notCompared = comparison.onlyFirst + comparison.onlySecond
    if notCompared:
        titleText += '; ' + self.i18nNes('tab-result', 'compare', 'not-compared').format(', '.join(notCompared))
    sourceName = f"{tabName or table.window().windowTitle()} / {otherName}"
    compareWindow = ResultCopyWindow(self, differences, 'base', sourceName, titleText)
    compareWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    #Kept until it is destroyed, and closed with LUCK, like a copy of results
    self.resultCopyWindows.append(compareWindow)
    compareWindow.destroyed.connect(partial(forgetResultCopyWindow, self, compareWindow))
    compareWindow.show()
    compareWindow.fitToResults()
    return compareWindow

#SQL over the results already fetched
def informLocalSql(self, text, icon=QMessageBox.Icon.Information, *args):
    """Shows `text` in a message box titled as the local SQL."""
    msg = QMessageBox(self)
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('tab-result', 'local-sql', 'title'))
    msg.setText(text)
    msg.exec()

def queryResultsLocally(self, *args):
    """
    Runs the selected text, or the query of the cursor, over the results of the tabs and of the
    copy windows, as polars SQL on this computer, and shows its rows in an independent window.
    Each result is a table named after its title (``core.localSql.tableName``); nothing is
    sent to the data source. A partial result is queried on its fetched rows.

    Returns:
        ResultCopyWindow or None: The window with the rows of the query.
    """
    editor = getattr(self, 'current_etlEditor', None)
    if editor is None:
        return None
    selected = editor.textCursor().selectedText().replace('\u2029', '\n')
    text = selected if selected.strip() else self.identifyQuery()[0]
    results = self.comparableResults(None)
    if not results:
        self.informLocalSql(self.i18nNes('tab-result', 'local-sql', 'no-results'))
        return None
    tables = localTables([(name, table.model.ResultDF) for name, table, _ in results])
    tablesText = self.i18nNes('tab-result', 'local-sql', 'tables').format(', '.join(tables))
    try:
        rows = runLocalSql(text, tables)
    except LocalSqlError as exc:
        logging.info(f'Local SQL not run: {exc}')
        message = self.i18nNes('tab-result', 'local-sql', 'error', exc.reason).format(exc.detail)
        self.informLocalSql(f'{message}\n\n{tablesText}', QMessageBox.Icon.Warning)
        return None
    #The window shows "title - tables (time)"
    titleText = self.i18nNes('tab-result', 'local-sql', 'title')
    if any(partialResult for _, _, partialResult in results):
        titleText += ' ' + self.i18nNes('tab-result', 'local-sql', 'partial')
    localWindow = ResultCopyWindow(self, rows, 'base', tablesText, titleText)
    localWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    #Kept until it is destroyed, and closed with LUCK, like a copy of results
    self.resultCopyWindows.append(localWindow)
    localWindow.destroyed.connect(partial(forgetResultCopyWindow, self, localWindow))
    localWindow.show()
    localWindow.fitToResults()
    return localWindow

#Execution plan of a query
#-------------------------
def informQueryPlan(self, text, icon=QMessageBox.Icon.Warning, *args):
    """Shows `text` in a message box titled as the execution plan."""
    msg = QMessageBox(self)
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('tab-result', 'plan', 'title'))
    msg.setText(text)
    msg.exec()

def showQueryPlan(self, *args):
    """
    Asks the execution plan of the selected text, or of the query of the cursor, to the
    metadata worker, which reads it with the EXPLAIN of the database without running the
    query (``core.queryPlan``); ``endQueryPlan`` shows it. Only one statement is explained, and
    not one that is already an EXPLAIN. Its parameters are checked as in a run
    (``verifyFilterParams``) and the worker writes their values. A connection is needed.

    Returns:
        int or None: The identifier of the request; None when the plan is not asked.
    """
    editor = getattr(self, 'current_etlEditor', None)
    if editor is None:
        return None
    selected = editor.textCursor().selectedText().replace('\u2029', '\n')
    found = self.identifyQuery() if not selected.strip() else None
    text = selected if selected.strip() else (found[0] if found else '')
    try:
        statement = planQuery(text)
    except PlanError as exc:
        logging.info(f'Execution plan not asked: {exc}')
        self.informQueryPlan(self.i18nNes('tab-result', 'plan', 'error', exc.reason).format(exc.detail))
        return None
    if not self.verifyConn():
        return None
    ready, params = self.verifyFilterParams(statement)
    if not ready:
        return None
    self.lbl_status.setText(self.i18nNes('tab-result', 'plan', 'reading'))
    return self.requestMetadata('plan', '', partial(self.endQueryPlan, statement), payload=(statement, params))

def endQueryPlan(self, statement, requestId, plan, error, *args):
    """
    Shows the execution plan read by the metadata worker in an independent window, with
    letters of one width so that its tree keeps its shape, and its warnings first (Impala).

    Args:
        statement (str): The query explained.
        requestId (int): Identifier of the request.
        plan (QueryPlan): The plan, or None on failure.
        error (str): Error message ('' if none).

    Returns:
        ResultCopyWindow or None: The window with the plan.
    """
    self.lbl_status.setText('')
    if error or plan is None:
        self.informQueryPlan(self.i18nNes('tab-result', 'plan', 'error', 'failed').format(error))
        return None
    if plan.lines is None:
        self.informQueryPlan(self.i18nNes('tab-result', 'plan', 'error', 'unsupported').format(plan.dbms))
        return None
    warnings = [self.i18nNes('tab-result', 'plan', 'warning', kind).format(*values)
                for kind, values in planWarnings(plan.dbms, plan.lines)]
    lines = warnings + ([''] if warnings else []) + plan.lines
    rows = pl.DataFrame({self.i18nNes('tab-result', 'plan', 'column'): lines}).cast(pl.String)
    planWindow = ResultCopyWindow(self, rows, 'base', plan.dbms, self.i18nNes('tab-result', 'plan', 'title'))
    planWindow.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )
    #Letters of one width: the indentation draws the tree of the plan
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    font.setPointSize(self.cfg_session.index.get('prede_font')['result-size'])
    planWindow.result.setFont(font)
    planWindow.result.setToolTip(statement[:500])
    #Kept until it is destroyed, and closed with LUCK, like a copy of results
    self.resultCopyWindows.append(planWindow)
    planWindow.destroyed.connect(partial(forgetResultCopyWindow, self, planWindow))
    planWindow.show()
    planWindow.fitToResults()
    return planWindow

#Showing the results of the tabs in a second window, and only the code here
def unlinkResults(self, *args):
    """
    Shows the results of the tabs in a second window, leaving only the code in the main window.
    When the second window exists, it is brought to the front.

    Returns:
        UnlinkedResultsWindow: The window of the results.
    """
    if self.unlinkedWindow is not None:
        self.unlinkedWindow.raise_()
        self.unlinkedWindow.activateWindow()
        return self.unlinkedWindow
    self.unlinkedWindow = UnlinkedResultsWindow(self)
    #New, closed and moved tabs are followed while the results are unlinked
    self.tabWidget.tabCloseRequested.connect(self.syncUnlinkedWindow)
    self.tabWidget.tabBar().tabMoved.connect(self.syncUnlinkedWindow)
    self.syncUnlinkedWindow()
    #Only the collapse button is shown: it links the results again
    self.fm_title.bt_unlink.hide()
    self.fm_title.bt_expand.hide()
    self.fm_title.bt_panelize.show()
    self.unlinkedWindow.show()
    #The pinned copies of results stay above the window of the results
    followPinOwners(self)
    return self.unlinkedWindow

#Moving the results of new tabs to the second window, and back those of closed tabs
def syncUnlinkedWindow(self, *args):
    """
    Keeps the second window in step with the tabs: the results of new tabs move to it, those of
    closed tabs go back to their splitter, and its tabs follow the main window.
    """
    window = self.unlinkedWindow
    if window is None:
        return None
    results = {key: tabData['result'] for key, tabData in self.tabInfo.items() if tabData.get('result') is not None}
    #Results of closed tabs: back to their splitter, as they were before unlinking
    for key in [key for key in self.unlinkedResults if results.get(key) is not self.unlinkedResults[key][0]]:
        result, splitter = self.unlinkedResults.pop(key)
        returnResultToSplitter(window, result, splitter)
    #Results of the tabs: to the second window, keeping the splitter they leave
    for key, result in results.items():
        if key not in self.unlinkedResults:
            self.unlinkedResults[key] = (result, result.parentWidget())
            window.holdResult(result)
    window.syncTabs()

#Putting a result table back next to the code of its tab
def returnResultToSplitter(window, result, splitter):
    """
    Puts a result table back next to the code of its tab, visible.

    Args:
        window (UnlinkedResultsWindow): The window that held the table.
        result (MyResultTable): The table.
        splitter (QSplitter): The splitter of its tab.
    """
    window.releaseResult(result)
    splitter.addWidget(result)
    #The stack of the second window hides the tables it does not show, and a hidden
    ##widget takes no space in the splitter: the results stayed at width 0
    result.show()

#Showing the results of the tabs again next to their code
def relinkResults(self, *args):
    """
    Shows the results next to their code again and closes the second window. The
    pinned copies of results go back to the main window first.
    """
    window = self.unlinkedWindow
    if window is None:
        return None
    self.unlinkedWindow = None
    self.tabWidget.tabCloseRequested.disconnect(self.syncUnlinkedWindow)
    self.tabWidget.tabBar().tabMoved.disconnect(self.syncUnlinkedWindow)
    for result, splitter in self.unlinkedResults.values():
        returnResultToSplitter(window, result, splitter)
    self.unlinkedResults.clear()
    #The pinned copies of results go back to the main window before the second window is
    ##destroyed, which would destroy them with it
    followPinOwners(self)
    #The original presentation: code and results side by side
    self.fm_title.bt_unlink.show()
    self.panelizeFrame(None)
    window.close()

#Result tables that follow the changes of font, profile and light and dark: those of
##the central widget (tabs, ecosystem and unlinked results) and those of the copies of
##results, which are separate windows
def resultTables(self) -> list:
    """
    Result tables that follow the changes of font, profile and light: those of the central
    widget and those of the copies of results.

    Returns:
        list: The tables.
    """
    tables = self.centralWidget().findChildren(MyResultTable)
    for copyWindow in self.resultCopyWindows:
        if copyWindow.result not in tables:
            tables.append(copyWindow.result)
    return tables

#Giving the pinned copies of results the owner they must have now
def followPinOwners(self):
    """
    Gives every pinned copy of results the window it must stay above now.
    """
    for copyWindow in list(self.resultCopyWindows):
        copyWindow.followPinOwner()

#Forgetting a copy of results that was closed
def forgetResultCopyWindow(self, copyWindow, *args):
    """
    Forgets a copy of results that was destroyed.

    Args:
        copyWindow (ResultCopyWindow): The copy.
    """
    if copyWindow in self.resultCopyWindows:
        self.resultCopyWindows.remove(copyWindow)

#Decompose version
def decomposeVersion(version:str, *args):
    """
    Splits a version such as 'v1.2.3' into its numbers.

    Args:
        version (str): The version, with or without a leading 'v'.

    Returns:
        tuple or None: (major, minor, patch), or None for an empty version.
    """
    #Closing early
    if not version:
        return
    #Eliminating V from the version, if applied
    version = version.lower()
    if version.startswith('v'):
        version = version[1:]
    #Transforming the version entered
    major, minor, patch = map(int, version.split('.'))
    return major, minor, patch

#Function to compare versions
#True if the current version is lower
def compareVersion(WebVersion, currentVersion, *args):
    """
    Tells whether the published version is newer than the current one.

    Args:
        WebVersion (str): The published version.
        currentVersion (str): The version of LUCK.

    Returns:
        bool: True when the published version is newer.
    """
    majorW, minorW, pathW = decomposeVersion(WebVersion)
    majorC, minorC, pathC = decomposeVersion(currentVersion)
    versionW = majorW*10000 + minorW*100 + pathW
    versionC = majorC*10000 + minorC*100 + pathC
    #Comparing
    return True if versionW > versionC else False

#Software update
def openReleasePage(self, url, *args):
    """
    Opens the page of a release in the browser. When no browser can be opened (for
    example on Linux without xdg-open), Qt only writes to the console, so a warning
    shows the address, selectable to copy it.

    Args:
        url (str): Address of the release page.
    """
    if openWithSystem(url, isUrl=True):
        return
    logging.warning(f'Unable to open the release page: {url}')
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('msgs', 'msg3'))
    msg.setText(self.i18nNes('update-app', 'browser-error'))
    msg.setInformativeText(url)
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()

#Pages of the public repository that the help menu opens in the browser
projectPage = 'https://github.com/jlondohi/Luck'
documentationPages = {'en': 'EN-First-steps', 'es': 'ES-Primeros-pasos'}

def documentationAddress(language: str) -> str:
    """Return the address of the first steps of the wiki in `language` ('es-CO'), or in English."""
    page = documentationPages.get(str(language).split('-')[0].lower(), documentationPages['en'])
    return f'{projectPage}/wiki/{page}'

def openDocumentation(self, *args):
    """Opens the documentation in the browser, in the language of LUCK."""
    openReleasePage(self, documentationAddress(self.lgg))

def openProblemReport(self, *args):
    """Opens in the browser the page where problems are reported. LUCK sends nothing."""
    openReleasePage(self, f'{projectPage}/issues')

def reportRestoredSettings(self, restored, *args):
    """
    Tells the user which damaged settings files were restored at the start, and where
    the copies of the damaged files are, selectable to copy them.

    Args:
        restored (list[tuple[str, Path]]): Name and copy of each restored file.
    """
    copies = '\n'.join(f'{name}: {damagedCopy}' for name, damagedCopy in restored)
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('msgs', 'msg3'))
    msg.setText(self.i18nNes('msgs', 'settings-restored'))
    msg.setInformativeText(copies)
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()

def reportPackProblem(self, *args):
    """
    Tells the user, once for each problem, that the pack of their organization could not be
    used at the start (``core.settingPacks``). Without a new problem it does nothing.
    """
    state = self.appContext.inheritedSettings
    if not state.get('problem') or state.get('told'):
        return
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('packs-msg', 'title'))
    msg.setText(self.i18nNes('packs-msg', f"problem-{state['problem']}"))
    msg.setInformativeText(state.get('detail', ''))
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()
    markProblemTold(Path(self.UserDataDir) / 'Settings')

def reportUnusableSession(self, path, *args):
    """
    Tells the user that the saved session could not be used at the start, and where its copy
    is, selectable to copy it.

    Args:
        path (Path): The copy of the session (``SessionHandler.unusableSession``).
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('msgs', 'msg3'))
    msg.setText(self.i18nNes('msgs', 'session-unusable'))
    msg.setInformativeText(str(path))
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()

def startUpdate(self, silent=False, *args):
    """
    Checks for a newer version on request.

    In the Microsoft Store version, a message offers the Store page. Otherwise the latest
    published version is requested: a failure shows a connection error; a newer version offers
    its release page; otherwise a message shows the current version, unless ``silent``.

    Args:
        silent (bool, optional): True to say nothing when LUCK is up to date.
    """
    error = False
    #Microsoft Store update
    #----------------------
    #Identifying if the execution is in an MSIX environment
    #In these environments the update is done through the application store
    if isStorePackage():
        #Creating informative message and allowing the user to be redirected to the app page
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(self.i18nNes('update-app', 'title4'))
        msg.setText(self.i18nNes('update-app', 'msix-info'))
        answer = msg.exec()
        if answer == QMessageBox.StandardButton.Ok:
            url = self.version.index.get('msix_url')
            openReleasePage(self, url)
        return
    
    #GitHub update
    #--------------
    #Instantiating updater
    updater = Updater(self)
    current_version = self.version.index.get('version')
    
    #Requesting official version in repo (web)
    try:
        web_version = updater.checkForUpdate()
    except Exception as e:
        logging.warning(f'Unable to check for updates: {type(e).__name__}: {e}')
        error = True
    else:
        #None: the repository has no published release, so no version is newer
        if web_version is not None and web_version.startswith('error'):
            error = True
    
    if error:
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        # msg.setIcon(QMessageBox.Icon.Information)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(self.i18nNes('update-app', 'title3'))
        msg.setText(self.i18nNes('update-app', 'connection-error')) 
        answer = msg.exec()
        return

    #Comparing versions
    outdated = web_version is not None and compareVersion(web_version, current_version)
    #Ending early
    if silent and not outdated:
            return

    #Creating message according to the case
    if outdated:
        askOpenReleasePage(self, updater, web_version)
    else:
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(self.i18nNes('update-app', 'title1'))
        msg.setText(f'{web_version}')
        msg.setText(f"{self.i18nNes('update-app', 'update')}: {current_version}")
        msg.exec()

#Function to offer the page of a newer version (shared with the automatic check)
def askOpenReleasePage(self, updater, webVersion, *args):
    """
    Tells the user that a newer version exists and opens its release page if the user
    accepts. The update is downloaded by the user from the browser: LUCK does not
    download or extract files.

    Args:
        updater (Updater): The updater that found the version.
        webVersion (str): The newer version.
    """
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setIcon(QMessageBox.Icon.Information)
    msg.setWindowTitle(self.i18nNes('update-app', 'title2'))
    msg.setText(f"{self.i18nNes('update-app', 'outdated')}: {webVersion}")
    answer = msg.exec()
    if answer == QMessageBox.StandardButton.Yes:
        openReleasePage(self, updater.releasePageUrl())

#==================================================================
#Automatic update check at start
#==================================================================
#Setting of config_app.yaml: days between two checks; 0 or empty disables the check
updateCheckSetting = 'update-check-days'
updateCheckRange   = (0, 365)
#Date of the last automatic check, in the session settings of the user
lastUpdateCheckKey = 'last-update-check'

def isUpdateCheckDue(lastCheck, days: int, today: date) -> bool:
    """
    Return True if an automatic check is due: it is enabled (days > 0) and `days` days
    have passed since `lastCheck`. A missing or unreadable date, or a date in the future
    (the clock was changed), means that the check is due.

    Args:
        lastCheck (str | None): Date of the last check, as YYYY-MM-DD.
        days (int): Days between two checks.
        today (date): The current date.
    """
    if days <= 0:
        return False
    try:
        elapsed = (today - date.fromisoformat(str(lastCheck))).days
    except ValueError:
        return True
    return elapsed >= days or elapsed < 0

def startAutomaticUpdateCheck(self, policy: AdminPolicy | None = None, today: date | None = None, *args):
    """
    Checks for a newer version at start, at most once every `update-check-days` days.
    Disabled by default; an administrator can set or lock the setting. Not
    run in the Microsoft Store version, which the Store updates. The request runs in a
    helper thread, so the interface is never blocked; a failure is only logged, and the
    user is only told when a newer version exists.

    Args:
        policy (AdminPolicy | None): The administrator's policy; read from the system
            when None.
        today (date | None): The current date; today when None.
    """
    if isStorePackage():
        return
    if policy is None:
        policy = AdminPolicy()
    days, source = policy.resolveInt(updateCheckSetting, self.cfg_app.index, 0, *updateCheckRange)
    for problem in policy.warnings:
        logging.warning(problem)
    today = today or date.today()
    if not isUpdateCheckDue(self.cfg_session.index.get(lastUpdateCheckKey), days, today):
        return
    #The date is kept before the request, so a failing check is not repeated at every start
    self.cfg_session.index[lastUpdateCheckKey] = today.isoformat()
    self.cfg_session.save()
    logging.info(f"Automatic update check (every {days} days, {source})")
    updater = Updater(self)
    threading.Thread(target=runAutomaticUpdateCheck, args=(self, updater), daemon=True).start()

def runAutomaticUpdateCheck(self, updater, *args):
    """Run in a helper thread: request the latest version and send it to the window."""
    #checkForUpdate does not raise: a failure is logged and returned as 'error: ...'
    webVersion = updater.checkForUpdate()
    try:
        self.updateCheckFinished.emit(updater, webVersion)
    except RuntimeError as e:
        #LUCK was closed during the request
        logging.debug(f"The automatic update check ended after the window was closed: {e}")

def endAutomaticUpdateCheck(self, updater, webVersion, *args):
    """
    Tells the user when the automatic check found a newer version. Nothing is shown
    when the version is the latest or the check failed (already logged).
    """
    if webVersion is None or str(webVersion).startswith('error'):
        return
    if not compareVersion(webVersion, self.version.index.get('version')):
        logging.info(f"The automatic update check found no newer version (latest: {webVersion})")
        return
    logging.info(f"The automatic update check found a newer version: {webVersion}")
    askOpenReleasePage(self, updater, webVersion)

def disguiseFrame(self, *args):
    """
    Opens a hidden script in a new tab. It is written to a temporary folder that is removed
    once the tab is loaded.
    """
    info2    = 'KP5wSd9foRj+c9puxDUr8JKuH0l4hnDnRlMDceF7wybYLKOTsqHZBPcri94nHTup1Gns3mOx3jgHpiUXBdxtRqZOCpWFzFyTSUzrAJLkMvHE0eeA7c/MUCAoMtKTt/VP1qb3+zcidaYp4XsUkxwc1euqPPVavMpbfZX8HOgQSHislTG8dogfPnKnOLbeL6BzWqNypjo0KWywOYyCLgcbs8m6P6dWpPKoaewRfcDkmRPtE33XPnMjI5bXiG8hkiJTVXHStkesCcI2ftu8BmrQ54+JLlgtJ6QxA2en3r8OlgG13yHZIvOCKPCZkqVEbk+pA7weyiwP1UE3sY1zQumwvQOIyPvPYX4s4NLtyjOnJtTUs3Z7nhs5uisAB1PYAfEA/La8d6gUdZcGOYndpSaHARdkO9C8UkJ8sUoKJzZ2CII9SOYg7uwPegOT4w/KKNLwM4iPkDBKLLEpC+soXsPT+u2Td43fA/H3uvnofult/IaXgV6KCFa9lP3tuZ1mocCp9qAlAJEOeyES9vcwCANo1Z+fhFCcAowrL4/iDqprXfgBdqk58IdfLJstkzNJ/hQCkvy9DUbOhddTHNIYBhHGxugob08lyNH8CpMUWYDQ+QApK5oEwEWJ/vujY5GwAppJ//Ntqi3z+TLt943LyC0E762U877IVkRSx2FE3bZExhjfDEsFiTn5jO4X0Z4RPogFtFe7kPb0y66gbRK/0TPDUCYSV7wfcgUM8VQNkKyvcpCpJIGDoaLVQZsp03TF8PHaVVgurKbJJonyqraw2enzIozfB6kpdGlgfBGAnoBfHwQ='
    msg_comp = base64.b64decode(info2)
    iv       = msg_comp[:16]
    msg_cif  = msg_comp[16:]
    cipher   = AES.new(b'wa8P4bbhboiKKCRe', AES.MODE_CBC, iv=iv)
    msg_org  = unpad(cipher.decrypt(msg_cif), AES.block_size).decode()
    rnn      = ''.join(random.choice( string.ascii_lowercase ) for _ in range(3))
    #A new temporary folder of its own: the old %TEMP%/Luck folder was never created, so
    ##writing the file failed on a fresh system. The folder and the file are removed when
    ##the tab is loaded, also if loading fails
    with tempfile.TemporaryDirectory(prefix='Luck-') as tempDir:
        path = os.path.join(tempDir, f'{rnn}.sql')
        with open(path, 'w', encoding='utf-8') as arcv:
            arcv.write(msg_org)
        self.newScriptTab(path)

def disguiseFrameOff(self, *args):
    """
    Resets the count of clicks on the title (``timerDsgs`` ends).
    """
    self.clickLabelCount = 0

def labelTitleClicked(self, event, *args):
    """
    Handles a click on the title. Three right clicks with Alt in three seconds open the hidden
    script; any other click acts on the window as a normal click.

    Args:
        event (QMouseEvent): The click.
    """
    if event.button() == Qt.MouseButton.RightButton and event.modifiers() == Qt.KeyboardModifier.AltModifier:
        self.clickLabelCount += 1
        if self.clickLabelCount == 1:
            self.timerDsgs.start()
        elif self.clickLabelCount == 3:
            self.timerDsgs.stop()
            self.clickLabelCount = 0
            self.disguiseFrame()
    else:
        self.mousePressEvent(event)

#-------------------------------------------------
# Functions focused on moving or rescaling window
#-------------------------------------------------
#The edges and corners of the frameless windows are handled by WindowEdges (by Windows with the native frame)
#Saving the geometry when the click is released after moving the window
def mouseReleaseEvent(self, event, *args):
    """
    Ends moving the window by its title bar and saves its position and size
    (``rememberGeometry``).

    Args:
        event (QMouseEvent): The release.
    """
    self.rememberGeometry()
    super(self.__class__, self).mouseReleaseEvent(event)

def rememberGeometry(self, *args):
    """
    When the window is not maximized, keeps its position and size in the session settings
    as fractions of the free area of its screen (at most 0.3 for the position and 0.7 for
    the size), and the name of that screen. Called after the window is moved or resized.
    """
    if self.parentWindow.isMaximized():
        return
    screen = self.screen()
    fractions = fractionsOfArea(self.geometry(), screen.availableGeometry(), 0.3, 0.7)
    #The list is updated in place: the session settings keep the same object
    self.cfg_session.index.get('prede_geo')[:] = fractions
    self.cfg_session.index['prede_screen'] = screen.name()

