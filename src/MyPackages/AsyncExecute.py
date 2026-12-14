"""
Worker that runs the queries of a tab, one after another, in its own thread, and reports
the status and the results of each one with signals.

The functions at module level (``applyParams``, ``rowsToFrame``, ``formatLogEntry``) are
shared with silent mode, so both write the same results and log entries.
"""
import re, yaml, pyodbc, logging, threading
import polars as pl
from datetime import datetime
from PyQt6.QtCore import pyqtSignal, QThread
from MyPackages.utils import polars_methods as pm
#==============================================================================
### Query helpers shared with the silent mode
#==============================================================================
def applyParams(query: str, params: dict) -> str:
    """
    Return `query` with each parameter of `params` replaced by its value. The keys are
    the parameters as written in the query ('{year}'); parameters without a value in
    `params` are left as they are.
    """
    if not params:
        return query
    #Compile a regular expression that detects all params to replace
    pattern = re.compile('|'.join(map(re.escape, params.keys())))
    return pattern.sub(lambda match: str(params[match.group(0)]), query)

def uniqueColumnNames(names) -> list:
    """
    Return `names` with each repeated name numbered from its second time on ('id', 'id_2'),
    since a DataFrame cannot hold two columns with the same name.

    Args:
        names: The column names, as the cursor gives them.

    Returns:
        list: The names, all different, in the same order.
    """
    seen = set()
    unique = []
    for name in names:
        name = str(name)
        candidate, number = name, 1
        while candidate in seen:
            number += 1
            candidate = f'{name}_{number}'
        seen.add(candidate)
        unique.append(candidate)
    return unique

def rowsToFrame(description, rows) -> pl.DataFrame:
    """
    Return the rows fetched from a cursor as a DataFrame, respecting the type of each column.

    Repeated column names (``SELECT a.id, b.id``) are numbered (``uniqueColumnNames``); before,
    the later column replaced the earlier one. A column whose values have several types (some
    drivers give an int and then a float) takes their common type, a float or a text, instead
    of failing.

    Args:
        description: The ``cursor.description`` of the query.
        rows (list): The rows fetched.

    Returns:
        pl.DataFrame: The result.
    """
    columnNames = uniqueColumnNames(desc[0] for desc in description)
    columns = list(zip(*rows)) if rows else [()] * len(columnNames)
    series = []
    for name, values in zip(columnNames, columns):
        try:
            series.append(pl.Series(name, values))
        except (TypeError, OverflowError):
            series.append(pl.Series(name, values, strict=False))
    return pl.DataFrame(series)

def formatLogEntry(labels: dict, timestamp: str, query: str, kind: str, status: str,
                   error: str, delta: str, failed: str) -> str:
    """
    Return the entry of the query log for one query (the log recorded from the window,
    and the one of the silent mode).

    Args:
        labels (dict): Translated labels: 'query', 'type', 'status', 'error' and 'time'.
        failed (str): The translated status of a failed query; its entry includes the error.
    """
    query = '    ' + query.replace('\n', '\n    ')
    error = '    ' + str(error).replace('\n', '\n    ')
    entry = f'\n[{timestamp}]\n  [{labels["query"].upper()}]: \n{query}' + \
            f'\n  [{labels["type"].upper()}]: {kind}\n  [{labels["status"].upper()}]: {status}'
    if status == failed:
        entry = entry + f'\n  [{labels["error"].upper()}]:\n{error}'
    return entry + f'\n  [{labels["time"].upper()}]: {delta}'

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
        toFile (pl.DataFrame, bool): Emitted when data should be saved to a file.
        recInLog (object): Emitted to record a log entry.
        inProcess (str, dict): Emitted when a query is in process, with its parameters.

    Attributes:
        parent (QObject): Parent object.
        tasks (pl.DataFrame): DataFrame containing the tasks to execute.
        current_task (int): Index of the current task being executed.
        total_task (int): Total number of tasks to execute.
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
    inProcess = pyqtSignal(str, dict)
    fetchedState = pyqtSignal(str, bool)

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
        self.total_task   = None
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
        self._wating    = self.i18nNes('execution', 'status', 'wating')
        #Msgs
        self._msg0  = self.i18nNes('execution', 'msgs', 'msg0')
        self._msg1  = self.i18nNes('execution', 'msgs', 'msg1')
        self._msg2  = self.i18nNes('execution', 'msgs', 'msg2')
        self._msg3  = self.i18nNes('execution', 'msgs', 'msg3')
        self._msg4  = self.i18nNes('execution', 'msgs', 'msg4')
        self._msg5  = self.i18nNes('execution', 'msgs', 'msg5')
        #Type
        self._msgI  = self.i18nNes('execution', 'msgs', 'msgI')
        self._msgBE = self.i18nNes('execution', 'msgs', 'msgBE')
        self._msgF  = self.i18nNes('execution', 'msgs', 'msgF')
        self._msgT  = self.i18nNes('execution', 'msgs', 'msgT')
        #Others
        self._type      = self.i18nNes('tab-eco', 'history', 'type')

        #Structure of the DataFrame that will be used to emit the status
        new_row = pl.DataFrame({
            self._status: pl.Series([], dtype=pl.String),
            self._query: pl.Series([], dtype=pl.String),
            self._shape: pl.Series([], dtype=pl.String),
            self._time: pl.Series([], dtype=pl.String),
            self._resources: pl.Series([], dtype=pl.String),
            self._error: pl.Series([], dtype=pl.String)
        })
      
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
        self.conn = self.parent.conn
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
            
            #Creating the final query to execute
            #-----------------------------------
            final_query = applyParams(_query, _params)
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
            if _cls=='console':
                state, status, error = self.executionConsole(final_query)
                _type = self._msgBE
                if singleTask and state:
                    state, status, error, data = self.downloadFetchedResult()
                    _type = self._msgI

            elif _cls=='file':
                state, status, error, data = self.downloadResult(final_query)
                _type = self._msgF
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
        if isinstance(exc, pyodbc.Error):
            return str(exc.args[1]) if len(exc.args) > 1 else str(exc)
        return str(exc)

    #Function to prepare the entrance tasks and update the necessary slots for 
    # the proper functioning of the AsyncExecute
    def prepareTask(self, nextTask, *args):
        """
        Prepares the entrance tasks and updates the necessary slots for AsyncExecute.

        Args:
            nextTask (pl.DataFrame): The next set of tasks to execute.
            *args: Additional arguments (unused).
        """
        with self.lock:
            if self.working:
                start = self.tasks.height
                self.tasks = pl.concat([self.tasks, nextTask], how='vertical')
                self.queue += list(range(start, self.tasks.height))
            else:
                self._stop = False
                self.tasks = nextTask
                self.queue = list(range(nextTask.height))
            #Updating other slots
            self.total_task = self.tasks.height

    #Function to run again rows of the status table, in the same table
    def requeueTasks(self, rows, tasks=None, *args) -> list:
        """
        Queues rows of the status table to run again, in place: each row goes back to
        waiting and keeps its place in the table; the other rows keep their result.
        Rows already queued or running are skipped.

        Args:
            rows (list[int]): Rows of the status table, in the order to run them.
            tasks (pl.DataFrame): The status table, when the executor is not running. While
                it runs, the rows are of the table it is running and this is ignored.

        Returns:
            list[int]: The rows queued.
        """
        with self.lock:
            if not self.working:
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
                    {'status': self._wating, 'shape': '', 'time': '', 'resources': '', 'error': ''})
                self.queue.append(row)
                busy.add(row)
                queued.append(row)
            self.total_task = self.tasks.height
        return queued
    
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
        try:
            self.cursor.execute(query)
        except Exception as exc:
            #Handling the error
            if isinstance(exc, pyodbc.Error):
                error = exc.args[1] if len(exc.args) > 1 else str(exc)
            else:
                error = exc
            
            _state  = False
            _status = self._failed
            _error  = str(error)
        else:
            _state  = True
            _status = self._executed
            _error  = ''
        return _state, _status, _error
            
    #Running under the typology console waiting for the result to download
    def downloadFetchedResult(self, *args):
        """
        Downloads the result of a query after execution in console mode.

        Args:
            *args: Additional arguments (unused).

        Returns:
            tuple: (_state (bool), _status (str), _error (str), _data (pl.DataFrame or None))
        """
        _data = None
        columns = None
        columnNames = []
        try:
            description = self.cursor.description
            if not description:
                _state = True
                _status = self._executed
                _error = ''
                _data = None
                return _state, _status, _error, _data
            #Fetching data
            rows = self.cursor.fetchmany(int(self.fetch)+1)
        except Exception as exc:
            #Handling the error
            if isinstance(exc, pyodbc.Error):
                _error = exc.args[1] if len(exc.args) > 1 else str(exc)
            else:
                _error = exc
            
            _state = False
            _status = self._failed
            _data = None
        else:
            #Creating database. IMPORTANT, respecting original data type
            _len = len(rows)
            #Marking as fetched if applied
            if _len > self.fetch:
                rows = rows[:self.fetch]
                if not self.abandoned:
                    self.fetchedState.emit(self.tab_name, True)
            #Creating DataFrame, respecting the types of each column
            _data = rowsToFrame(description, rows)
            #Handling the NO error
            _state = True
            _status = self._executed
            _error  = ''
        return _state, _status, _error, _data
            
    #Running under the typology file waiting for the result to download    
    def downloadResult(self, query, *args):
        """
        Downloads the result of a file-type query.

        Args:
            query (str): The SQL query to execute.
            *args: Additional arguments (unused).

        Returns:
            tuple: (_state (bool), _status (str), _error (str), _data (pl.DataFrame or None))
        """
        _data = None
        try:
            #The cursor of the execution, as in the console mode: the same conversion of the
            ##rows (rowsToFrame), and the query can be stopped (killProcess)
            self.cursor.execute(query)
            description = self.cursor.description
            rows = self.cursor.fetchall() if description else []
            if description:
                _data = rowsToFrame(description, rows)
            del rows
        except Exception as exc:
            #Handling the error
            if isinstance(exc, pyodbc.Error):
                _error = exc.args[1] if len(exc.args) > 1 else str(exc)
            else:
                _error = exc
            
            _state = False
            _status = self._failed
            _data = None
        else:
            #Handling the error
            _state = True
            _status = self._executed
            _error  = ''
        return _state, _status, _error, _data
   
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
