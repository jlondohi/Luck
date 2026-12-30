# SPDX-License-Identifier: GPL-3.0-or-later
"""
The main window of LUCK.

``MainWindow`` builds the interface from the Qt Designer files and holds the state of
the session: the tabs, the connection, the settings and the workers. Most of its methods
are functions of the modules of ``MyPackages.utils``, bound to the class at the end of
this module.
"""
#Importing native packages
import os, sys, getpass, subprocess, copy
import polars as pl
from datetime import datetime
from pathlib import Path
#Importing log packages
import logging
#Importing PyQt6 packages
from PyQt6 import uic
from PyQt6.QtWidgets import (QMainWindow, QApplication
    , QMenu, QSystemTrayIcon, QFrame, QSizePolicy)
from PyQt6.QtGui import (QAction, QIcon, QGuiApplication)
from PyQt6.QtCore import (Qt , QTimer, pyqtSignal
                          , QThread, QStringListModel)
#Importing custom classes and methods
from MyPackages.AppPaths import AppPaths
from MyPackages.AppContext import AppContext
from MyPackages.WindowFrame import WindowFrame
from MyPackages.ConnectionOptions import resolveLoginTimeout, describeLoginTimeout
from MyPackages.YamlHandler import YamlHandler
from MyPackages.SessionHandler import SessionHandler
from MyPackages.AsyncConnectionManager import AsyncConnectionManager
from MyPackages.MyTitleBar import MyTitleBar
from MyPackages.MyStatusLabel import MyStatusLabel
from MyPackages.AsyncTree import AsyncTree
from MyPackages.AsyncEditor import AsyncEditor
from MyPackages.AsyncMetadata import AsyncMetadata
from MyPackages.ScreenAwake import ScreenAwake
from MyPackages.MoonChaseController import MoonChaseController
from MyPackages.core.sqlText import textFingerprint
from MyPackages.QueryReviewOptions import resolveQueryReview
from MyPackages.core.connectionRegistry import ConnectionRegistry
from MyPackages.core.profileNames import currentProfileName
from MyPackages.core.settingPacks import readInherited
from MyPackages.core.systemLanguage import sessionLanguage, systemLanguageSetting
from MyPackages.utils import (contrast_methods, create_menus, set_shortcuts
    , dsn_mark_methods, ecosystem_methods, execute_methods, font_methods, keep_awake_methods, open_with_methods
    , pack_methods, plain_text_edit_methods, preferences_methods
    , results_table_methods, schedule_methods, settings_tab_methods, tabs_methods, window_methods)

#Session autosave: milliseconds after typing stops, and between periodic saves
autosaveDelay    = 3 * 1000
autosaveInterval = 2 * 60 * 1000
#Pause in the typing before the columns of the tables of the query are asked
completionDelay  = 1000

def restartCommand() -> list[str]:
    """
    Return the command that starts LUCK again with the options it received.

    From the source code it is the interpreter, the script and its options
    (``python Luck.py ...``). In the PyInstaller build ``sys.executable`` is LUCK itself
    and ``sys.argv[0]`` is that same executable, so only the options are added:
    passing ``sys.argv[0]`` again made the new process reject it as an unknown argument
    and end at once. The files of the command line are left out: their tabs come back
    with the session, so they would open twice.
    """
    options = [argument for argument in sys.argv[1:] if argument.startswith('-')]
    if getattr(sys, 'frozen', False):
        return [sys.executable] + options
    return [sys.executable, sys.argv[0]] + options

#===========================================
### Main (Execution in first thread)
#===========================================
class MainWindow(QMainWindow):
    """
    Main application window for the Luck SQL editor, managing tabs, themes, sessions, and database connections.

    Signals:
        firstConnectionSignal (): Emitted when the first connection is established.
        splitHChanged (int): Emitted when the horizontal splitter changes.
        splitVChanged (int): Emitted when the vertical splitter changes.
        sendTextEditor (object, str): Emitted to send the text editor and its content.
        languageChanged (): Emitted when the language changed and every text was written again.

    Attributes:
        updating_splits (bool): Flag for updating splitters.
        updating_paramsParentheses (bool): Flag for updating parameter parentheses.
        tabInfo (dict): Information about each tab.
        current_tabName (str): Name of the current tab.
        current_etlEditor (object): Reference to the current text editor.
        current_pManager (object): Reference to the current parameter manager.
        current_paramsEtl (dict): Current ETL parameters.
        current_result (object): Current result object.
        current_fetched (bool): Whether the current result is fetched.
        dict_MySearchWidget (dict): Dictionary of search widgets.
        lgg (str): Current language code.
        theme (str): Current theme name.
        internalProfile (str): Current profile name.
        dict_languages (dict): Loaded language dictionaries.
        dict_profiles (dict): Loaded profile dictionaries.
        originalProfiles (dict): The same profiles as they are in their files.
        dict_themeSheets (dict): Loaded theme CSS handlers.
        dict_styleSheets (dict): Loaded widget style sheets.
        dict_styledSheets (dict): Formatted style sheets.
        re_parameters (str): Regex for parameters.
        user (str): Current username.
        app (QApplication): Application instance.
        gui (QGuiApplication): GUI application instance.
        parentWindow (QWidget): Reference to the parent window.
        version (YamlHandler): Version configuration handler.
        cfg_app (YamlHandler): App configuration handler.
        cfg_session (YamlHandler): Session configuration handler.
        cfg_shortcut (YamlHandler): Shortcut configuration handler.
        syntaxList (YamlHandler): Syntax list handler.
        list_assist (YamlHandler): Assistant list handler.
        list_tmplts (YamlHandler): Templates list handler.
        autoCompleteList (YamlHandler): Autocomplete list handler.
        i18nNes (callable): Internationalization function.
        appContext (AppContext): Texts, paths, shortcuts, version, settings and color profiles given to the widgets that take a context.
        shc (callable): Shortcut getter.
        prepareFramework (callable): Framework preparation method.
        actualSession (SessionHandler): Session handler.
        icon, icon1, icon2, icon3 (QIcon): Application icons.
        excWorkerIcon1, excWorkerIcon2 (QIcon): Execution worker icons.
        recIcon1, recIcon2 (QIcon): Recording icons.
        baseSetterIcon, baseUnSetterIcon (QIcon): Base setter icons.
        globalTheme (str): Name of the global theme.
        num_Stab (int): Counter for editor tabs.
        cursorIsWorking (bool): Flag for cursor working state.
        textNumbersNotice (int): Columns of numbers kept as exact text in the running
            execution, told in the status bar when it ends.
        stoppingQuery (bool): A stop of the running query was requested and has not ended yet.
        retiredConnections (list): Shared connections replaced during a query, closed when it ends.
        fetch (int): Fetch limit for queries.
        windowFrame (WindowFrame): The frame of LUCK: window flags, edges and title bar.
        windowEdges (WindowEdges | None): Resize cursor and resize from the edges and corners of the
            window (None on Windows, whose native frame resizes the window).
        iconTimer (QTimer): Timer for restoring icon.
        timerDsn (QTimer): Timer for DSN reconnection.
        timerDsgs (QTimer): Timer for disguise frame off.
        animationTimer (QTimer): Timer for execution worker animation.
        animationW_state (bool): State for execution worker animation.
        timerRec (QTimer): Timer for recording animation.
        autosaveEnabled (bool): Whether the session autosave runs (after the session is restored).
        autosaveTimer (QTimer): Saves the session a few seconds after typing stops.
        autosavePeriodicTimer (QTimer): Saves the session every few minutes.
        completionWords (list): Words of the autocompletion (None before the first editor).
        completionKeys (list): The sort keys of ``completionWords``, in the same order.
        completionModel (QStringListModel): The words of the autocompletion, shared by the editors.
        completionColumns (dict): Column names known for the autocompletion, per (DSN, database, table).
        completionAsked (set): Tables whose columns were already asked for the autocompletion.
        completionTimer (QTimer): Asks the columns of the tables of the query when typing stops.
        sessionBackupWarned (bool): Whether the user was told that a backup copy of the session failed.
        animationR_state (bool): State for recording animation.
        recordingLog (bool): Flag for recording log.
        trayIcon (QSystemTrayIcon): System tray icon.
        fm_title (MyTitleBar): Custom title bar.
        clickLabelCount (int): Counter for title label clicks.

    Methods:
        __init__(self): Initializes the main window, loads settings, themes, and sets up the UI.
        restartApp(self, beforeStart=None): Closes the window (running its closing tasks) and restarts the application.
        tabChanged(self, index:int=0): Updates references and status bar when the tab changes.
        ... (many methods are dynamically bound at the end of the file)
    """

    #Paths
    #--------------------------
    baseDir        = None
    UserDataDir    = None
    paths          = None

    #LogFile
    #---------------------------
    log_file       = None
        
    #Signals
    #--------------------------
    firstConnectionSignal = pyqtSignal()
    splitHChanged  = pyqtSignal(int)
    splitVChanged  = pyqtSignal(int)
    sendTextEditor = pyqtSignal(object, str)
    #Metadata worker: (requestId, kind, dsn, query, payload), (dsn) and (the DSNs in use)
    sendMetadataRequest = pyqtSignal(int, str, str, str, object)
    openMetadataConnection = pyqtSignal(str)
    keepMetadataConnections = pyqtSignal(object)
    #A cancel request of the running query failed: (error)
    queryCancelFailed = pyqtSignal(str)
    #Result of the automatic update check, sent from its helper thread
    updateCheckFinished = pyqtSignal(object, object)
    #Text of the rows and columns of the status bar, also shown in the unlinked results
    rowsColsChanged = pyqtSignal(str)
    #A backup copy of the session failed: (folder and error), sent from its helper thread
    sessionBackupFailed = pyqtSignal(str)
    #The language changed: every text was written again in it (changeLanguage)
    languageChanged = pyqtSignal()

    #Flags
    #--------------------------
    updating_splits = False
    updating_paramsParentheses = False

    #Slots
    #--------------------------
    #Metadata of all taps
    tabInfoTemplate = {
          'text_editor'    : None #Widget reference
        , 'params_manager' : None #Widget reference
        , 'result'         : None #Widget reference
        , 'saved'          : True
        , 'savedFingerprint': textFingerprint('') #Of the saved text (sameText); None: unknown
        , 'dict_paramsEtl' : {}
        , 'origin'         : ''
        , 'origin_param'   : ''
        , 'result_data'    : {}
        , 'rType'          : 'base' #('base', 'status', 'result')
        , 'fetched'        : False
        , 'dsn'            : None #The data source of the tab: its queries run there
    }
    #Each tab gets a deep copy of the template (newTabInfo), so the dictionaries of the
    ##template are never shared between tabs. The mutable dictionaries of the
    ##window (tabInfo, current_paramsEtl, current_result, dict_MySearchWidget,
    ##dict_languages, dict_profiles, dict_themeSheets, dict_styleSheets and
    ##dict_styledSheets) are instance attributes created in __init__: as class attributes
    ##they were shared by every window of the process.

    #Reference current tab
    current_tabName   = None
    current_etlEditor = None
    current_pManager  = None
    current_fetched   = False

    #Languages, styles or themes
    lgg               = None
    theme             = None
    internalProfile   = None

    #Definitions
    #--------------------------
    re_parameters = r'\{([^\n{}]*)\}'

    #Launch a new process with the same arguments
    def restartApp(self, beforeStart=None):
        """
        Closes LUCK and starts it again with the same arguments.

        The window is closed first, so its closing tasks run (session, recorded log, connections
        and threads); nothing starts again if the user refuses to close it.

        Args:
            beforeStart (callable | None): Run after the window closed and before the new
                process starts, such as the copy of the distributed settings, which the
                closing tasks would otherwise overwrite; not run if the close is refused.
        """
        #The window is closed first so that closeEvent runs the closing tasks (session,
        ##recorded log, connections and threads); the new process starts only after
        ##the session was saved, and not at all if the close was refused
        if not self.close():
            return
        if beforeStart is not None:
            beforeStart()
        #The new process must not hand its start to this one, which is ending
        instanceServer = getattr(self, 'instanceServer', None)
        if instanceServer is not None:
            instanceServer.close()
        subprocess.Popen(restartCommand())
        QApplication.exit(0)
    
    #New entry of tabInfo
    def newTabInfo(self):
        """
        Returns the tabInfo entry of a new tab: a deep copy of tabInfoTemplate, so that
        no tab shares the dictionaries of the template or of another tab.

        Returns:
            dict: The new entry, with the keys and values of the template.
        """
        return copy.deepcopy(self.tabInfoTemplate)

    #Binding Current Tab
    def bindCurrentTab(self, tab_name=None):
        """
        Points the ``current_*`` attributes to the data of the current tab: its name, editor,
        parameter manager and values, results table, type of result and whether the results are
        partial. A settings tab only gives its editor, so that the search and the moves of the
        cursor work on it; the other attributes keep the last script tab. Another tab without
        data in ``tabInfo`` (the Ecosystem tab) gives back the editor of the last script tab.

        Args:
            tab_name (str): The script tab to bind instead of the current tab (used when the
                bound tab is closed while another tab is shown).
        """
        if tab_name is None:
            tab_name = self.tabWidget.currentWidget().objectName()
        tab_data = self.tabInfo.get(tab_name)
        if not tab_data:
            settingsData = self.settingsTabs.get(tab_name)
            scriptData = self.tabInfo.get(self.current_tabName)
            if settingsData is not None:
                self.current_etlEditor = settingsData['text_editor']
            elif scriptData is not None:
                self.current_etlEditor = scriptData['text_editor']
            return

        self.current_tabName   = tab_name
        self.current_etlEditor = tab_data['text_editor']
        self.current_pManager  = tab_data['params_manager']
        self.current_paramsEtl = tab_data['dict_paramsEtl']
        self.current_result    = tab_data['result']
        self.current_fetched   = tab_data['fetched']
      
    #Function to update current references
    def tabChanged(self, index:int=0):
        """
        Updates the window for the tab shown: its data (``bindCurrentTab``), the icons of the tabs,
        the status bar (rows and columns, whether the results are partial, tab spaces, lines
        and cursor position) and, for a script tab, the DSN of the window (``followTabDsn``).

        Args:
            index (int): Index of the tab shown (the current tab is read instead).
        """
        #Terminating process if there is no active tab
        if not self.tabWidget:
            return None

        #Default value
        tl_2 = self.profile['result-trafficlight'][1]
        
        #Binding Current Tab
        self.bindCurrentTab()
        #The actions of the scripts do not apply to a settings tab
        self.updateSettingsTabActions()
        #Updating tab icons
        self.updateTabIcons()
        
        #Modifying status bar
        #--------------------------
        #Status bar
        self.lbl_status.setText(self.i18nNes('status-bar', 'end'))
        #Fetch info
        if self.current_fetched:
            self.bt_fetch.setText(self.i18nNes('status-bar', 'fetched'))
        else:
            self.bt_fetch.setText(self.i18nNes('status-bar', 'no-fetched'))
        #Result info
        result = self.current_result
        rows, cols = result.model.ResultDF.shape if result else (0, 0)
        self.showRowsCols(rows, cols)
        #Spaces
        label = f"{self.i18nNes('status-bar', 'spaces')}: {int(self.cfg_session.index.get('tab-spaces')):,}"
        self.bt_spaces.setText(label)

        if self.current_etlEditor:
            #Total lines
            _lines = self.i18nNes('status-bar', 'lines')
            count = self.current_etlEditor.blockCount()
            self.bt_totalLines.setText(f'{_lines}: {count:,}')
            #Lines and blocks
            _line, _block = self.i18nNes('status-bar', 'line-block')
            self.bt_lineBlock.setText(
                f'{_line}: {self.current_etlEditor.textCursor().blockNumber()+1}, {_block}: {self.current_etlEditor.textCursor().columnNumber()+1}'
            )
        
        #Emphasizing the fetch
        if self.current_fetched:
            self.bt_fetch.setStyleSheet(f'QPushButton{{ background-color: {tl_2}; }}')
        else:
            self.bt_fetch.setStyleSheet(f'QPushButton{{ background-color: transparent; }}')
        #The DSN of a script tab becomes the DSN of the window
        self.followTabDsn()

    def __init__(self, baseDir, UserDataDir):
        """
        Builds the main window: settings, languages, profiles, styles, menus, tabs and workers.

        Args:
            baseDir (Path): Application folder, the one that holds ``resources``.
            UserDataDir (Path): User folder of LUCK, with ``Settings``, ``Sessions`` and ``Logs``.
        """
        super().__init__()
        #Mutable state of this window
        self.tabInfo             = {}
        #Open settings tabs by the object name of their page (settings_tab_methods)
        self.settingsTabs        = {}
        #Independent windows with copies of results
        self.resultCopyWindows   = []
        #Export threads still writing a file (startExport); closing LUCK waits for them
        self.exportWorkers       = set()
        #Second window with the results of the tabs, and the splitter of each result
        self.unlinkedWindow      = None
        self.unlinkedResults     = {}
        self.current_paramsEtl   = {}
        self.current_result      = {}
        self.dict_MySearchWidget = {}
        self.dict_languages      = {}
        self.dict_profiles       = {}
        self.dict_themeSheets    = {}
        self.dict_styleSheets    = {} #Original
        self.dict_styledSheets   = {} #Formated with styler()

        self.user = getpass.getuser()
        self.app  = QApplication.instance()
        self.gui  = QGuiApplication.instance()
        self.parentWindow = self.window()

        #Defining initial paths
        self.baseDir        = baseDir
        self.UserDataDir    = UserDataDir
        #Every distributed file is found through AppPaths
        self.paths          = AppPaths(self.baseDir)
        #The bundled fonts are registered before the interface and the styles use them,
        ##so the first start looks the same on every system
        self.bundledFonts   = font_methods.loadBundledFonts(self.paths.fontsDir)
        
        #Initial message
        logging.info(f"Main workspace window initializing")

        #Loading Settings
        #----------------
        self.version          = YamlHandler(str(self.UserDataDir / 'Settings' / 'version.yaml'))
        self.cfg_app          = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_app.yaml'))
        self.cfg_session      = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_session.yaml'))
        #The font menus offer only the bundled fonts: a font of the session that is not one
        ##of them is replaced by its default font
        if isinstance(self.cfg_session.index.get('prede_font'), dict):
            font_methods.keepOfferedFonts(self.cfg_session.index['prede_font'], self.bundledFonts)
        #Login timeout of every connection: the user's setting or the administrator's policy
        self.loginTimeout, source, problems = resolveLoginTimeout(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        logging.info(describeLoginTimeout(self.loginTimeout, source))
        #Rows kept in the query history: the user's setting or the administrator's policy
        self.historyRows, problems = execute_methods.resolveHistoryRows(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        #Review of the queries before they run: the user's settings or the administrator's policy
        self.queryReviewRules, self.queryReviewConfirm, problems = \
            resolveQueryReview(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        #Scheduled runs: allowed by the user's settings or the administrator's policy
        self.scheduleEnabled, problems = schedule_methods.resolveScheduleEnabled(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        self.scheduleMaxAttempts, problems = schedule_methods.resolveScheduleMaxAttempts(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        #Keep the computer awake: offered by the user's settings or the administrator's policy
        self.keepAwakeEnabled, problems = keep_awake_methods.resolveKeepAwakeEnabled(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        #Show Luck (Moon Chase) while the computer is kept awake: offered by the settings or the policy
        self.moonChaseEnabled, problems = keep_awake_methods.resolveMoonChaseEnabled(self.cfg_app.index)
        for problem in problems:
            logging.warning(problem)
        self.cfg_shortcut     = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_shortcut.yaml'))
        self.syntaxList       = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_syntax_list.yaml'))
        self.list_assist      = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_assistant.yaml'))
        self.list_tmplts      = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_templates.yaml'))
        self.autoCompleteList = YamlHandler(str(self.UserDataDir / 'Settings' / 'config_autocomplete_list.yaml'))

        #Adding resource path to cfg_app dictionary
        self.cfg_app.index['resourcesPath'] = str(self.paths.iconsDir).replace('\\', '/')

        #Loading language
        for filename in os.listdir(str(self.paths.i18nDir)):
            if filename.endswith('.yaml'):
                #Getting file name without extension
                key = os.path.splitext(filename)[0]
                #Reading file content
                self.dict_languages[key] = YamlHandler(str(self.paths.i18nDir / filename)).index
        
        #Loading profiles: a profile that cannot be used is skipped with a warning, and
        ##each window has its own dictionary instead of the class one
        self.originalProfiles = window_methods.loadProfiles(str(self.paths.profilesDir))
        #The ones in use: with the high contrast, their colors change (applyThemeVariables)
        self.dict_profiles = dict(self.originalProfiles)

        #Preparing language
        self.lgg, followed = sessionLanguage(self.cfg_session.index, self.dict_languages)
        if followed and (self.cfg_session.index.get('language'),
                         self.cfg_session.index.get(systemLanguageSetting)) != (self.lgg, self.lgg):
            logging.info(f'Language of the system: {self.lgg}')
            self.cfg_session.index.update({'language': self.lgg, systemLanguageSetting: self.lgg})
            self.cfg_session.save()
        i18n = YamlHandler(str(self.paths.i18nDir / f'{self.lgg}.yaml'))
        adopted = window_methods.adoptRenamedLanguageKeys(i18n.index)
        if adopted:
            logging.info(f"The language file {self.lgg} uses former keys, still read: {', '.join(adopted)}")
        self.i18nNes = i18n.getNested
        window_methods.applyQtLanguage(self)
        #Services of the application for the widgets that do not need the window
        self.appContext = AppContext(i18nNes=self.i18nNes, paths=self.paths,
                                     cfg_shortcut=self.cfg_shortcut, version=self.version,
                                     cfg_app=self.cfg_app, cfg_session=self.cfg_session,
                                     dict_profiles=self.dict_profiles, list_assist=self.list_assist,
                                     dict_styledSheets=self.dict_styledSheets,
                                     inheritedSettings=readInherited(Path(self.UserDataDir) / 'Settings'))

        #Checking the profile of the session before anything is styled with it
        sessionProfile = self.cfg_session.index.get('internal_profile')
        profileName = window_methods.chooseProfile(self.dict_profiles, sessionProfile)
        if profileName is None:
            logging.critical(f"No style profile can be used in {self.paths.profilesDir}")
            raise window_methods.NoValidProfileError(self.i18nNes('msgs', 'msg3'), self.i18nNes('msgs', 'no-profiles'))
        if profileName != sessionProfile:
            if profileName == currentProfileName(sessionProfile, self.dict_profiles):
                logging.info(f"Style profile '{sessionProfile}' is now named '{profileName}'")
            else:
                logging.warning(f"Style profile '{sessionProfile}' of the session cannot be used; using '{profileName}'")
            self.cfg_session.index['internal_profile'] = profileName
            self.cfg_session.save()
        #Preparing shurtcuts
        self.shc = self.cfg_shortcut.getNested
        self.prepareFramework()
        self.actualSession    = SessionHandler(self)
        self.icon             = QIcon(str(self.paths.appIconsDir / 'icon0.ico'))
        self.icon1            = QIcon(str(self.paths.appIconsDir / 'icon1.ico'))
        self.icon2            = QIcon(str(self.paths.appIconsDir / 'icon2.ico'))
        self.icon3            = QIcon(str(self.paths.appIconsDir / 'icon3.ico'))
        self.excWorkerIcon1   = QIcon(str(self.paths.iconsDir / 'working-1.png'))
        self.excWorkerIcon2   = QIcon(str(self.paths.iconsDir / 'working-2.png'))
        self.recIcon1         = QIcon(str(self.paths.iconsDir / 'log1.png'))
        self.recIcon2         = QIcon(str(self.paths.iconsDir / 'log2.png'))
        self.setWindowIcon(self.icon)

        #The theme chosen (the original one or the high contrast): its variables, the style
        ##sheets of the widgets, the icons that change with it and the colors of the profiles
        self.loadThemes()
        self.applyThemeVariables()
        
        #Defining variables and functions of the entire environment
        #---------------------------------------------------
        self.num_Stab = -1  #Class variable to identify editor tabs

        self.cursorIsWorking = False
        self.stoppingQuery = False
        self.textNumbersNotice = 0
        self.fetch = self.cfg_session.index.get('fetch-limit', 1000)
        
        #Setting timers
        #-------------------------------
        ##Setting the icon restore timer
        self.iconTimer = QTimer()
        self.iconTimer.setInterval(3000)
        self.iconTimer.timeout.connect(self.stopIconTimer)
        #Setting reconnection timer
        self.timerDsn = QTimer(self)
        self.timerDsn.timeout.connect(self.reconnectDsn)
        self.timerDsn.setInterval(1795*1000) #Value in milliseconds
        self.timerDsn.start()
        self.timerDsgs = QTimer(self)
        self.timerDsgs.timeout.connect(self.disguiseFrameOff)
        self.timerDsgs.setInterval(3000)
        self.timerDsgs.setSingleShot(True)
        #Setting excWorker animation timer
        self.animationTimer = QTimer(self)
        self.animationTimer.setInterval(250)
        self.animationTimer.timeout.connect(self.animationExcWorker)
        self.animationW_state = False
        #Setting Rec animation timer
        self.timerRec = QTimer(self)
        self.timerRec.setInterval(700)
        self.timerRec.timeout.connect(self.animationRec)
        self.animationR_state = False
        self.recordingLog = False
        #Session autosave: a few seconds after typing stops (restarted by the
        ##editors) and every few minutes. Enabled once the previous session is restored: a
        ##save in the middle would write it half restored and remove its results
        self.autosaveEnabled = False
        #A failed backup copy of the session is reported once per session
        self.sessionBackupWarned = False
        self.autosaveTimer = QTimer(self)
        self.autosaveTimer.setSingleShot(True)
        self.autosaveTimer.setInterval(autosaveDelay)
        self.autosaveTimer.timeout.connect(self.autosaveSession)
        self.autosavePeriodicTimer = QTimer(self)
        self.autosavePeriodicTimer.setInterval(autosaveInterval)
        self.autosavePeriodicTimer.timeout.connect(self.autosaveSession)
        #Names of the source in the autocompletion: the words of the model that the editors
        ##share (built with the first editor), the columns known per (DSN, database, table)
        ##and the tables already asked; the columns of the query are asked a moment after
        ##typing stops
        self.completionWords = None
        self.completionKeys = []
        self.completionModel = QStringListModel(self)
        self.completionColumns = {}
        self.completionAsked = set()
        #The column requests not answered yet, and whether tables were left for the next round
        self.completionInFlight = set()
        self.completionMore = False
        self.completionTimer = QTimer(self)
        self.completionTimer.setSingleShot(True)
        self.completionTimer.setInterval(completionDelay)
        self.completionTimer.timeout.connect(self.loadQueryColumns)
        #Scheduled runs of the session (schedule_methods), checked by a timer while one is left;
        ##the clock is replaced in the tests
        self.scheduledRuns = []
        self.nextScheduledRunId = 1
        self.scheduleClock = datetime.now
        self.scheduleAsking = False
        #The scheduled run that the executor is running, whose end decides a retry
        self.activeScheduledRun = None
        self.scheduleTimer = QTimer(self)
        self.scheduleTimer.setInterval(schedule_methods.scheduleCheckInterval)
        self.scheduleTimer.timeout.connect(self.checkScheduledRuns)
        #The request to keep the computer awake (keep_awake_methods), held while the option is on
        self.screenAwake = ScreenAwake()
        #The Moon Chase animation (Settings > Show Luck), shown while the computer is kept awake
        self.moonChase = MoonChaseController(self.paths.moonChaseDir, self)

        #==================================================================
        #Settings to create menu and system tray icon
        #==================================================================
        #Loading icon
        self.trayIcon = QSystemTrayIcon(self)
        self.trayIcon.setIcon(self.icon)
        #Creating system tray menu
        trayMenu = QMenu()
        #Adding actions to menu
        stopExec   = QAction(self.i18nNes('sql', 'stop-run'), self)
        #Abandon the running query: enabled only while a query runs
        self.trayAbandonAction = QAction(self.i18nNes('sql', 'abandon-run'), self)
        self.trayAbandonAction.setEnabled(False)
        quitAction = QAction(self.i18nNes('file', 'close'), self)
        trayMenu.addAction(stopExec)
        trayMenu.addAction(self.trayAbandonAction)
        trayMenu.addAction(quitAction)
        ##Connect actions to corresponding methods
        stopExec.triggered.connect(self.stopExcWorker)
        self.trayAbandonAction.triggered.connect(self.abandonQuery)
        quitAction.triggered.connect(self.close)
        ##Set menu to system tray icon
        self.trayIcon.setContextMenu(trayMenu)
        ##Show icon in system tray, only on desktops that have one: on others
        ##(GNOME without an extension, WSLg) showing it only produces a D-Bus error. The
        ##icon object is kept, so the status updates and the close work the same way, and
        ##the execution status is still shown in the window icon
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.trayIcon.show()
        else:
            logging.info('The desktop has no system tray: the tray icon and its menu are not shown')

        #=================
        #Loading interface
        #=================
        #Loading GUI template
        uic.loadUi(str(self.paths.uiDir / 'MainWindow.ui'), self)
        #The messages of the status bar take its free width and scroll when they do not fit
        self.lbl_status = MyStatusLabel.replacing(self.lbl_status)
        statusLayout = self.lbl_status.parentWidget().layout()
        spacer = statusLayout.itemAt(statusLayout.indexOf(self.lbl_status) + 1).spacerItem()
        if spacer is not None:
            spacer.changeSize(0, 0, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
            statusLayout.invalidate()
        #Loading user default style
        self.internalProfile = self.cfg_session.index.get('internal_profile')
        self.profile         = self.dict_profiles[self.internalProfile]
        self.styler(self.internalProfile)

        #Overriding internal general style (From users)
        self.tabWidget.setStyleSheet( self.dict_styledSheets['QTabWidget'] )
        self.tabWidget.setElideMode(Qt.TextElideMode.ElideMiddle)
        #Indicating the version
        version = 'V' + str(self.version.index.get('version')) + ' '*2
        self.lbl_version.setText(version)
        
        self.initWindow()
        #Opening GUI without the windows title bar: the frame of LUCK (flags and edges); the
        ##edges and corners resize the window, and the geometry is kept after a resize
        self.windowFrame = WindowFrame(self, onResizeFinished=self.rememberGeometry)
        self.windowEdges = self.windowFrame.edges
        self.setWindowOpacity(1)

        #----------------------------
        #Second thread connections
        #----------------------------
        #connection with excute worker
        #Each script tab runs its queries on its own DSN; the tabs on the same DSN share its
        ##connection, kept in the registry. The DSN of the window is the one of the tab shown,
        ##and the shared connection (self.conn) is its connection: used only by AsyncExecute
        ##(second thread). Other threads open their own connection: AsyncTree and AsyncMetadata.
        self.dsn = self.cfg_session.index.get('prede_dsn')
        self.connections = ConnectionRegistry()
        self.conn = None
        #Shared connections replaced during a query, closed when it ends
        self.retiredConnections = []
        #DSNs waiting for the connection thread, connected one after another
        self.connectionQueue = []
        #The connections start once the tabs of the session are restored
        self.connectionsStarted = False
        #The last DSN written to the log being recorded
        self.loggedDsn = None
        #Abandoned queries still running, with the connections to close when they end
        self.abandonedExecutions = []
        #Places of the queries of the status tables in their editors
        self.queryAnchors = {}
        self.asyncExecute = self.newAsyncExecute()
        self.queryCancelFailed.connect(self.showQueryCancelFailed)
        self.updateCheckFinished.connect(self.endAutomaticUpdateCheck)
        self.sessionBackupFailed.connect(self.reportSessionBackupFailure)
    
        #Connection with data source
        self.asyncConnMan = AsyncConnectionManager(self)
        self.asyncConnMan.conManWorking.connect(self.connectingDSN)
        self.asyncConnMan.conManFinished.connect(self.connectedDSN)
        self.asyncConnMan.conManError.connect(self.reportLog)
        self.asyncConnMan.finished.connect(self.startPendingConnection)
        self.firstConnectionSignal.connect(self.downloadTree)
        
        #Connecting with tree updater
        self.asyncTree = AsyncTree(self)
        self.asyncTree.asyncTreeFinished.connect(self.endAsyncTree)
        #The trees of the other DSNs wait for the end of the thread
        self.treeQueue = []
        self.asyncTree.finished.connect(self.startNextTree)
        
        #Connection with analyzer


        #Second thread for editor
        #---------------------------
        self.editorThread = QThread()
        self.asyncEditor = AsyncEditor(self)
        self.asyncEditor.moveToThread(self.editorThread)
        #Text being processed (editor, text) and latest waiting text of each editor,
        ##kept on the interface thread
        self.parenthesisInFlight = None
        self.pendingParentheses = {}

        #Connections
        self.sendTextEditor.connect(self.asyncEditor.processTextEditor)
        self.asyncEditor.finished.connect(self.paintParentheses)
        self.editorThread.start()

        #Second thread for metadata queries
        #---------------------------------------------
        #DESCRIBE and SHOW TABLES of the interface, with their own connection
        self.metadataThread = QThread()
        self.asyncMetadata = AsyncMetadata()
        self.asyncMetadata.loginTimeout = self.loginTimeout
        self.asyncMetadata.moveToThread(self.metadataThread)
        self.metadataRequestId = 0
        self.metadataCallbacks = {}
        #The requests waiting to be sent, and the one the worker runs (requestMetadata)
        self.metadataQueue = []
        self.metadataInFlight = None
        self.metadataDsn = None
        #Connections
        self.sendMetadataRequest.connect(self.asyncMetadata.runRequest)
        self.openMetadataConnection.connect(self.asyncMetadata.openConnection)
        self.keepMetadataConnections.connect(self.asyncMetadata.keepConnections)
        self.asyncMetadata.finished.connect(self.endMetadataRequest)
        self.metadataThread.start()

        #==================================================
        #Setting up my new title bar
        #==================================================
        #Replacing title bar
        original_fm = self.findChild(QFrame, 'fm_title')
        self.fm_title = MyTitleBar(self.appContext, self, menus=True)
        self.windowFrame.attachTitleBar(self.fm_title)
        self.fm_title.setObjectName('fm_title')
        #The buttons of the bar ask; the window answers with its functions
        self.fm_title.downloadsRequested.connect(self.openDownloadsFolder)
        self.fm_title.baseSetterRequested.connect(self.baseSetter)
        self.fm_title.lighterRequested.connect(self.lightenFrame)
        self.fm_title.darkerRequested.connect(self.darkenFrame)
        self.fm_title.exportRequested.connect(self.copyResultsToWindow)
        self.fm_title.panelizeRequested.connect(self.panelizeFrame)
        self.fm_title.expandRequested.connect(self.expandFrame)
        self.fm_title.unlinkRequested.connect(self.unlinkResults)
        layout = original_fm.parentWidget().layout()
        layout.replaceWidget(original_fm, self.fm_title)      
        original_fm.deleteLater()
        #Creating menus and submenus
        self.createPMenu()
        #Setting shortcuts
        self.setShortcuts()


        self.clickLabelCount = 0
        self.fm_title.lbl_title.mousePressEvent = self.labelTitleClicked

        #==================================================
        #Setting up my status bar
        #==================================================
        #Setting the various tooltips of the status bar
        #Connect and reconnect
        self.bt_connect.setToolTip(self.i18nNes('tooltips', 'sb1'))
        #The data source of the tab shown, with the square of its color (dsn_mark_methods)
        self.createDsnButton()
        self.bt_working.setToolTip(self.i18nNes('tooltips', 'sb2'))
        self.bt_log.setToolTip(self.i18nNes('tooltips', 'sb3'))
        self.lbl_status.setToolTip(self.i18nNes('tooltips', 'sb5'))
        self.bt_totalLines.setToolTip(self.i18nNes('tooltips', 'sb6'))
        self.bt_lineBlock.setToolTip(self.i18nNes('tooltips', 'sb7'))
        self.bt_spaces.setToolTip(self.i18nNes('tooltips', 'sb8'))
        self.bt_rowsCols.setToolTip(self.i18nNes('tooltips', 'sb9'))
        self.bt_fetch.setToolTip(self.i18nNes('tooltips', 'sb10'))
        self.lbl_version.setToolTip(self.i18nNes('tooltips', 'sb11'))
        
        #=================================
        #Setting Qtabwidget
        #=================================
        #Setting Drops
        self.tabWidget.setAcceptDrops(True)
        self.tabWidget.dragEnterEvent = self.dragEnterEvent
        self.tabWidget.dropEvent = self.dropEvent

        #-----------------------------------
        #Various connections and definitions
        #-----------------------------------
        #Connection to close the tab
        self.tabWidget.tabCloseRequested.connect(self.closeTab)
        self.tabWidget.currentChanged.connect(self.tabChanged)
        #Bottons
        self.bt_connect.clicked.connect(self.connectActiveDsn)
        self.bt_working.clicked.connect(self.stopExcWorker)
        self.bt_log.clicked.connect(self.recLog)
        self.bt_keepAwake.clicked.connect(self.clickKeepAwakeButton)
        self.bt_lineBlock.clicked.connect(self.goToLineBlock)
        self.bt_spaces.clicked.connect(self.changeSpacePerTab)
        self.bt_fetch.clicked.connect(self.changeFetch)

        #Applying general styles
        self.setStyleSheet( self.dict_themeSheets[self.globalTheme].rendered )       
        
        #-----------------------------------------------------------
        # Trying to restore the previous session or create a new one
        #-----------------------------------------------------------
        #Adding the ecosystem tab
        self.ecosystemTab()
        lag = self.tabWidget.count()
        #Adding previous session
        if self.actualSession.sessionExists:
            #Creating all tabs from the previous session without info yet
            for key in self.actualSession.session.keys():
                #Omitting the 'version' key
                if key == 'version':
                    continue
                #Creating tab
                self.newScriptTab()
                
            #Loading information to the tab
            ##Moving in each of the created tabs
            for count, widgetName in enumerate(self.tabInfo.keys()):
                tab_data = self.tabInfo[widgetName]
                session_data = self.actualSession.session.get(count)
        
                ##Moving inside each key of its corresponding tabdata
                for key in tab_data.keys():
                    #Exceptions because they are references to current widgets
                    #1. They are references to widgets or redundants.
                    if key in ('params_manager'):
                        None
                    
                    #2. Loading the text in the editor reference
                    elif key == 'text_editor':
                        tab_data[key].setPlainText(session_data[key])
                    
                    #3. Loading results into memory
                    elif key == 'result':
                        _result = pl.DataFrame(session_data['result_data'])
                        _rType  = session_data['rType']
                        tab_data[key].loadData(_result, _rType)

                    #4. Loading parameters to the visual
                    elif key == 'dict_paramsEtl':
                        tab_data[key] = session_data[key]
                        self.updatePManager((tab_data['params_manager'], session_data['dict_paramsEtl']))
                        
                    #5. Loading all data that shares the same key and does not need special treatment
                    else:
                        #Restore all other values
                        tab_data[key] = session_data[key]
                        
                #A session of an earlier version: its tabs run on the default DSN
                if not tab_data['dsn']:
                    tab_data['dsn'] = self.cfg_session.index.get('prede_dsn')
                #A session of an earlier version: the text of a saved tab is its saved text
                if tab_data['savedFingerprint'] is None and tab_data['saved']:
                    tab_data['savedFingerprint'] = textFingerprint(tab_data['text_editor'].toPlainText())
                #Updating current references
                self.bindCurrentTab()

                #Updating tab toolTips
                self.updateTabTooltips()
                #Updating tab icons
                self.updateTabIcons()

                #Updating the parameter manager
                # self.updatePManager()
                #Change the tab name if applicable
                origin = tab_data['origin']
                if origin:
                    name = origin.rsplit('/', 1)[-1]
                    self.tabWidget.setTabText(count + lag, name)
                  
            #If the size is 1 then there are no tabs, only the version info
            if len(self.actualSession.session.keys()) == 1:
                self.newScriptTab()
        else:
            self.newScriptTab()
        
        #The previous session is restored: the autosave can start
        self.startAutosave()

        #Restoring last state of Basetter
        if self.cfg_session.index.get('baseSetter', False):
            self.baseSetter(None)
        
        #---------------------------------
        #Showing window to the world
        #---------------------------------
        #Open window
        self.show()
        self.tabChanged()
        logging.info(f"Main workspace window initialized successfully.")
        #Starting the connections of the DSNs of the tabs
        self.startConnections()

#==================================================================
#Binding related functions to the main window
#==================================================================
MainWindow.createCustomCloseButton = window_methods.createCustomCloseButton
MainWindow.updateTabTooltips = window_methods.updateTabTooltips
MainWindow.updateTabIcons = window_methods.updateTabIcons
MainWindow.onTabCloseClicked = window_methods.onTabCloseClicked

MainWindow.buildTabTooltip = window_methods.buildTabTooltip
MainWindow.applySelectedLanguage = window_methods.applySelectedLanguage
MainWindow.changeLanguage = window_methods.changeLanguage
MainWindow.styler = window_methods.styler
MainWindow.captureProfileFormat = window_methods.captureProfileFormat
MainWindow.changeDefaultPack = window_methods.changeDefaultPack
MainWindow.fillProfileMenu = create_menus.fillProfileMenu
MainWindow.fillPackMenu = pack_methods.fillPackMenu
MainWindow.fillPackHelp = pack_methods.fillPackHelp
MainWindow.showPackContact = pack_methods.showPackContact
MainWindow.openPackLink = pack_methods.openPackLink
MainWindow.usePack = pack_methods.usePack
MainWindow.importPack = pack_methods.importPack
MainWindow.removeImportedPack = pack_methods.removeImportedPack
MainWindow.exportPreferences = preferences_methods.exportPreferences
MainWindow.importPreferences = preferences_methods.importPreferences
MainWindow.applyProfileFormat = window_methods.applyProfileFormat

MainWindow.updateTrayIcon = window_methods.updateTrayIcon
MainWindow.stopIconTimer = window_methods.stopIconTimer
MainWindow.dropEventParam = window_methods.dropEventParam

MainWindow.dragEnterEvent = window_methods.dragEnterEvent
MainWindow.editorDragMoveEvent = window_methods.dragMoveEvent
MainWindow.dropEvent = window_methods.dropEvent
MainWindow.mouseReleaseEvent = window_methods.mouseReleaseEvent
MainWindow.rememberGeometry = window_methods.rememberGeometry
MainWindow.closeEvent = window_methods.closeEvent
MainWindow.startAutosave = window_methods.startAutosave
MainWindow.stopAutosave = window_methods.stopAutosave
MainWindow.autosaveSession = window_methods.autosaveSession
MainWindow.autosaveOnStateChange = window_methods.autosaveOnStateChange
MainWindow.chooseSessionBackupFolder = window_methods.chooseSessionBackupFolder
MainWindow.stopSessionBackup = window_methods.stopSessionBackup
MainWindow.restoreSessionBackup = window_methods.restoreSessionBackup
MainWindow.updateSessionBackupActions = window_methods.updateSessionBackupActions
MainWindow.reportSessionBackupFailure = window_methods.reportSessionBackupFailure
MainWindow.askCloseWithRunningQuery = window_methods.askCloseWithRunningQuery
MainWindow.restoreDefaultSettings = window_methods.restoreDefaultSettings

MainWindow.prepareFramework = window_methods.prepareFramework
MainWindow.prepareUrlsDrop = window_methods.prepareUrlsDrop
MainWindow.initWindow = window_methods.initWindow
MainWindow.syncSplitterH = window_methods.syncSplitterH
MainWindow.syncSplitterV = window_methods.syncSplitterV
MainWindow.saveEcoSplittersSizes = window_methods.saveEcoSplittersSizes
MainWindow.panelizeFrame = window_methods.panelizeFrame
MainWindow.expandFrame = window_methods.expandFrame
MainWindow.darkenFrame = window_methods.darkenFrame
MainWindow.baseSetter = window_methods.baseSetter
MainWindow.disguiseFrame = window_methods.disguiseFrame
MainWindow.disguiseFrameOff = window_methods.disguiseFrameOff
MainWindow.lightenFrame = window_methods.lightenFrame
MainWindow.openDownloadsFolder = window_methods.openDownloadsFolder

MainWindow.showMenu = window_methods.showMenu
MainWindow.openFile = window_methods.openFile
MainWindow.openFileP = window_methods.openFileP
MainWindow.openBlockFiles = window_methods.openBlockFiles
MainWindow.openBlockFilesP = window_methods.openBlockFilesP
MainWindow.reloadETL = window_methods.reloadETL
MainWindow.saveFileAs = window_methods.saveFileAs
MainWindow.saveFilePAs = window_methods.saveFilePAs
MainWindow.loadThemes = contrast_methods.loadThemes
MainWindow.applyThemeVariables = contrast_methods.applyThemeVariables
MainWindow.changeHighContrast = contrast_methods.changeHighContrast
MainWindow.showAbout = window_methods.showAbout
MainWindow.copyResultsToWindow = window_methods.copyResultsToWindow
MainWindow.profileResults = window_methods.profileResults
MainWindow.openReceivedFiles = window_methods.openReceivedFiles
MainWindow.informCompare = window_methods.informCompare
MainWindow.comparableResults = window_methods.comparableResults
MainWindow.compareResults = window_methods.compareResults
MainWindow.informLocalSql = window_methods.informLocalSql
MainWindow.queryResultsLocally = window_methods.queryResultsLocally
MainWindow.informQueryPlan = window_methods.informQueryPlan
MainWindow.showQueryPlan = window_methods.showQueryPlan
MainWindow.endQueryPlan = window_methods.endQueryPlan
MainWindow.resultTables = window_methods.resultTables
MainWindow.unlinkResults = window_methods.unlinkResults
MainWindow.syncUnlinkedWindow = window_methods.syncUnlinkedWindow
MainWindow.relinkResults = window_methods.relinkResults
MainWindow.startUpdate = window_methods.startUpdate
MainWindow.openDocumentation = window_methods.openDocumentation
MainWindow.openProblemReport = window_methods.openProblemReport
MainWindow.startAutomaticUpdateCheck = window_methods.startAutomaticUpdateCheck
MainWindow.endAutomaticUpdateCheck = window_methods.endAutomaticUpdateCheck
MainWindow.labelTitleClicked = window_methods.labelTitleClicked
MainWindow.createPMenu = create_menus.createPMenu
MainWindow.setShortcuts = set_shortcuts.setShortcuts

#==================================================================
#Binding functions related to the database structure
#==================================================================
MainWindow.downloadTree = ecosystem_methods.downloadTree
MainWindow.ecosystemTab = ecosystem_methods.ecosystemTab
MainWindow.endAsyncTree = ecosystem_methods.endAsyncTree
MainWindow.useDsnTree = ecosystem_methods.useDsnTree
MainWindow.showDsnTrees = ecosystem_methods.showDsnTrees
MainWindow.dsnColor = dsn_mark_methods.dsnColor
MainWindow.dsnIcon = dsn_mark_methods.dsnIcon
MainWindow.createDsnButton = dsn_mark_methods.createDsnButton
MainWindow.showDsnName = dsn_mark_methods.showDsnName
MainWindow.openDsnMenu = dsn_mark_methods.openDsnMenu
MainWindow.showDsnMarks = dsn_mark_methods.showDsnMarks
MainWindow.startNextTree = ecosystem_methods.startNextTree
MainWindow.saveUpdatedTree = ecosystem_methods.saveUpdatedTree

#==================================================================
#Binding functions related to tabs in general
#==================================================================
MainWindow.closeTab = tabs_methods.closeTab
MainWindow.closeCurrentTab = tabs_methods.closeCurrentTab
MainWindow.unsavedChanges = tabs_methods.unsavedChanges
MainWindow.showDialogSavingChanges = tabs_methods.showDialogSavingChanges
MainWindow.savingChanges = tabs_methods.savingChanges
MainWindow.savingChangesP = tabs_methods.savingChangesP
MainWindow.goPreviousTab = tabs_methods.goPreviousTab
MainWindow.goNextTab = tabs_methods.goNextTab
MainWindow.isSettingsTab = settings_tab_methods.isSettingsTab
MainWindow.isSettingsTabShown = settings_tab_methods.isSettingsTabShown
MainWindow.updateSettingsTabActions = settings_tab_methods.updateSettingsTabActions
MainWindow.distributedSettingsFile = settings_tab_methods.distributedSettingsFile
MainWindow.userSettingsFile = settings_tab_methods.userSettingsFile
MainWindow.openSettingsFile = settings_tab_methods.openSettingsFile
MainWindow.markSettingsUnsaved = settings_tab_methods.markSettingsUnsaved
MainWindow.requiredSettingsKeys = settings_tab_methods.requiredSettingsKeys
MainWindow.showSettingsProblems = settings_tab_methods.showSettingsProblems
MainWindow.saveSettingsTab = settings_tab_methods.saveSettingsTab
MainWindow.applySettingsFile = settings_tab_methods.applySettingsFile
MainWindow.restoreSettingsFile = settings_tab_methods.restoreSettingsFile
MainWindow.closeSettingsTab = settings_tab_methods.closeSettingsTab
MainWindow.confirmSettingsTabsClose = settings_tab_methods.confirmSettingsTabsClose

#==================================================================
#Binding functions related to the Scripts tabs (Editor and Param)
#==================================================================
MainWindow.newScriptTab = plain_text_edit_methods.newScriptTab
MainWindow.addParmScriptTab = plain_text_edit_methods.addParmScriptTab
MainWindow.addParamToManager = plain_text_edit_methods.addParamToManager
MainWindow.applyFontSize = plain_text_edit_methods.applyFontSize
MainWindow.applyEditorFont = plain_text_edit_methods.applyEditorFont
MainWindow.changeEtlFontSize = plain_text_edit_methods.changeEtlFontSize
MainWindow.changeSpacePerTab = plain_text_edit_methods.changeSpacePerTab
MainWindow.goToLineBlock = plain_text_edit_methods.goToLineBlock
MainWindow.findSpecialEntries = plain_text_edit_methods.findSpecialEntries
MainWindow.paintParentheses = plain_text_edit_methods.paintParentheses
MainWindow.paramSearcher = plain_text_edit_methods.paramSearcher
MainWindow.markEditorUnsaved = plain_text_edit_methods.markEditorUnsaved
MainWindow.checkEditorSaved = plain_text_edit_methods.checkEditorSaved
MainWindow.paramDefiner = plain_text_edit_methods.paramDefiner
MainWindow.updatePManager = plain_text_edit_methods.updatePManager
MainWindow.applyManagerParams = plain_text_edit_methods.applyManagerParams
MainWindow.findSearched = plain_text_edit_methods.findSearched
MainWindow.replaceOne = plain_text_edit_methods.replaceOne
MainWindow.replaceAll = plain_text_edit_methods.replaceAll
MainWindow.searchText = plain_text_edit_methods.searchText
MainWindow.moveMySearchWidget = plain_text_edit_methods.moveMySearchWidget
MainWindow.closeMySearchWidget = plain_text_edit_methods.closeMySearchWidget
MainWindow.replaceText = plain_text_edit_methods.replaceText
MainWindow.commentText = plain_text_edit_methods.commentText
MainWindow.insertSuperComment = plain_text_edit_methods.insertSuperComment
MainWindow.convertKeywordsToUppercase = plain_text_edit_methods.convertKeywordsToUppercase
MainWindow.specialFind = plain_text_edit_methods.specialFind
MainWindow.selectUpToPreviousQuery = plain_text_edit_methods.selectUpToPreviousQuery
MainWindow.selectUpToNextQuery = plain_text_edit_methods.selectUpToNextQuery
MainWindow.goToStartOfDocument = plain_text_edit_methods.goToStartOfDocument
MainWindow.goToEndOfDocument = plain_text_edit_methods.goToEndOfDocument
MainWindow.addNextOccurrence = plain_text_edit_methods.addNextOccurrence
MainWindow.addCursorsToLineBorders = plain_text_edit_methods.addCursorsToLineBorders
MainWindow.addCursorToAboveBelow = plain_text_edit_methods.addCursorToAboveBelow
MainWindow.buildCompletionWords = plain_text_edit_methods.buildCompletionWords
MainWindow.openCompletionLists = plain_text_edit_methods.openCompletionLists
MainWindow.selectCompletionAgain = plain_text_edit_methods.selectCompletionAgain
MainWindow.refreshCompletionWords = plain_text_edit_methods.refreshCompletionWords
MainWindow.rememberCompletionColumns = plain_text_edit_methods.rememberCompletionColumns
MainWindow.loadQueryColumns = plain_text_edit_methods.loadQueryColumns
MainWindow.endQueryColumns = plain_text_edit_methods.endQueryColumns
MainWindow.qualifiedNames = plain_text_edit_methods.qualifiedNames

#==================================================================
#Binding related functions to results tabs
#==================================================================
MainWindow.applyFontResult = results_table_methods.applyFontResult
MainWindow.changeFontSizeResult = results_table_methods.changeFontSizeResult
MainWindow.changeFetch = results_table_methods.changeFetch
MainWindow.createResultTable = results_table_methods.createResultTable
MainWindow.showRowsCols = results_table_methods.showRowsCols
MainWindow.showStatusMenu = results_table_methods.showStatusMenu
MainWindow.runStatusAction = results_table_methods.runStatusAction

#==================================================================   
#Linking functions focused on the execution of one or several queries
#==================================================================
MainWindow.getFullUsername = execute_methods.getFullUsername
MainWindow.applySelectedDSN = execute_methods.applySelectedDSN
MainWindow.connectingDSN = execute_methods.connectingDSN
MainWindow.connectedDSN = execute_methods.connectedDSN
MainWindow.startPendingConnection = execute_methods.startPendingConnection
MainWindow.reconnectDsn = execute_methods.reconnectDsn
MainWindow.connectActiveDsn = execute_methods.connectActiveDsn
MainWindow.startConnections = execute_methods.startConnections
MainWindow.followTabDsn = execute_methods.followTabDsn
MainWindow.retireConnection = execute_methods.retireConnection
MainWindow.closeRetiredConnections = execute_methods.closeRetiredConnections
MainWindow.endAsyncExecute = execute_methods.endAsyncExecute

MainWindow.changeWordWrap = execute_methods.changeWordWrap
MainWindow.verifyConn = execute_methods.verifyConn
MainWindow.animationExcWorker = execute_methods.animationExcWorker
MainWindow.animationRec = execute_methods.animationRec
MainWindow.cleanQ = execute_methods.cleanQ
MainWindow.verifyFilterParams = execute_methods.verifyFilterParams
MainWindow.identifyQuery = execute_methods.identifyQuery
MainWindow.identifyTable = execute_methods.identifyTable
MainWindow.runShortTask = execute_methods.runShortTask
MainWindow.runLongTask = execute_methods.runLongTask
MainWindow.runLongTaskSelected = execute_methods.runLongTaskSelected
MainWindow.runLongTaskAbove = execute_methods.runLongTaskAbove
MainWindow.runLongTaskBelow = execute_methods.runLongTaskBelow
MainWindow.runQueries = execute_methods.runQueries
MainWindow.prepareTasks = execute_methods.prepareTasks
MainWindow.startTasks = execute_methods.startTasks
MainWindow.applyKeepAwakePolicy = keep_awake_methods.applyKeepAwakePolicy
MainWindow.changeKeepAwake = keep_awake_methods.changeKeepAwake
MainWindow.showOpenWithState = open_with_methods.showOpenWithState
MainWindow.changeOpenWith = open_with_methods.changeOpenWith
MainWindow.syncKeepAwakeButton = keep_awake_methods.syncKeepAwakeButton
MainWindow.clickKeepAwakeButton = keep_awake_methods.clickKeepAwakeButton
MainWindow.releaseKeepAwake = keep_awake_methods.releaseKeepAwake
MainWindow.changeMoonChase = keep_awake_methods.changeMoonChase
MainWindow.applySchedulePolicy = schedule_methods.applySchedulePolicy
MainWindow.askScheduleRun = schedule_methods.askScheduleRun
MainWindow.scheduledQueries = schedule_methods.scheduledQueries
MainWindow.scheduleRun = schedule_methods.scheduleRun
MainWindow.checkScheduledRuns = schedule_methods.checkScheduledRuns
MainWindow.askMissedRun = schedule_methods.askMissedRun
MainWindow.startScheduledRun = schedule_methods.startScheduledRun
MainWindow.scheduledRunEnded = schedule_methods.scheduledRunEnded
MainWindow.logScheduledStatement = schedule_methods.logScheduledStatement
MainWindow.cancelScheduledRun = schedule_methods.cancelScheduledRun
MainWindow.showScheduledRuns = schedule_methods.showScheduledRuns
MainWindow.confirmScheduledRunsTab = schedule_methods.confirmScheduledRunsTab
MainWindow.confirmScheduledRunsClose = schedule_methods.confirmScheduledRunsClose
MainWindow.closeScheduledRunLogs = schedule_methods.closeScheduledRunLogs
MainWindow.startAsyncExecute = execute_methods.startAsyncExecute
MainWindow.anchorQueries = execute_methods.anchorQueries
MainWindow.pruneQueryAnchors = execute_methods.pruneQueryAnchors
MainWindow.resultTabName = execute_methods.resultTabName
MainWindow.statusTasks = execute_methods.statusTasks
MainWindow.runnableStatusRows = execute_methods.runnableStatusRows
MainWindow.rerunStatusRows = execute_methods.rerunStatusRows
MainWindow.queryAnchor = execute_methods.queryAnchor
MainWindow.goToQuery = execute_methods.goToQuery
MainWindow.statusMenu = execute_methods.statusMenu
MainWindow.stopExcWorker = execute_methods.stopExcWorker
MainWindow.newAsyncExecute = execute_methods.newAsyncExecute
MainWindow.fromExecutor = execute_methods.fromExecutor
MainWindow.setTabFetched = execute_methods.setTabFetched
MainWindow.setTabTextNumbers = execute_methods.setTabTextNumbers
MainWindow.setAbandonEnabled = execute_methods.setAbandonEnabled
MainWindow.abandonQuery = execute_methods.abandonQuery
MainWindow.endAbandonedQueries = execute_methods.endAbandonedQueries
MainWindow.showQueryCancelFailed = execute_methods.showQueryCancelFailed
MainWindow.runAssist = execute_methods.runAssist
MainWindow.finishAssist = execute_methods.finishAssist
MainWindow.requestMetadata = execute_methods.requestMetadata
MainWindow.endMetadataRequest = execute_methods.endMetadataRequest
MainWindow.runTemplate = execute_methods.runTemplate
MainWindow.processHistory = execute_methods.processHistory
MainWindow.showHistory = execute_methods.showHistory
MainWindow.normalizeHistory = execute_methods.normalizeHistory
MainWindow.historyForDisplay = execute_methods.historyForDisplay
MainWindow.saveResult = execute_methods.saveResult
MainWindow.saveResultAs = execute_methods.saveResultAs
MainWindow.reportData = execute_methods.reportData
MainWindow.reportLog = execute_methods.reportLog
MainWindow.toFile = execute_methods.toFile
MainWindow.toFile_save = execute_methods.toFile_save
MainWindow.toFile_excelError = execute_methods.toFile_excelError
MainWindow.toFile_defaultSave = execute_methods.toFile_defaultSave
MainWindow.startExport = execute_methods.startExport
MainWindow.finishExport = execute_methods.finishExport
MainWindow.recLog = execute_methods.recLog

#================================================
#Linking AI-focused features
#================================================
