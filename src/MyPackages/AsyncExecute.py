# SPDX-License-Identifier: GPL-3.0-or-later
"""
Worker that runs the queries of a tab, one after another, in its own thread, and reports
the status and the results of each one with signals.

The query helpers shared with the silent mode are in ``MyPackages.core``, without Qt.
"""
import yaml, pyodbc, logging, threading
import polars as pl
from datetime import datetime
from PyQt6.QtCore import pyqtSignal, QThread
from MyPackages.utils import polars_methods as pm
#==============================================================================
### Query helpers shared with the silent mode
#==============================================================================
from MyPackages.core.sqlText import applyParams, formatLogEntry  # noqa: E402
from MyPackages.core.queryRunner import (StatementResult, backslashRule, countRows, driverError,  # noqa: E402
    executeStatement, fetchResult, runStatement, unreadableNumberColumns)
from MyPackages.core.rowAssertions import failedAssertions, parseAssertion  # noqa: E402
from MyPackages.core.typedParameters import ParameterValueError, needsQuoteRule  # noqa: E402

#==============================================================================
### Creating AsyncExecute (Execution in second thread)
#==============================================================================
#Creating the AsyncExecute class
class AsyncExecute(QThread):
    """
    Asynchronous executor for running database queries and emitting results in a separate thread.

    Inherits from:
        QThread

    Signals:
        status (pl.DataFrame, object, str): Emitted to update the status of the execution.
        executionFinished (str): Emitted when execution is finished, passing the final status, also when it stops on an unexpected error. It does not hide the inherited QThread.finished signal.
        fetchedState (str, bool): Emitted with the tab name and whether its result is partial (more rows than the fetch limit). The window writes it in the data of the tab: the worker never writes the data of the interface.
        textNumbersFound (str, dict): Emitted with the tab name and the columns of numbers of the rows just fetched that were kept as exact text, with their reasons (empty when none), before the rows are shown.
        toFile (pl.DataFrame, bool): Emitted when data should be saved to a file.
        recInLog (object): Emitted to record a log entry.
        statementLogged (str, str, str, str): Emitted with each log entry, for the log of a scheduled run: the query with the values of its parameters, its status, its error and its time.
        inProcess (str, dict): Emitted when a query is in process, with its parameters.
        statementFinished (str, dict, dict): Emitted when a query ends, with its parameters and its details: 'seconds', 'status' ('executed' or 'failed') and 'rows' (the rows of its result, '' when it has none or they are not downloaded).

    Attributes:
        parent (QObject): Parent object.
        tasks (pl.DataFrame): DataFrame containing the tasks to execute.
        current_task (int): Index of the current task being executed.
        queue (list[int]): Rows of tasks still to run, in order.
        lock (threading.Lock): Guards tasks and queue, changed by the window while the
            executor runs.
        _stop (bool): Flag to stop execution.
        working (bool): Indicates if the executor is currently working.
        tab_name (str): Name of the tab associated with this execution.
        fetch (int): Number of rows to fetch from the database.
        i18nNes (callable): Internationalization function.
        Various _status, _query, _shape, _time, _resources, _error, _running, _executed, _failed, _msg0-5, _msgI, _msgBE, _msgF, _msgT, _type: Localized strings for UI and logging.

    Methods:
        __init__(self, tab_name, parent): Initializes the AsyncExecute object.
        run(self, *args): Executes all tasks in order.
        runQueue(self, *args): Runs the queued tasks; called by run, which always reports the end.
        failPendingTasks(self, error, *args): Marks the running and waiting tasks as failed.
        errorText(exc): The text of an error as the status table shows it.
        prepareTask(self, nextTask, *args): Prepares and updates the tasks to be executed.
        requeueTasks(self, rows, tasks=None, *args): Runs again rows of the status table, in place.
        executionConsole(self, query, *args): Executes a query in console mode.
        downloadFetchedResult(self, *args): Downloads the result of a query after execution.
        statusOf(self, result): The translated status of a statement.
        errorOf(self, result): The translated error of a statement.
        unreadableNumbersText(self, columns): The translated message of a decimal that cannot be read.
        downloadResult(self, query, *args): Downloads the result of a file-type query.
        killProcess(self, *args): Terminates the execution process.
        closeCursor(self, *args): Closes the database cursor after finishing.
        toLog(self, tuple, *args): Prepares and sends information to the log.
    """

    #Creating AsyncExecute signals
    status    = pyqtSignal(pl.DataFrame, object, str)
    executionFinished = pyqtSignal(str)
    toFile    = pyqtSignal(pl.DataFrame, bool)
    recInLog  = pyqtSignal(object)
    statementLogged = pyqtSignal(str, str, str, str)
    inProcess = pyqtSignal(str, dict)
    statementFinished = pyqtSignal(str, dict, dict)
    fetchedState = pyqtSignal(str, bool)
    textNumbersFound = pyqtSignal(str, object)

    def __init__(self, tab_name, parent):
        """
        Initializes the AsyncExecute object.

        Args:
            tab_name (str): Name of the tab associated with this execution.
            parent (QObject): The parent QObject.
        """
        super().__init__()
        self.parent = parent
        #Slots
        self.tasks        = None
        self.current_task = None
        #Rows of tasks still to run: the rows of a block, then the rows run again from
        ##the status table
        self.queue        = []
        self.lock         = threading.Lock()
        #Flag to stop the AsyncExecute
        self._stop        = False
        self.working      = False
        #Abandoned by the user: the query keeps running, but the window is no longer
        ##changed
        self.abandoned    = False
        #Cursor of the running execution; None until the connection gives one
        self.cursor       = None
        #The DSN of the block and the connection to run it on, given by the window when it
        ##starts the block; without one, the shared connection of the window
        self.dsn          = None
        self.assignedConn = None
        #---

        self.tab_name = tab_name
        self.fetch    = parent.fetch
        self.executionFinished.connect(self.closeCursor)

        #Language
        self.i18nNes    = parent.i18nNes
        #Headers
        self._status    = self.i18nNes('execution', 'header', 'status')
        self._query     = self.i18nNes('execution', 'header', 'query')
        self._shape     = self.i18nNes('execution', 'header', 'shape')
        self._time      = self.i18nNes('execution', 'header', 'time')
        self._resources = self.i18nNes('execution', 'header', 'resources')
        self._error     = self.i18nNes('execution', 'header', 'error')
        #States
        self._running   = self.i18nNes('execution', 'status', 'running')
        self._executed  = self.i18nNes('execution', 'status', 'executed')
        self._failed    = self.i18nNes('execution', 'status', 'failed')
        self._waiting    = self.i18nNes('execution', 'status', 'waiting')
        #Msgs
        self._msg0  = self.i18nNes('execution', 'msgs', 'msg0')
        self._msg2  = self.i18nNes('execution', 'msgs', 'msg2')
        self._msg5  = self.i18nNes('execution', 'msgs', 'msg5')
        #Type
        self._msgI  = self.i18nNes('execution', 'msgs', 'msgI')
        self._msgBE = self.i18nNes('execution', 'msgs', 'msgBE')
        self._msgF  = self.i18nNes('execution', 'msgs', 'msgF')
        self._msgT  = self.i18nNes('execution', 'msgs', 'msgT')
        #Others
        self._type      = self.i18nNes('tab-eco', 'history', 'type')
      
    #Everything in tasks will be executed, in order
    def run(self, *args):
        """
        Executes all tasks in the tasks DataFrame in order.

        The end is always reported: when the execution stops on an unexpected error (a broken
        connection that gives no cursor, for example), the running and waiting tasks are shown
        as failed and ``executionFinished`` is emitted with the failed status, so the window
        does not stay working.

        Args:
            *args: Additional arguments (unused).

        Emits:
            status (pl.DataFrame, object, str): To update the status.
            executionFinished (str): When execution is complete.
            toFile (pl.DataFrame, bool): When data should be saved to a file.
            inProcess (str, dict): When a query is in process.
            fetchedState (str, bool): Whether the result of the tab is partial.
            textNumbersFound (str, dict): The columns of numbers kept as exact text.
        """
        status = self._failed
        data = None
        try:
            status, data = self.runQueue()
        except Exception as exc:
            logging.exception("The query execution stopped on an unexpected error")
            self.failPendingTasks(self.errorText(exc))
            status = self._failed
            data = None
        finally:
            #Going down Flag of Working
            with self.lock:
                self.working = False
            #Emmiting the data
            if isinstance(data, pl.DataFrame):
                self.status.emit(data, self.tab_name, 'result')
            #Finishing the work
            self.executionFinished.emit(status)

    #Running the queued tasks, one after another
    def runQueue(self, *args) -> tuple:
        """
        Runs the queued tasks in order, until the queue is empty, a task fails or the user
        stops the execution. Unexpected errors are left to ``run``, which reports the end.

        Returns:
            tuple: (status (str), data (pl.DataFrame | None)): the status of the last task and
            the result to show, if any.
        """
        #Starting
        #--------
        #The connection of the DSN of the block, given by the window when it started it
        ##(startAsyncExecute); the shared connection when it gave none
        conn = getattr(self, 'assignedConn', None)
        self.assignedConn = None
        self.conn = conn if conn is not None else self.parent.conn
        self.current_task=0
        #Forgetting the cursor of the previous execution before asking for a new one: when
        ##the connection gives none, nothing refers to a closed cursor
        self.cursor = None
        self.cursor = self.conn.cursor()
        _type = self._msgBE

        #Nothing to execute: finishing normally instead of failing below
        if not self.queue:
            return self._executed, None

        #Restoring fetch mark
        self.fetchedState.emit(self.tab_name, False)
        #Raising Flag of Working: from here on, new tasks are added to the queue
        self.working = True
        status = self._executed
        data = None
        #How the connection reads a backslash, asked once, when a parameter needs it
        backslash, ruleAsked = None, False
        #Process every task of the queue
        #-------------------------------
        while True:
            #Taking query in process
            #-----------------------
            with self.lock:
                if not self.queue:
                    break
                self.current_task = self.queue.pop(0)
                row = self.tasks.row(self.current_task, named=True)
            _query   = row['query']
            _params  = yaml.safe_load(row['params'])
            _cls     = row['cls']
            _saveAs  = row['saveAs']
            #Conditions on the rows of the query (--#assert), one per line
            _asserts = [parseAssertion(text) for text in (row.get('assert') or '').split('\n') if text]
            
            #Creating the final query to execute
            #-----------------------------------
            paramError = ''
            try:
                if not ruleAsked and needsQuoteRule(_params):
                    backslash, ruleAsked = backslashRule(self.conn, self.cursor), True
                final_query = applyParams(_query, _params, backslash=backslash)
            except ParameterValueError as exc:
                #A value that cannot be written for this engine: the query fails without running
                final_query = _query
                paramError = str(exc)
            #Time marcs
            start = datetime.now()
            #Showing processing message
            now = datetime.now()
            strNow = now.strftime('%Y-%m-%d %H:%M:%S')
            #Showing processing message
            with self.lock:
                self.tasks = pm.replace_row(self.tasks, self.current_task,
                    {'status': self._running,
                    'time': f'{self._msg2}: {strNow}'} )
                #One row in the status table: its data is shown instead
                singleTask = self.tasks.height == 1
            self.status.emit(self.tasks, self.tab_name, 'status')
            

            #Flag to end the process
            #-----------------------
            if self._stop:
                #Ending message. The status is a text: the stop flag (a boolean) broke
                ##the task list when the stopped query was not cancelled
                state  = False
                status = self._failed
                error  = self._msg5
                with self.lock:
                    self.tasks = pm.replace_row(self.tasks, self.current_task,
                        {'status': status,
                        'time': '',
                        'error': error })
                    #The rows still queued are not run
                    self.queue.clear()
                    #Going down flags
                    self.working = False
                    self._stop = False
                self.status.emit(self.tasks, self.tab_name, 'status')
                break

            #Running query
            #-------------
            #The frame of the previous query is released here; frames hold no reference
            ##cycles, so no garbage collection is needed (a full one ran before each query)
            data = None
            rows = ''
            if paramError:
                state, status, error = False, self._failed, paramError
            elif _cls=='console':
                state, status, error = self.executionConsole(final_query)
                _type = self._msgBE
                if singleTask and state:
                    state, status, error, data = self.downloadFetchedResult()
                    _type = self._msgI
                    rows = data.height if isinstance(data, pl.DataFrame) else ''
                if state and _asserts:
                    state, status, error, rows = self.checkAssertions(_asserts, data if singleTask else None,
                        downloaded=singleTask)

            elif _cls=='file':
                state, status, error, data = self.downloadResult(final_query)
                _type = self._msgF
                rows = data.height if isinstance(data, pl.DataFrame) else ''
                if state and _asserts:
                    state, status, error, rows = self.checkAssertions(_asserts, data, complete=True)
                if not singleTask and state:
                    _saveAs = False
                if data is not None and not error:
                    self.toFile.emit(data, _saveAs)
                #Prevent data from being displayed in the results
                data = None
 
            #Presenting progress
            #-------------------
            now = datetime.now()
            delta = now - start
            delta = str( int(delta.total_seconds()) )+f' {self._msg0}'
            with self.lock:
                self.tasks = pm.replace_row(self.tasks, self.current_task,
                    {'status': status,
                     'time': delta,
                     'error': error })
                #Stopping if at least one consultation fails: the rows still queued
                ##stay waiting and are not run
                if not state:
                    self.queue.clear()
            self.status.emit(self.tasks, self.tab_name, 'status')
            self.inProcess.emit(_query, _params)
            self.statementFinished.emit(_query, _params, {
                'seconds': f'{(now - start).total_seconds():.1f}',
                'status': 'executed' if state else 'failed', 'rows': str(rows)})
            self.toLog((self.cursor, strNow, final_query, _type, status, error, delta))
            if not state:
                break
        return status, data

    #Showing the running and waiting tasks as failed, after an unexpected error
    def failPendingTasks(self, error: str, *args):
        """
        Marks the running task and the queued ones as failed with `error`, empties the queue
        and emits the status table. Used when the execution stops on an unexpected error.

        Args:
            error (str): The text of the error, shown in the status table.
        """
        with self.lock:
            tasks = self.tasks
            rows = list(self.queue)
            self.queue.clear()
            if not isinstance(tasks, pl.DataFrame) or 'status' not in tasks.columns:
                return None
            current = self.current_task
            if (isinstance(current, int) and 0 <= current < tasks.height
                    and tasks['status'][current] == self._running):
                rows.insert(0, current)
            for row in rows:
                if 0 <= row < tasks.height:
                    tasks = pm.replace_row(tasks, row,
                        {'status': self._failed, 'time': '', 'error': error})
            self.tasks = tasks
        self.status.emit(tasks, self.tab_name, 'status')

    @staticmethod
    def errorText(exc: Exception) -> str:
        """Return the text of an error as the status table shows it: the message of a pyodbc error."""
        return driverError(exc)

    #Function to prepare the entrance tasks and update the necessary slots for 
    # the proper functioning of the AsyncExecute
    def prepareTask(self, nextTask, append=False, *args):
        """
        Prepares the entrance tasks and updates the necessary slots for AsyncExecute.

        Args:
            nextTask (pl.DataFrame): The next set of tasks to execute.
            append (bool): The window still shows a block running: the tasks are added to it
                even when its thread just ended, and the window runs them when it receives
                that end (``endAsyncExecute``).
            *args: Additional arguments (unused).
        """
        with self.lock:
            if self.working or (append and self.tasks is not None):
                start = self.tasks.height
                self.tasks = pl.concat([self.tasks, nextTask], how='vertical')
                self.queue += list(range(start, self.tasks.height))
            else:
                self._stop = False
                self.tasks = nextTask
                self.queue = list(range(nextTask.height))

    #Function to run again rows of the status table, in the same table
    def requeueTasks(self, rows, tasks=None, *args) -> list:
        """
        Queues rows of the status table to run again, in place: each row goes back to
        waiting and keeps its place in the table; the other rows keep their result.
        Rows already queued or running are skipped.

        Args:
            rows (list[int]): Rows of the status table, in the order to run them.
            tasks (pl.DataFrame): The status table, when the executor is not running. While
                it runs, the rows are of the table it is running and this is ignored; None
                keeps the table and the queue of the block whose thread just ended.

        Returns:
            list[int]: The rows queued.
        """
        with self.lock:
            if not self.working and tasks is not None:
                self._stop = False
                self.tasks = tasks
                self.queue = []
            busy = set(self.queue)
            if self.working:
                busy.add(self.current_task)
            queued = []
            for row in rows:
                if row in busy or not 0 <= row < self.tasks.height:
                    continue
                self.tasks = pm.replace_row(self.tasks, row,
                    {'status': self._waiting, 'shape': '', 'time': '', 'resources': '', 'error': ''})
                self.queue.append(row)
                busy.add(row)
                queued.append(row)
        return queued
    
    #The three steps of a query, through the runner shared with the silent mode
    ##(MyPackages.core.queryRunner)
    def statusOf(self, result: StatementResult) -> str:
        """Return the translated status of a statement: executed or failed."""
        return self._executed if result.ok else self._failed

    def errorOf(self, result: StatementResult) -> str:
        """Return the error of a statement as the status table shows it, translated when its rows failed on a decimal that cannot be read."""
        if result.unreadableNumbers:
            return self.unreadableNumbersText(result.unreadableNumbers)
        return result.error

    def unreadableNumbersText(self, columns) -> str:
        """Return the translated message of a result whose rows failed on a decimal that pyodbc cannot read (NaN or infinity)."""
        return self.i18nNes('execution', 'msgs', 'unreadable-numbers').format(', '.join(columns), columns[0])

    #Running under the typology console without waiting for the result to download
    def executionConsole(self, query, *args):
        """
        Executes a query in console mode without waiting for the result to download.

        Args:
            query (str): The SQL query to execute.
            *args: Additional arguments (unused).

        Returns:
            tuple: (_state (bool), _status (str), _error (str))
        """
        result = executeStatement(self.cursor, query)
        return result.ok, self.statusOf(result), result.error

    #Running under the typology console waiting for the result to download
    def downloadFetchedResult(self, *args):
        """
        Downloads the result of a query after execution in console mode: at most ``fetch``
        rows; when there are more, the tab is marked as partial (``fetchedState``).

        Args:
            *args: Additional arguments (unused).

        Returns:
            tuple: (_state (bool), _status (str), _error (str), _data (pl.DataFrame or None))
        """
        result = fetchResult(self.cursor, int(self.fetch))
        #The row read past the limit to know it: an assertion counts it and the rest
        self.lastFetchTruncated = result.truncated
        if result.truncated and not self.abandoned:
            self.fetchedState.emit(self.tab_name, True)
        if not self.abandoned:
            self.textNumbersFound.emit(self.tab_name, dict(result.textNumbers))
        return result.ok, self.statusOf(result), self.errorOf(result), result.frame

    #Checking the assertions (--#assert) of the query just run
    def checkAssertions(self, assertions, data=None, downloaded=False, complete=False, *args) -> tuple:
        """
        Counts the rows of the query just run and checks its assertions.

        The rows not downloaded are counted on the cursor without keeping them. With
        `downloaded`, `data` holds the rows read by ``downloadFetchedResult`` (at most the
        fetch limit, plus the one read past it when the result was truncated); with
        `complete`, `data` holds every row and the cursor is not read.

        Args:
            assertions (list[RowAssertion]): The conditions of the query.
            data (pl.DataFrame | None): The rows already downloaded.
            downloaded (bool): The rows were downloaded with the fetch limit.
            complete (bool): `data` holds every row.

        Returns:
            tuple: (_state (bool), _status (str), _error (str), _rows (int or '')).
        """
        try:
            if complete or downloaded:
                rows = data.height if isinstance(data, pl.DataFrame) else None
                if downloaded and rows is not None and getattr(self, 'lastFetchTruncated', False):
                    rows += 1 + (countRows(self.cursor) or 0)
            else:
                rows = countRows(self.cursor)
        except Exception as exc:
            #A closed pyodbc cursor has no description
            columns = unreadableNumberColumns(exc, getattr(self.cursor, 'description', None))
            error = self.unreadableNumbersText(columns) if columns else driverError(exc)
            return False, self._failed, error, ''
        if rows is None:
            texts = ', '.join(assertion.text for assertion in assertions)
            return False, self._failed, self.i18nNes('execution', 'msgs', 'assert-no-rows').format(texts), ''
        failed = failedAssertions(assertions, rows)
        if failed:
            texts = ', '.join(assertion.text for assertion in failed)
            return False, self._failed, self.i18nNes('execution', 'msgs', 'assert-failed').format(texts, rows), rows
        return True, self._executed, '', rows

    #Running under the typology file waiting for the result to download
    def downloadResult(self, query, *args):
        """
        Downloads the result of a file-type query: every row, on the cursor of the execution,
        so the query can be stopped (``killProcess``).

        Args:
            query (str): The SQL query to execute.
            *args: Additional arguments (unused).

        Returns:
            tuple: (_state (bool), _status (str), _error (str), _data (pl.DataFrame or None))
        """
        result = runStatement(self.cursor, query, fetch=True)
        if result.textNumbers and not self.abandoned:
            self.textNumbersFound.emit(self.tab_name, dict(result.textNumbers))
        return result.ok, self.statusOf(result), self.errorOf(result), result.frame

    #Function to terminate the process, whether in block or not.    
    def killProcess(self, *args):
        """
        Terminates the execution process and cancels the current cursor.

        Args:
            *args: Additional arguments (unused).
        """
        self._stop = True
        self.working = False
        #No cursor yet: the stop flag ends the execution before its first query
        if self.cursor is not None:
            self.cursor.cancel()
        
    #Function to close the cursor after finishing
    def closeCursor(self, *args):
        """
        Closes the database cursor after finishing execution.

        Args:
            *args: Additional arguments (unused).
        """
        #Finishing cursor. When LUCK is closed with a query running, the shared
        ##connection may already be closed when this slot runs
        if self.cursor is None:
            return None
        try:
            self.cursor.close()
        except pyodbc.Error as e:
            logging.debug(f"The cursor was not closed, its connection is already closed: {e}")
    
    #Function to prepare and send information to the registry
    def toLog(self, tuple, *args):
        """
        Prepares and sends information to the registry log.

        Args:
            tuple (tuple): Contains cursor, timestamp, query, type, status, error, and delta.
            *args: Additional arguments (unused).

        Emits:
            recInLog (object): With the formatted log entry.
            statementLogged (str, str, str, str): With the parts of the entry.
        """
        #Formatting
        if tuple[3] == 'file':
            _type = self._msgF
        elif tuple[3] == 'console':
            _type = self._msgI
        else:
            _type = tuple[3]

        #Creating a log entry, as the silent mode does
        labels = {'query': self._query, 'type': self._type, 'status': self._status,
                  'error': self._error, 'time': self._msgT}
        log_entry = formatLogEntry(labels, tuple[1], tuple[2], _type, tuple[4], tuple[5],
                                   tuple[6], self._failed)
        
        #Sending Message
        self.recInLog.emit(log_entry)
        self.statementLogged.emit(tuple[2], tuple[4], str(tuple[5]), tuple[6])
