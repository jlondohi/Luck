# SPDX-License-Identifier: GPL-3.0-or-later
"""
Running queries from the main window: the connection to the DSN, the preparation and
splitting of the SQL, block execution and its status table, cancelling a query, the
assistants and templates, the query history, the exports and the query log.

Its functions are bound to ``MainWindow`` as methods, so they take the window as
``self``. The preparation of the SQL text is in ``MyPackages.core.sqlText``, without Qt,
shared with the silent mode.
"""
#Importing native packages
import re, os, sys, yaml, platform \
    , subprocess , ctypes \
    , logging, threading, uuid
#Platform-specific modules: pwd only on Linux/macOS, ctypes.wintypes only on Windows
if sys.platform != 'win32':
    import pwd
else:
    import ctypes.wintypes
    pwd = None

import polars as pl
from datetime import datetime
from functools import partial
from typing import Literal

#Importing PyQt6 packages
from PyQt6.QtWidgets import QInputDialog, QLineEdit, QMessageBox, QMenu
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor, QAction
#Importing custom classes and methods
from MyPackages.MyPlainTextEdit import MyPlainTextEdit
from MyPackages.AsyncExecute import AsyncExecute
from MyPackages.utils.window_methods import askSaveFileName, currentStatusTexts, showWriteError
from MyPackages.utils.file_methods import externalProgramEnvironment
from MyPackages.utils.schedule_methods import scheduledRunEnded
from MyPackages.AsyncExport import AsyncExport
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.ResultExport import ExportPlan, excelRowLimit
from MyPackages.MyTreeView import ingestionCountQuery
from MyPackages.utils.set_shortcuts import keyedShortcut
from MyPackages.core.rowAssertions import AssertionSyntaxError, statementAssertions
from MyPackages.core.typedParameters import ParameterValueError, hasDefault, invalidParameters, parameterSpec
from MyPackages.core.connectionRegistry import ConnectionRegistry
from MyPackages.core.metadataCatalog import dbmsName, usesShowStatements
from MyPackages.core.scheduledRuns import openStates
from MyPackages.core.queryReview import changingStatements, defaultReviewRules, reviewStatements
from MyPackages.core.settingPacks import confirmChangesKey, dataSource, dataSourceLabel, dateColumns, inheritedSettings

#============================================================
#SQL text scanning: MyPackages.core.sqlText (without Qt, shared with the silent mode).
#============================================================
from MyPackages.core.sqlText import (indexFromUtf16, statementRanges, utf16Length, utf16Positions, applyParams, sqlSeparatorPositions, splitSqlStatements, statementStarts,
    defaultCsvSeparator, cleanSql)

#============================================================   
#Functions focused on the execution of one or several queries
#============================================================
#SQL Menu Functions
#------------------
#Function to establish DSN
def applySelectedDSN(self, action, *args):
    """
    Gives the DSN chosen in the DSN menu (the data of `action`) to the
    tab shown, which runs its queries there from now on. The DSN also becomes the default
    of the session settings, taken by the tabs of a session saved before each tab had its own
    DSN. The connection of the DSN is used when it is open, or asked for (``activateDsn``);
    the connection of the previous DSN is closed when no tab uses it any more.

    Args:
        action (QAction): The action of the menu.
    """
    dsn = action.data()
    #The shared connection belongs to the DSN of the window before the change
    adoptSharedConnection(self)
    self.dsn = activeDsn(self)
    self.cfg_session.index['prede_dsn'] = dsn
    #Saving the session
    self.cfg_session.save()
    tabData = self.tabInfo.get(getattr(self, 'current_tabName', None))
    if tabData is not None:
        tabData['dsn'] = dsn
        updateTooltips = getattr(self, 'updateTabTooltips', None)
        if updateTooltips is not None:
            updateTooltips()
    activateDsn(self, dsn)

#Function to tell the DSN of the window
def activeDsn(self, *args):
    """
    Return the DSN of the window: the one of the script tab shown, or of the last one shown
    while another tab (Ecosystem, a settings tab) is shown. Before it is known, the default DSN
    of the session settings.
    """
    dsn = getattr(self, 'dsn', None)
    return dsn if dsn is not None else defaultDsn(self)

#Function to tell the default DSN
def defaultDsn(self, *args):
    """Return the default DSN of the session settings, or None."""
    settings = getattr(self, 'cfg_session', None)
    return settings.index.get('prede_dsn') if settings is not None else None

#Function to tell the DSN of a tab
def tabDsn(self, tabName, *args):
    """Return the DSN of the script tab `tabName`; the default DSN when it has none."""
    data = getattr(self, 'tabInfo', {}).get(tabName) or {}
    return data.get('dsn') or defaultDsn(self)

#Function to tell the connection registry of the window
def connectionRegistry(self, *args) -> ConnectionRegistry:
    """Return the registry of the connections of the window, made when it has none yet."""
    registry = getattr(self, 'connections', None)
    if registry is None:
        registry = self.connections = ConnectionRegistry()
    return registry

#Function to keep the shared connection in the registry
def adoptSharedConnection(self, *args):
    """
    Keeps the shared connection (``self.conn``) in the registry as the one of the DSN of the
    window, when the registry has none for it: the shared connection is always the one of that
    DSN, also when it was given to ``self.conn`` directly.
    """
    registry = connectionRegistry(self)
    dsn = activeDsn(self)
    if self.conn is not None and dsn is not None and registry.connection(dsn) is None:
        registry.connections[dsn] = self.conn

#Function to tell the DSNs that need a connection
def dsnsInUse(self, *args) -> set:
    """
    Return the DSNs that need their connection: the ones of the script tabs, the one of the
    window and the ones of the scheduled runs still to run.
    """
    prede = defaultDsn(self)
    dsns = {data.get('dsn') or prede for data in getattr(self, 'tabInfo', {}).values()}
    dsns.add(activeDsn(self))
    dsns.update(run.dsn for run in getattr(self, 'scheduledRuns', []) if run.state in openStates)
    dsns.discard(None)
    return dsns

#Function to make a DSN the one of the window
def activateDsn(self, dsn, *args):
    """
    Makes `dsn` the DSN of the window, when it is not already: the shared connection
    (``self.conn``) becomes the one of `dsn`, the autocompletion keeps the columns read from it,
    the DSN menu marks it, the status bar shows its connection, and the tree of the Ecosystem tab
    is the one of `dsn`. A DSN without a connection is connected, once LUCK has started its
    connections; the connections that no tab uses any more are closed.

    Args:
        dsn (str | None): The DSN.
    """
    if dsn == getattr(self, 'dsn', None):
        return None
    adoptSharedConnection(self)
    self.dsn = dsn
    registry = connectionRegistry(self)
    self.conn = registry.connection(dsn)
    useDsnTree = getattr(self, 'useDsnTree', None)
    if useDsnTree is not None:
        useDsnTree(dsn)
    #The autocompletion keeps only the tree and the columns read from this DSN
    self.refreshCompletionWords()
    markDsnAction(self, dsn)
    if self.conn is None:
        if getattr(self, 'connectionsStarted', True) and dsn and dsn not in registry.connecting:
            requestConnection(self, dsn)
    elif dsn != getattr(self, 'metadataDsn', None):
        self.metadataDsn = dsn
        self.openMetadataConnection.emit(dsn)
    showConnectionState(self)
    releaseUnusedConnections(self)

#Function to follow the DSN of the tab shown
def followTabDsn(self, *args):
    """Makes the DSN of the script tab shown the DSN of the window (``activateDsn``)."""
    tabName = getattr(self, 'current_tabName', None)
    if tabName in self.tabInfo:
        activateDsn(self, tabDsn(self, tabName))

#Function to mark the DSN of the window in the DSN menu
def markDsnAction(self, dsn, *args):
    """
    Checks the action of `dsn` in the DSN menu, and no other, and shows the marks of the DSNs
    on the tabs and the status bar (``showDsnMarks``).
    """
    menu = getattr(self, 'menuSelectDSN', None)
    if menu is None:
        return None
    for action in menu.actions():
        action.setChecked(action.data() == dsn)
    showDsnMarks = getattr(self, 'showDsnMarks', None)
    if showDsnMarks is not None:
        showDsnMarks()

#Function to ask for the connection of a DSN
def requestConnection(self, dsn, *args):
    """
    Asks the connection thread for a connection to `dsn`. The thread opens one connection at a
    time: while it is busy, `dsn` waits in ``connectionQueue`` and is connected when the thread
    ends (``startPendingConnection``).

    Args:
        dsn (str | None): The DSN; nothing is asked without one, nor while LUCK closes.
    """
    if not dsn or getattr(self, 'windowClosing', False):
        return None
    registry = connectionRegistry(self)
    registry.connecting.add(dsn)
    thread = self.asyncConnMan
    if thread.isRunning():
        queue = self.__dict__.setdefault('connectionQueue', [])
        if dsn != getattr(thread, 'targetDsn', None) and dsn not in queue:
            queue.append(dsn)
    else:
        thread.targetDsn = dsn
        thread.start()
    if dsn == activeDsn(self):
        showConnectionState(self)

#Function to connect again the DSN of the window
def connectActiveDsn(self, *args):
    """The connection button and the Connect action: connect again the DSN of the window."""
    requestConnection(self, activeDsn(self))

#Function to connect the DSNs in use at start
def startConnections(self, *args):
    """Connects the DSNs in use when LUCK starts: the one of the window first."""
    self.connectionsStarted = True
    active = activeDsn(self)
    for dsn in [active] + sorted(dsnsInUse(self) - {active}):
        requestConnection(self, dsn)
    showConnectionState(self)
    showTabDsns(self)

#Function to show the DSNs of the tabs
def showTabDsns(self, *args):
    """
    Shows the DSNs of the tabs where the window shows them, when it has them: their trees in
    the Ecosystem tab, and their marks on the tabs and the status bar.
    """
    for name in ('showDsnTrees', 'showDsnMarks'):
        show = getattr(self, name, None)
        if show is not None:
            show()

#Function to start the connection left pending by a DSN change
def startPendingConnection(self, *args):
    """
    Slot of ``asyncConnMan.finished``: starts the connection of the next DSN waiting in
    ``connectionQueue`` that is still in use.
    """
    queue = self.__dict__.setdefault('connectionQueue', [])
    registry = connectionRegistry(self)
    #Not while LUCK closes: its threads are being stopped
    if getattr(self, 'windowClosing', False):
        queue.clear()
    while queue:
        dsn = queue.pop(0)
        if dsn in dsnsInUse(self):
            self.asyncConnMan.targetDsn = dsn
            self.asyncConnMan.start()
            return None
        registry.connecting.discard(dsn)

#Function to indicate 'in process of connection with DSN'
def connectingDSN(self, *args):
    """
    Slot of ``asyncConnMan.conManWorking``: shows in the status bar that LUCK is connecting,
    when the attempt is for the DSN of the window.
    """
    target = getattr(self.asyncConnMan, 'targetDsn', None) if hasattr(self, 'asyncConnMan') else None
    if target not in (None, activeDsn(self)):
        return None
    #The element of the data source next to it already shows the DSN
    self.dsn = activeDsn(self)

    self.lbl_status.setText(self.i18nNes('status-bar', 'sc-db'))
    setConnectedButton(self, False)

#Function to show whether the connection button is connected
def setConnectedButton(self, connected, *args):
    """Shows the connection button of the status bar as connected or not."""
    self.bt_connect.setProperty('connected', connected)
    self.bt_connect.style().unpolish(self.bt_connect)
    self.bt_connect.style().polish(self.bt_connect)

#Function to show the connection of the DSN of the window
def showConnectionState(self, *args):
    """
    Shows in the status bar the connection of the DSN of the window: connected, being
    connected, not connected, or no DSN chosen yet.
    """
    dsn = activeDsn(self)
    if self.conn:
        text = self.i18nNes('status-bar', 'c-db')
    elif dsn and dsn in connectionRegistry(self).connecting:
        text = self.i18nNes('status-bar', 'sc-db')
    elif dsn:
        text = self.i18nNes('status-bar', 'nc-db')
    else:
        text = self.i18nNes('status-bar', 'no-dsn')
    self.lbl_status.setText(text)
    setConnectedButton(self, bool(self.conn))

#DSN function connected
def connectedDSN(self, conn, dsn=None, *args):
    """
    Receives the result of the connection thread.

    A connection is kept as the one of its DSN, and the one it replaces is retired. When the
    DSN is the one of the window, it also becomes the shared connection (``self.conn``): the
    status bar and the connection button show it, ``firstConnectionSignal`` is emitted, the
    metadata connection is opened when the DSN changed (not on the periodic reconnection)
    and the DSN is written to the log when it is being recorded. Without a connection, the
    status bar shows that there is none.

    A result for a DSN that no tab uses any more (it was changed while the attempt was
    running) is discarded, and its connection is closed without being used.

    Args:
        conn: The new connection, or None when it failed.
        dsn (str | None): The DSN tried; the one asked of the thread when None.
    """
    _dsnC = self.i18nNes('log-messages', 'dsn-changed')
    adoptSharedConnection(self)
    registry = connectionRegistry(self)
    if dsn is None:
        dsn = getattr(self.asyncConnMan, 'targetDsn', None) if hasattr(self, 'asyncConnMan') else None
        if dsn is None:
            dsn = activeDsn(self)

    #Result of an attempt for a DSN that no tab uses: its connection is never shared, so
    ##it is closed now
    if dsn not in dsnsInUse(self):
        logging.info("The DSN changed while connecting: the connection to the previous DSN is discarded")
        registry.connecting.discard(dsn)
        if conn:
            closeConnection(conn)
        return None

    if conn:
        #The replaced connection is closed instead of being left open
        self.retireConnection(registry.put(dsn, conn))
        #Read now, while no query uses the connection
        self.__dict__.setdefault('dbmsNames', {})[dsn] = dbmsName(conn)
    else:
        registry.connecting.discard(dsn)
    if dsn != activeDsn(self):
        #The tree of another DSN of the tabs is checked once it is connected
        downloadTree = getattr(self, 'downloadTree', None)
        if conn and downloadTree is not None:
            downloadTree(dsn=dsn)
        return None

    self.dsn = dsn
    self.conn = registry.connection(dsn)
    if conn:
        self.lbl_status.setText(self.i18nNes('status-bar', 'c-db'))
        setConnectedButton(self, True)
        self.firstConnectionSignal.emit()
        #Opening the metadata connection at start and when the DSN changes; the periodic
        #reconnection to the same DSN does not reopen it
        if dsn != self.metadataDsn:
            self.metadataDsn = dsn
            self.openMetadataConnection.emit(dsn)

        #Bringing new connection to the log
        if self.recordingLog:
            self.log_file.write(f'\n[{_dsnC.upper()}]: {dsn}')
            self.loggedDsn = dsn
    else:
        #Without a DSN (a new installation) the status bar asks for one
        _nc_db = self.i18nNes('status-bar', 'nc-db')
        self.lbl_status.setText(_nc_db if dsn else self.i18nNes('status-bar', 'no-dsn'))
        setConnectedButton(self, False)

#Function to close the connections that no tab uses
def releaseUnusedConnections(self, *args):
    """
    Retires the connections of the DSNs that are not in use any more (``dsnsInUse``), and
    the ones the metadata worker keeps for them.
    """
    adoptSharedConnection(self)
    registry = connectionRegistry(self)
    inUse = dsnsInUse(self)
    for dsn in registry.unused(inUse):
        logging.info('The connection of a data source that no tab uses is closed')
        self.retireConnection(registry.take(dsn))
    #The metadata worker closes its connections of those DSNs too
    keepMetadata = getattr(self, 'keepMetadataConnections', None)
    if keepMetadata is not None:
        keepMetadata.emit(set(inUse))

#Function to close every connection of the window
def closeAllConnections(self, *args):
    """Retires every connection of the window, the shared one included (closing LUCK)."""
    connections = connectionRegistry(self).takeAll()
    if self.conn is not None and all(conn is not self.conn for conn in connections):
        connections.append(self.conn)
    self.conn = None
    for conn in connections:
        self.retireConnection(conn)

#Function to close a connection that is no longer the shared one
def retireConnection(self, conn, *args):
    """
    Closes a replaced shared connection. While a query is running, AsyncExecute may
    still be using it, so it is kept in `retiredConnections` and closed when the
    query ends (endAsyncExecute).

    Args:
        conn (pyodbc.Connection | None): The replaced connection; None is ignored.
    """
    if conn is None:
        return None
    if self.cursorIsWorking:
        self.retiredConnections.append(conn)
    else:
        closeConnection(conn)

#Function to close the connections retired while a query was running
def closeRetiredConnections(self, *args):
    """Closes every connection waiting in `retiredConnections`."""
    connections, self.retiredConnections = self.retiredConnections, []
    for conn in connections:
        closeConnection(conn)

#Function to close one connection; a failure is only logged
def closeConnection(conn, *args):
    """
    Closes `conn`. A failure to close is logged and does not stop LUCK.

    Args:
        conn (pyodbc.Connection): Connection to close.
    """
    try:
        conn.close()
    except Exception as e:
        logging.warning(f'Unable to close a replaced connection: {type(e).__name__}: {e}')

#Function to reconnect DSN
def reconnectDsn(self, *args):
    """
    Periodic reconnection (``timerDsn``, about every 30 minutes): restarts the timer and connects
    again the DSNs in use (``dsnsInUse``), unless a query is running.
    """
    #Resetting timer
    self.timerDsn.stop()
    self.timerDsn.start()
    #Reconnect the DSNs in use if the cursor is not working
    if not self.cursorIsWorking:
        for dsn in sorted(dsnsInUse(self)):
            requestConnection(self, dsn)
        return None

#Function to change the state of word wrap
def changeWordWrap(self, event, *args):
    """
    Wraps the long lines of every editor, or not, and keeps the choice in the session settings.

    Args:
        event (bool): True to wrap the lines.
    """
    #Applying changes to each plain text widget
    for editor in self.centralWidget().findChildren(MyPlainTextEdit):
        editor.changeWrapMode(event)
    self.cfg_session.index['worldWrap'] = event
    self.cfg_session.save()

#Function to verify connection, used before executing one or more 
##queries.
def verifyConn(self, *args):
    """
    Returns True when there is a connection; otherwise tells the user and returns False.
    """
    #Checking if there is a connection
    try:
        conn = self.conn
    except AttributeError:
        #Creating a QMessageBox instance to display the error message
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgE'))
        msg.setText(self.i18nNes('execution', 'msgs', 'msg6'))
        msg.exec()
        return False
    else:
        if conn:
            return True
        else:
            #Creating a QMessageBox instance to display the error message
            msg = QMessageBox()
            msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgE'))
            msg.setText(self.i18nNes('execution', 'msgs', 'msg6'))
            msg.exec()
            return False

#Function focused on executing the query(s). This is the last instance before executing in a second thread. 
# Its purpose is to determine whether to execute it or add it to the current execution list. 
# Use the asyncExecute to execute it.
def runQueries(self, queries, cls: Literal['console', 'file']='console', saveAs=False, origin=None, *args):
    """
    Runs the queries of `queries`, or adds them to the running block: they are prepared
    (``prepareTasks``) and started in the current tab (``startTasks``), on its DSN. While a block
    of another DSN runs, the user is told to wait: the block uses the connection of its own DSN.

    Args:
        queries (str): The queries, without comments (cleanQ).
        cls (str): 'console' (shown in LUCK) or 'file' (saved to a file).
        saveAs (bool): Ask where to save the file.
        origin (tuple): (editor, text, offset) when the queries come from an editor:
            the editor, the text of it they were taken from, before cleanQ, and the
            position of that text in the editor. Each row of the status table then
            keeps the place where its query starts, for "Go to query".
    """
    tasks = prepareTasks(self, queries, cls, saveAs, origin)
    if tasks is None:
        return None
    #Determining whether to send the block or add it to the existing
    if self.cursorIsWorking:
        #While a stop is pending, new queries would undo it and be lost
        if self.stoppingQuery:
            msg = QMessageBox(self)
            msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle(self.i18nNes('execution', 'status', 'running'))
            msg.setText(self.i18nNes('execution', 'msgs', 'msg13'))
            msg.exec()
            return None
        #The running block uses the connection of its DSN: queries of another DSN cannot join it
        if getattr(self.asyncExecute, 'dsn', None) not in (None, activeDsn(self)):
            msg = QMessageBox(self)
            msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle(self.i18nNes('execution', 'status', 'running'))
            msg.setText(self.i18nNes('execution', 'msgs', 'other-dsn-running'))
            msg.exec()
            return None
        #Showing new queries
        all_tasks = pl.concat([self.asyncExecute.tasks, tasks], how='vertical')
        #Do not exceed app limit
        limit = self.cfg_app.index.get('query-queue-limit')
        if limit is not None and isinstance(limit, int) and all_tasks.shape[0] > limit:
            #Creating a QMessageBox instance to display the error message
            msg = QMessageBox()
            msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
            msg.setWindowIcon(self.icon)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle(self.i18nNes('execution', 'status', 'running'))
            msg.setText(self.i18nNes('execution', 'msgs', 'msg11'))
            msg.exec()
            return
        
        result = self.current_result
        rType = result.rType
        result.loadData(all_tasks, rType)
        #Sending new queries
        self.asyncExecute.prepareTask(tasks, append=True)
        return None

    startTasks(self, tasks, self.current_tabName)

#Function to prepare the queries of a run
def prepareTasks(self, queries, cls: Literal['console', 'file']='console', saveAs=False, origin=None, *args):
    """
    Prepares the queries of `queries` to run, without running them: the session is saved,
    the connection is checked, the queries are reviewed (``confirmQueryReview``), their
    ``--#assert`` conditions read and their parameters checked, and each one gets its row of the
    status table, with its place in the editor. Every question to the user is asked here, so
    the tasks can also run later (a scheduled run).

    Args:
        queries (str): The queries, without comments (cleanQ).
        cls (str): 'console' (shown in LUCK) or 'file' (saved to a file).
        saveAs (bool): Ask where to save the file.
        origin (tuple): (editor, text, offset) when the queries come from an editor (see
            ``runQueries``).

    Returns:
        pl.DataFrame | None: The status table of the tasks; None when nothing can run (no tab,
        no query, no connection, a refused review, an assertion error or a missing parameter).
    """
    _waiting  = self.i18nNes('execution', 'status', 'waiting')
    
    #Save session
    self.actualSession.saveSession(self.tabInfo)
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    #Terminating if there is nothing to execute (empty text, only comments
    #or only ';'). Starting asyncExecute with no tasks would fail.
    statements = splitSqlStatements(queries)
    if not statements:
        return None
    #Verifying connection
    if not self.cursorIsWorking:
        msg = self.verifyConn()
        if not msg:
            return None
    #Common mistakes, before anything runs (rules without AI, nothing is sent)
    if not confirmQueryReview(self, statements):
        return None

    #Creating a list of formatted queries that will be sent to the asyncExecute
    tasks = [] 
    ##Creating a template row for the Status DataFrame  
    template_row = {
          'status':     ''
        , 'query':      ''
        , 'params':     ''
        , 'shape':      ''
        , 'time':       ''
        , 'resources':  ''
        , 'error':      ''
        #Internal operation columns
        , 'cls':        ''
        , 'saveAs':     False
        #Place of the query in its editor, for "Go to query"
        , 'anchor':     ''
        #Conditions on the rows of the query (--#assert), one per line
        , 'assert':     ''
    }

    #Assertions of the queries, read from the text with its comments
    try:
        assertions = queryAssertions(origin, statements)
    except AssertionSyntaxError as exc:
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'assert-syntax'))
        msg.setText(str(exc))
        msg.exec()
        return None
    
    #Separating Queries and Parameters
    #---------------------------------
    for query in statements:
        #Passing the next in case of blank query
        if not query.strip():
            continue
        #Validating and filtering parameters
        state, params = self.verifyFilterParams(query)
        #Giving a more leible format to the parameter dictionary
        params = str(yaml.dump(params, allow_unicode=True))
        params = params.rstrip('\n')
        #Ending if at least one query has missing parameters
        if not state:
            return
        #Adding the new row to the status DataFrame
        new_row = template_row.copy()
        new_row['status'] = _waiting
        new_row['query']  = query
        new_row['params'] = params
        new_row['cls']    = cls
        new_row['saveAs'] = saveAs
        tasks += [new_row.copy()]

    #Places of the queries in their editor
    for row, anchor in zip(tasks, self.anchorQueries(origin, statements)):
        row['anchor'] = anchor
    for row, conditions in zip(tasks, assertions):
        row['assert'] = conditions
    
    #Creating the DataFrame with the status
    return pl.DataFrame(tasks)

#Function to start prepared tasks in a tab
def startTasks(self, tasks, tabName, dsn=None, *args):
    """
    Starts the executor with the prepared `tasks` (``prepareTasks``); their results go to the
    tab `tabName`. LUCK must not be running another block.

    Args:
        tasks (pl.DataFrame): The status table of the tasks.
        tabName (str): Key of the tab in ``tabInfo``.
        dsn (str | None): The DSN to run them on; the one of the tab when None.
    """
    self.pruneQueryAnchors(tasks)
    self.asyncExecute.tab_name = tabName
    self.asyncExecute.prepareTask(tasks)
    self.startAsyncExecute(dsn)

#Function to start the executor, with its tasks ready, and show that LUCK is working
def startAsyncExecute(self, dsn=None, *args):
    """
    Starts the execution thread with the fetch limit and marks LUCK as working: the Abandon
    actions are enabled, the status bar, the working animation and the tray icon show it.

    The block runs on the connection of `dsn`, given to the thread before it starts: changing
    tab while it runs does not change it. The DSN is written to the log being recorded when it
    is not the last one written.

    Args:
        dsn (str | None): The DSN of the block; the one of its tab when None.
    """
    worker = self.asyncExecute
    if dsn is None:
        dsn = tabDsn(self, getattr(worker, 'tab_name', None))
    conn = connectionRegistry(self).connection(dsn)
    if conn is None and dsn == activeDsn(self):
        conn = self.conn
    worker.dsn = dsn
    worker.assignedConn = conn
    if getattr(self, 'recordingLog', False) and dsn != getattr(self, 'loggedDsn', None):
        self.log_file.write(f"\n[{self.i18nNes('log-messages', 'dsn-changed').upper()}]: {dsn}")
        self.loggedDsn = dsn
    self.asyncExecute.fetch = self.fetch
    #Working from now on: queries sent before the thread starts are added to the queue
    ##instead of replacing the block
    with self.asyncExecute.lock:
        self.asyncExecute.working = True
    self.asyncExecute.start()
    _running = self.i18nNes('execution', 'status', 'running')
    
    #Marking the system as working
    self.cursorIsWorking = True
    self.setAbandonEnabled(True)
    self.lbl_status.setText(self.i18nNes('status-bar', 'working'))
    #Starting working animation
    self.animationW_state = True
    self.animationTimer.start()
    self.updateTrayIcon(_running)

    
#Function to handle the animation of the asyncExecute button
def animationExcWorker(self, *args):
    """
    Alternates the icon of the working animation while a query runs.
    """
    #Exchanging icon according to status
    if self.animationW_state:
        self.bt_working.setIcon(self.excWorkerIcon2)
    else:
        self.bt_working.setIcon(self.excWorkerIcon1)
    self.animationTimer.start()
    self.animationW_state = not self.animationW_state

#Function to run the queries that arrived when the block was ending
def runTasksLeft(self, status, *args) -> bool:
    """
    Starts the executor again when its block ended well with tasks still queued: they were sent
    between the end of its thread and the moment the window received it, so nothing ran them.
    After a failure or a stop they stay waiting, as the rest of the block.

    Args:
        status (str): The final state of the block.

    Returns:
        bool: True when the executor was started.
    """
    worker = getattr(self, 'asyncExecute', None)
    if (not isinstance(worker, AsyncExecute) or status != worker._executed
            or getattr(self, 'windowClosing', False)):
        return False
    with worker.lock:
        if not worker.queue:
            return False
    #The thread reported its end as its last action: it ends at once
    worker.wait()
    logging.info('Queries sent when the previous ones were ending: they run now')
    self.startAsyncExecute(worker.dsn)
    return True

#Function to indicate that the asyncExecute has finished
def endAsyncExecute(self, status, *args):
    """
    Marks the end of the execution: the status bar, the animation and the tray icon show it, the
    connections replaced while the query ran are closed, the reconnection timer starts again and
    the data of the current tab is reloaded. When columns of numbers were kept as exact text
    (``setTabTextNumbers``), the status bar says how many. The end of a scheduled run decides
    whether it is tried again (``scheduledRunEnded``). The queries that arrived while the block was
    ending run then (``runTasksLeft``). The end of an abandoned query changes nothing.

    Args:
        status (str): The final state, shown by the tray icon.
    """
    #Status bar
    self.cursorIsWorking = False
    stopped = getattr(self, 'stoppingQuery', False)
    self.stoppingQuery = False
    self.setAbandonEnabled(False)
    #Closing the connections replaced while the query was running
    self.closeRetiredConnections()
    self.lbl_status.setText(self.i18nNes('status-bar', 'end'))
    #Finishing the working animation
    self.animationTimer.stop()
    self.updateTrayIcon(status)
    #Resetting reconnectDsn timer
    self.timerDsn.stop()
    self.timerDsn.start()
    #Updating the Information of the Active Tab
    self.tabChanged()
    #Numbers shown as text, so that the user knows why they sort and filter as texts. After
    ##tabChanged, which writes the end in the status bar
    if self.textNumbersNotice:
        self.lbl_status.setText(self.i18nNes('status-bar', 'text-numbers').format(self.textNumbersNotice))
        self.textNumbersNotice = 0
    #A scheduled run that ended is finished, failed or tried again; last, so that the status
    ##bar shows its retry
    scheduledRunEnded(self, stopped)
    if not stopped:
        runTasksLeft(self, status)

#Identifying the query (query between ';') running
def identifyQuery(self, *args):
    """
    Returns the query of the cursor of the current editor: the text between the ``;`` before and
    after the cursor, skipping those inside quotes or comments (the start or the end of the text
    when there is none). The selection of the editor is not changed.

    Returns:
        tuple | None: (query, start, end) positions in the text; None when there are no tabs.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Getting the current cursor
    cursor = self.current_etlEditor.textCursor()
    etl_text = self.current_etlEditor.toPlainText()
    #Qt counts an emoji as two characters: without this, the ones before the cursor moved it to
    ##another query
    cursor_position = indexFromUtf16(etl_text, cursor.position())

    #The text between the ';' before and after the cursor, ignoring the ones inside quotes or
    ##comments; the silent mode lists the same ranges
    [(left_index, right_index)] = statementRanges(etl_text, [cursor_position])
    return etl_text[left_index:right_index], left_index, right_index


#Identifying the table in which right click was clicked
def identifyTable(self, *args):
    """
    Returns the word of the cursor of the current editor, delimited by spaces, ``;`` and line
    breaks: the table name used by the assistants.

    Returns:
        str | None: The word; None when there are no tabs.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Getting the current cursor
    cursor = self.current_etlEditor.textCursor()
    etl_text = self.current_etlEditor.toPlainText()
    #Qt counts an emoji as two characters: the positions are converted to the ones of the text
    cursor_position = indexFromUtf16(etl_text, cursor.position())
    #Getting the index of the end of the block
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
    end_block = indexFromUtf16(etl_text, cursor.position())
    #Find the index of the closest character before and after the cursor
    left = []
    right = []
    for item in [' ', ';', '\n']:
        #Searching for mark to the left
        value = etl_text.rfind(item, 0, cursor_position) + 1
        left += [value] if value > 0 else [0]
        #Searching mark to the right
        value = etl_text.find(item, cursor_position)
        right += [value] if value > 0 else right

    left_index = 0 if len(left) == 0 else max(left)
    right_index = end_block if len(right) == 0 else min(right)

    #Get the text to the left and right of the cursor
    text_left = etl_text[left_index:cursor_position]
    text_right = etl_text[cursor_position:right_index]
    return text_left + text_right

        
#Creating a query without comments to be executed. Remember that
#comments are those that begin with -- or /* */. Text inside quotes and the
#user's spacing and line breaks are preserved.
def cleanQ(self, queries, params={}, *args):
    """
    Returns `queries` without comments, ready to execute: line comments are removed, a block
    comment becomes a space (so the words around it stay apart), line breaks become ``\\n`` and
    the text is stripped. A byte order mark (U+FEFF) outside quotes is removed. Optimizer hints (comments whose text starts with ``+``, such as
    ``/* +SHUFFLE */`` or ``-- +NOSHUFFLE``) are kept as they are, so that the database reads them.

    Args:
        queries (str): The SQL text.
        params (dict): Not used.

    Returns:
        str: The cleaned text.
    """
    return cleanSql(queries)

#Function to verify and filter only the parameters of the consultation
def verifyFilterParams(self, queries, *args):
    """
    Checks the parameters (``{name}``) that `queries` uses: when some of them have no value, the
    user is told which ones (a general message for more than five). A typed parameter without
    a value takes its default (``{d:date=today}``), and a value that does not fit its type
    (``core.typedParameters``) is reported too.

    Args:
        queries (str): The SQL text.

    Returns:
        tuple | None: (True, the parameters used with their values) or (False, the names without
        a value); None when there are no tabs.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Taking the necessary parameters for the Querie
    params = self.current_paramsEtl.copy()
    params_query = {f'{{{match}}}' for match in re.findall(self.re_parameters, queries)}
    filtered_params = {key: params[key] for key in params_query if key in params}
    #A typed parameter without a value takes its default
    for key, value in filtered_params.items():
        spec = parameterSpec(key)
        if value == '' and spec is not None and spec.default is not None:
            filtered_params[key] = spec.default
    #If some of the parameters are not defined, then the return is false + the missing ones
    missing = [key for key, value in filtered_params.items() if value == '' and not hasDefault(key)]
    if missing:
        message = f"{self.i18nNes('execution', 'msgs', 'msg8')}: {', '.join(missing)}"
        #If there are multiple without specifying, the error message changes
        if len(missing) > 5:
            message = self.i18nNes('execution', 'msgs', 'msg9')
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msg7'))
        msg.setText(message)
        msg.exec()
        #At least a parameter is empty
        return False, missing
    #Values that do not fit the type of their parameter
    invalid = invalidParameters(filtered_params)
    if invalid:
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'param-invalid'))
        msg.setText('\n'.join(invalid))
        msg.exec()
        return False, invalid
    #If everything is fine, return true + the parameters
    return True, filtered_params

#Function linked directly to execute.
##Find the inputs to run query between ';'
def runShortTask(self, *args):
    """
    Executes the query of the cursor (``identifyQuery``), without comments; nothing when it is
    empty.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    #Identifying the query on the cursor
    rawQuery, left_index, _ = self.identifyQuery()
    #Cleaning comments
    query = self.cleanQ(rawQuery)
    if query == '':
        return None
    #Sending to execution
    offset = utf16Length(self.current_etlEditor.toPlainText()[:left_index])
    self.runQueries(query, cls='console', saveAs=False,
                    origin=(self.current_etlEditor, rawQuery, offset))
    
#Function linked directly to run all.
def runLongTask(self, *args):
    """
    Executes every query of the current editor, after the user confirms it.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Cleaning comments
    etl_text = self.current_etlEditor.toPlainText()
    queries = self.cleanQ(etl_text)
    #Terminating process if there is no query
    if queries == '':
        return None

    #Asking the user if they are sure
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgBE'))
    msg.setText(self.i18nNes('execution', 'msgs', 'msg10'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    answer = msg.exec()
    if answer == QMessageBox.StandardButton.Yes:
        #Sending to execution
        self.runQueries(queries, cls='console', saveAs=False,
                        origin=(self.current_etlEditor, etl_text, 0))
    else:
        return None

#Function linked directly to run selected.
def runLongTaskSelected(self, *args):
    """
    Executes the selected text. The user confirms it first when the selection has more than one
    ``;`` separator.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Getting the selected text
    cursor = self.current_etlEditor.textCursor()
    selected = cursor.selectedText()
    #Cleaning comments
    queries = self.cleanQ(selected)
    
    #Terminating process if there is no query
    if not queries:
        return None

    #Determining if there are multiple queries and if it should ask about their execution
    answer = QMessageBox.StandardButton.Yes #Default
    if len(sqlSeparatorPositions(str(queries)))>1:
        #Asking the user if they are sure
        msg = QMessageBox(self)
        msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        msg.setWindowIcon(self.icon)
        msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgBE'))
        msg.setText(self.i18nNes('execution', 'msgs', 'msg10'))
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.Yes)
        answer = msg.exec()
  
    if answer == QMessageBox.StandardButton.Yes:
        #Sending to execution. selectedText ends lines with U+2029, one character as '\n'
        self.runQueries(queries, cls='console', saveAs=False,
                        origin=(self.current_etlEditor, selected, cursor.selectionStart()))
    else:
        return None

#Function linked directly to run Above.
def runLongTaskAbove(self, *args):
    """
    Executes the queries before the query of the cursor, after the user confirms it.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Identifying previous queries
    _, left_index, _ = self.identifyQuery()
    etl_text = self.current_etlEditor.toPlainText()
    queries = etl_text[0:left_index]
    
    #Cleaning comments
    queries = self.cleanQ(queries)
    if queries == '':
        return None
    
    #Asking the user if they are sure
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgBE'))
    msg.setText(self.i18nNes('execution', 'msgs', 'msg10a'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    answer = msg.exec()
    if answer == QMessageBox.StandardButton.Yes:
        #Sending to execution
        self.runQueries(queries, cls='console', saveAs=False,
                        origin=(self.current_etlEditor, etl_text[0:left_index], 0))
    else:
        return None
    
#Function linked directly to run Below.
def runLongTaskBelow(self, *args):
    """
    Executes the query of the cursor and the ones below it, after the user confirms it.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None

    #Identifying previous queries
    query, left_index, right_index = self.identifyQuery()
    etl_text = self.current_etlEditor.toPlainText()
    
    #Get the text to the right of the current query, up to the end of the text
    text_right = etl_text[right_index:]
    queries = query + ";" + text_right

    #Cleaning comments
    queries = self.cleanQ(queries)
    if queries == '':
        return None
    
    #Asking the user if they are sure
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgBE'))
    msg.setText(self.i18nNes('execution', 'msgs', 'msg10b'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    answer = msg.exec()
    if answer == QMessageBox.StandardButton.Yes:
        #Sending to execution. The current query and the ones below it are the text
        ##from the start of the current query to the end
        self.runQueries(queries, cls='console', saveAs=False,
                        origin=(self.current_etlEditor, etl_text[left_index:],
                                utf16Length(etl_text[:left_index])))
    else:
        return None

#Function to stop the asyncExecute from executing. The cancel request is sent from a
##helper thread: some drivers (Impala) do not return from it until the query ends,
##which froze the interface
def stopExcWorker(self, *args):
    """
    Asks the running query to stop, once: the cancellation runs in a second thread so the window
    does not freeze, and the status bar shows that the query is stopping.
    """
    if not self.cursorIsWorking or self.stoppingQuery:
        return
    self.stoppingQuery = True
    self.lbl_status.setText(self.i18nNes('status-bar', 'stopping'))
    logging.info("The user asked to stop the running query")
    threading.Thread(target=requestQueryCancel, args=(self,), daemon=True).start()

#------------------------------------------------------------
#Status table: places of the queries and their menu
#------------------------------------------------------------
#Function to keep the place of each query in its editor
def anchorQueries(self, origin, statements, *args) -> list:
    """
    Keeps, for each statement, a cursor of its editor at the place where it starts.
    Qt moves these cursors when the text before them is edited, so they keep pointing
    to the start of their query.

    Args:
        origin (tuple or None): (editor, text, offset), as runQueries receives it.
        statements (list[str]): The statements that will run, from the text without comments.

    Returns:
        list[str]: One identifier per statement ('' when its place is unknown).
    """
    if not origin:
        return [''] * len(statements)
    editor, text, offset = origin
    starts = statementStarts(text)
    #The places are only kept when they match the statements one by one
    if editor is None or len(starts) != len(statements):
        return [''] * len(statements)
    document = editor.document()
    anchors = []
    #The offset is a position of Qt, and the starts are of the text
    for start in utf16Positions(text, starts):
        cursor = QTextCursor(document)
        cursor.setPosition(min(offset + start, document.characterCount() - 1))
        anchor = uuid.uuid4().hex
        self.queryAnchors[anchor] = cursor
        anchors.append(anchor)
    return anchors

#Function to read the assertions (--#assert) of the queries sent from an editor
def queryAssertions(origin, statements) -> list:
    """
    Return, for each statement, its assertions (``--#assert``) as text, one per line.

    The assertions are read from the text of the editor, with its comments; they are only
    kept when its statements match `statements` one by one, as the places of
    ``anchorQueries``.

    Args:
        origin (tuple or None): (editor, text, offset), as runQueries receives it.
        statements (list[str]): The statements that will run, from the text without comments.

    Returns:
        list[str]: The conditions of each statement ('' when it has none).

    Raises:
        AssertionSyntaxError: When an assertion is not written in a known form.
    """
    if not origin:
        return [''] * len(statements)
    found = statementAssertions(origin[1])
    if len(found) != len(statements):
        return [''] * len(statements)
    return ['\n'.join(assertion.text for assertion in conditions) for conditions in found]

#Function to forget the places of the queries that no status table shows
def pruneQueryAnchors(self, *frames) -> None:
    """
    Removes the kept places that no status table of the tabs, nor the running block, nor a
    scheduled run that did not start, nor `frames` refers to, and the ones of editors that
    were closed.
    """
    frames = list(frames) + [data.get('result_data') for data in self.tabInfo.values()]
    frames += [run.tasks for run in getattr(self, 'scheduledRuns', ()) if run.isOpen]
    frames.append(getattr(self.asyncExecute, 'tasks', None))
    used = set()
    for frame in frames:
        if isinstance(frame, pl.DataFrame) and 'anchor' in frame.columns:
            used.update(frame['anchor'].to_list())
    self.queryAnchors = {anchor: cursor for anchor, cursor in self.queryAnchors.items()
                         if anchor in used and not cursor.isNull()}

#Function to find the tab of a results table
def resultTabName(self, table, *args):
    """Return the name of the tab whose results table is `table`, or None (a copy of results)."""
    return next((name for name, data in self.tabInfo.items() if data.get('result') is table), None)

#Function to read the status table of a tab, with the columns needed to run it again
def statusTasks(self, tabName, *args):
    """
    Return the status table of the tab `tabName` with its internal columns, or None
    when the tab does not show a status table that can be run again.
    """
    data = self.tabInfo.get(tabName)
    if not data or data.get('rType') != 'status':
        return None
    tasks = data.get('result_data')
    table = data.get('result')
    if not isinstance(tasks, pl.DataFrame) or not {'status', 'query', 'params', 'cls', 'saveAs'} <= set(tasks.columns):
        return None
    #The table shows these rows, in this order
    if table is None or table.model.rowCount() != tasks.height:
        return None
    return tasks

#Function to tell which rows of a status table can be run again
def runnableStatusRows(self, tabName, rows, *args) -> list:
    """
    Return the rows of `rows` that can run again: queries sent from LUCK, not
    running and not waiting in the running block. While a block of another tab runs,
    none can.
    """
    tasks = self.statusTasks(tabName)
    if tasks is None:
        return []
    busy = set()
    if self.cursorIsWorking:
        worker = self.asyncExecute
        if worker.tab_name != tabName or self.stoppingQuery:
            return []
        #The tab changed its DSN while its block runs: the block keeps its own
        if getattr(worker, 'dsn', None) not in (None, tabDsn(self, tabName)):
            return []
        with worker.lock:
            busy = set(worker.queue)
            if worker.working:
                busy.add(worker.current_task)
    kinds = tasks['cls'].to_list()
    return [row for row in rows
            if 0 <= row < tasks.height and kinds[row] in ('console', 'file') and row not in busy]

#Function to run again rows of a status table, in the same table
def rerunStatusRows(self, tabName, rows, *args):
    """
    Runs again `rows` of the status table of the tab `tabName`, with the query and
    the parameters that the table keeps. The rows go back to waiting in the same
    table; the others keep their result. While the block of that tab runs, they are
    added to its queue.
    """
    rows = self.runnableStatusRows(tabName, rows)
    if not rows:
        return None
    worker = self.asyncExecute
    if self.cursorIsWorking:
        queued = worker.requeueTasks(rows)
        if queued:
            self.reportData(worker.tasks, tabName, 'status')
        return None
    #Verifying connection
    if not self.verifyConn():
        return None
    queued = worker.requeueTasks(rows, self.statusTasks(tabName))
    if not queued:
        return None
    worker.tab_name = tabName
    self.reportData(worker.tasks, tabName, 'status')
    self.startAsyncExecute()

#Function to find the kept place of a query
def queryAnchor(self, anchor, *args):
    """Return the cursor kept for `anchor`, or None if it is unknown or its editor was closed."""
    cursor = self.queryAnchors.get(anchor) if anchor else None
    if cursor is None or cursor.isNull():
        return None
    return cursor

#Function to take the cursor of the editor to the start of a query
def goToQuery(self, anchor, *args) -> bool:
    """
    Shows the tab of the query kept as `anchor` and puts its editor cursor at the
    start of the query.

    Returns:
        bool: False when the place is unknown or its tab was closed.
    """
    cursor = self.queryAnchor(anchor)
    if cursor is None:
        return False
    document = cursor.document()
    for name, data in self.tabInfo.items():
        editor = data.get('text_editor')
        if editor is None or editor.document() is not document:
            continue
        for index in range(self.tabWidget.count()):
            if self.tabWidget.widget(index).objectName() == name:
                self.tabWidget.setCurrentIndex(index)
                break
        target = QTextCursor(document)
        target.setPosition(cursor.position())
        editor.setTextCursor(target)
        editor.centerCursor()
        #The status table may be in the unlinked results window
        self.activateWindow()
        self.raise_()
        editor.setFocus()
        return True
    return False

#Function to build the context menu of a status table
def statusMenu(self, table, row, *args):
    """
    Return the context menu of the status table `table` for its row `row` (-1 when
    the click is not on a row), or None when `table` is not the results table of a
    tab (a copy of results).
    """
    tabName = self.resultTabName(table)
    if tabName is None:
        return None
    tasks = self.statusTasks(tabName)
    height = tasks.height if tasks is not None else 0
    validRow = 0 <= row < height
    menu = QMenu(table)

    def addAction(key, slot, enabled):
        """
        Adds to the menu the action of the text `key`, enabled or not, connected to `slot`.
        It shows the key of the action in the shortcut file, which works on the status table
        (``MyResultTable.statusActionRequested``); in the menu it only works while it is open.
        """
        action = QAction(self.i18nNes('tab-result', 'status-menu', key), menu)
        action.setObjectName(key)
        action.setShortcut(keyedShortcut(self.appContext, 'status-table', key))
        action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        action.setEnabled(enabled)
        action.triggered.connect(slot)
        menu.addAction(action)

    anchor = tasks['anchor'][row] if validRow and 'anchor' in tasks.columns else ''
    addAction('go-to-query', partial(self.goToQuery, anchor), self.queryAnchor(anchor) is not None)
    menu.addSeparator()
    addAction('stop', self.stopExcWorker, self.cursorIsWorking and not self.stoppingQuery)
    addAction('abandon', self.abandonQuery, self.cursorIsWorking)
    menu.addSeparator()
    for key, rows in (('rerun-previous', list(range(0, row)) if validRow else []),
                      ('rerun-current', [row] if validRow else []),
                      ('run-current-following', list(range(row, height)) if validRow else [])):
        addAction(key, partial(self.rerunStatusRows, tabName, rows),
                  bool(self.runnableStatusRows(tabName, rows)))
    return menu

#Function to create the query executor and connect it to the window
def newAsyncExecute(self, *args):
    """
    Creates the query executor (AsyncExecute) and connects its signals to the window.
    Used at start and after a query is abandoned, when the abandoned executor keeps
    running and a new one takes its place.

    Returns:
        AsyncExecute: The new executor, not started.
    """
    worker = AsyncExecute(None, self)
    #These four change the window, so they are ignored once the query is abandoned. The partial of
    ##a method of the window runs in the interface thread, as the method itself
    worker.status.connect(partial(self.fromExecutor, worker, self.reportData))
    worker.statementFinished.connect(self.processHistory)
    worker.recInLog.connect(self.reportLog)
    worker.statementLogged.connect(partial(self.fromExecutor, worker, self.logScheduledStatement))
    worker.executionFinished.connect(partial(self.fromExecutor, worker, self.endAsyncExecute))
    worker.toFile.connect(self.toFile)
    worker.fetchedState.connect(partial(self.fromExecutor, worker, self.setTabFetched))
    worker.textNumbersFound.connect(partial(self.fromExecutor, worker, self.setTabTextNumbers))
    return worker

#Function to keep in the data of a tab whether its result is partial
def setTabFetched(self, tab_name, fetched, *args):
    """
    Writes in the data of the tab `tab_name` whether its result is partial (more rows than the
    fetch limit), as the query executor reports it. A tab closed while its query ran, and the
    reports of an abandoned query, change nothing.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.
        fetched (bool): Whether the result is partial.
    """
    tab_data = self.tabInfo.get(tab_name)
    if tab_data is not None:
        tab_data['fetched'] = fetched

#Function to keep the columns of numbers that the result of a tab shows as text
def setTabTextNumbers(self, tab_name, textNumbers, *args):
    """
    Keeps in the data of the tab `tab_name` the columns of numbers of its next result that were
    kept as exact text (a decimal that polars cannot hold), for ``reportData``, which marks
    them in the header of the table, and counts them for the status bar at the end of the
    execution. A tab closed while its query ran, and the reports of an abandoned query,
    change nothing.

    Args:
        tab_name (str): Key of the tab in ``tabInfo``.
        textNumbers (dict): The reason of each column kept as text, by column name.
    """
    self.textNumbersNotice += len(textNumbers)
    tab_data = self.tabInfo.get(tab_name)
    if tab_data is not None:
        tab_data['textNumbers'] = dict(textNumbers)

#Function that receives the signals of an executor that change the window
def fromExecutor(self, worker, slot, *args):
    """
    Calls `slot` with a signal of the executor `worker`, or does nothing when the query was
    abandoned: signals queued before that are still delivered.

    The executor comes with the connection (``newAsyncExecute``) instead of ``sender()``: PyQt
    keeps the last sender in one variable for every thread, so a slot that runs in another
    thread at the same time can change it, or leave there an object already destroyed, whose
    use ends the process.

    Args:
        worker (AsyncExecute): The executor of the signal.
        slot (callable): The method of the window that receives it.
    """
    if worker.abandoned:
        return None
    return slot(*args)

#Function to enable the "Abandon query" actions of the SQL menu and the tray
def setAbandonEnabled(self, enabled, *args):
    """
    Enables or disables the Abandon actions of the menu and of the tray icon.

    Args:
        enabled (bool): True while a query runs.
    """
    for action in (self.actionAbandonRun, self.trayAbandonAction):
        action.setEnabled(enabled)

#Function to abandon the running query and keep working with a new connection
def abandonQuery(self, *args):
    """
    Leaves the running query behind. Some engines (Impala) do not cancel a query, so
    the stop waits until it ends. After a confirmation, the executor is detached from
    the window: it keeps running in the background, its results are discarded, and
    its connection is closed when it ends (endAbandonedQueries). A new executor and a
    new connection take its place, so the user can keep working.
    """
    if not self.cursorIsWorking:
        return None
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('sql', 'abandon-run'))
    msg.setText(self.i18nNes('execution', 'msgs', 'msg14'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    if msg.exec() != QMessageBox.StandardButton.Yes:
        return None
    #The query may have ended while the confirmation was open
    if not self.cursorIsWorking:
        return None

    _failed = self.i18nNes('execution', 'status', 'failed')
    _running = self.i18nNes('execution', 'status', 'running')
    _waiting = self.i18nNes('execution', 'status', 'waiting')
    old = self.asyncExecute
    #Detaching the abandoned executor from the window: nothing it sends is shown
    for signal in (old.status, old.inProcess, old.statementFinished, old.recInLog, old.executionFinished,
                   old.toFile, old.fetchedState, old.textNumbersFound):
        try:
            signal.disconnect()
        except TypeError:
            pass
    #The executor's own slot that closes its cursor stays connected
    old.executionFinished.connect(old.closeCursor)
    old.abandoned = True
    #No other task of the abandoned block is started
    old._stop = True

    #Connections that the abandoned executor may still be using: its own and the ones
    ##replaced while it was running. They are closed when it ends
    oldConn = getattr(old, 'conn', None) or self.conn
    connections = self.retiredConnections + [oldConn]
    self.retiredConnections = []
    connectionRegistry(self).takeConnection(oldConn)
    if self.conn is oldConn:
        self.conn = None
    self.abandonedExecutions.append((old, [conn for conn in connections if conn is not None]))
    old.finished.connect(self.endAbandonedQueries)
    if old.isFinished():
        self.endAbandonedQueries()

    #Showing the abandoned and the waiting tasks as failed
    #States of the current language, also for an execution started before the language changed
    tasks = currentStatusTexts(self, old.tasks)
    if isinstance(tasks, pl.DataFrame) and 'status' in tasks.columns:
        _abandoned = self.i18nNes('execution', 'msgs', 'msg15')
        pending = pl.col('status').is_in([_running, _waiting])
        tasks = tasks.with_columns(
              pl.when(pending).then(pl.lit(_abandoned)).otherwise(pl.col('error')).alias('error')
            , pl.when(pending).then(pl.lit(_failed)).otherwise(pl.col('status')).alias('status'))
        self.reportData(tasks, old.tab_name, 'status')

    #New executor and new connection
    self.asyncExecute = self.newAsyncExecute()
    self.cursorIsWorking = False
    self.stoppingQuery = False
    #An abandoned scheduled run is not tried again
    scheduledRunEnded(self, abandoned=True)
    self.setAbandonEnabled(False)
    self.animationTimer.stop()
    self.updateTrayIcon(_failed)
    #The DSN of the abandoned query is connected again, not the last one that was connected
    dsn = getattr(old, 'dsn', None) or activeDsn(self)
    if dsn in dsnsInUse(self):
        requestConnection(self, dsn)
    self.lbl_status.setText(self.i18nNes('status-bar', 'abandoned'))
    logging.info("The user abandoned the running query; a new connection is opened")
    self.timerDsn.stop()
    self.timerDsn.start()

#Function to close the connections of the abandoned queries that ended
def endAbandonedQueries(self, *args):
    """
    Closes the connections of every abandoned executor that has ended and releases it.
    The executors still running are kept until they end.
    """
    running = []
    for worker, connections in self.abandonedExecutions:
        if worker.isRunning():
            running.append((worker, connections))
            continue
        for conn in connections:
            closeConnection(conn)
        worker.deleteLater()
        logging.info("An abandoned query ended; its connection was closed")
    self.abandonedExecutions = running

#Function run in a helper thread to cancel the running query
def requestQueryCancel(self, *args):
    """
    Asks the database to cancel the running query. Runs in a helper thread, so a
    driver that blocks the cancel does not freeze the interface. A failure is logged
    and reported to the interface thread through `queryCancelFailed`.
    """
    try:
        self.asyncExecute.killProcess()
    except Exception as e:
        logging.warning(f"Unable to cancel the running query: {e}")
        self.queryCancelFailed.emit(str(e))

#Function to tell the user that the database could not cancel the query
def showQueryCancelFailed(self, error, *args):
    """
    Tells the user that the running query could not be cancelled, with the error as details.

    Args:
        error (Exception): The error of the cancellation.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('execution', 'msgs', 'msgE'))
    msg.setText(self.i18nNes('execution', 'msgs', 'msg12'))
    msg.setDetailedText(str(error))
    msg.exec()

#Function linked directly to execute.
##Find the inputs to run query between ';'
def runAssist(self, action, *args):
    """
    Runs the assistant of the Assistants menu of `action`: its query
    (``list_assist``) with ``{table}`` replaced by the word of the cursor. 'Explain' shows the
    execution plan of the query of the cursor (``showQueryPlan``); 'Count by ingestion' and 'Copy columns' first ask
    the metadata worker for the columns of the table and continue in ``finishAssist``. A
    connection is needed.

    Args:
        action (QAction): The action of the menu.
    """
    #------------------------------------------------------------
    # Exit conditions
    #------------------------------------------------------------
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    
    #Running queries do not block the assistants: the DESCRIBE goes to the metadata
    #worker and the other queries are queued by runQueries
    #Verifying connection
    msg = self.verifyConn()
    if not msg:
        return None
    
    #------------------------------------------------------------
    # Real code
    #------------------------------------------------------------
    #Identifying the target table
    table = self.identifyTable()
    #Taking the query corresponding to the actionMenu
    query = self.list_assist.index[action.text()]
    
    #'Explain' shows the execution plan of the query of the cursor in its own window
    if action.text() == 'Explain':
        self.showQueryPlan()
        return None

    #Other exit conditions -- Checking table name
    if table == False:
        return None

    #The actions that need the columns of the table continue in finishAssist when the
    #metadata worker returns the DESCRIBE. 'Describe' too in a database without that statement
    dbms = getattr(self, 'dbmsNames', {}).get(activeDsn(self))
    withCatalog = action.text() == 'Describe' and bool(dbms) and not usesShowStatements(dbms)
    if withCatalog or action.text() in ('Count by ingestion', 'Copy columns'):
        self.requestMetadata('describe', f'DESCRIBE {table};'
            , partial(self.finishAssist, action.text(), table, query))
        return None

    #EXECUTION
    #---------
    query = askAssistParameters(self, action.text(), query.replace('{table}', table))
    if query is None:
        return None
    #Sending to execution
    self.runQueries(query)
    return None

#Function to ask for the parameters of an assistant
def askAssistParameters(self, name, query, *args) -> str | None:
    """
    Return the query of an assistant with the values of its own parameters (``{input}``), asked to
    the user one by one. A parameter that the tab has with a value is left for the run, which
    writes it.

    Args:
        name (str): The assistant, for the title of the question.
        query (str): Its query, with its table.

    Returns:
        str | None: The query; None when the user cancels, writes nothing, or gives a value that
        does not fit the type of the parameter (the reason is shown in the results).
    """
    values = {}
    for parameter in dict.fromkeys(f'{{{match}}}' for match in re.findall(self.re_parameters, query)):
        if self.current_paramsEtl.get(parameter):
            continue
        spec = parameterSpec(parameter)
        value, accepted = QInputDialog.getText(self, name, f'{parameter}:', QLineEdit.EchoMode.Normal,
                                               spec.default if spec is not None and spec.default else '')
        if not accepted or not value.strip():
            return None
        values[parameter] = value.strip()
    try:
        return applyParams(query, values)
    except ParameterValueError as exc:
        showAssistStatus(self, name, 'failed', str(exc))
        return None

#Function to finish the assistants that need the columns of the table
def finishAssist(self, actionText, table, query, requestId, describe, error, *args):
    """Continue 'Describe', 'Count by ingestion' or 'Copy columns' with the columns of `table`.

    Called on the interface thread by endMetadataRequest. A failure, a table without
    columns (it was not found) and a table without the date columns are shown in the results of
    the tab.

    Args:
        actionText (str): Text of the assistant action.
        table (str): Target table.
        query (str): Template query of the action.
        requestId (int): Identifier of the metadata request.
        describe (pl.DataFrame): Description of the table, or None on failure.
        error (str): Error of the request ('' if none).
    """
    if error or describe is None:
        showAssistStatus(self, f'{actionText}: {table}', 'failed', error)
        return None
    if describe.height == 0:
        showAssistStatus(self, f'{actionText}: {table}', 'failed',
                         self.i18nNes('tab-eco', 'tree', 'no-columns').format(table))
        return None

    if actionText == 'Describe':
        self.current_result.loadData(describe, 'result')
        return None
    if actionText == 'Copy columns':
        self.app.clipboard().setText('\n, '.join( describe['name'].to_list() ))
        showAssistStatus(self, 'Copy columns', 'executed')
        return None

    #Performing a check if it is count by ingestion and modifying query
    if actionText == 'Count by ingestion':
        #Built from the ingestion columns, as the tree assistant does
        columns = dateColumns(inheritedSettings(self))
        query = ingestionCountQuery(describe, table, columns)
        if query is None:
            showAssistStatus(self, f'{actionText}: {table}', 'failed',
                             self.i18nNes('tab-eco', 'tree', 'no-ingestion').format(', '.join(columns)))
            return None

    #EXECUTION
    #---------
    query = query.replace('{table}', table)
    #Sending to execution
    self.runQueries(query)
    return None

#Function to show the end of an assistant that runs no query
def showAssistStatus(self, text, state, error=''):
    """
    Shows in the results of the tab a status table with one line: what was done and how it ended.

    Args:
        text (str): The assistant, with its table.
        state (str): 'executed' or 'failed'.
        error (str): The error, for 'failed'.
    """
    row = {
              'status':     self.i18nNes('execution', 'status', state)
            , 'query':      text
            , 'params':     ''
            , 'shape':      ''
            , 'time':       ''
            , 'resources':  ''
            , 'error':      error
            #Internal operation columns
            , 'cls':        ''
            , 'saveAs':     False
    }
    self.current_result.loadData(pl.DataFrame(row), 'status')

#Function to send a metadata query to the metadata worker
def requestMetadata(self, kind, query, callback, *args, payload=None, background=False, dsn=None):
    """Send a metadata request to AsyncMetadata without blocking the interface.

    The window sends one request at a time to the worker (``sendNextMetadataRequest``): the
    requests of the user first (a description, the tables of the tree, a plan), and the
    background ones (the columns asked by the autocompletion) only when no request of the user
    waits. A request of the user waits at most for the one the worker is running.

    Args:
        kind (str): 'describe' or 'treeColumns' (the result is a DataFrame), 'tables' or
            'treeTables' (a list of names); see AsyncMetadata.
        query (str): Query to run ('describe' and 'tables').
        callback (callable): Called on the interface thread as
            callback(requestId, result, error) when the worker answers.
        payload (object): The database or schema for 'treeTables', and (database or
            schema, table) for 'treeColumns'.
        background (bool): Whether the request runs after the requests of the user.
        dsn (str | None): The DSN of the request (an item of the tree of another DSN); the
            DSN of the tab shown when None.

    Returns:
        int: Identifier of the request.
    """
    self.metadataRequestId += 1
    requestId = self.metadataRequestId
    self.metadataCallbacks[requestId] = callback
    dsn = dsn or activeDsn(self)
    self.metadataQueue.append((background, requestId, kind, dsn, query, payload))
    sendNextMetadataRequest(self)
    return requestId

#Function to send the next metadata request to the worker
def sendNextMetadataRequest(self, *args):
    """
    Sends the next waiting metadata request to the worker when it runs none: the first
    request of the user, or else the first background request.
    """
    if self.metadataInFlight is not None or not self.metadataQueue:
        return None
    position = next((index for index, item in enumerate(self.metadataQueue) if not item[0]), 0)
    _, requestId, kind, dsn, query, payload = self.metadataQueue.pop(position)
    self.metadataInFlight = requestId
    self.sendMetadataRequest.emit(requestId, kind, dsn, query, payload)

#Function to receive the answer of the metadata worker
def endMetadataRequest(self, requestId, kind, payload, result, error, *args):
    """
    Slot of AsyncMetadata.finished: sends the next waiting request to the worker and runs the
    callback of the request (interface thread).
    """
    if self.metadataInFlight == requestId:
        self.metadataInFlight = None
    sendNextMetadataRequest(self)
    callback = self.metadataCallbacks.pop(requestId, None)
    if callback is not None:
        callback(requestId, result, error)

#Query history: stored with fixed internal names, translated only when shown
historyColumns = ('type', 'time', 'query', 'params', 'dsn', 'seconds', 'status', 'rows')
#Columns of the histories saved before the DSN, duration, status and rows were kept
formerHistoryColumns = historyColumns[:4]
##i18n keys (tab-eco > history) of the column headers and of the type values
historyHeaderKeys = {'type': 'type', 'time': 'time', 'query': 'query', 'params': 'param',
                     'dsn': 'dsn', 'seconds': 'seconds', 'status': 'status', 'rows': 'rows'}
historyTypeKeys = {'single': 'type-u', 'block': 'type-b'}
##i18n keys (execution > status) of the status values
historyStatusKeys = {'executed': 'executed', 'failed': 'failed'}
#Rows kept in the history (history-rows in config_app.yaml)
historyRowsSetting = 'history-rows'
historyRowsDefault = 100
historyRowsRange = (1, 10000)

def resolveHistoryRows(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[int, list]:
    """
    Return the number of rows the query history keeps, and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[int, list[str]]: The rows (1 to 10000, 100 by default) and the warnings of the
        policy and of invalid values, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    rows, _ = policy.resolveInt(historyRowsSetting, userSettings, historyRowsDefault, *historyRowsRange)
    return rows, list(policy.warnings)

#Reviewing the queries before they run
def confirmQueryReview(self, statements, *args) -> bool:
    """
    Reviews `statements` with the rules of the user (``core.queryReview``) and, when there
    are findings, asks whether to run them anyway. Without confirmation
    (``query-review-confirm: false``) the findings are only logged.

    A statement that may change data is always asked when the pack of the organization says so
    for the DSN of the tab (``confirm-changes``), whatever the rules of the user.

    Args:
        statements (list[str]): The statements that will run.

    Returns:
        bool: True when the statements can run.
    """
    rules = getattr(self, 'queryReviewRules', defaultReviewRules)
    findings = reviewStatements(statements, rules)
    dsn = activeDsn(self)
    inherited = inheritedSettings(self)
    changes = changingStatements(statements) if dataSource(inherited, dsn).get(confirmChangesKey) else []
    if not findings and not changes:
        return True
    lines = [self.i18nNes('execution', 'review', 'finding').format(
                 finding.statement, self.i18nNes('execution', 'review', 'rules', finding.rule))
             for finding in findings]
    if findings:
        logging.info('Review of the queries: ' + '; '.join(f'{finding.rule} in statement {finding.statement}'
                                                           for finding in findings))
    if not getattr(self, 'queryReviewConfirm', True):
        if not changes:
            return True
        lines = []
    msg = QMessageBox(self)
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning if changes or any(finding.risky for finding in findings)
                else QMessageBox.Icon.Question)
    msg.setWindowTitle(self.i18nNes('execution', 'review', 'title'))
    parts = []
    if changes:
        logging.info(f"Statements that may change data in {dsn}: {', '.join(map(str, changes))}")
        parts.append(self.i18nNes('execution', 'review', 'confirm-changes').format(
            dataSourceLabel(inherited, dsn), ', '.join(map(str, changes))))
    if lines:
        parts.append(self.i18nNes('execution', 'review', 'text') + '\n\n' + '\n'.join(lines))
    #The name of the data source comes from a file: it is not HTML
    msg.setTextFormat(Qt.TextFormat.PlainText)
    msg.setText('\n\n'.join(parts))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes

def emptyHistory() -> pl.DataFrame:
    """Return an empty query history with the internal columns."""
    return pl.DataFrame({column: pl.Series([], dtype=pl.String) for column in historyColumns})

#Function to convert a saved history to the internal format
def normalizeHistory(self, history, *args) -> pl.DataFrame:
    """
    Return `history` with the internal column names and type values.

    Previous versions saved the history with the column names and type values of the
    language in use, so a history saved in another language could not be extended.
    The columns are renamed by position (type, time, query, parameters: the order has
    never changed) and the type values of every known language are mapped back. A
    history of the four former columns gets the DSN, duration, status and rows empty. A
    history that does not have either shape is replaced by an empty one, and logged.

    Args:
        history (pl.DataFrame | None): History loaded from the session file.

    Returns:
        pl.DataFrame: History with the internal columns.
    """
    if history is None:
        return emptyHistory()
    if not isinstance(history, pl.DataFrame) or history.width not in (len(formerHistoryColumns), len(historyColumns)):
        logging.warning(f'The query history has an unexpected shape and was restarted: {type(history).__name__}')
        return emptyHistory()
    try:
        history = history.rename(dict(zip(history.columns, historyColumns))).cast(pl.String)
    except Exception as e:
        logging.warning(f'The query history could not be read and was restarted: {type(e).__name__}: {e}')
        return emptyHistory()
    #The columns added after the first versions, empty for the saved rows
    history = history.with_columns(pl.lit('').alias(column) for column in historyColumns
                                   if column not in history.columns)
    #Type values saved translated by previous versions
    translated = {}
    for language in self.dict_languages.values():
        texts = ((language or {}).get('tab-eco') or {}).get('history') or {}
        for internal, key in historyTypeKeys.items():
            if texts.get(key):
                translated[texts[key]] = internal
    return history.with_columns(pl.col('type').replace(translated))

#Function to translate the history to the current language, only to show it
def historyForDisplay(self, history, *args) -> pl.DataFrame:
    """
    Return a copy of the internal `history` with the headers, type values and status values
    of the current language.

    Args:
        history (pl.DataFrame): History with the internal columns.

    Returns:
        pl.DataFrame: History to show in the Ecosystem tab.
    """
    headers = {column: self.i18nNes('tab-eco', 'history', key) for column, key in historyHeaderKeys.items()}
    types = {internal: self.i18nNes('tab-eco', 'history', key) for internal, key in historyTypeKeys.items()}
    statuses = {internal: self.i18nNes('execution', 'status', key) for internal, key in historyStatusKeys.items()}
    return history.with_columns(pl.col('type').replace(types), pl.col('status').replace(statuses)).rename(headers)

#Function to show the history, filtered by the text of the filter box
def showHistory(self, *args):
    """
    Shows the query history in the Ecosystem tab, in the current language: only the rows
    with the text of the filter box (any letter case) in any column, or every row
    without a text.
    """
    history = self.actualSession.history
    if not isinstance(history, pl.DataFrame):
        return None
    #The filter box exists once the Ecosystem tab is built
    historyFilter = getattr(self, 'historyFilter', None)
    text = historyFilter.text().strip().lower() if historyFilter is not None else ''
    if text:
        history = history.filter(pl.any_horizontal(
            pl.col(column).fill_null('').str.to_lowercase().str.contains(text, literal=True)
            for column in historyColumns))
    self.hitoricResult.loadData(self.historyForDisplay(history), 'base')

#Function to process and store query history
def processHistory(self, queries, params, details=None, *args):
    """
    Adds `queries` to the query history (type, time, queries, parameters, DSN, duration,
    status and rows), keeps the last ``historyRows``, saves it and shows it in the history table.

    Args:
        queries (str): The queries executed.
        params (dict): The parameters used.
        details (dict | None): 'seconds', 'status' ('executed' or 'failed') and 'rows' of
            the execution; empty when not given.
    """
    details = details or {}
    #Previous history in the internal format (empty if it does not exist)
    saved = self.actualSession.history if self.actualSession.sessionHistoryExists else None
    prev = self.normalizeHistory(saved)
    #Defining type
    cls = 'block' if len(sqlSeparatorPositions(queries)) > 0 else 'single'
    #Defining time
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    #Creating the new row
    new_row = pl.DataFrame({
        'type':    [cls],
        'time':    [now],
        'query':   [str(queries)],
        'params':  [str(params)],
        'dsn':     [str(getattr(getattr(self, 'asyncExecute', None), 'dsn', None) or activeDsn(self) or '')],
        'seconds': [str(details.get('seconds', ''))],
        'status':  [str(details.get('status', ''))],
        'rows':    [str(details.get('rows', ''))],
    })
    #Concatenate the new record and the previous ones, and limit the rows
    historial = new_row.vstack(prev.slice(0, self.historyRows - 1))
    self.actualSession.history = historial
    #Watching
    self.actualSession.saveSessionHistory()
    #Showing, in the current language and with the filter of the user
    self.showHistory()

#Function to add the template to the text
def runTemplate(self, action, *args):
    """
    Inserts at the cursor of the current editor the template of `action`
    (``list_tmplts``).

    Args:
        action (QAction): The action of the menu.
    """
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    
    #Get the name of the active tab
    tab_name = self.tabWidget.currentWidget().objectName()
    #Get the QPlainTextEdit object corresponding to the active tab
    textEditor = self.tabInfo[tab_name]['text_editor']
    #Adding the info
    template = self.list_tmplts.index[action.text()]
    cursor = textEditor.textCursor()
    #One undo step, apart from the text typed before it
    cursor.beginEditBlock()
    cursor.insertText( template )
    cursor.endEditBlock()

#Function linked to the query to file menu
def saveResult(self, *args):
    """
    Executes the query of the cursor and saves its result to a CSV file in the data folder, which
    is then opened (``toFile``). A connection is needed.
    """
    #Verifying connection
    msg = self.verifyConn()
    if not msg:
        return None
    #Identifying the query on the cursor
    query, _, _ = self.identifyQuery()
    #Cleaning comments
    query = self.cleanQ(query)
    if query == '':
        return None
    #Sending to execution
    self.runQueries(query, cls='file', saveAs=False)

#Function linked to the query to file menu
def saveResultAs(self, *args):
    """
    Executes the query of the cursor and saves its result to a file the user chooses: CSV with
    comma, semicolon or pipe, or Excel (``toFile``). A connection is needed.
    """
    #Verifying connection
    msg = self.verifyConn()
    if not msg:
        return None
    #Identifying the query on the cursor
    query, _, _ = self.identifyQuery()
    #Cleaning comments
    query = self.cleanQ(query)
    if query == '':
        return None
    #Sending to execution
    self.runQueries(query, cls='file', saveAs=True)

#Function to report info in the log file
def reportLog(self, data, *args):
    """
    Writes `data` to the log file when the log is being recorded.

    Args:
        data (str): The entry, as the execution thread sends it.
    """
    #Reporting in the log
    if not self.recordingLog:
        return
    #No wait here: this slot runs on the interface thread, and the queued signal of
    ##AsyncExecute already delivers the entries in order
    self.log_file.write(data)
    return

#Function to report progress
def reportData(self, data, tab_name, rType, *args):
    """
    Keeps the result of the execution in its tab, shows it in the results table of that tab
    (with the columns of numbers kept as text that ``setTabTextNumbers`` received, marked in
    its header) and updates the tooltips of the tabs, which say whether a result is partial or
    full.
    The results of an abandoned query change nothing.

    Args:
        data (pl.DataFrame): The result.
        tab_name (str): Key of the tab in ``tabInfo``.
        rType (str): The type of the result: 'status' (the status table of the execution) or
            'result' (the rows of a query).
    """
    #Getting info from the specific tab
    tab_data = self.tabInfo.get(tab_name)    
    #Reporting message to results table
    if tab_data:
        if rType == 'status':
            #An execution started before the language changed reports its states in the former one
            data = currentStatusTexts(self, data)
        tab_data['result_data'] = data
        tab_data['rType'] = rType
        result = tab_data['result']
        if rType == 'result':
            #The columns of numbers kept as text are marked in the header of the table
            result.loadData(data, rType, textNumbers=tab_data.pop('textNumbers', {}))
        else:
            result.loadData(data, rType)
        #The tooltip of the tab says whether its result is partial or full
        self.updateTabTooltips()

#Function to name the file of an export
def freeExportPath(self, folder, now, *args) -> str:
    """
    Return a name for the CSV of an export in `folder`: the date and time, and a number when that
    name exists or an export still running writes it (several exports in the same second).

    Args:
        folder (str): The data folder.
        now (datetime): The time of the export.
    """
    taken = set()
    for worker in getattr(self, 'exportWorkers', ()):
        taken.update((worker.plan.path, worker.plan.fallbackPath))
    stamp = f'{now:%Y%m%d-%H%M%S}'
    path, number = os.path.join(folder, f'{stamp}.csv'), 2
    while path in taken or os.path.exists(path):
        path, number = os.path.join(folder, f'{stamp}-{number}.csv'), number + 1
    return path

#File types of the extensions that the save dialog offers
savedFileTypes = {'.csv': 'csv', '.xlsx': 'excel', '.parquet': 'parquet', '.ndjson': 'ndjson'}

#Function to save the file (csv, xlsx, parquet or ndjson)
def toFile(self, data:pl.DataFrame, saveAs=False, *args):
    """
    Saves `data` to a file.

    Without `saveAs`, it is a CSV with the separator of the system in the data folder, named
    with the date and time, and it is opened (the user is told where it is when it cannot be
    opened). With `saveAs`, the user chooses the name and the type: CSV with comma, semicolon or
    pipe, Excel, Parquet or NDJSON; a typed extension of one of these types decides the type. An Excel file with more rows
    than Excel holds is saved as CSV (``toFile_excelError``), and a cancelled dialog saves to the
    data folder (``toFile_defaultSave``). The file is written in a worker thread
    (``startExport``).

    Args:
        data (pl.DataFrame): The result to save.
        saveAs (bool): Ask for the name and the type.
    """
    #Labels
    _toFile1 = self.i18nNes('save-files', 'toFile1')
    _toFile2 = self.i18nNes('save-files', 'toFile2')
    _toFile3 = self.i18nNes('save-files', 'toFile3')
    _toFile4 = self.i18nNes('save-files', 'toFile4')
    _toFile8 = self.i18nNes('save-files', 'toFile8')
    _toFile9 = self.i18nNes('save-files', 'toFile9')
    _save2   = self.i18nNes('save-files', 'save2')
    _saveM3  = self.i18nNes('save-files', 'saveM3')

    #Getting current date and time
    now = datetime.now()
    download_folder = freeExportPath(self, self.cfg_app.index.get('dataPath'), now)
    
    if saveAs:
        #Defining file type dictionary (each label names its own separator;
        #the first filter is the default one in the dialog)
        dic_clss = {
            f'{_toFile1} (*.csv)': ('csv', ','),  #Comma-delimited
            f'{_toFile2} (*.csv)': ('csv', ';'),  #Semicolon-delimited
            f'{_toFile3} (*.csv)': ('csv', '|'),  #Pipe-delimited
            f'{_toFile4} (*.xlsx)': ('excel', ''),
            f'{_toFile8} (*.parquet)': ('parquet', ''),
            f'{_toFile9} (*.ndjson)': ('ndjson', ''),
        }
        
        #Opening save as window
        initial_dir = self.cfg_app.index.get('dataPath')
        file_filter = ';;'.join(dic_clss.keys())
        #(the name comes completed with the extension of the filter)
        fileName, cls = askSaveFileName(self, _save2, initial_dir, file_filter)
        
        if not fileName:
            #Saving to download path if no file is selected
            self.toFile_defaultSave(data, download_folder, _saveM3)
            return
        
        #A typed extension of an offered type decides the type; otherwise the filter does
        #(the comma is the separator when a .csv name is saved with another filter)
        filterType, filterSep = dic_clss.get(cls, ('csv', ','))
        fileType = savedFileTypes.get(os.path.splitext(fileName)[1].lower(), filterType)
        sep = filterSep if fileType == filterType == 'csv' else ','
        if fileType == 'excel' and data.height > excelRowLimit: #Excel does not support more than a million rows
            self.toFile_excelError(data, fileName, download_folder)
        else:
            self.toFile_save(data, fileName, download_folder, file_type=fileType, sep=sep)
    else:
        #Saving to download path, with the separator of the system, and opening the file
        self.startExport(data, ExportPlan('quick', download_folder, sep=defaultCsvSeparator()))

#toFile auxiliary function
def openExportedFile(path, *args):
    """
    Opens an exported file with the application of the system. Runs in the export thread.

    Args:
        path (str): The file.

    Raises:
        OSError: The system could not open it (for example, ``xdg-open`` ended with an error).
    """
    _system = platform.system()
    if _system == 'Windows':
        os.startfile(path)
    else:
        #open on macOS (Darwin); xdg-open on Linux and other Unix-like systems, with the
        ##environment of the system and not that of the Linux package of LUCK
        opener = 'open' if _system == 'Darwin' else 'xdg-open'
        code = subprocess.call([opener, path], env=externalProgramEnvironment())
        if code != 0:
            raise OSError(f'{opener} ended with code {code}')

#toFile auxiliary function
def startExport(self, data, plan, *args):
    """
    Writes `data` as `plan` says in a worker thread (``AsyncExport``), with the busy cursor;
    ``finishExport`` tells the user the outcome. The window stays responsive meanwhile.

    Args:
        data (pl.DataFrame): The result.
        plan (ExportPlan): Where and how to write it.
    """
    self.app.setOverrideCursor(Qt.CursorShape.BusyCursor)
    worker = AsyncExport(data, plan, openExportedFile)
    #The window keeps the worker until it ends; closing LUCK waits for it (closeEvent)
    self.exportWorkers.add(worker)
    worker.exported.connect(self.finishExport)
    worker.finished.connect(lambda: self.exportWorkers.discard(worker))
    worker.finished.connect(worker.deleteLater)
    worker.start()

#toFile auxiliary function
def finishExport(self, outcome, *args):
    """
    Restores the cursor and tells the user the outcome of an export (``ExportOutcome``).

    Args:
        outcome (ExportOutcome): What the export did.
    """
    self.app.restoreOverrideCursor()
    if outcome.kind == 'opened':
        return
    if outcome.kind == 'openFailed':
        logging.warning(f'Unable to open the exported file {outcome.path}: {outcome.error}')
        showOpenExportError(self, outcome.path)
        return
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    if outcome.kind == 'saved':
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(self.i18nNes('save-files', 'save1'))
        msg.setText(self.i18nNes('save-files', 'saveM4'))
    elif outcome.kind == 'savedAsCsv':
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(self.i18nNes('save-files', 'saveM1'))
        msg.setText(f"{self.i18nNes('save-files', 'error3')}:")
        msg.setInformativeText(str(outcome.path))
    elif outcome.kind == 'savedDefault':
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(outcome.title)
        msg.setText(f"{self.i18nNes('save-files', 'saveM2')}:")
        msg.setInformativeText(str(outcome.path))
    else:
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(self.i18nNes('save-files', 'error2'))
        msg.setText(f"{self.i18nNes('save-files', 'error4')}:")
        msg.setInformativeText(f'{outcome.error}')
    msg.exec()

#toFile auxiliary function
def showOpenExportError(self, path, *args):
    """Tell the user that the exported file was saved but could not be opened."""
    msg = QMessageBox()
    msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('save-files', 'saveM1'))
    msg.setText(self.i18nNes('open-file', 'file-error'))
    msg.setInformativeText(str(path))
    msg.exec()

#toFile auxiliary function
def toFile_save(self, data, fileName, download_folder, file_type='csv', sep=';', *args):
    """
    Writes `data` to `fileName`, as Excel, Parquet, NDJSON or CSV with `sep`, and tells the user. When the file
    cannot be written for lack of permission, it is saved to `download_folder` instead; any
    other error is shown to the user. Written in a worker thread (``startExport``).

    Args:
        data (pl.DataFrame): The result.
        fileName (str): The file chosen by the user.
        download_folder (str): The file of the data folder used instead.
        file_type (str): 'excel', 'parquet', 'ndjson' or 'csv'.
        sep (str): The separator of the CSV.
    """
    self.startExport(data, ExportPlan('save', fileName, download_folder, file_type, sep,
                                      self.i18nNes('save-files', 'saveM4')))

#toFile auxiliary function
def toFile_excelError(self, data, fileName, download_folder, *args):
    """
    Saves `data`, which has more rows than Excel holds, as a CSV with ``;`` and the name of
    `fileName`, and tells the user. Without permission it goes to `download_folder`. Written
    in a worker thread (``startExport``).

    Args:
        data (pl.DataFrame): The result.
        fileName (str): The ``.xlsx`` file chosen by the user.
        download_folder (str): The file of the data folder used instead.
    """
    self.startExport(data, ExportPlan('excelTooLarge', fileName, download_folder,
                                      title=self.i18nNes('save-files', 'error1')))

#toFile auxiliary function
def toFile_defaultSave(self, data, download_folder, msg_text, *args):
    """
    Saves `data` as a CSV with ``;`` to `download_folder` and tells the user where, with
    `msg_text` as the title; an error is shown to the user. Written in a worker thread
    (``startExport``).

    Args:
        data (pl.DataFrame): The result.
        download_folder (str): The file of the data folder.
        msg_text (str): Title of the message.
    """
    self.startExport(data, ExportPlan('default', download_folder, title=msg_text))

#Function to obtain the user's full name
def getFullUsername(self, *args):
    """
    Returns the full name of the user of the system: the display name on Windows, the first field
    of the account information (GECOS) on Linux and macOS.

    Returns:
        str | None: The name, or None when the system does not give one.
    """
    #Detecting the operating system   
    if platform.system() == 'Windows':
        #Defining the buffer and its maximum size
        buffer = ctypes.create_unicode_buffer(1024)
        size = ctypes.wintypes.DWORD(len(buffer))
        #Calling the Windows function to get the user's full name
        if ctypes.windll.secur32.GetUserNameExW(3, buffer, ctypes.byref(size)):
            return buffer.value
        else:
            return None

    elif platform.system() in ['Linux', 'Darwin']:  #Darwin is the identifier for macOS
        try:
            #Account of the current process (os.getlogin() fails without a terminal)
            user_info = pwd.getpwuid(os.getuid())
        except KeyError:
            return None
        #The full name is the first GECOS field; it may be empty (e.g. ',,,')
        fullName = user_info.pw_gecos.split(',')[0].strip()
        return fullName or None
    else:
        return None

#Function to record or log recording
def recLog(self, *args):
    """
    Starts or ends the recording of the log.

    To start, the user chooses the ``.log`` file, which gets a header with the date, the user and
    the DSN; the queries are then written to it (``reportLog``) and an animation shows the
    recording. To end, a closing line is written and the file is closed. A file that cannot be
    created starts no recording, and the user is told.
    """
    #Labels
    _toFile5 = self.i18nNes('save-files', 'toFile5')
    _save2 = self.i18nNes('save-files', 'save2')
    _logStarted = self.i18nNes('log-messages', 'log-started')
    _logEnd = self.i18nNes('log-messages', 'log-end')
    _user = self.i18nNes('log-messages', 'user')
        
    now = datetime.now().strftime('%Y-%m-%d %H-%M-%S')
    #Starting rec animation
    if not self.recordingLog:
        #Starting recording file
        filepath = os.path.join(self.cfg_app.index.get('dataPath'), f'Luck Log-{now}')
        #(the name comes completed with .log)
        fileName, _ = askSaveFileName(self, _save2, filepath, f'{_toFile5} (*.log)')
        if not fileName:
            return

        ##Open the file to write logs
        try:
            self.log_file = open(fileName, 'w', encoding='utf-8', buffering=1)
        except OSError as exc:
            showWriteError(self, fileName, exc)
            return
        #Writing standard output to log file
        msg = f'{_logStarted} {now}'
        leng = len(msg)
        self.log_file.write(f"{'='*leng}\n{msg}\n{'='*leng}\n")
        #Indicating user
        self.log_file.write(f'[{_user.upper()}]: ({self.user}) {self.getFullUsername()}\n')
        #Indicating the DSN
        self.log_file.write(f'[DSN]: {activeDsn(self)}\n')
        self.loggedDsn = activeDsn(self)
        #Flushing
        self.log_file.flush()
        
        #Various modifications to the ecosystem
        self.animationR_state = True
        self.recordingLog = True
        self.timerRec.start()
        self.bt_log.setToolTip(self.i18nNes('tooltips', 'sb4'))
        self.actionRecLog.setText(self.i18nNes('sql', 'end-log'))
    else:
        #Looking at the Log
        msg = f'{_logEnd} {now}'
        leng = len(msg)

        #Witing the closure directly before closing the file
        #(entries end without a line break, so the closure starts with one)
        self.log_file.write(f"\n{'='*leng}\n{msg}\n{'='*leng}\n")
        self.log_file.close()
        self.log_file = None #Cleaning the reference
        
        self.recordingLog = False
        self.animationR_state = False
        
        self.timerRec.stop()
        self.bt_log.setIcon(self.recIcon1)
        self.lbl_status.setText(self.i18nNes('status-bar', 'log-end'))
        self.bt_log.setToolTip(self.i18nNes('tooltips', 'sb3'))
        self.actionRecLog.setText(self.i18nNes('sql', 'start-log'))

#Function to handle rec button animation
def animationRec(self, *args):
    """
    Shows in the status bar that the log is being recorded and alternates the icon of its button.
    """
    #Indicating the start of recording
    self.lbl_status.setText(self.i18nNes('status-bar', 'log-started'))
    #Exchanging icon according to status
    if self.animationR_state:
        self.bt_log.setIcon(self.recIcon2)
    else:
        self.bt_log.setIcon(self.recIcon1)
    self.timerRec.start()
    self.animationR_state = not self.animationR_state