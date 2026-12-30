# SPDX-License-Identifier: GPL-3.0-or-later
"""
The menus of the main window (``createPMenu``): their actions and the lists of data
sources, fonts, languages and style profiles. Its functions are bound to ``MainWindow``
as methods, so they take the window as ``self``.
"""
import logging
import pyodbc
from functools import partial
#Importing PyQt6 packages
from PyQt6.QtWidgets import QMenu
from PyQt6.QtGui import (QAction, QActionGroup, QKeySequence)

from MyPackages.core.profileNames import profileDisplayName
from MyPackages.core.settingPacks import dataSourceLabel
from MyPackages.core.settingsCheck import settingsFiles
from MyPackages.core.systemLanguage import followSystem, sessionLanguage
from MyPackages.utils import window_methods
from MyPackages.utils.icon_methods import isHighContrast

#===========================================================
#Creating menus and submenus of the main window. An action whose slot needs it goes with the
##connection (partial): PyQt keeps the sender of a signal in one variable for every thread, so
##sender() is not reliable
#===========================================================
def addFontActions(self, font, group_fontEditor, group_fontResult):
    """
    Add the font `font` to the font menus of the editor and of the results.

    Args:
        font (str): Font family.
        group_fontEditor (QActionGroup): Exclusive group of the editor fonts.
        group_fontResult (QActionGroup): Exclusive group of the result fonts.
    """
    #font for Editor and Parameters
    action_fontEditor = QAction(font, self)
    action_fontEditor.setCheckable(True)
    group_fontEditor.addAction(action_fontEditor)
    action_fontEditor.triggered.connect(partial(self.applyEditorFont, action_fontEditor))
    self.menuFontEditor.addAction(action_fontEditor)
    #font for Results
    accion_fontResult = QAction(font, self)
    accion_fontResult.setCheckable(True)
    group_fontResult.addAction(accion_fontResult)
    accion_fontResult.triggered.connect(partial(self.applyFontResult, accion_fontResult))
    self.menuFontResult.addAction(accion_fontResult)

def fillProfileMenu(self, *args):
    """
    Fills **Style profile** with the profiles, by the name of each one in the language of LUCK
    and sorted by it. It runs again when the language changes.
    """
    self.menuProfile.clear()
    former = self.menuProfile.findChild(QActionGroup)
    if former is not None:
        former.deleteLater()
    group = QActionGroup(self.menuProfile)
    group.setExclusive(True)
    names = {fileName: profileDisplayName(profile, fileName, self.lgg)
             for fileName, profile in self.dict_profiles.items()}
    current = self.cfg_session.index.get('internal_profile')
    for count, fileName in enumerate(sorted(names, key=lambda name: names[name].casefold()), start=11):
        #Owned by the menu, which deletes it when it is filled again
        action = QAction(names[fileName].replace('&', '&&'), self.menuProfile)
        #The file name stays in the action: it is the value saved in the session
        action.setData(fileName)
        action.setCheckable(True)
        action.setChecked(fileName == current)
        group.addAction(action)
        action.triggered.connect(partial(self.captureProfileFormat, action))
        self.menuProfile.addAction(action)
        if count % 4 == 0:
            self.menuProfile.addSeparator()

#Function to fill the menus of the assistants and the templates
def fillAssistantMenus(self, *args):
    """
    Adds an action for each assistant (``list_assist``) and each template (``list_tmplts``) to
    their menus, with the shortcuts ``Alt+A,<n>`` and ``Alt+P,<n>``. It can run again after one
    of the files changed: the actions added before (``assistantMenuItems``) are removed first,
    so the run actions at the top of the assistant menu stay.
    """
    for menu, item in getattr(self, 'assistantMenuItems', ()):
        menu.removeAction(item)
        self.centralwidget.removeAction(item)
        item.deleteLater()
    self.assistantMenuItems = []
    count = 10
    for assist in self.list_assist.index.keys():
        count += 1
        shortcut = 'Alt+A,{}'.format(','.join(list(str(count))))
        action_assist = QAction(assist, self)
        action_assist.triggered.connect(partial(self.runAssist, action_assist))
        action_assist.setShortcut(QKeySequence(shortcut))
        self.menuAssistant.addAction(action_assist)
        self.centralwidget.addAction(action_assist)
        self.assistantMenuItems.append((self.menuAssistant, action_assist))
        if count % 4 == 0:
            self.assistantMenuItems.append((self.menuAssistant, self.menuAssistant.addSeparator()))
    #Creating actions for templates
    count = 10
    for template in self.list_tmplts.index.keys():
        count += 1
        shortcut = 'Alt+P,{}'.format(','.join(list(str(count))))
        template_assist = QAction(template, self)
        template_assist.setShortcut(QKeySequence(str(count)))
        template_assist.triggered.connect(partial(self.runTemplate, template_assist))
        template_assist.setShortcut(QKeySequence(shortcut))
        self.menuTemplates.addAction(template_assist)
        self.centralwidget.addAction(template_assist)
        self.assistantMenuItems.append((self.menuTemplates, template_assist))
        if count % 4 == 0:
            self.assistantMenuItems.append((self.menuTemplates, self.menuTemplates.addSeparator()))

def createPMenu(self, *args):
    """
    Builds the menus of the main window: creates every action, the submenus of data sources,
    fonts, languages and style profiles, and connects the actions to their functions.
    """
    #1. Creating all actions
    #-----------------------
    #File menu actions
    self.actionNew          = QAction(self.i18nNes('file', 'new'), self)
    self.actionOpen         = QAction(self.i18nNes('file', 'open'), self)
    self.actionOpenBlock    = QAction(self.i18nNes('file', 'open-block'), self)
    self.actionReload       = QAction(self.i18nNes('file', 'reload'), self)
    self.actionSave         = QAction(self.i18nNes('file', 'save'), self)
    self.actionSaveAs       = QAction(self.i18nNes('file', 'save-as'), self)
    self.actionOpenP        = QAction(self.i18nNes('file', 'open-param'), self)
    self.actionOpenBlockP   = QAction(self.i18nNes('file', 'open-param-block'), self)
    self.actionSaveP        = QAction(self.i18nNes('file', 'save-param'), self)
    self.actionSaveAsP      = QAction(self.i18nNes('file', 'save-param-as'), self)
    self.actionCloseTab     = QAction(self.i18nNes('file', 'close-tab'), self)
    self.actionClose        = QAction(self.i18nNes('file', 'close'), self)
    #Backup copy of the session in a folder chosen by the user
    self.menuSessionBackup   = QMenu(self.i18nNes('file', 'session-backup'), self)
    self.actionBackupChoose  = QAction(self.i18nNes('file', 'backup-choose'), self)
    self.actionBackupStop    = QAction(self.i18nNes('file', 'backup-stop'), self)
    self.actionBackupRestore = QAction(self.i18nNes('file', 'backup-restore'), self)
    
    #Edit Menu Actions
    self.actionSearch       = QAction(self.i18nNes('edit', 'search'), self)
    self.actionReplace      = QAction(self.i18nNes('edit', 'replace'), self)
    self.actionComment      = QAction(self.i18nNes('edit', 'comment'), self)
    self.actionSuperComment = QAction(self.i18nNes('edit', 'super-com'), self)
    self.actionUppercase    = QAction(self.i18nNes('edit', 'uppercase'), self)
    
    #Select menu actions
    self.actionSelectToPrevQuery = QAction(self.i18nNes('select', 'stpq'), self)
    self.actionSelectToNextQuery = QAction(self.i18nNes('select', 'stnq'), self)
    self.actionSelNextOcurrence = QAction(self.i18nNes('select', 'snexo'), self)
    self.actionAddCursorToLinesEnd  = QAction(self.i18nNes('select', 'acel'), self)
    self.actionAddCursorToLinesStart = QAction(self.i18nNes('select', 'acsl'), self)
    self.actionAddCursorAbove       = QAction(self.i18nNes('select', 'ac-above'), self)
    self.actionAddCursorBelow   = QAction(self.i18nNes('select', 'ac-below'), self)

    #View menu actions
    self.actionSizeEditor_up    = QAction(self.i18nNes('view', 'ifse'), self)
    self.actionSizeEditor_down  = QAction(self.i18nNes('view', 'lfse'), self)
    self.actionSizeResult_up    = QAction(self.i18nNes('view', 'ifsr'), self)
    self.actionSizeResult_down  = QAction(self.i18nNes('view', 'lfsr'), self)
    self.actionTabSpace         = QAction(self.i18nNes('view', 'tab-space'), self)
    self.actionResultFetch      = QAction(self.i18nNes('view', 'result-fetch'), self)
    self.actionWordWrap         = QAction(self.i18nNes('view', 'ww'), self)
    self.actionWordWrap.setCheckable(True)
    self.actionHighContrast     = QAction(self.i18nNes('settings', 'high-contrast'), self)
    self.actionHighContrast.setCheckable(True)
    self.actionKeepAwake        = QAction(self.i18nNes('settings', 'keep-awake'), self)
    self.actionKeepAwake.setCheckable(True)
    self.actionMoonChase        = QAction(self.i18nNes('settings', 'moon-chase'), self)
    self.actionMoonChase.setCheckable(True)
    self.actionOpenWith         = QAction(self.i18nNes('settings', 'open-with'), self)
    self.actionOpenWith.setCheckable(True)
    self.actionDefaultPack      = QAction(self.i18nNes('sql', 'packs'), self)
    self.actionDefaultPack.setCheckable(True)

    #Go menu actions
    self.actionGoStartDocument  = QAction(self.i18nNes('go', 'go-ini'), self)
    self.actionGoEndDocument    = QAction(self.i18nNes('go', 'go-end'), self)
    self.actionGoToLineBlock    = QAction(self.i18nNes('go', 'goto'), self)
    self.actionPrevQuery        = QAction(self.i18nNes('go', 'prev-q'), self)
    self.actionNextQuery        = QAction(self.i18nNes('go', 'next-q'), self)
    self.actionPrevBlock        = QAction(self.i18nNes('go', 'prev-block'), self)
    self.actionNextBlock        = QAction(self.i18nNes('go', 'next-block'), self)
    self.actionPreviousTab      = QAction(self.i18nNes('go', 'pt'), self)
    self.actionNextTab          = QAction(self.i18nNes('go', 'nt'), self)

    #SQL Menu Actions
    self.actionConnectDSN   = QAction(self.i18nNes('sql', 'con-dsn'), self)
    self.actionStopRun      = QAction(self.i18nNes('sql', 'stop-run'), self)
    self.actionAbandonRun   = QAction(self.i18nNes('sql', 'abandon-run'), self)
    self.actionRun          = QAction(self.i18nNes('sql', 'run-query'), self)
    self.actionRunSelected  = QAction(self.i18nNes('sql', 'run-selected'), self)
    self.actionRunAll       = QAction(self.i18nNes('sql', 'run-all'), self)
    self.actionRunAbove     = QAction(self.i18nNes('sql', 'run-above'), self)
    self.actionRunBelow     = QAction(self.i18nNes('sql', 'run-below'), self)
    self.actionSaveResult   = QAction(self.i18nNes('sql', 'save-result'), self)
    self.actionSaveResultAs = QAction(self.i18nNes('sql', 'save-result-as'), self)
    self.actionQueryResults = QAction(self.i18nNes('sql', 'query-results'), self)
    self.actionQueryPlan    = QAction(self.i18nNes('sql', 'query-plan'), self)
    self.actionScheduleRun  = QAction(self.i18nNes('sql', 'schedule-run'), self)
    self.actionScheduledRuns = QAction(self.i18nNes('sql', 'scheduled-runs'), self)
    self.actionRecLog       = QAction(self.i18nNes('sql', 'start-log'), self)

    #AI Menu Actions
    self.actionAnalyze     = QAction(self.i18nNes('ai', 'analyze-query1'), self)
    self.actionLintAnalyze = QAction(self.i18nNes('ai', 'analyze-query2'), self)
    
    #Settings menu actions (the other entries are the actions and submenus of the settings)
    self.actionExportPreferences = QAction(self.i18nNes('preferences', 'export'), self)
    self.actionImportPreferences = QAction(self.i18nNes('preferences', 'import'), self)
    self.actionRestoreDefaults = QAction(self.i18nNes('settings', 'restore-defaults'), self)
    self.menuOrganizationPack = QMenu(self.i18nNes('organization-pack', 'menu'), self)
    self.fillPackMenu()
    #The settings files that open in a settings tab, one action each
    self.menuEditSettings = QMenu(self.i18nNes('settings', 'edit'), self)
    self.settingsFileActions = {}
    for fileName in settingsFiles:
        label = self.i18nNes('settings', 'files', fileName.removesuffix('.yaml'))
        self.settingsFileActions[fileName] = QAction(label, self)
        self.menuEditSettings.addAction(self.settingsFileActions[fileName])

    #Help menu actions
    self.actionDocumentation = QAction(self.i18nNes('help', 'documentation'), self)
    self.actionReportProblem = QAction(self.i18nNes('help', 'report'), self)
    self.actionAbout    = QAction(self.i18nNes('help', 'about'), self)
    self.actionUpdate   = QAction(self.i18nNes('help', 'update'), self)
    
    #2. Creating menus and adding their actions
    #-----------------------------------------
    self.menuFile   = QMenu(self)
    self.menuFile.addAction(self.actionNew)
    self.menuFile.addSeparator()
    self.menuFile.addAction(self.actionOpen)
    self.menuFile.addAction(self.actionOpenBlock)
    self.menuFile.addAction(self.actionReload)
    self.menuFile.addSeparator()
    self.menuFile.addAction(self.actionSave)
    self.menuFile.addAction(self.actionSaveAs)
    self.menuFile.addSeparator()
    self.menuFile.addAction(self.actionOpenP)
    self.menuFile.addAction(self.actionOpenBlockP)
    self.menuFile.addSeparator()
    self.menuFile.addAction(self.actionSaveP)
    self.menuFile.addAction(self.actionSaveAsP)
    self.menuFile.addSeparator()
    self.menuFile.addAction(self.actionCloseTab)
    self.menuFile.addAction(self.actionClose)
    self.menuSessionBackup.addAction(self.actionBackupChoose)
    self.menuSessionBackup.addAction(self.actionBackupStop)
    self.menuSessionBackup.addSeparator()
    self.menuSessionBackup.addAction(self.actionBackupRestore)

    self.menuEdit   = QMenu(self)
    self.menuEdit.addAction(self.actionSearch)
    self.menuEdit.addAction(self.actionReplace)
    self.menuEdit.addSeparator()
    self.menuEdit.addAction(self.actionComment)
    self.menuEdit.addAction(self.actionSuperComment)
    self.menuEdit.addSeparator()
    self.menuEdit.addAction(self.actionUppercase)

    self.menuSelect = QMenu(self)
    self.menuSelect.addAction(self.actionSelectToPrevQuery)
    self.menuSelect.addAction(self.actionSelectToNextQuery)
    self.menuSelect.addSeparator()
    self.menuSelect.addAction(self.actionSelNextOcurrence)
    self.menuSelect.addSeparator()
    self.menuSelect.addAction(self.actionAddCursorToLinesEnd)
    self.menuSelect.addAction(self.actionAddCursorToLinesStart)
    self.menuSelect.addSeparator()
    self.menuSelect.addAction(self.actionAddCursorAbove)
    self.menuSelect.addAction(self.actionAddCursorBelow)
    self.menuSelect.addSeparator()
    
    self.menuView       = QMenu(self)
    self.menuLanguage   = QMenu(self.i18nNes('view', 'language'), self)
    self.menuProfile    = QMenu(self.i18nNes('view', 'profile'), self)
    self.menuFont       = QMenu(self.i18nNes('view', 'font', 'main'), self)
    self.menuFontEditor = QMenu(self.i18nNes('view', 'font', 'font-editor'), self)
    self.menuFontResult = QMenu(self.i18nNes('view', 'font', 'font-result'), self)
    self.menuFont.addMenu(self.menuFontEditor)
    self.menuFont.addMenu(self.menuFontResult)
    self.menuView.addAction(self.actionSizeEditor_up)
    self.menuView.addAction(self.actionSizeEditor_down)
    self.menuView.addSeparator()
    self.menuView.addAction(self.actionSizeResult_up)
    self.menuView.addAction(self.actionSizeResult_down)
    self.menuView.addSeparator()
    self.menuView.addAction(self.actionWordWrap)
    
    self.menuGo         = QMenu(self)
    self.menuGo.addAction(self.actionGoStartDocument)
    self.menuGo.addAction(self.actionGoEndDocument)
    self.menuGo.addSeparator()
    self.menuGo.addAction(self.actionGoToLineBlock)
    self.menuGo.addSeparator()
    self.menuGo.addAction(self.actionPrevQuery)
    self.menuGo.addAction(self.actionNextQuery)
    self.menuGo.addSeparator()
    self.menuGo.addAction(self.actionPrevBlock)
    self.menuGo.addAction(self.actionNextBlock)
    self.menuGo.addSeparator()
    self.menuGo.addAction(self.actionPreviousTab)
    self.menuGo.addAction(self.actionNextTab)

    self.menuSQL        = QMenu(self)
    self.menuSelectDSN  = QMenu(self.i18nNes('sql', 'sel-dsn'), self)
    self.menuAssistant  = QMenu(self.i18nNes('sql', 'assistant'), self)
    self.menuTemplates  = QMenu(self.i18nNes('sql', 'tmplts'), self)
    self.menuSQL.addMenu(self.menuSelectDSN)
    self.menuSQL.addAction(self.actionConnectDSN)
    self.menuSQL.addSeparator()
    self.menuSQL.addAction(self.actionStopRun)
    self.menuSQL.addAction(self.actionAbandonRun)
    self.menuSQL.addSeparator()
    self.menuSQL.addAction(self.actionRun)
    self.menuSQL.addAction(self.actionRunSelected)
    self.menuSQL.addAction(self.actionRunAll)
    self.menuSQL.addAction(self.actionRunAbove)
    self.menuSQL.addAction(self.actionRunBelow)
    self.menuSQL.addAction(self.actionScheduleRun)
    self.menuSQL.addAction(self.actionScheduledRuns)
    self.menuSQL.addSeparator()
    self.menuSQL.addAction(self.actionSaveResult)
    self.menuSQL.addAction(self.actionSaveResultAs)
    self.menuSQL.addAction(self.actionQueryResults)
    self.menuSQL.addAction(self.actionQueryPlan)
    self.menuSQL.addSeparator()
    self.menuSQL.addMenu(self.menuTemplates)
    self.menuSQL.addMenu(self.menuAssistant)
    self.menuSQL.addSeparator()
    self.menuSQL.addAction(self.actionRecLog)

    #The settings of LUCK, gathered in one menu
    self.menuSettings = QMenu(self)
    self.menuSettings.addMenu(self.menuLanguage)
    self.menuSettings.addMenu(self.menuProfile)
    self.menuSettings.addMenu(self.menuFont)
    self.menuSettings.addAction(self.actionHighContrast)
    self.menuSettings.addSeparator()
    self.menuSettings.addAction(self.actionTabSpace)
    self.menuSettings.addAction(self.actionResultFetch)
    self.menuSettings.addAction(self.actionKeepAwake)
    self.menuSettings.addAction(self.actionMoonChase)
    self.menuSettings.addAction(self.actionOpenWith)
    self.menuSettings.addSeparator()
    self.menuSettings.addAction(self.actionDefaultPack)
    self.menuSettings.addMenu(self.menuOrganizationPack)
    self.menuSettings.addMenu(self.menuSessionBackup)
    self.menuSettings.addSeparator()
    self.menuSettings.addMenu(self.menuEditSettings)
    self.menuSettings.addAction(self.actionExportPreferences)
    self.menuSettings.addAction(self.actionImportPreferences)
    self.menuSettings.addAction(self.actionRestoreDefaults)

    self.menuAI     = QMenu(self)
    self.menuAI.addAction(self.actionAnalyze)
    self.menuAI.addAction(self.actionLintAnalyze)
    
    self.menuHelp   = QMenu(self)
    self.menuHelp.addAction(self.actionDocumentation)
    self.menuHelp.addAction(self.actionReportProblem)
    self.menuHelp.addSeparator()
    self.menuHelp.addAction(self.actionAbout)
    self.menuHelp.addAction(self.actionUpdate)
    self.fillPackHelp()

    #3. Create custom actions per user
    #----------------------------------------------
    #Creating submenus to select dsn
    try:
        dict_dsn = pyodbc.dataSources()
    except Exception as e:
        #For example, without unixODBC on Linux; the reason is logged
        logging.warning(f'Unable to read the ODBC data sources: {type(e).__name__}: {e}')
        dict_dsn = {'None':self.i18nNes('msgs', 'msg1')}
    
    dsnGroup = QActionGroup(self)
    dsnGroup.setExclusive(True)
    inherited = self.appContext.inheritedSettings
    count = 0
    for _dsn in sorted(dict_dsn.keys()):
        count += 1
        #The name of the pack of the organization, with the DSN, which stays as its data
        action_dsn = QAction(dataSourceLabel(inherited, _dsn).replace('&', '&&'), self)
        action_dsn.setData(_dsn)
        action_dsn.setCheckable(True)
        action_dsn.setToolTip(dict_dsn.get(_dsn, ''))
        dsnGroup.addAction(action_dsn)
        action_dsn.triggered.connect(partial(self.applySelectedDSN, action_dsn))
        self.menuSelectDSN.addAction(action_dsn)
        if count % 4 == 0:
            self.menuSelectDSN.addSeparator()

    #Creating the submenus for view\font and view\profile
    list_languages = list(self.dict_languages.keys())
    
    #Creating actions for the Editor and Results fonts: only the fonts distributed with
    ##LUCK are offered, so every system shows the same fonts
    group_fontEditor = QActionGroup(self)
    group_fontEditor.setExclusive(True)
    group_fontResult = QActionGroup(self)
    group_fontResult.setExclusive(True)
    for font in self.bundledFonts:
        addFontActions(self, font, group_fontEditor, group_fontResult)
    #Creating actions for Language
    group_language = QActionGroup(self)
    group_language.setExclusive(True)
    #The one of the system, until another one is chosen
    self.systemLanguageAction = QAction(self.i18nNes('view', 'system-language'), self)
    self.systemLanguageAction.setData(followSystem)
    self.systemLanguageAction.setCheckable(True)
    group_language.addAction(self.systemLanguageAction)
    self.systemLanguageAction.triggered.connect(partial(self.applySelectedLanguage, self.systemLanguageAction))
    self.menuLanguage.addAction(self.systemLanguageAction)
    self.menuLanguage.addSeparator()
    count = 10
    for language in sorted(list_languages):
        count += 1
        accion_language = QAction(language, self)
        accion_language.setCheckable(True)
        group_language.addAction(accion_language)
        accion_language.triggered.connect(partial(self.applySelectedLanguage, accion_language))
        self.menuLanguage.addAction(accion_language)
        self.menuLanguage.addSeparator() if count % 4 == 0 else None
    #Creating actions for profiles
    fillProfileMenu(self)
    #Creating actions for assistance
    self.menuAssistant.addAction(self.actionRun)
    self.menuAssistant.addAction(self.actionRunSelected)
    self.menuAssistant.addAction(self.actionRunAll)
    self.menuAssistant.addAction(self.actionRunAbove)
    self.menuAssistant.addAction(self.actionRunBelow)
    self.menuAssistant.addSeparator()
    #Creating actions for the assistants and the templates of the user
    fillAssistantMenus(self)
    #Creating the shortcuts for these custom functions
    self.actionShowAssistant = QAction('Show assistant', self)
    self.actionShowTemplates = QAction('Show tmplts', self)
    self.centralwidget.addAction(self.actionShowAssistant)
    self.centralwidget.addAction(self.actionShowTemplates)
    self.actionShowAssistant.triggered.connect(partial(self.showMenu, 'assistant'))
    self.actionShowTemplates.triggered.connect(partial(self.showMenu, 'tmplts'))
    
    #4. Linking buttons, menus and actions
    #-----------------------------------------
    self.fm_title.bt_file.clicked.connect(partial(self.showMenu, 'file'))
    self.fm_title.bt_edit.clicked.connect(partial(self.showMenu, 'edit'))
    self.fm_title.bt_select.clicked.connect(partial(self.showMenu, 'select'))
    self.fm_title.bt_view.clicked.connect(partial(self.showMenu, 'view'))
    self.fm_title.bt_go.clicked.connect(partial(self.showMenu, 'go'))
    self.fm_title.bt_sql.clicked.connect(partial(self.showMenu, 'sql'))
    self.fm_title.bt_settings.clicked.connect(partial(self.showMenu, 'settings'))
    self.fm_title.bt_ai.clicked.connect(partial(self.showMenu, 'ai'))
    self.fm_title.bt_help.clicked.connect(partial(self.showMenu, 'help'))
    #The menus that do not fit in a narrow window are submenus of the overflow button
    self.fm_title.setOverflowMenus({'file': self.menuFile, 'edit': self.menuEdit, 'select': self.menuSelect,
                                    'view': self.menuView, 'go': self.menuGo, 'sql': self.menuSQL,
                                    'settings': self.menuSettings, 'help': self.menuHelp})

    #MenuFile Actions
    self.actionNew.triggered.connect(partial(self.newScriptTab, ''))
    self.actionReload.triggered.connect(self.reloadETL)
    self.actionOpen.triggered.connect(partial(self.openFile, True))
    self.actionOpenBlock.triggered.connect(partial(self.openBlockFiles, True))
    self.actionSave.triggered.connect(partial(self.savingChanges, '', 'save'))
    self.actionSaveAs.triggered.connect(partial(self.savingChanges, '', 'saveAs'))
    self.actionOpenP.triggered.connect(partial(self.openFileP, True))
    self.actionOpenBlockP.triggered.connect(partial(self.openBlockFilesP, True))
    self.actionSaveP.triggered.connect(partial(self.savingChangesP, '', 'save'))
    self.actionSaveAsP.triggered.connect(partial(self.savingChangesP, '', 'saveAs'))
    self.actionCloseTab.triggered.connect(self.closeCurrentTab)
    self.actionClose.triggered.connect(self.close)
    self.actionBackupChoose.triggered.connect(self.chooseSessionBackupFolder)
    self.actionBackupStop.triggered.connect(self.stopSessionBackup)
    self.actionBackupRestore.triggered.connect(self.restoreSessionBackup)
    self.menuSettings.aboutToShow.connect(self.updateSessionBackupActions)
    self.actionExportPreferences.triggered.connect(self.exportPreferences)
    self.actionImportPreferences.triggered.connect(self.importPreferences)
    self.actionRestoreDefaults.triggered.connect(self.restoreDefaultSettings)
    self.actionHighContrast.setChecked(isHighContrast(self))
    self.actionHighContrast.triggered.connect(self.changeHighContrast)
    self.actionKeepAwake.triggered.connect(self.changeKeepAwake)
    #The button of the status bar shows the state of the option (keep_awake_methods)
    self.actionKeepAwake.changed.connect(self.syncKeepAwakeButton)
    self.actionMoonChase.triggered.connect(self.changeMoonChase)
    self.actionOpenWith.triggered.connect(self.changeOpenWith)
    self.showOpenWithState()
    self.actionDefaultPack.triggered.connect(self.changeDefaultPack)
    window_methods.showDefaultPackState(self)
    #Keep computer awake and Show Luck: shown only when the policy allows them; the saved
    ##choices are applied
    self.applyKeepAwakePolicy()
    for fileName, action in self.settingsFileActions.items():
        action.triggered.connect(partial(self.openSettingsFile, fileName))

    #Edit actions
    self.actionSearch.triggered.connect(self.searchText)
    self.actionReplace.triggered.connect(self.replaceText)
    self.actionComment.triggered.connect(self.commentText)
    self.actionSuperComment.triggered.connect(self.insertSuperComment)
    self.actionUppercase.triggered.connect(self.convertKeywordsToUppercase)

    #Select actions
    self.actionSelectToNextQuery.triggered.connect(self.selectUpToNextQuery)
    self.actionSelectToPrevQuery.triggered.connect(self.selectUpToPreviousQuery)
    self.actionSelNextOcurrence.triggered.connect(self.addNextOccurrence)
    self.actionAddCursorToLinesEnd.triggered.connect(partial(self.addCursorsToLineBorders, _start=False))
    self.actionAddCursorToLinesStart.triggered.connect(partial(self.addCursorsToLineBorders, _start=True))
    self.actionAddCursorAbove.triggered.connect(partial(self.addCursorToAboveBelow, _above=True))
    self.actionAddCursorBelow.triggered.connect(partial(self.addCursorToAboveBelow, _above=False))
    
    #View
    self.actionWordWrap.triggered.connect(self.changeWordWrap)
    self.actionSizeEditor_up.triggered.connect(partial(self.changeEtlFontSize, 1))
    self.actionSizeEditor_down.triggered.connect(partial(self.changeEtlFontSize, -1))
    self.actionSizeResult_up.triggered.connect(partial(self.changeFontSizeResult, 1))
    self.actionSizeResult_down.triggered.connect(partial(self.changeFontSizeResult, -1))
    self.actionTabSpace.triggered.connect(self.changeSpacePerTab)
    self.actionResultFetch.triggered.connect(self.changeFetch)
   
    #Go
    self.actionGoStartDocument.triggered.connect(self.goToStartOfDocument)
    self.actionGoEndDocument.triggered.connect(self.goToEndOfDocument)
    self.actionGoToLineBlock.triggered.connect(self.goToLineBlock)
    self.actionPrevQuery.triggered.connect(partial(self.specialFind, ';', False))
    self.actionNextQuery.triggered.connect(partial(self.specialFind, ';', True))
    self.actionPrevBlock.triggered.connect(partial(self.specialFind, '--#-', False))
    self.actionNextBlock.triggered.connect(partial(self.specialFind, '--#-', True))
    self.actionPreviousTab.triggered.connect(self.goNextTab)
    self.actionNextTab.triggered.connect(self.goPreviousTab)

    #menuSQL actions
    self.actionConnectDSN.triggered.connect(self.connectActiveDsn)
    self.actionRun.triggered.connect(self.runShortTask)
    self.actionRunSelected.triggered.connect(self.runLongTaskSelected)
    self.actionRunAll.triggered.connect(self.runLongTask)
    self.actionRunAbove.triggered.connect(self.runLongTaskAbove)
    self.actionRunBelow.triggered.connect(self.runLongTaskBelow)
    self.actionSaveResult.triggered.connect(self.saveResult)
    self.actionSaveResultAs.triggered.connect(self.saveResultAs)
    self.actionQueryResults.triggered.connect(self.queryResultsLocally)
    self.actionQueryPlan.triggered.connect(self.showQueryPlan)
    self.actionScheduleRun.triggered.connect(self.scheduleRun)
    self.actionScheduledRuns.triggered.connect(self.showScheduledRuns)
    #The scheduled runs are shown only when the policy allows them
    self.applySchedulePolicy()
    self.actionStopRun.triggered.connect(self.stopExcWorker)
    #Abandon the running query: enabled only while a query runs
    self.actionAbandonRun.triggered.connect(self.abandonQuery)
    self.actionAbandonRun.setEnabled(False)
    self.actionRecLog.triggered.connect(self.recLog)
    
    #AI Menu Actions

    #Menu ActionsHelp
    self.actionDocumentation.triggered.connect(self.openDocumentation)
    self.actionReportProblem.triggered.connect(self.openProblemReport)
    self.actionAbout.triggered.connect(self.showAbout)
    self.actionUpdate.triggered.connect(self.startUpdate)

    #5. Checking in Menus the actions previously defined by the user
    #--------------------------------------------------------------------
    #DSN: the one of the window
    dsn = getattr(self, 'dsn', None) or self.cfg_session.index.get('prede_dsn')
    for action in self.menuSelectDSN.actions():
        action.setChecked(action.data() == dsn)
    #Language
    _, followed = sessionLanguage(self.cfg_session.index, self.dict_languages)
    for action in self.menuLanguage.actions():
        action.setChecked(action is self.systemLanguageAction if followed else action.text() == self.lgg)
    #Editor font
    font = self.cfg_session.index.get('prede_font')
    for action in self.menuFontEditor.actions():
        action.setChecked(action.text() == font['editor-font'])
    #Result font
    for action in self.menuFontResult.actions():
        action.setChecked(action.text() == font['result-font'])
    #Word Wrap
    self.actionWordWrap.setChecked(self.cfg_session.index.get('worldWrap'))
    