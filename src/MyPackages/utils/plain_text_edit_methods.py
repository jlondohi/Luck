# SPDX-License-Identifier: GPL-3.0-or-later
"""
The editor functions of the main window: script tabs, font and tab size, parameters,
find and replace, comments, moving between queries and several cursors. Its functions
are bound to ``MainWindow`` as methods, so they take the window as ``self``.
"""
#Importing native packages
import re, os, json, logging
from functools import partial

#Importing PyQt6 packages
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QSplitter
    , QLabel, QLineEdit, QHBoxLayout, QScrollArea, QInputDialog, QTabBar, QMessageBox)
from PyQt6.QtCore import Qt
from PyQt6 import sip
from PyQt6.QtGui import (QFont, QTextDocument, QTextCursor, QFontMetrics)
#Importing custom classes and methods
from MyPackages.MySearchWidget import MySearchWidget
from MyPackages.MyPlainTextEdit import MyPlainTextEdit
from MyPackages.MyParamsManager import MyParamsManager, MyFlowLayout
from MyPackages.AsyncEditor import ParenthesisBlockData
from MyPackages.utils.execute_methods import activeDsn, sqlSeparatorPositions
from MyPackages.utils.file_methods import readParameterFile, readScript
from MyPackages.utils.window_methods import showOpenError
from MyPackages.core.sqlText import indexFromUtf16, sameText, textFingerprint, utf16Positions
from MyPackages.core.typedParameters import parameterSpec
from MyPackages.core.completionNames import (resolveQualifier,
    completionWords, insertCompletionWords, treeNames, columnNames,
    referencedTables, sortKey)

#The parameters declared in a script: -- PARAMS: {"{name}": "value", ...}. A value ends at the quote
##followed by another name or by the closing brace. The groups do not try other divisions of the text
##((?>...) and ++): without the closing brace, their number doubles with each parameter
parameterName = r'\{[^}]+\}"\s*:\s*"'
scriptParameters = re.compile(
    r'--\s*PARAMS?\s*:\s*(\{\s*"(?>' + parameterName + r'.*?"\s*+(?:,\s*+)?(?="?' + parameterName + r'|\})"?)++\})',
    re.IGNORECASE | re.DOTALL)

#==================================================================
#Creating functions related to the Scripts tabs (Editor and Param)
#==================================================================
#Function that creates a new tab in the window
def newScriptTab(self, origin = '', *args):
    """
    Opens a new script tab, with its editor, parameter bar and results table, and shows it.

    With `origin`, the script of that file is loaded and the tab takes its name. Its parameters
    come from the companion file (the same name with a final ``p``, such as ``query.sqlp``)
    or, without one, from the last ``-- PARAMS: {...}`` comment of the script; comment
    parameters that are not valid JSON are ignored and logged. The tab gets a stable key
    (``scriptTab<n>``) in ``tabInfo``.

    The files are read before the tab is created: a script that cannot be read (it does not
    exist, or is not UTF-8) opens no tab, and a companion file that cannot be read leaves the
    tab without parameters. The user is told in both cases (``showOpenError``).

    Args:
        origin (str): Path of the script to open; empty for a new script.

    Returns:
        bool: False when the script could not be read, so no tab was opened.
    """
    text = ''
    if origin != '':
        try:
            text = readScript(origin)
        except (OSError, UnicodeDecodeError) as exc:
            showOpenError(self, origin, exc)
            return False
    companionError = None
    #Changing mouse pointer to standby state
    self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)

    self.num_Stab += 1
    tab_new = QWidget()
    #Stable key of the tab in tabInfo: num_Stab only grows, so a name is
    ##never reused, also after a tab is closed
    tab_new.setObjectName(f'scriptTab{self.num_Stab}')
    layoutTab = QVBoxLayout()
    layoutTab.setContentsMargins(0, 0, 0, 0)
    tab_new.setLayout(layoutTab)
    #Loading default font
    font = self.cfg_session.index.get('prede_font')
    internalProfile = self.cfg_session.index.get('internal_profile')
    self.styler(internalProfile)

    #Creating a horizontal spliter
    splitter_h = QSplitter(Qt.Orientation.Horizontal)
    splitter_h.splitterMoved.connect(self.syncSplitterH)
    self.splitHChanged.connect(splitter_h_slot := lambda pos: splitter_h.setSizes([pos, splitter_h.width() - pos]))
    
    #Creating a vertical spliter
    splitter_v = QSplitter(Qt.Orientation.Vertical)
    splitter_v.splitterMoved.connect(self.syncSplitterV)
    self.splitVChanged.connect(splitter_v_slot := lambda pos: splitter_v.setSizes([pos, splitter_v.height() - pos]))
    #Kept with the page: the slots capture its splitters, so they are disconnected when the
    ##tab is closed and its page deleted (removeScriptTab)
    tab_new.splitSlots = ((self.splitHChanged, splitter_h_slot), (self.splitVChanged, splitter_v_slot))

    #Text Widget Editor
    textEditor = MyPlainTextEdit(self.syntaxList, self.autoCompleteList, self.appContext)
    #Every editor writes the shared status bar, as the visible one; a change of text marks
    ##the tab that owns the editor as not saved
    textEditor.totalLinesText.connect(self.bt_totalLines.setText)
    textEditor.lineBlockText.connect(self.bt_lineBlock.setText)
    textEditor.textModified.connect(self.markEditorUnsaved)
    #Stable key of the editor in dict_MySearchWidget
    textEditor.setObjectName(f'scriptEditor{self.num_Stab}')
    textEditor.changeWrapMode( self.cfg_session.index.get('worldWrap') )
    textEditor.setAcceptDrops(True)
    textEditor.dragEnterEvent = self.dragEnterEvent
    #Without Qt's handling of the drag: its drop indicator stayed after a drop
    textEditor.dragMoveEvent = self.editorDragMoveEvent
    textEditor.dropEvent = self.dropEvent

    textEditor.setPlaceholderText(self.i18nNes('tab-editor', 'pht-editor'))
    textEditor.setStyleSheet( self.dict_styledSheets['MyPlainTextEdit'] )
    _qfont = QFont(font['editor-font'], font['editor-size'])
    textEditor.setFont( _qfont )
    textEditor.sizeChanged.connect(lambda font: self.applyFontSize(font, 'editor'))
    
    #Changing the spaces for tab
    spaces = self.cfg_session.index.get('tab-spaces')
    fm = QFontMetrics(_qfont)
    tab_width = fm.horizontalAdvance(' '*spaces)
    textEditor.setTabStopDistance(tab_width)

    #Function to replace context menu
    textEditor.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    textEditor.customContextMenuRequested.connect(partial(self.showMenu, 'assistant'))
    splitter_v.addWidget(textEditor)
    #Wire textChanged signal from textEditor to findSpecialEntries method
    textEditor.textReady.connect(self.findSpecialEntries)
    #After a pause in typing, the tab is saved again when its text is the saved one
    textEditor.textReady.connect(self.checkEditorSaved)
    #Saving the session a few seconds after typing stops
    textEditor.textChanged.connect(self.autosaveTimer.start)
    #The autocompletion knows the names of the source; the columns of the tables of the
    ##query are asked when typing stops
    if self.completionWords is None:
        self.refreshCompletionWords()
    textEditor.setCompletionModel(self.completionModel)
    #After a name and a dot, the editor shows what the name names in the query
    textEditor.qualifierNames = self.qualifiedNames
    textEditor.textChanged.connect(self.completionTimer.start)

    #Creating a QWidget to manage the parameters
    #All parameters are sorted here
    params_manager = MyParamsManager(self.appContext, self)
    params_manager.openRequested.connect(partial(self.openFileP, True))
    params_manager.saveRequested.connect(partial(self.savingChangesP, ''))
    params_manager.paramsChanged.connect(partial(self.applyManagerParams, params_manager))
    params_manager.setAcceptDrops(True)
    params_manager.dragEnterEvent = self.dragEnterEvent
    params_manager.dropEvent = self.dropEventParam
    params_manager.setProperty('cls', 'MyParamsManager')
    params_manager.setStyleSheet( self.dict_styledSheets['MyParamsManager'] )
    params_manager.setLayout(MyFlowLayout())
    scroll_params = QScrollArea()
    scroll_params.setWidgetResizable(True)
    scroll_params.setWidget(params_manager)
    splitter_v.addWidget(scroll_params)
    self.current_pManager = params_manager

    #RESULTS table widget
    result = self.createResultTable()
    result.setStyleSheet( self.dict_styledSheets['MyResultTable'] )
    result.setFont( QFont(font['result-font'], font['result-size']) )
    result.sizeChanged.connect(lambda font: self.applyFontSize(font, 'result'))
    
    #concatenating the splitters
    splitter_h.addWidget(splitter_v)
    splitter_h.addWidget(result)
    layoutTab.addWidget(splitter_h)

    #Adding and activating the new tab
    self.tabWidget.addTab(tab_new, f"{self.i18nNes('tab-editor', 'new')} ({self.num_Stab})")
    #Setting the index of the newly created tab
    currentIndex = self.tabWidget.count() - 1
    self.tabWidget.setCurrentIndex(currentIndex)
    #Establishing code for when the command arises from OpenFile
    origin_param = ''
    dict_params  = {}
    if origin != '':
        #Loading script
        textEditor.setPlainText( text )
        #Changing the name of the tab
        origin = origin.replace('\\', '/')
        name   = origin.rsplit('/', 1)[-1]
        self.tabWidget.setTabText(currentIndex, name)

        #Checking if the companion file exists
        if os.path.exists(origin+'p'):
            #Loading parameters. A file that cannot be used is not the one of the tab: a later
            ##save must not replace it
            try:
                dict_params = readParameterFile(origin+'p')
                origin_param = origin+'p'
            except (OSError, ValueError) as exc:
                companionError = exc
        else:
            matches = scriptParameters.findall(text)
            if matches:
                #Taking the last set of parameters found
                last = matches[-1]
                try:
                    #Loading parameters as a dictionary
                    dict_params = json.loads(last)                    
                except json.JSONDecodeError as e:
                    #The parameters of the script are ignored; the reason is logged
                    logging.warning(f'The parameters written in the script are not valid JSON and were ignored: {e}')
                    dict_params = {}

    #Store tab information in the tabInfo dictionary
    tab_name = self.tabWidget.currentWidget().objectName()
    #A deep copy: the dictionaries of the template are not shared between tabs
    self.tabInfo[tab_name] = self.newTabInfo()
    tab_data = self.tabInfo[tab_name]
    tab_data['text_editor']     = textEditor
    tab_data['params_manager']  = params_manager
    tab_data['dict_paramsEtl']  = dict_params
    tab_data['result']          = result
    tab_data['origin']          = origin
    tab_data['origin_param']    = origin_param
    #A new tab runs on the DSN of the window: the one of the tab shown until now
    tab_data['dsn']             = activeDsn(self)
    #The text of the file is the saved text; a new tab is compared with the empty text
    if origin != '':
        tab_data['savedFingerprint'] = textFingerprint(text)
    
    #Modifying the original button of the created tab
    self.createCustomCloseButton(currentIndex)
    #Modifying states
    tabBar = self.tabWidget.tabBar()
    btn = tabBar.tabButton(currentIndex, QTabBar.ButtonPosition.RightSide)
    btn.setProperty('type', 'saved')
    btn.style().unpolish(btn)
    btn.style().polish(btn)

    #Updating tab toolTips
    self.updateTabTooltips()
    #Note, do not update icons here (the close buttons); the square of its DSN is shown
    showDsnMarks = getattr(self, 'showDsnMarks', None)
    if showDsnMarks is not None:
        showDsnMarks()

    #Setting splitter sizes
    geo = self.cfg_session.index.get('splitter_geo')
    splitter_h.setSizes([int( self.screen_width*geo[0] ), int( self.screen_width*(1-geo[0]) )])
    splitter_v.setSizes([int( self.screen_height*geo[1] ), int( self.screen_height*(1-geo[1]) )])
    #Setting the splitter handles to hover state
    handle_h = splitter_h.handle(1)
    handle_h.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    handle_v = splitter_v.handle(1)
    handle_v.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
    #Changing mouse pointer to default state
    self.app.restoreOverrideCursor()
    #Loading info from the active tab
    self.tabChanged()
    #Running parameter search immediately starts
    self.findSpecialEntries(textEditor, textEditor.toPlainText()) #Only run after updating tabInfo
    #Showing the parameters of the companion file, if any
    self.updatePManager()
    #Saving the session with the new tab
    self.autosaveSession()
    if companionError is not None:
        showOpenError(self, origin+'p', companionError)
    return True


#Function to add the parameters to the corresponding parameter segment
def addParmScriptTab(self, origin, *args):
    """
    Loads the parameter file `origin` into the current tab: it becomes the parameter file of
    the tab and its values are shown in the parameter bar. A file that cannot be read, or that
    does not hold parameters, changes nothing and the user is told.

    Args:
        origin (str): Path of the YAML parameter file.
    """
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    
    #Only script tabs have parameters
    tab_data = self.tabInfo.get(self.tabWidget.currentWidget().objectName())
    if tab_data is None:
        return None
    try:
        params = readParameterFile(origin)
    except (OSError, ValueError) as exc:
        showOpenError(self, origin, exc)
        return None
    #Saving the origin of the parameters
    tab_data['origin_param']   = origin
    tab_data['dict_paramsEtl'] = params
    self.current_paramsEtl     = params
    self.updatePManager()

#Names of the data source in the autocompletion
#-----------------------------------------------
#Tables whose columns are asked at most each time typing stops
completionColumnRequests = 3

def completionKey(dsn, container, table) -> tuple:
    """Return the key of the columns of a table of a DSN in ``completionColumns``."""
    return (dsn, sortKey(container), sortKey(table))

def buildCompletionWords(self, *args) -> list:
    """
    Returns the words of the autocompletion: the list of the user (``levelOne``), the
    databases or schemas and the tables of the schema tree, and the columns known of the
    tables of the current DSN, sorted without regard to case.
    """
    dsn = activeDsn(self)
    session = self.actualSession
    tree = session.tree if session.sessionTreeExists else None
    columns = [names for key, names in self.completionColumns.items() if key[0] == dsn]
    return completionWords(self.autoCompleteList.index.get('levelOne'), treeNames(tree), *columns)

def openCompletionLists(self, *args) -> list:
    """
    The editors whose suggestion list of the shared words is open, with the word selected
    in it, so that a change of the words can select it again (``selectCompletionAgain``).

    Returns:
        list[tuple[MyPlainTextEdit, str | None]]: The editors and their selected words.
    """
    lists = []
    for editor in self.centralWidget().findChildren(MyPlainTextEdit):
        completer = editor.completer
        if completer.model() is self.completionModel and completer.popup().isVisible():
            lists.append((editor, completer.popup().currentIndex().data()))
    return lists

def selectCompletionAgain(self, openLists, *args):
    """
    Selects again, in the suggestion lists that were open, the word that was selected: Qt
    filters the list again when the words change and loses the selection.

    Args:
        openLists (list): What ``openCompletionLists`` returned before the change.
    """
    for editor, word in openLists:
        completionModel = editor.completer.completionModel()
        found = completionModel.match(completionModel.index(0, 0), Qt.ItemDataRole.DisplayRole, word, 1,
                                      Qt.MatchFlag.MatchFixedString | Qt.MatchFlag.MatchCaseSensitive) \
            if word is not None else []
        editor.completer.popup().setCurrentIndex(found[0] if found else completionModel.index(0, 0))

def refreshCompletionWords(self, *args):
    """
    Builds the words of the autocompletion again, in the model that every editor shares:
    called when the schema tree changes, when the columns of a table already known change
    and when the DSN changes. An open suggestion list keeps its selected word.
    """
    openLists = self.openCompletionLists()
    self.completionWords = self.buildCompletionWords()
    self.completionKeys = [sortKey(word) for word in self.completionWords]
    self.completionModel.setStringList(self.completionWords)
    self.selectCompletionAgain(openLists)

def rememberCompletionColumns(self, container, table, describe, dsn=None, *args):
    """
    Keeps the column names of a table for the autocompletion and gives them to the editors.

    The names of a new table of the current DSN are inserted in their place in the words and
    as new rows of the shared model, without building the list again nor resetting the model,
    which would also cost the time of sorting every name again. An open suggestion list keeps
    its selected word. The list is built again when the
    columns of a table already known change; the columns of another DSN only wait for it.

    Args:
        container (str): The database or schema of the table.
        table (str): The table.
        describe (pl.DataFrame): Its description (the column ``name``).
        dsn (str): The DSN the description was read from; the current one when None.
    """
    names = columnNames(describe)
    if not names:
        return
    if dsn is None:
        dsn = activeDsn(self)
    key = completionKey(dsn, container, table)
    if self.completionColumns.get(key) == names:
        return
    known = key in self.completionColumns
    self.completionColumns[key] = names
    if dsn != activeDsn(self):
        return
    if known or self.completionWords is None:
        self.refreshCompletionWords()
        return
    openLists = self.openCompletionLists()
    model = self.completionModel
    for position, word in insertCompletionWords(self.completionWords, self.completionKeys, names):
        model.insertRows(position, 1)
        model.setData(model.index(position, 0), word)
    self.selectCompletionAgain(openLists)

def loadQueryColumns(self, *args):
    """
    Slot of ``completionTimer`` (typing stopped): asks the metadata worker for the columns of
    the tables of the schema tree that the query of the cursor names (``referencedTables``)
    and that are not known yet, a few at a time, as background requests (the requests of the
    user go first). Nothing new is asked while a request of an earlier round has not been
    answered; when the last answer arrives, the timer starts again if tables were left
    (``endQueryColumns``), so that they are asked without a new change of the text. Nothing is
    asked without a connection, and a table is asked once per DSN, also when its answer fails.
    The editor never waits for the answer.
    """
    session = self.actualSession
    if not getattr(self, 'conn', None) or not session.sessionTreeExists:
        return
    #An earlier round is not answered yet: this one waits for it
    if self.completionInFlight:
        self.completionMore = True
        return
    found = self.identifyQuery()
    if not found or not found[0].strip():
        return
    dsn = activeDsn(self)
    pending = [(container, table) for container, table in referencedTables(found[0], session.tree)
               if completionKey(dsn, container, table) not in self.completionColumns
               and completionKey(dsn, container, table) not in self.completionAsked]
    for container, table in pending[:completionColumnRequests]:
        self.completionAsked.add(completionKey(dsn, container, table))
        requestId = self.requestMetadata('treeColumns', '', partial(self.endQueryColumns, container, table, dsn),
                                         payload=(container, table), background=True)
        self.completionInFlight.add(requestId)
    #The tables left are asked in the next round, when this one is answered
    self.completionMore = len(pending) > completionColumnRequests

def qualifiedNames(self, editor, qualifier, *args):
    """
    The names after a dot in `editor` (``MyPlainTextEdit.qualifierNames``): what the name
    `qualifier` names in the query of the cursor (``resolveQualifier``). A table, or an alias of
    one, gives its columns: the known ones, and the unknown ones are asked at once, before the
    requests of the autocompletion, and shown when they arrive (``endQueryColumns``). A
    database or schema of the tree gives its tables.

    Args:
        editor (MyPlainTextEdit): The editor where the dot was written.
        qualifier (tuple[str, ...]): The name before the dot, in one or two parts.

    Returns:
        list[str] | None: The names, sorted without case (empty while the columns are asked),
        or None when the name is not resolved: the editor keeps its usual list.
    """
    session = self.actualSession
    if not session.sessionTreeExists:
        return None
    if editor is getattr(self, 'current_etlEditor', None):
        found = self.identifyQuery()
        query = found[0] if found else ''
    else:
        query = editor.toPlainText()
    resolved = resolveQualifier(query, qualifier, session.tree)
    if resolved is None:
        return None
    kind, items = resolved
    if kind == 'tables':
        return completionWords(items)
    dsn = activeDsn(self)
    names = []
    for container, table in items:
        key = completionKey(dsn, container, table)
        if key in self.completionColumns:
            names.extend(self.completionColumns[key])
        elif key not in self.completionAsked and getattr(self, 'conn', None):
            self.completionAsked.add(key)
            self.requestMetadata('treeColumns', '', partial(self.endQueryColumns, container, table, dsn),
                                 payload=(container, table))
    return completionWords(names)

def endQueryColumns(self, container, table, dsn, requestId, result, error, *args):
    """
    Receives the columns asked by ``loadQueryColumns`` or ``qualifiedNames`` from the metadata
    worker; the list after a dot of the current editor is shown again with them. The last
    answer of a round of the autocompletion starts the next round when tables were left.

    Args:
        container (str): The database or schema of the table.
        table (str): The table.
        dsn (str): The DSN of the request.
        requestId (int): Identifier of the request.
        result (pl.DataFrame): The description, or None on failure.
        error (str): Error message ('' if none).
    """
    #The last answer of a round starts the next one when tables were left
    self.completionInFlight.discard(requestId)
    if not self.completionInFlight and self.completionMore:
        self.completionMore = False
        self.completionTimer.start()
    if error or result is None:
        logging.info(f'The columns of {container}.{table} for the autocompletion were not read: {error}')
        return
    self.rememberCompletionColumns(container, table, result, dsn)
    #The list after a dot of the current editor shows the columns that arrived
    editor = getattr(self, 'current_etlEditor', None)
    if editor is not None and hasattr(editor, 'refreshQualifiedCompletion'):
        editor.refreshQualifiedCompletion()

#Function to apply the new font to all text boxes connected to the signal  
def applyFontSize(self, new_font, cls, *args):
    """
    Applies `new_font` to every editor and parameter bar (`cls` 'editor', also adjusting the
    tab width) or to every results table (`cls` 'result'). Connected to the ``sizeChanged``
    signal of the editors and the tables, so a zoom in one reaches all of them.

    Args:
        new_font (QFont): The font to apply.
        cls (str): 'editor' or 'result'.
    """
    if cls == 'editor':
        #Applying changes to all editors
        for editor in self.centralWidget().findChildren(MyPlainTextEdit):
            editor.setFont(new_font)
            #Changing the tab spaces
            fm = QFontMetrics(new_font)
            spaces = self.cfg_session.index.get('tab-spaces')
            tab_width = fm.horizontalAdvance(' '*spaces)
            editor.setTabStopDistance(tab_width)
        
        #Applying changes to all ParamsManager
        for manager in self.centralWidget().findChildren(MyParamsManager):
            #Change source in all QLabel Children
            for label in manager.findChildren(QLabel):
                label.setFont(new_font)
            #Change source in all QLineEdit Children
            for input in manager.findChildren(QLineEdit):
                input.setFont(new_font)
    elif cls == 'result':
        #Applying changes to all QTableView
        for result in self.resultTables():
            result.setFont(new_font)

#Function to apply formatting according to source
def applyEditorFont(self, action, *args):
    """
    Applies the font chosen in the font menu (the text of `action`) to
    every editor and parameter bar, and records it in the session settings.

    Args:
        action (QAction): The action of the menu.
    """
    font = self.cfg_session.index.get('prede_font')
    font['editor-font'] = action.text()
    #Applying changes to each plain text widget
    for editor in self.centralWidget().findChildren(MyPlainTextEdit):
        editor.setFont( QFont(font['editor-font'], font['editor-size']) )

    #Applying changes to all ParamsManager
    for manager in self.centralWidget().findChildren(MyParamsManager):
        #Change source in all QLabel Children
        for label in manager.findChildren(QLabel):
            label.setFont( QFont(font['editor-font'], font['editor-size']) )
        #Change source in all QLineEdit Children
        for input in manager.findChildren(QLineEdit):
            input.setFont( QFont(font['editor-font'], font['editor-size']) )
        
#Function to change the font size of Editor
def changeEtlFontSize(self, delta, *args):
    """
    Changes the font size of the editor of the current tab by `delta` points.

    Args:
        delta (int | float): Points to add; negative to make the font smaller.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    self.current_etlEditor.changeFontSize(delta, *args)

#Function to tell the user that a typed number is not valid
def warnInvalidNumber(self, title, text, value, *args):
    """Show `text` and the typed `value` when an input dialog expected a number."""
    msg = QMessageBox(self)
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(title)
    msg.setText(text)
    msg.setInformativeText(str(value))
    msg.exec()

#Function to change the spaces for tab
def changeSpacePerTab(self, *args):
    """
    Asks how many spaces a tab is worth, saves it in the session settings and applies it to
    every editor and to the status bar. A value that is not a whole number is reported.
    """
    current_spaces = self.cfg_session.index.get('tab-spaces')
    #Getting text of msg
    _input_title = self.i18nNes('status-bar', 'spaces')
    _input_msg   = self.i18nNes('status-bar', 'lines-msg')
    #Showing the message
    value, ok = QInputDialog.getText(self, _input_title, _input_msg, QLineEdit.EchoMode.Normal, str(current_spaces))
    if not ok:
        return
    try:
        value = int(value)
    except ValueError:
        #Not a whole number: the user is told instead of nothing happening
        warnInvalidNumber(self, _input_title, self.i18nNes('status-bar', 'invalid-integer'), value)
        return
    #Making changes
    if ok and isinstance(value, int):
        #Loading the system source
        font = self.cfg_session.index.get('prede_font')
        _qfont = QFont(font['editor-font'], font['editor-size'])
        fm = QFontMetrics(_qfont)
        #converting the spaces
        spaces = int(value)
        self.cfg_session.index['tab-spaces'] = spaces
        self.cfg_session.save()

        tab_width = fm.horizontalAdvance(' '*spaces)
        #Applying changes to each plain text widget
        for editor in self.centralWidget().findChildren(MyPlainTextEdit):
            editor.setTabStopDistance(tab_width)
            editor.tabSpaces = spaces
        #Changing the visualization in the status bar
        label = f"{self.i18nNes('status-bar', 'spaces')}: {spaces:,}"
        self.bt_spaces.setText(label)

#Function to go to a specific line and block
def goToLineBlock(self, *args):
    """
    Asks for a line, or a line and a column (``line, column``), and moves the cursor of the
    current editor there, centered. Several cursors are stopped first; an input that is not
    a number is reported; a line outside the document does nothing.
    """
    if not self.current_etlEditor:
        return
    #Stopping the multicursor in case this asset
    if self.current_etlEditor.multiCursorEnabled:
        self.current_etlEditor.stopMultiCursor()
    #Current reference
    cursor = self.current_etlEditor.textCursor()
    current_line = cursor.blockNumber()+1
    #Getting text of msg
    _input_title = self.i18nNes('status-bar', 'goto-title')
    _input_msg   = self.i18nNes('status-bar', 'goto-msg')
    #Showing the message
    value, ok = QInputDialog.getText(self, _input_title, _input_msg, QLineEdit.EchoMode.Normal, str(current_line))
    if not ok:
        return
    try: 
        if ',' in str(value):
            line, block = str(value).split(',')
            line = int(line)
            block = int(block)
        else:
            line = int(value)
            block = 1
    except ValueError:
        #Not 'line' or 'line, block': the user is told instead of nothing happening
        warnInvalidNumber(self, _input_title, self.i18nNes('status-bar', 'goto-invalid'), value)
        return
    #Making changes
    if ok and isinstance(line, int) and isinstance(block, int):
        line = max(0, line - 1)
        column = max(0, block - 1)
        block = self.current_etlEditor.document().findBlockByNumber(line)
        if block.isValid():
            cursor.setPosition(block.position() + column)
            self.current_etlEditor.setTextCursor(cursor)
            self.current_etlEditor.centerCursor()
            self.current_etlEditor.setFocus()

#Defining a function that will search for parenthesis and the etl parameters
def findSpecialEntries(self, textEditor, plainText, *args):
    """
    Slot of the ``textReady`` signal of the editors: finds the parameters of the text for the
    tab of `textEditor` (not always the current one) and sends the text to ``AsyncEditor`` to
    match its parentheses. While ``AsyncEditor`` is busy, the latest text of each editor
    waits in ``pendingParentheses``.

    Args:
        textEditor (MyPlainTextEdit): The editor that sent the text.
        plainText (str): Its text.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Searchin params
    #---------------
    #The parameters belong to the tab of the editor that sent the text, which
    #is not always the active tab (for example, when a session is restored)
    self.paramSearcher(plainText, findTabDataByEditor(self.tabInfo, textEditor))
    #Searchin parenthesis
    #--------------------
    #AsyncEditor processes one text at a time. Meanwhile, the latest text of each
    ##editor waits here, on the interface thread, and is sent when the results
    ##arrive (paintParentheses): before, it was dropped. An empty text
    ##is processed too, so the colors of the deleted text are cleared
    if self.parenthesisInFlight is not None:
        self.pendingParentheses[textEditor] = plainText
        return
    sendParenthesisText(self, textEditor, plainText)

#Function to send a text to AsyncEditor, remembering what is being processed
def sendParenthesisText(self, textEditor, plainText, *args):
    """
    Sends `plainText` of `textEditor` to ``AsyncEditor`` and remembers it as the text being
    processed (``parenthesisInFlight``).
    """
    self.parenthesisInFlight = (textEditor, plainText)
    self.sendTextEditor.emit(textEditor, plainText)

#Function to send the next text waiting for AsyncEditor, if any
def sendPendingParenthesisText(self, *args):
    """
    Sends to ``AsyncEditor`` the oldest text waiting in ``pendingParentheses``, skipping the
    editors of tabs closed meanwhile. Does nothing when no text is waiting.
    """
    while self.pendingParentheses:
        #The oldest waiting editor goes first
        textEditor = next(iter(self.pendingParentheses))
        plainText = self.pendingParentheses.pop(textEditor)
        #The editor of a closed tab no longer exists
        if not sip.isdeleted(textEditor):
            sendParenthesisText(self, textEditor, plainText)
            return

#Function to paint the new parentheses structure
def paintParentheses(self, textEditor, results=None, *args):
    """Apply the parenthesis results of AsyncEditor and repaint the visible blocks.

    Runs on the interface thread, which owns the document.

    The results are not applied if the editor's text changed since it was sent:
    the columns may now hold other characters. Then the next waiting text is sent.

    Args:
        textEditor (MyPlainTextEdit): Editor whose text was processed.
        results (dict, optional): {line number: [ParenthesisInfo, ...]}.
    """
    inFlight, self.parenthesisInFlight = self.parenthesisInFlight, None
    try:
        if sip.isdeleted(textEditor) or not isinstance(textEditor, MyPlainTextEdit):
            return
        #Results computed for an older text are not applied over a newer one
        if inFlight is not None and (inFlight[0] is not textEditor
                                     or inFlight[1] != textEditor.toPlainText()):
            return
        applyParentheses(self, textEditor, results)
    finally:
        sendPendingParenthesisText(self)

#Function to store the parenthesis results in the blocks and repaint the visible ones
def applyParentheses(self, textEditor, results=None, *args):
    """
    Stores the parentheses found by ``AsyncEditor`` in the blocks of `textEditor` and repaints
    them.

    Only the lines of the results and the ones that had parentheses before are touched
    (``textEditor.parenthesisBlocks``), not every block of the document. Lines whose
    parentheses were all deleted get their old data cleared. The visible blocks are highlighted
    again, and so are the cleared ones outside the view.

    Args:
        textEditor (MyPlainTextEdit): The editor of the results.
        results (dict | None): The ``ParenthesisInfo`` list of each line number that has
            parentheses; None to repaint only.
    """

    #Storing the parenthesis data in the blocks of the document. The lines whose
    ##parentheses were all deleted are not in the results: their old data is cleared,
    ##or the highlighter would keep coloring the old columns
    clearedBlocks = []
    if results is not None:
        document = textEditor.document()
        current = []
        for line_index, parens in results.items():
            block = document.findBlockByNumber(line_index)
            if not block.isValid():
                continue
            userData = block.userData()
            if userData is None:
                userData = ParenthesisBlockData()
                block.setUserData(userData)
            userData.parens = parens
            current.append((block, userData))
        kept = {id(userData) for _, userData in current}
        for block, userData in textEditor.parenthesisBlocks:
            if id(userData) in kept or not userData.parens:
                continue
            userData.parens = []
            #A deleted line has no block to repaint
            if block.isValid() and block.userData() is userData:
                clearedBlocks.append(block)
        textEditor.parenthesisBlocks = current

    #Update the parenthesis index in highlight
    highlighter = textEditor.highlighter
    #Temporarily deactivate text change signals, if necessary
    textEditor.suppressTextChanged = True
    
    #Calculate the visible area of the editor
    viewport = textEditor.viewport()
    visible_rect = viewport.rect()
    top_left = textEditor.cursorForPosition(visible_rect.topLeft())
    bottom_left = textEditor.cursorForPosition(visible_rect.bottomLeft())
    start_block = top_left.block().blockNumber()
    end_block = bottom_left.block().blockNumber()

    #Rehighlight only visible blocks
    for block_number in range(start_block, end_block + 1):
        block = textEditor.document().findBlockByNumber(block_number)
        if block.isValid():
            highlighter.rehighlightBlock(block)
    #Cleared blocks outside the view would show the old colors when scrolled to
    for block in clearedBlocks:
        if not start_block <= block.blockNumber() <= end_block:
            highlighter.rehighlightBlock(block)

    #Update the viewport to reflect the changes
    viewport.update()
    textEditor.suppressTextChanged = False

#Function to find the tab information that owns a text editor
def findTabDataByEditor(tabInfo, textEditor, *args):
    """Return the tabInfo entry whose 'text_editor' is `textEditor`, or None."""
    for tab_data in tabInfo.values():
        if tab_data.get('text_editor') is textEditor:
            return tab_data
    return None

#Function linked to a change of text in an editor
def markEditorUnsaved(self, textEditor, *args):
    """
    Marks the tab that owns `textEditor` as not saved (not the current tab, which may be
    another one: a background editor changes during the session restore), and updates the
    tooltips and icons of the tabs when that changes. After a pause in the typing,
    ``checkEditorSaved`` marks it as saved again if its text is the saved one.

    Args:
        textEditor (MyPlainTextEdit): The editor whose text changed.
    """
    tab_data = findTabDataByEditor(self.tabInfo, textEditor)
    if tab_data:
        past = tab_data['saved']
        present = False
        tab_data['saved'] = present
        #Updating only if there was a change
        if past != present:
            #Updating tab toolTips
            self.updateTabTooltips()
            #Updating tab icons
            self.updateTabIcons()

#Function linked to a pause in the typing of an editor
def checkEditorSaved(self, textEditor, plainText, *args):
    """
    Marks the tab that owns `textEditor` as saved when its text is again the saved text (the
    user undid or deleted what they wrote), and as not saved otherwise, by comparing the text
    with the fingerprint kept when it was opened or saved (``savedFingerprint``). A tab whose
    fingerprint is unknown (a session of an earlier version) keeps its mark. The tooltips and
    icons of the tabs are updated when the mark changes.

    Args:
        textEditor (MyPlainTextEdit): The editor whose typing paused.
        plainText (str): Its text.
    """
    tab_data = findTabDataByEditor(self.tabInfo, textEditor)
    if not tab_data:
        return None
    present = sameText(tab_data.get('savedFingerprint'), plainText)
    if present is None or present == tab_data['saved']:
        return None
    tab_data['saved'] = present
    self.updateTabTooltips()
    self.updateTabIcons()

#Optimized function to look for ETL parameters
def paramSearcher(self, text, tabData=None, *args):
    """Look for parameters between {} keys and update the dictionary.

    Args:
        text (str): Text of the editor.
        tabData (dict, optional): tabInfo entry that owns the text. Defaults to
            the active tab (current_paramsEtl and current_pManager).
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Target dictionary and parameter manager
    if tabData:
        params_manager = tabData['params_manager']
        params         = tabData['dict_paramsEtl']
    else:
        params_manager = self.current_pManager
        params         = self.current_paramsEtl

    params_etl = {f'{{{match}}}' for match in re.findall(self.re_parameters, text)}

    #If the keys to the new dictionary and the local are the same then the process ends
    if params_etl == set(params.keys()):
        return

    #Keep only keys that do not already exist in text_etl
    for key in params_etl - params.keys():
        params[key] = ''
    #Removing keys that no longer exist in text_etl
    for key in list(params.keys() - params_etl):
        params.pop(key)
    #Update view
    self.updatePManager((params_manager, params))

#Defining a function that will give values ​​to the stored ETL parameters
#in a dictionary
def paramDefiner(self, value, sender, params=None, *args):
    """Store the value typed in a parameter field.

    Args:
        value (str): New value of the field.
        sender (QLineEdit): The field.
        params (dict, optional): Parameter dictionary of the tab that owns the
            field. Defaults to the active tab (current_paramsEtl).
    """
    sender_name = str(sender.objectName())[4:]
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Modifying the parameters dictionary of the tab that owns the field
    params = params if params is not None else self.current_paramsEtl
    params[sender_name] = str(value)
    sender.style().unpolish(sender)
    sender.setProperty('empty', True if str(value).strip()=='' else False)
    sender.style().polish(sender)

#Defining function that updates display in parameters manager
#Order of the parameters in the panel: length of the name, then alphabetical
def parameterOrder(key) -> tuple:
    """
    Sort key of the parameters in the bar: the length of the name, then the name.

    Args:
        key: Name of the parameter.

    Returns:
        tuple: (length, name).
    """
    name = str(key)
    return (len(name), name)

def updatePManager(self, params_tuple:tuple=(), *args):
    """
    Shows the parameters in a parameter bar: removes its fields and adds one for each
    parameter, the shortest names first. A parameter without a value takes the last value
    typed for it in that bar (its ``parameterBag``).

    Args:
        params_tuple (tuple): (parameter bar, parameter dictionary); empty for those of the
            current tab.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Checking if parameter references were supplied
    if params_tuple:
        params_manager = params_tuple[0]
        params         = params_tuple[1]
    else:
        #Each parameter must have its corresponding label and entry into the manager
        params_manager = self.current_pManager
        params = self.current_paramsEtl
    #The bar copies and pastes over the parameters it shows
    params_manager.params = params
    #Cleaning the parameter manager
    for i in reversed(range(params_manager.layout().count())):
        widget = params_manager.layout().itemAt(i).widget()
        if widget is not None:
            widget.deleteLater()
    #Adding the parameters to the manager: the shortest names first, then in
    ##alphabetical order
    for key in sorted(params, key=parameterOrder):
        value = params[key]
        #If the value is void, then looking in the parameter bag
        if not value:
            value = params_manager.parameterBag.get(key, '')
        params_manager.parameterBag[key] = value
        #The field is created in this manager and writes into this dictionary
        self.addParamToManager(str(key), str(value), params_manager, params)
        
    #PENDING: drop if no error
    # #Adding the parameter to the parameter bag
    # params_manager = self.current_pManager

#Function to add a parameter to a tab (the active one by default)
#Function linked to the parameters pasted or cleared in a parameter bar
def applyManagerParams(self, params_manager, params, *args):
    """
    Stores the parameters that a parameter bar pasted or cleared in the tab of that bar,
    and draws them again.

    Args:
        params_manager (MyParamsManager): The bar that emitted the parameters.
        params (dict): The new parameters of its tab.
    """
    for tab_data in self.tabInfo.values():
        if tab_data.get('params_manager') is params_manager:
            tab_data['dict_paramsEtl'] = params
            break
    else:
        return
    if params_manager is self.current_pManager:
        self.current_paramsEtl = params
    self.updatePManager((params_manager, params))

def addParamToManager(self, key, value, params_manager=None, params=None, *args):
    """Create the label and input field of a parameter.

    Args:
        key (str): Parameter name, e.g. '{year}'.
        value (str): Initial value.
        params_manager (MyParamsManager, optional): Target manager. Defaults to
            the active tab's manager (current_pManager).
        params (dict, optional): Parameter dictionary the field writes into.
            Defaults to the active tab's dictionary (current_paramsEtl).
    """
    #Identifying the parameter widget and dictionary
    params_manager = params_manager if params_manager is not None else self.current_pManager
    params = params if params is not None else self.current_paramsEtl
    #Terminating if there is no active tab
    if not self.tabWidget or not params_manager:
        return None
    
    #Predetermined Font
    fonts = self.cfg_session.index.get('prede_font')
    font = fonts.get('editor-font', 'Cascadia Mono')
    size = fonts.get('editor-size', 10)
    formated_font = QFont(font, size)
    
    #Creating a label and input field for the parameter
    name = f'{key}'
    _label = QLabel(name)
    _label.setObjectName(f'lbl_{name}')
    _label.setFont(formated_font)
    
    _input = QLineEdit()
    #A typed parameter with a default shows it while its field is empty
    spec = parameterSpec(name)
    _input.setPlaceholderText(spec.default if spec is not None and spec.default else 'None')
    _input.setObjectName(f'qle_{name}')
    _input.setFont(formated_font)
    #Function that adjusts the width to the content
    def adjust_width():
        """Makes the field as wide as its text, or as its placeholder when it is empty."""
        padding = 15
        fm = _input.fontMetrics()
        text_width = fm.horizontalAdvance(_input.text() or _input.placeholderText())
        _input.setFixedWidth(text_width+padding)
    #Connecting the textChanged signal to adjust_width
    _input.textChanged.connect(adjust_width)
    _input.textChanged.connect(partial(self.paramDefiner, sender=_input, params=params))
    _input.setText(value)
    _input.setProperty('empty', True if value.strip()=='' else False)
    
    #Creating a horizontal layout for the label and input
    pair_layout = QHBoxLayout()
    pair_layout.setContentsMargins(0, 0, 0, 0) #(left, top, right, bottom)
    pair_layout.setSpacing(0)
    pair_layout.addWidget(_label)
    pair_layout.addWidget(_input)
    #Creating a container widget for the previous layout
    container = QWidget()
    container.setLayout(pair_layout)
    #Adding the container to the params_manager layout
    params_manager.layout().addWidget(container)
    #Initialize size
    adjust_width()

#Function to search the text
def findSearched(self, textEditor, cls='n', *args):
    """
    Finds the text of the search window of `textEditor`, forward (`cls` 'n') or backward
    ('p'); at the end of the document the search starts again from the other end.

    Args:
        textEditor (MyPlainTextEdit): The editor searched.
        cls (str): 'n' (next) or 'p' (previous).

    Returns:
        bool | None: For 'p', whether the first search found the text; None for 'n' or when
        the editor has no search window.
    """
    searchWidget = self.dict_MySearchWidget.get(textEditor.objectName(), None)
    if searchWidget:
        textF = searchWidget.qle_textSearch.text()
        if cls == 'n':
            status = textEditor.find(textF, QTextDocument.FindFlag(0))
            if status == False:
                textEditor.moveCursor(QTextCursor.MoveOperation.Start)
                textEditor.find(textF, QTextDocument.FindFlag(0))
        elif cls == 'p':
            status = textEditor.find(textF, QTextDocument.FindFlag.FindBackward)
            if status == False:
                textEditor.moveCursor(QTextCursor.MoveOperation.End)
                textEditor.find(textF, QTextDocument.FindFlag.FindBackward)
            return status
    
#Function to replace one of the elements as determined by the user
def replaceOne(self, textEditor, *args):
    """
    Replaces the selected text of `textEditor` with the replacement text of its search window
    and finds the next occurrence; without a selection, only finds it.

    Returns:
        What ``findSearched`` returns for 'n' (None).
    """
    searchWidget = self.dict_MySearchWidget.get(textEditor.objectName(), None)
    if searchWidget:
        textR = searchWidget.qle_textReplace.text()
        cursor = textEditor.textCursor()
        selected_text = cursor.selectedText()
        if selected_text:
            cursor.insertText(textR)
            status = self.findSearched(textEditor, cls='n')
            return status
        else:
            status = self.findSearched(textEditor, cls='n')
            return status

#Function to replace all elements as determined by the user
def replaceAll(self, textEditor, *args):
    """
    Replaces every occurrence of the searched text of `textEditor` with the replacement text
    of its search window, as one undo step, and puts the cursor back where it was.
    """
    searchWidget = self.dict_MySearchWidget.get(textEditor.objectName(), None)
    if searchWidget:
        textF = searchWidget.qle_textSearch.text()
        textR = searchWidget.qle_textReplace.text()
        actualCursor = textEditor.textCursor()
        #All the replacements are one undo step: before, Ctrl+Z reverted them one
        ##by one. The edit block belongs to the document, so it also
        ##groups the insertions made with the cursors that find selects
        editBlock = textEditor.textCursor()
        editBlock.beginEditBlock()
        try:
            textEditor.moveCursor(QTextCursor.MoveOperation.Start)
            status = textEditor.find(textF, QTextDocument.FindFlag(0))
            while status:
                textEditor.textCursor().insertText(textR)
                status = textEditor.find(textF, QTextDocument.FindFlag(0))
        finally:
            editBlock.endEditBlock()
        textEditor.setTextCursor(actualCursor)

#Features to search
def searchText(self, *args):
    """
    Opens the search window of the editor of the current tab, or focuses it if it is already
    open, with the selected text as the text to find. Several cursors are stopped first. Each
    editor has its own search window in ``dict_MySearchWidget``. A selection of several
    lines is left out (Qt separates its lines with U+2029).
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    textEditor = self.current_etlEditor
    #Disabling multicursor mode
    if textEditor.multiCursorEnabled:
        textEditor.stopMultiCursor()

    #Creating cursor to determine selection
    cursor = textEditor.textCursor()
    selectedText = cursor.selectedText()
    #Qt separates the lines of a selection with U+2029 (paragraph separator)
    selectedText = '' if '\u2029' in selectedText or '\n' in selectedText else selectedText
    #Checking if self.MySearchWidget already exists
    if not self.dict_MySearchWidget.get(textEditor.objectName(), None):
        #Instantiating Search
        self.MySearchWidget = MySearchWidget(self.appContext, textEditor)
        self.MySearchWidget.setStyleSheet( self.dict_styledSheets['MySearchWidget'] )
        #Adding instance to search engine dictionary
        self.dict_MySearchWidget[textEditor.objectName()] = self.MySearchWidget
        #Making connections
        self.MySearchWidget.endSearching.connect(partial(self.closeMySearchWidget, textEditor))
        self.MySearchWidget.returnKeyF.connect(partial(self.findSearched, textEditor, 'n'))
        self.MySearchWidget.upBoton.connect(partial(self.findSearched, textEditor, 'p'))
        self.MySearchWidget.downBoton.connect(partial(self.findSearched, textEditor, 'n'))
        self.MySearchWidget.reemOne.connect(partial(self.replaceOne, textEditor))
        self.MySearchWidget.reemAll.connect(partial(self.replaceAll, textEditor))
        #Parenting to anchor the window
        parent = textEditor.parentWidget().parentWidget()
        parent.splitterMoved.connect(lambda : self.moveMySearchWidget(textEditor))
        self.MySearchWidget.setParent(textEditor)
        #Showing window and defining search text
        self.MySearchWidget.myShow()
        self.MySearchWidget.qle_textSearch.setText(selectedText)
        self.MySearchWidget.qle_textSearch.setFocus()
    else:
        self.dict_MySearchWidget[textEditor.objectName()].qle_textSearch.setText(selectedText)
        self.dict_MySearchWidget[textEditor.objectName()].qle_textSearch.setFocus()


#Function to move the search window as the parent spliter moves
def moveMySearchWidget(self, textEditor, *args):
    """Moves every open search window along with its editor, when a splitter moves."""
    for element in self.dict_MySearchWidget.keys():
        searchWidget = self.dict_MySearchWidget.get(element, None)
        if searchWidget:
            searchWidget.myMove(textEditor)

#Function to close dependencies created with the search engine
def closeMySearchWidget(self, textEditor, *args):
    """Forgets the search window of `textEditor` when it is closed."""
    searchWidget = self.dict_MySearchWidget.get(textEditor.objectName(), None)
    if searchWidget:
        self.dict_MySearchWidget.pop(textEditor.objectName(), None)

#Functions replace the replace text button
def replaceText(self, *args):
    """
    Opens the search window of the current editor with its replacement field.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    self.searchText()
    searchWidget = self.dict_MySearchWidget.get(textEditor.objectName(), None)
    
    searchWidget.fm_replace.show()
    searchWidget.bt_showReplace.setEnabled(False)
    searchWidget.setGeometry(searchWidget.geometry().x()
                    , searchWidget.geometry().y()
                    , 400, 80)
    #Modifying the visual style of replace
    searchWidget.fm_search.setProperty('search', False)
    searchWidget.fm_search.style().unpolish(searchWidget.fm_search)
    searchWidget.style().polish(searchWidget.fm_search)

#Function to comment or uncomment text
def commentText(self, *args):
    """
    Comments the line of the cursor (or the selected lines) with ``--``, or uncomments it
    when the line of the cursor already starts with ``--``.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    textEditor = self.current_etlEditor
    cursor = textEditor.textCursor()
    cursor.select(QTextCursor.SelectionType.LineUnderCursor)
    line_text = cursor.selectedText()
    if line_text.startswith('--'):
        #Remove '--' from start of line
        textEditor.uncommentSelection()
    else:
        #Insert '--' at the beginning of the line
        textEditor.commentSelection()
    return None

#Converting to uppercase the words that the editor shows in uppercase
def uppercaseRanges(editor, start: int, end: int) -> list:
    """
    The ranges of the text between `start` and `end` that the highlighter of `editor` shows in
    uppercase (the keywords of the groups with uppercase in the profile): strings, comments
    and parameters have their own format, so they are never among them. The blocks are
    highlighted again first, so the ranges are those of the text as it is now.

    Args:
        editor (MyPlainTextEdit): The editor.
        start (int): The first position, in the document.
        end (int): The position after the last one.

    Returns:
        list: The (start, end) positions of each range, in the document.
    """
    document = editor.document()
    ranges = []
    block = document.findBlock(start)
    while block.isValid() and block.position() <= end:
        editor.highlighter.rehighlightBlock(block)
        for formatRange in block.layout().formats():
            if formatRange.format.fontCapitalization() != QFont.Capitalization.AllUppercase:
                continue
            rangeStart = max(block.position() + formatRange.start, start)
            rangeEnd = min(block.position() + formatRange.start + formatRange.length, end)
            if rangeStart < rangeEnd:
                ranges.append((rangeStart, rangeEnd))
        block = block.next()
    return ranges

def upperKeepingLength(text: str) -> str:
    """
    `text` in uppercase, character by character; a character whose uppercase has another
    length (such as ``ß``) is kept, so the positions of the text do not change.

    Args:
        text (str): The text.

    Returns:
        str: The text in uppercase.
    """
    return ''.join(char.upper() if len(char.upper()) == 1 else char for char in text)

def convertKeywordsToUppercase(self, *args):
    """
    Writes in uppercase the words that the editor of the current tab shows in uppercase: those
    of the selection, or of the whole text without one. Strings, comments and parameters are
    not changed, and with a profile without uppercase keywords nothing changes. The change is
    one undo step, and the cursor and the selection are kept.
    """
    textEditor = getattr(self, 'current_etlEditor', None)
    if textEditor is None or sip.isdeleted(textEditor):
        return None
    cursor = textEditor.textCursor()
    anchor, position = cursor.anchor(), cursor.position()
    if cursor.hasSelection():
        start, end = cursor.selectionStart(), cursor.selectionEnd()
    else:
        start, end = 0, textEditor.document().characterCount() - 1
    #Highlighting again does not change the text: the tab is not marked as changed
    textEditor.suppressTextChanged = True
    try:
        ranges = uppercaseRanges(textEditor, start, end)
    finally:
        textEditor.suppressTextChanged = False
    document = textEditor.document()
    changes = []
    for rangeStart, rangeEnd in ranges:
        edit = QTextCursor(document)
        edit.setPosition(rangeStart)
        edit.setPosition(rangeEnd, QTextCursor.MoveMode.KeepAnchor)
        original = edit.selectedText()
        upper = upperKeepingLength(original)
        if upper != original:
            changes.append((rangeStart, rangeEnd, upper))
    if not changes:
        return 0
    edit = QTextCursor(document)
    edit.beginEditBlock()
    for rangeStart, rangeEnd, upper in changes:
        edit.setPosition(rangeStart)
        edit.setPosition(rangeEnd, QTextCursor.MoveMode.KeepAnchor)
        edit.insertText(upper)
    edit.endEditBlock()
    #The text keeps its length: the cursor and the selection go back where they were
    cursor = textEditor.textCursor()
    cursor.setPosition(anchor)
    cursor.setPosition(position, QTextCursor.MoveMode.KeepAnchor)
    textEditor.setTextCursor(cursor)
    return len(changes)

#Function to insert a super comment
def insertSuperComment(self, *args):
    """
    Comments the line of the cursor (or the selected lines) with ``--#``, the heading of a
    block; a line already commented with ``--`` becomes ``--#``.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    
    textEditor = self.current_etlEditor
    cursor = textEditor.textCursor()
    cursor.select(QTextCursor.SelectionType.LineUnderCursor)
    line_text = cursor.selectedText()
    if line_text.startswith('--'):
        #Remove '--' from start of line
        textEditor.uncommentSelection()
        textEditor.commentSelection('#')
    else:
        #Insert '--#' at the beginning of the line
        textEditor.commentSelection('#')
    return None

#Generalized function to search for a specific character
def specialFind(self, character=';', forward=True, *args):
    """
    Selects the previous or next `character` in the current editor, starting again from the
    other end of the document when there is none in that direction.

    For ``;`` (Go > Previous query, Next query), the cursor moves to the ``;`` that separates
    queries as the execution sees them, skipping those in quotes and comments
    (``findQuerySeparator``). Any other text is found as it is: the menus use it for the
    ``--#-`` headings of the blocks (Go > Previous block, Next block).

    Args:
        character (str): The character to find.
        forward (bool): True for the next one, False for the previous one.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #The query separator moves to the ';' that the execution uses, skipping the
    ##ones inside quotes or comments
    if character == ';':
        findQuerySeparator(self.current_etlEditor, forward)
        return None
    #going back
    if forward==False:
        textEditor = self.current_etlEditor
        status = textEditor.find(character, QTextDocument.FindFlag.FindBackward)
        if status == False:
            #Starting again from the end
            textEditor.moveCursor(QTextCursor.MoveOperation.End)
            textEditor.find(character, QTextDocument.FindFlag.FindBackward)
    #going forward
    elif forward==True:
        textEditor = self.current_etlEditor
        status = textEditor.find(character, QTextDocument.FindFlag(0))
        if status == False:
            textEditor.moveCursor(QTextCursor.MoveOperation.Start)
            textEditor.find(character, QTextDocument.FindFlag(0))

#Function to move to the previous or next query separator
def findQuerySeparator(textEditor, forward=True):
    """
    Selects the previous or next ';' that separates queries, as the execution does
    (sqlSeparatorPositions): a ';' inside quotes or comments is skipped.

    It moves the cursor as QPlainTextEdit.find did: the found ';' is selected,
    forward searches start after the current selection and backward searches before
    it. Without a separator forward, the first one of the text is selected; without
    one backward, the cursor goes to the start of the text.

    Args:
        textEditor (QPlainTextEdit): The editor whose cursor is moved.
        forward (bool): True for the next separator, False for the previous one.
    """
    text = textEditor.toPlainText()
    #As positions of the cursor: Qt counts an emoji as two characters
    separators = utf16Positions(text, sqlSeparatorPositions(text))
    cursor = textEditor.textCursor()
    if forward:
        found = [pos for pos in separators if pos >= cursor.selectionEnd()]
        target = found[0] if found else (separators[0] if separators else None)
    else:
        found = [pos for pos in separators if pos < cursor.selectionStart()]
        target = found[-1] if found else None
    if target is None:
        textEditor.moveCursor(QTextCursor.MoveOperation.Start)
        return None
    cursor.setPosition(target)
    cursor.setPosition(target + 1, QTextCursor.MoveMode.KeepAnchor)
    textEditor.setTextCursor(cursor)

#Function to select up to previous query
def selectUpToPreviousQuery(self, *args):
    """Selects the text from the cursor back to the previous query separator."""
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    #Current position
    pos_start = textEditor.textCursor().position()
    #Going to previous ;
    self.specialFind(';', False)
    #Final position
    pos_end = textEditor.textCursor().position()
    #Selecting route
    cursor = QTextCursor(textEditor.document())
    cursor.setPosition(pos_start+1)
    cursor.setPosition(pos_end, QTextCursor.MoveMode.KeepAnchor)
    textEditor.setTextCursor(cursor)

#Function to select until next query
def selectUpToNextQuery(self, *args):
    """Selects the text from the cursor up to the next query separator."""
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    #Current position
    pos_start = textEditor.textCursor().position()
    #Going to next ; 
    self.specialFind(';', True)
    #Final position
    pos_end = textEditor.textCursor().position()
    #Selecting route
    cursor = QTextCursor(textEditor.document())
    cursor.setPosition(pos_start)
    cursor.setPosition(pos_end-1, QTextCursor.MoveMode.KeepAnchor)
    textEditor.setTextCursor(cursor)

#Function to go to the beginning of the document
def goToStartOfDocument(self, *args):
    """Moves the cursor of the current editor to the start of the document."""
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    cursor = QTextCursor(textEditor.document())
    cursor.movePosition(QTextCursor.MoveOperation.Start)
    textEditor.setTextCursor(cursor)

#Function to go to the end of the document
def goToEndOfDocument(self, *args):
    """Moves the cursor of the current editor to the end of the document."""
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    cursor = QTextCursor(textEditor.document())
    cursor.movePosition(QTextCursor.MoveOperation.End)
    textEditor.setTextCursor(cursor)

#Function to add the next occurrence to the selection
def addNextOccurrence(self, *args):
    """
    Adds the next occurrence of the selected text to the selection, with one more cursor
    (several cursors mode). Without a selection, nothing is added.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    textEditor = self.current_etlEditor
    cursor = textEditor.textCursor()
    #Only acts if there is any selection
    if cursor.hasSelection():
        #Getting the selection
        findText = cursor.selectedText()
        #Looking for the next occurrence
        text = textEditor.toPlainText()
        #Qt counts an emoji as two characters: the positions are converted to the ones of the text and back
        right_index = text.find(findText, indexFromUtf16(text, cursor.selectionEnd()))
        if right_index != -1:
            #Creating new cursor
            new_cursor = textEditor.textCursor()
            start, end = utf16Positions(text, (right_index, right_index + len(findText)))
            new_cursor.setPosition(start)
            new_cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            #Saving the previous cursor
            if cursor not in textEditor.multiCursorList:
                textEditor.multiCursorList.append(cursor)
            #Setting the new cursor
            textEditor.setTextCursor(new_cursor)
            #Adding the new cursor to the list
            textEditor.multiCursorList.append(new_cursor)
            #Setting multicursor values
            textEditor.multiCursorEnabled = True
            textEditor.blinkState = False
            textEditor.blinkTimer.stop()
            textEditor.viewport().update()
    textEditor.cursorChanged()
   
#Function to create a cursor on each line. At the beginning or at the end
def addCursorsToLineBorders(self, checked, _start=True, *args):
    """
    Puts a cursor at the start (`_start` True) or the end of each line of a selection that
    covers several lines (several cursors mode). Does nothing without such a selection, or
    when there are several cursors already.

    Args:
        checked (bool): State of the menu action (not used).
        _start (bool): True for the start of the lines, False for the end.
    """
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    #Determining direction
    if _start:
        direction = QTextCursor.MoveOperation.StartOfBlock
    else:
        direction = QTextCursor.MoveOperation.EndOfBlock

    textEditor = self.current_etlEditor
    cursor = textEditor.textCursor()
    #It only acts if there is a selection and not multicursor
    if cursor.hasSelection() \
        and cursor.document().findBlock(cursor.selectionStart()).blockNumber() != cursor.document().findBlock(cursor.selectionEnd()).blockNumber() \
        and not textEditor.multiCursorEnabled:

        #Getting the range of the selection
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        #Moving through each of the rows of the cursor
        cursor.setPosition(start)
        cursor.movePosition(direction, QTextCursor.MoveMode.KeepAnchor)
        #Activating multiCursor
        textEditor.multiCursorEnabled = True
        textEditor.multiCursorList.clear()
        #Moving through each line in the selection
        while cursor.position() < end:
            #Creating a copy of the cursor
            new_cursor = textEditor.textCursor()
            new_cursor.setPosition(cursor.position())
            #Moving to the end of the first line block
            new_cursor.movePosition(direction)
            #Saving the new cursor to the list
            textEditor.multiCursorList.append(new_cursor)
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            #Moving to the next block and stopping if you have reached the end
            moved = cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
            if not moved:
                break
        #Removing initial selection shading
        cursor.setPosition(new_cursor.position())
        textEditor.setTextCursor(cursor)

        #Resetting blinker
        textEditor.blinkState = True
        textEditor.blinkTimer.start(500)
        textEditor.viewport().update()
        textEditor.cursorChanged()

#Function to create an up or down cursor
def addCursorToAboveBelow(self, checked, _above=True, *args):
    """
    Adds a cursor on the line above (`_above` True) or below the cursor, or below or above
    each cursor when there are several already (several cursors mode).

    Args:
        checked (bool): State of the menu action (not used).
        _above (bool): True for the line above, False for the line below.
    """
    #Terminating if there is no active tab
    if not self.tabWidget:
        return
    #Determining direction of the new cursor
    if _above:
        direction = QTextCursor.MoveOperation.Up
    else:
        direction = QTextCursor.MoveOperation.Down
    #Referencing current cursor
    textEditor = self.current_etlEditor
    #If the multicursor is active
    if textEditor.multiCursorEnabled:
        #Moving through each of the already constructed cursors
        actual_cursors = textEditor.multiCursorList.copy()
        for cursor in actual_cursors:
            new_cursor = QTextCursor(cursor)
            new_cursor.setPosition(cursor.position())
            new_cursor.movePosition(direction)
            #Saving only if it does not exist in the list
            if all(new_cursor.position() != c.position() for c in actual_cursors):
                textEditor.multiCursorList.append(new_cursor)
                #Depending on where it was added, auto-scrolling
                textEditor.setTextCursor(new_cursor)
                textEditor.ensureCursorVisible()
                textEditor.setTextCursor(QTextCursor())
    #If there is multicursor active yet
    else:
        cursor = textEditor.textCursor()
        #Activating multiCursor
        textEditor.multiCursorEnabled = True
        #Creating a new cursor
        new_cursor = textEditor.textCursor()
        new_cursor.setPosition(cursor.position())
        new_cursor.movePosition(direction)
        #Saving cursors in the list
        textEditor.multiCursorList.append(cursor)
        textEditor.multiCursorList.append(new_cursor)

    #Resetting blinker
    textEditor.startMultiCursor()
    textEditor.cursorChanged()