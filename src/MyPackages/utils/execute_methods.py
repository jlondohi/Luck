"""
Running queries from the main window: the connection to the DSN, the preparation and
splitting of the SQL, block execution and its status table, cancelling a query, the
assistants and templates, the query history, the exports and the query log.

Its functions are bound to ``MainWindow`` as methods, so they take the window as
``self``. Silent mode also uses ``cleanQ``, ``splitSqlStatements`` and
``defaultCsvSeparator``.
"""
#Importing native packages
import re, os, sys, yaml, platform \
    , subprocess , ctypes, locale \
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
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QMenu
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor, QAction
#Importing custom classes and methods
from MyPackages import (MyPlainTextEdit, AsyncExecute)
from MyPackages.utils.window_methods import askSaveFileName
from MyPackages.MyTreeView import ingestionCountQuery

#============================================================
#SQL text scanning (aware of quoted text and comments)
#============================================================
#These helpers are plain functions (not bound to MainWindow). They let the
#query preparation remove comments and split statements without altering
#anything written inside quotes:
#  - '...' and "..." literals, with doubled quotes ('it''s') or backslash
#    escapes ('it\'s');
#  - `...` identifiers, with doubled backticks;
#  - -- line comments and /* */ block comments.

#Line separators that must reach the database as '\n'. QTextCursor.selectedText()
#returns U+2029 (paragraph separator) instead of '\n'.
sqlLineBreaks = (('\r\n', '\n'), ('\r', '\n'), ('\u2029', '\n'), ('\u2028', '\n'))

#Invisible mark that some editors write at the start of a UTF-8 file; cleanQ removes it
##outside quotes
byteOrderMark = '\ufeff'

def normalizeLineBreaks(text: str) -> str:
    """Convert every line separator variant into '\\n'."""
    for old, new in sqlLineBreaks:
        text = text.replace(old, new)
    return text

def findQuotedEnd(text: str, start: int) -> int:
    """Return the index just after the quoted section that starts at `start`.

    An unterminated quote extends to the end of the text.
    """
    quote = text[start]
    index = start + 1
    length = len(text)
    while index < length:
        char = text[index]
        #Backslash escapes apply to string literals, not to `identifiers`
        if char == '\\' and quote != '`':
            index += 2
            continue
        if char == quote:
            #A doubled quote is an escaped quote, not the end
            if index + 1 < length and text[index + 1] == quote:
                index += 2
                continue
            return index + 1
        index += 1
    return length

def iterSqlSegments(text: str):
    """Yield (kind, chunk) pairs that cover `text` in order.

    kind is 'code', 'quoted', 'lineComment' or 'blockComment'. A line comment
    does not include its final '\\n'.
    """
    length = len(text)
    index = 0
    codeStart = 0
    while index < length:
        char = text[index]
        if char in ('\'', '"', '`'):
            kind = 'quoted'
            end = findQuotedEnd(text, index)
        elif text.startswith('--', index):
            kind = 'lineComment'
            end = text.find('\n', index)
            end = length if end == -1 else end
        elif text.startswith('/*', index):
            end = text.find('*/', index + 2)
            #An unclosed /* is left in the SQL as code, so the database
            #reports the syntax error instead of the text being ignored
            if end == -1:
                index += 2
                continue
            kind = 'blockComment'
            end += 2
        else:
            index += 1
            continue
        if codeStart < index:
            yield 'code', text[codeStart:index]
        yield kind, text[index:end]
        index = codeStart = end
    if codeStart < length:
        yield 'code', text[codeStart:]

def isHintComment(kind: str, chunk: str) -> bool:
    """Return True when the comment `chunk` is an optimizer hint, which must reach the database.

    Impala, Hive and Spark read hints from comments whose text starts with '+', after
    optional spaces: ``/*+ BROADCAST(t) */``, ``/* +SHUFFLE */``, ``--+NOSHUFFLE``,
    ``-- +NOSHUFFLE``.
    """
    if kind not in ('lineComment', 'blockComment'):
        return False
    return chunk[2:].lstrip(' \t').startswith('+')

def sqlSeparatorPositions(text: str) -> list:
    """Return the positions of the ';' that separate statements in `text`.

    Semicolons inside quotes or comments are ignored.
    """
    positions = []
    offset = 0
    for kind, chunk in iterSqlSegments(text):
        if kind == 'code':
            positions += [offset + i for i, char in enumerate(chunk) if char == ';']
        offset += len(chunk)
    return positions

def splitSqlStatements(text: str) -> list:
    """Split `text` into statements at the ';' outside quotes and comments.

    Each statement is stripped; empty statements are discarded.
    """
    bounds = [-1] + sqlSeparatorPositions(text) + [len(text)]
    statements = (text[start + 1:end].strip() for start, end in zip(bounds, bounds[1:]))
    return [statement for statement in statements if statement]

def statementStarts(text: str) -> list:
    """Return the position in `text` where each statement starts.

    The position is the first character of the statement that is not a space or
    part of a comment. Statements made only of spaces and comments are skipped, so
    the positions match, one by one, the statements that splitSqlStatements returns
    for the text without comments (cleanQ).
    """
    starts = []
    current = None
    offset = 0
    for kind, chunk in iterSqlSegments(text):
        if kind == 'code':
            for index, char in enumerate(chunk):
                if char == ';':
                    if current is not None:
                        starts.append(current)
                    current = None
                elif current is None and not char.isspace() and char != byteOrderMark:
                    current = offset + index
        elif (kind == 'quoted' or isHintComment(kind, chunk)) and current is None:
            #Quotes and optimizer hints are kept by cleanQ: they start a statement
            current = offset
        offset += len(chunk)
    if current is not None:
        starts.append(current)
    return starts

def defaultCsvSeparator() -> str:
    """Separator of the CSV files saved without asking: ';' where the decimal point is a comma."""
    locale.setlocale(locale.LC_ALL, '')
    return ',' if locale.localeconv()['decimal_point'] == '.' else ';'

#============================================================   
#Functions focused on the execution of one or several queries
#============================================================
#SQL Menu Functions
#------------------
#Function to establish DSN
def applySelectedDSN(self, *args):
    """
    Connects to the DSN chosen in the DSN menu (the text of the action that sent the signal):
    it becomes the default DSN of the session settings, the current connection is retired and
    the connection thread starts again. When the thread is still trying another connection,
    ``start`` would do nothing: the connection to the new DSN is left pending and starts when
    the thread ends (``startPendingConnection``); the result of the attempt in progress is
    discarded by ``connectedDSN``.
    """
    self.dsn = self.sender().text()
    self.cfg_session.index['prede_dsn'] = self.dsn
    #Saving the session
    self.cfg_session.save()
    #Requesting new connection; the previous one is closed
    self.retireConnection(self.conn)
    self.conn = None
    if self.asyncConnMan.isRunning():
        self.pendingDsnConnection = True
        #The status bar shows the DSN chosen, not the one of the attempt in progress
        self.connectingDSN()
    else:
        self.asyncConnMan.start()

#Function to start the connection left pending by a DSN change
def startPendingConnection(self, *args):
    """
    Slot of ``asyncConnMan.finished``: starts the connection to the DSN chosen while the
    thread was trying another one (``applySelectedDSN``).
    """
    if self.pendingDsnConnection:
        self.pendingDsnConnection = False
        self.asyncConnMan.start()

#Function to indicate 'in process of connection with DSN'
def connectingDSN(self, *args):
    """
    Shows in the status bar that LUCK is connecting to the default DSN, and the connection
    button as not connected.
    """
    _sc_db = self.i18nNes('status-bar', 'sc-db')
    self.dsn = self.cfg_session.index.get('prede_dsn')

    self.lbl_status.setText(_sc_db.format(self.dsn))
    self.bt_connect.setProperty('connected', False)
    self.bt_connect.style().unpolish(self.bt_connect)
    self.bt_connect.style().polish(self.bt_connect)

#DSN function connected
def connectedDSN(self, conn, dsn=None, *args):
    """
    Receives the result of the connection thread.

    With a connection: the replaced one is retired, the new one is kept, the status bar and the
    connection button show it, ``firstConexionSignal`` is emitted, the metadata connection is
    opened when the DSN changed (not on the periodic reconnection) and the DSN is written to the
    log when it is being recorded. Without one, the status bar shows that there is no connection.

    A result for a DSN other than the default one is discarded: the DSN was changed while
    the attempt was running, and its connection is closed without being used. The
    connection to the new DSN follows (``startPendingConnection``).

    Args:
        conn: The new connection, or None when it failed.
        dsn (str | None): The DSN tried; None skips the check.
    """
    _c_db = self.i18nNes('status-bar', 'c-db')
    _nc_db = self.i18nNes('status-bar', 'nc-db')
    _dsnC = self.i18nNes('log-messages', 'dsn-changed')
    self.dsn = self.cfg_session.index.get('prede_dsn')

    #Result of an attempt for a DSN that is no longer the chosen one: its connection is never
    ##shared, so it is closed now; the status bar keeps showing the connection in progress
    if dsn is not None and dsn != self.dsn:
        logging.info("The DSN changed while connecting: the connection to the previous DSN is discarded")
        if conn:
            closeConnection(conn)
        return None

    if conn:
        #The replaced connection is closed instead of being left open
        if self.conn is not conn:
            self.retireConnection(self.conn)
        self.conn = conn
        self.lbl_status.setText(_c_db.format(self.dsn))
        self.bt_connect.setProperty('connected', True)
        self.bt_connect.style().unpolish(self.bt_connect)
        self.bt_connect.style().polish(self.bt_connect)
        self.firstConexionSignal.emit()
        #Opening the metadata connection at start and when the DSN changes; the periodic
        #reconnection to the same DSN does not reopen it
        if self.dsn != self.metadataDsn:
            self.metadataDsn = self.dsn
            self.openMetadataConnection.emit(self.dsn)

        #Bringing new connection to the log
        if self.recordingLog:
            self.log_file.write(f'\n[{_dsnC.upper()}]: {self.dsn}')
    else:
        self.lbl_status.setText(_nc_db.format(self.dsn))
        self.bt_connect.setProperty('connected', False)
        self.bt_connect.style().unpolish(self.bt_connect)
        self.bt_connect.style().polish(self.bt_connect)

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
    again, unless a query is running.
    """
    #Resetting timer
    self.timerDsn.stop()
    self.timerDsn.start()
    #Reconnect if the cursor is not working
    if not self.cursorIsWorking:
        self.asyncConnMan.start()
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
    Runs the queries of `queries`, or adds them to the running block.

    Args:
        queries (str): The queries, without comments (cleanQ).
        cls (str): 'console' (shown in LUCK) or 'file' (saved to a file).
        saveAs (bool): Ask where to save the file.
        origin (tuple): (editor, text, offset) when the queries come from an editor:
            the editor, the text of it they were taken from, before cleanQ, and the
            position of that text in the editor. Each row of the status table then
            keeps the place where its query starts, for "Go to query".
    """
    _wating  = self.i18nNes('execution', 'status', 'wating')
    _running = self.i18nNes('execution', 'status', 'running')
    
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
    }
    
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
        new_row['status'] = _wating
        new_row['query']  = query
        new_row['params'] = params
        new_row['cls']    = cls
        new_row['saveAs'] = saveAs
        tasks += [new_row.copy()]

    #Places of the queries in their editor
    for row, anchor in zip(tasks, self.anchorQueries(origin, statements)):
        row['anchor'] = anchor
    
    #Creating the DataFrame with the status
    tasks = pl.DataFrame(tasks)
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
        self.asyncExecute.prepareTask(tasks)
        return None

    #Starting asyncExecute
    #----------------------------------------
    self.pruneQueryAnchors(tasks)
    self.asyncExecute.tab_name = self.current_tabName
    self.asyncExecute.prepareTask(tasks)
    self.startAsyncExecute()

#Function to start the executor, with its tasks ready, and show that LUCK is working
def startAsyncExecute(self, *args):
    """
    Starts the execution thread with the fetch limit and marks LUCK as working: the Abandon
    actions are enabled, the status bar, the working animation and the tray icon show it.
    """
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

#Function to indicate that the asyncExecute has finished
def endAsyncExecute(self, status, *args):
    """
    Marks the end of the execution: the status bar, the animation and the tray icon show it, the
    connections replaced while the query ran are closed, the reconnection timer starts again and
    the data of the current tab is reloaded. The end of an abandoned query changes nothing.

    Args:
        status (str): The final state, shown by the tray icon.
    """
    #The end of an abandoned query, already queued when it was abandoned, does not
    ##change the window
    if isAbandonedSender(self):
        return None
    #Status bar
    self.cursorIsWorking = False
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
    cursor_position = cursor.position()
    etl_text = self.current_etlEditor.toPlainText()
    
    #Finding the separator ';' closest before and after the cursor, ignoring
    #the ';' written inside quotes or comments
    separators = sqlSeparatorPositions(etl_text)
    left_index = max((pos + 1 for pos in separators if pos < cursor_position), default=0)
    #If ';' is not found on the right, the right boundary is the end of the text
    right_index = min((pos for pos in separators if pos >= cursor_position), default=len(etl_text))

    #Get the text to the left and right of the cursor
    text_left = etl_text[left_index:cursor_position]
    text_right = etl_text[cursor_position:right_index]
    query = text_left + text_right

    #Select text in textEditor widget
    cursor.setPosition(left_index)
    cursor.setPosition(right_index, QTextCursor.MoveMode.KeepAnchor)
    return query, left_index, right_index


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
    cursor_position = cursor.position()
    etl_text = self.current_etlEditor.toPlainText()
    #Getting the index of the end of the block
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
    end_block = cursor.position()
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
    query = text_left + text_right

    #Select text in textEditor widget
    cursor.setPosition(left_index)
    cursor.setPosition(right_index, QTextCursor.MoveMode.KeepAnchor)
    return query

        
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
    #Line breaks from a selection (U+2029) or from other systems become '\n'
    queries = normalizeLineBreaks(queries)
    cleaned = []
    for kind, chunk in iterSqlSegments(queries):
        if isHintComment(kind, chunk):
            #Optimizer hints change the plan of the query: they reach the database
            cleaned.append(chunk)
        elif kind == 'blockComment':
            #A space keeps the surrounding words apart: a/*x*/FROM -> a FROM
            cleaned.append(' ')
        elif kind == 'code':
            #A byte order mark (U+FEFF) is never SQL: one at the start of a file or of a
            ##text kept in a session would reach the database and break the statement
            cleaned.append(chunk.replace(byteOrderMark, ''))
        elif kind != 'lineComment':
            cleaned.append(chunk)
    #Generating output
    return ''.join(cleaned).strip()

#Function to verify and filter only the parameters of the consultation
def verifyFilterParams(self, queries, *args):
    """
    Checks the parameters (``{name}``) that `queries` uses: when some of them have no value, the
    user is told which ones (a general message for more than five).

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
    #If some of the parameters are not defined, then the return is false + the missing ones
    missing = [key for key, value in filtered_params.items() if value == '']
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
    self.runQueries(query, cls='console', saveAs=False,
                    origin=(self.current_etlEditor, rawQuery, left_index))
    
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
                        origin=(self.current_etlEditor, etl_text[left_index:], left_index))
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
    for start in starts:
        cursor = QTextCursor(document)
        cursor.setPosition(min(offset + start, document.characterCount() - 1))
        anchor = uuid.uuid4().hex
        self.queryAnchors[anchor] = cursor
        anchors.append(anchor)
    return anchors

#Function to forget the places of the queries that no status table shows
def pruneQueryAnchors(self, *frames) -> None:
    """
    Removes the kept places that no status table of the tabs, nor the running block,
    nor `frames` refers to, and the ones of editors that were closed.
    """
    frames = list(frames) + [data.get('result_data') for data in self.tabInfo.values()]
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
        """
        action = QAction(self.i18nNes('tab-result', 'status-menu', key), menu)
        action.setObjectName(key)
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
    worker.status.connect(self.reportData)
    worker.inProcess.connect(self.processHistory)
    worker.recInLog.connect(self.reportLog)
    worker.executionFinished.connect(self.endAsyncExecute)
    worker.toFile.connect(self.toFile)
    worker.fetchedState.connect(self.setTabFetched)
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
    if isAbandonedSender(self):
        return None
    tab_data = self.tabInfo.get(tab_name)
    if tab_data is not None:
        tab_data['fetched'] = fetched

#Function to tell whether the running slot was called by an abandoned executor
def isAbandonedSender(self) -> bool:
    """
    Returns True when the slot that is running was called by a signal of an abandoned
    executor. Signals queued before the executor was abandoned are still delivered.
    """
    return getattr(self.sender(), 'abandoned', False) is True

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
    _wating = self.i18nNes('execution', 'status', 'wating')
    old = self.asyncExecute
    #Detaching the abandoned executor from the window: nothing it sends is shown
    for signal in (old.status, old.inProcess, old.recInLog, old.executionFinished, old.toFile,
                   old.fetchedState):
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
    if self.conn is oldConn:
        self.conn = None
    self.abandonedExecutions.append((old, [conn for conn in connections if conn is not None]))
    old.finished.connect(self.endAbandonedQueries)
    if old.isFinished():
        self.endAbandonedQueries()

    #Showing the abandoned and the waiting tasks as failed
    tasks = old.tasks
    if isinstance(tasks, pl.DataFrame) and 'status' in tasks.columns:
        _abandoned = self.i18nNes('execution', 'msgs', 'msg15')
        pending = pl.col('status').is_in([_running, _wating])
        tasks = tasks.with_columns(
              pl.when(pending).then(pl.lit(_abandoned)).otherwise(pl.col('error')).alias('error')
            , pl.when(pending).then(pl.lit(_failed)).otherwise(pl.col('status')).alias('status'))
        self.reportData(tasks, old.tab_name, 'status')

    #New executor and new connection
    self.asyncExecute = self.newAsyncExecute()
    self.cursorIsWorking = False
    self.stoppingQuery = False
    self.setAbandonEnabled(False)
    self.animationTimer.stop()
    self.updateTrayIcon(_failed)
    self.lbl_status.setText(self.i18nNes('status-bar', 'abandoned'))
    logging.info("The user abandoned the running query; a new connection is opened")
    self.timerDsn.stop()
    self.timerDsn.start()
    if not self.asyncConnMan.isRunning():
        self.asyncConnMan.start()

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
def runAssist(self, *args):
    """
    Runs the assistant of the Assistants menu whose action sent the signal: its query
    (``list_assist``) with ``{table}`` replaced by the word of the cursor. 'Explain' runs
    ``explain`` with the query of the cursor; 'Count by ingestion' and 'Copy columns' first ask
    the metadata worker for the columns of the table and continue in ``finishAssist``. A
    connection is needed.
    """
    #------------------------------------------------------------
    # Exit conditions
    #------------------------------------------------------------
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    
    #Verify that the action is not null and get its text
    action = self.sender()
    if not action:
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
    
    #Identifying if it is the explainand and modifying query
    if action.text() == 'Explain':
        query, _, _ = self.identifyQuery()
        query = 'explain '+ query
        table = ' '

    #Other exit conditions -- Checking table name
    if table == False:
        return None

    #The actions that need the columns of the table continue in finishAssist when the
    #metadata worker returns the DESCRIBE
    if action.text() in ('Count by ingestion', 'Copy columns'):
        self.requestMetadata('describe', f'DESCRIBE {table};'
            , partial(self.finishAssist, action.text(), table, query))
        return None

    #EXECUTION
    #---------
    query = query.replace('{table}', table)
    #Sending to execution
    self.runQueries(query)
    return None

#Function to finish the assistants that need the columns of the table
def finishAssist(self, actionText, table, query, requestId, describe, error, *args):
    """Continue 'Count by ingestion' or 'Copy columns' with the DESCRIBE of `table`.

    Called on the interface thread by endMetadataRequest. As before, a
    failed DESCRIBE ends the assistant without a message.

    Args:
        actionText (str): Text of the assistant action.
        table (str): Target table.
        query (str): Template query of the action.
        requestId (int): Identifier of the metadata request.
        describe (pl.DataFrame): Result of the DESCRIBE, or None on failure.
        error (str): Error of the DESCRIBE ('' if none).
    """
    if error or describe is None:
        return None

    #Performing a check if it is count by ingestion and modifying query
    if actionText == 'Count by ingestion':
        #Built from the ingestion columns, as the tree assistant does
        query = ingestionCountQuery(describe, table)
        if query is None:
            return None
    elif actionText == 'Copy columns':
        _executed  = self.i18nNes('execution', 'status', 'executed')
        clipboard = self.app.clipboard()
        clipboard.setText('\n, '.join( describe['name'].to_list() ))
        template_row = {
                  'status':     _executed
                , 'query':      'Copy columns'
                , 'params':     ''
                , 'shape':      ''
                , 'time':       ''
                , 'resources':  ''
                , 'error':      ''
                #Internal operation columns
                , 'cls':        ''
                , 'saveAs':     False
        }
        df = pl.DataFrame(template_row)
        result = self.current_result
        result.loadData(df, 'status')
        return None

    #EXECUTION
    #---------
    query = query.replace('{table}', table)
    #Sending to execution
    self.runQueries(query)
    return None

#Function to send a metadata query to the metadata worker
def requestMetadata(self, kind, query, callback, *args):
    """Send a DESCRIBE or SHOW TABLES to AsyncMetadata without blocking the interface.

    Args:
        kind (str): 'describe' (the result is a DataFrame) or 'tables' (a list of names).
        query (str): Query to run.
        callback (callable): Called on the interface thread as
            callback(requestId, result, error) when the worker answers.

    Returns:
        int: Identifier of the request.
    """
    self.metadataRequestId += 1
    requestId = self.metadataRequestId
    self.metadataCallbacks[requestId] = callback
    dsn = self.cfg_session.index.get('prede_dsn')
    self.sendMetadataRequest.emit(requestId, kind, dsn, query, None)
    return requestId

#Function to receive the answer of the metadata worker
def endMetadataRequest(self, requestId, kind, payload, result, error, *args):
    """Slot of AsyncMetadata.finished: run the callback of the request (interface thread)."""
    callback = self.metadataCallbacks.pop(requestId, None)
    if callback is not None:
        callback(requestId, result, error)

#Query history: stored with fixed internal names, translated only when shown
historyColumns = ('type', 'time', 'query', 'params')
##i18n keys (tab-eco > history) of the column headers and of the type values
historyHeaderKeys = {'type': 'type', 'time': 'time', 'query': 'query', 'params': 'param'}
historyTypeKeys = {'single': 'type-u', 'block': 'type-b'}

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
    history that does not have that shape is replaced by an empty one, and logged.

    Args:
        history (pl.DataFrame | None): History loaded from the session file.

    Returns:
        pl.DataFrame: History with the internal columns.
    """
    if history is None:
        return emptyHistory()
    if not isinstance(history, pl.DataFrame) or history.width != len(historyColumns):
        logging.warning(f'The query history has an unexpected shape and was restarted: {type(history).__name__}')
        return emptyHistory()
    try:
        history = history.rename(dict(zip(history.columns, historyColumns))).cast(pl.String)
    except Exception as e:
        logging.warning(f'The query history could not be read and was restarted: {type(e).__name__}: {e}')
        return emptyHistory()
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
    Return a copy of the internal `history` with the headers and type values of the
    current language.

    Args:
        history (pl.DataFrame): History with the internal columns.

    Returns:
        pl.DataFrame: History to show in the Ecosystem tab.
    """
    headers = {column: self.i18nNes('tab-eco', 'history', key) for column, key in historyHeaderKeys.items()}
    types = {internal: self.i18nNes('tab-eco', 'history', key) for internal, key in historyTypeKeys.items()}
    return history.with_columns(pl.col('type').replace(types)).rename(headers)

#Function to process and store query history
def processHistory(self, queries, params, *args):
    """
    Adds `queries` to the query history (type, time, queries and parameters), keeps the last 100,
    saves it and shows it in the history table.

    Args:
        queries (str): The queries executed.
        params (dict): The parameters used.
    """
    #Previous history in the internal format (empty if it does not exist)
    saved = self.actualSession.history if self.actualSession.sessionHistoryExists else None
    prev = self.normalizeHistory(saved)
    #Defining type
    cls = 'block' if len(sqlSeparatorPositions(queries)) > 0 else 'single'
    #Defining time
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    #Creating the new row
    new_row = pl.DataFrame({
        'type':   [cls],
        'time':   [now],
        'query':  [str(queries)],
        'params': [str(params)]
    })
    #Concatenate the new record and the previous ones, and limit 100 rows
    historial = new_row.vstack(prev.slice(0, 99))
    self.actualSession.history = historial
    #Watching
    self.actualSession.saveSessionHistory()
    #Showing, in the current language
    self.hitoricResult.loadData(self.historyForDisplay(historial), 'base')

#Function to add the template to the text
def runTemplate(self, *args):
    """
    Inserts at the cursor of the current editor the template whose action sent the signal
    (``list_tmplts``).
    """
    #Terminating if there is no active tab
    if not self.tabWidget:
        return None
    
    action = self.sender()
    if action is not None:
        #Get the name of the active tab
        tab_name = self.tabWidget.currentWidget().objectName()
        #Get the QPlainTextEdit object corresponding to the active tab
        textEditor = self.tabInfo[tab_name]['text_editor']
        #Adding the info
        template = self.list_tmplts.index[action.text()]
        cursor = textEditor.textCursor()
        cursor.insertText( template )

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
    and updates the tooltips of the tabs, which say whether a result is partial or full.
    The results of an abandoned query change nothing.

    Args:
        data (pl.DataFrame): The result.
        tab_name (str): Key of the tab in ``tabInfo``.
        rType (str): The type of the result: 'status' (the status table of the execution) or
            'result' (the rows of a query).
    """
    #Results of an abandoned query, already queued when it was abandoned
    if isAbandonedSender(self):
        return None
    #Getting info from the specific tab
    tab_data = self.tabInfo.get(tab_name)    
    #Reporting message to results table
    if tab_data:
        tab_data['result_data'] = data
        tab_data['rType'] = rType
        result = tab_data['result']
        result.loadData(data, rType)
        #The tooltip of the tab says whether its result is partial or full
        self.updateTabTooltips()

#Function to save the file (csv or xlsx)
def toFile(self, data:pl.DataFrame, saveAs=False, *args):
    """
    Saves `data` to a file.

    Without `saveAs`, it is a CSV with the separator of the system in the data folder, named
    with the date and time, and it is opened (the user is told where it is when it cannot be
    opened). With `saveAs`, the user chooses the name and the type: CSV with comma, semicolon or
    pipe, or Excel; a typed ``.xlsx`` or ``.csv`` decides the type. An Excel file with more rows
    than Excel holds is saved as CSV (``toFile_excelError``), and a cancelled dialog saves to the
    data folder (``toFile_defaultSave``).

    Args:
        data (pl.DataFrame): The result to save.
        saveAs (bool): Ask for the name and the type.
    """
    #Labels
    _toFile1 = self.i18nNes('save-files', 'toFile1')
    _toFile2 = self.i18nNes('save-files', 'toFile2')
    _toFile3 = self.i18nNes('save-files', 'toFile3')
    _toFile4 = self.i18nNes('save-files', 'toFile4')
    _save2   = self.i18nNes('save-files', 'save2')
    _saveM3  = self.i18nNes('save-files', 'saveM3')

    #Getting current date and time
    now = datetime.now()
    formatted_date = now.strftime('%Y%m%d-%H%M%S')
    download_folder = os.path.join( self.cfg_app.index.get('dataPath'), f'{formatted_date}.csv' )
    
    if saveAs:
        #Defining file type dictionary (each label names its own separator;
        #the first filter is the default one in the dialog)
        dic_clss = {
            f'{_toFile1} (*.csv)': ',',  #Comma-delimited
            f'{_toFile2} (*.csv)': ';',  #Semicolon-delimited
            f'{_toFile3} (*.csv)': '|',  #Pipe-delimited
            f'{_toFile4} (*.xlsx)': ''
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
        #(the comma is the separator when a .csv name is saved with the Excel filter)
        suffix = os.path.splitext(fileName)[1].lower()
        if suffix == '.xlsx' or (suffix != '.csv' and cls == f'{_toFile4} (*.xlsx)'):
            if data.height > 999995: #Excel does not support more than a million rows
                self.toFile_excelError(data, fileName, download_folder)
            else:
                self.toFile_save(data, fileName, download_folder, file_type='excel')
        else:
            self.toFile_save(data, fileName, download_folder, file_type='csv', sep=dic_clss.get(cls) or ',')
    else:
        #Obtaining the separate system by system default
        _sep = defaultCsvSeparator()
        #Saving to download path
        data.write_csv(file=download_folder, separator=_sep, include_header=True)
        try:
            _system = platform.system()
            if _system == 'Windows':
                os.startfile(download_folder)
            else:
                #open on macOS (Darwin); xdg-open on Linux and other Unix-like systems
                opener = 'open' if _system == 'Darwin' else 'xdg-open'
                code = subprocess.call([opener, download_folder])
                if code != 0:
                    raise OSError(f'{opener} ended with code {code}')
        except Exception as exc:
            #The file is saved; the user is told where, to open it by hand
            logging.warning(f'Unable to open the exported file {download_folder}: {type(exc).__name__}: {exc}')
            showOpenExportError(self, download_folder)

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
    Writes `data` to `fileName`, as Excel or as CSV with `sep`, and tells the user. When the file
    cannot be written for lack of permission, it is saved to `download_folder` instead
    (``toFile_defaultSave``); other errors are not caught here.

    Args:
        data (pl.DataFrame): The result.
        fileName (str): The file chosen by the user.
        download_folder (str): The file of the data folder used instead.
        file_type (str): 'excel' or 'csv'.
        sep (str): The separator of the CSV.
    """
    #Labels
    _save1 = self.i18nNes('save-files', 'save1')
    _saveM4 = self.i18nNes('save-files', 'saveM4')
    _saveM4 = self.i18nNes('save-files', 'saveM4')
    
    try:
        #Changing mouse pointer to standby state
        self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)
        if file_type == 'excel':
            data = data.to_pandas()
            data.to_excel(fileName, index=False, engine='xlsxwriter')
        else:
            data.write_csv(file=fileName, separator=sep, include_header=True)
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        #Showing message
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(_save1)
        msg.setText(_saveM4)
        msg.exec()
    except PermissionError:
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        self.toFile_defaultSave(data, download_folder, _saveM4)

#toFile auxiliary function
def toFile_excelError(self, data, fileName, download_folder, *args):
    """
    Saves `data`, which has more rows than Excel holds, as a CSV with ``;`` and the name of
    `fileName`, and tells the user. Without permission it goes to `download_folder`.

    Args:
        data (pl.DataFrame): The result.
        fileName (str): The ``.xlsx`` file chosen by the user.
        download_folder (str): The file of the data folder used instead.
    """
    #Labels
    _saveM1 = self.i18nNes('save-files', 'saveM1')
    _error1 = self.i18nNes('save-files', 'error1')
    _error3 = self.i18nNes('save-files', 'error3')

    try:
        #Changing mouse pointer to standby state
        self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)
        data.write_csv(file=fileName[:-5] + '.csv', separator=';', include_header=True)
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(_saveM1)
        msg.setText(f'{_error3}:')
        msg.setInformativeText(str(fileName[:-5] + '.csv'))
        msg.exec()
    except PermissionError:
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        self.toFile_defaultSave(data, download_folder, _error1)

#toFile auxiliary function
def toFile_defaultSave(self, data, download_folder, msg_text, *args):
    """
    Saves `data` as a CSV with ``;`` to `download_folder` and tells the user where, with
    `msg_text` as the title; an error is shown to the user.

    Args:
        data (pl.DataFrame): The result.
        download_folder (str): The file of the data folder.
        msg_text (str): Title of the message.
    """
    #Labels
    _saveM2 = self.i18nNes('save-files', 'saveM2')
    _error2 = self.i18nNes('save-files', 'error2')
    _error4 = self.i18nNes('save-files', 'error4')

    try:
        #Changing mouse pointer to standby state
        self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)
        data.write_csv(file=download_folder, separator=';', include_header=True)
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(msg_text)
        msg.setText(f'{_saveM2}:')
        msg.setInformativeText(str(download_folder))
        msg.exec()
    except Exception as exc:
        #Restoring mouse cursor image
        self.app.restoreOverrideCursor()
        msg = QMessageBox()
        msg.setStyleSheet( self.dict_styledSheets['QMessageBox'] )
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(_error2)
        msg.setText(f'{_error4}:')
        msg.setInformativeText(f'{exc}')
        msg.exec()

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
    recording. To end, a closing line is written and the file is closed.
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
        self.log_file = open(fileName, 'w', encoding='utf-8', buffering=1)
        #Writing standard output to log file
        msg = f'{_logStarted} {now}'
        leng = len(msg)
        self.log_file.write(f"{'='*leng}\n{msg}\n{'='*leng}\n")
        #Indicating user
        self.log_file.write(f'[{_user.upper()}]: ({self.user}) {self.getFullUsername()}\n')
        #Indicating the DSN
        self.log_file.write(f'[DSN]: {self.dsn}\n')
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