# SPDX-License-Identifier: GPL-3.0-or-later
"""
Worker for the quick metadata queries of the interface (``DESCRIBE``, ``SHOW TABLES``),
with a connection of its own in its own thread.
"""
#Importing native packages
import logging
import threading
import pyodbc
from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot
from MyPackages.ConnectionOptions import openConnection
from MyPackages.core.metadataCatalog import describeTable, readDescription, readTables
from MyPackages.core.queryPlan import readPlan

#=============================================================
### Metadata queries in a second thread
#=============================================================
class AsyncMetadata(QObject):
    """
    Worker for the quick metadata queries of the interface: DESCRIBE of a table
    (tree and assistants) and SHOW TABLES of a database (tree).

    It lives in its own QThread (moveToThread) and uses connections of its own, so the
    interface never waits for the server and the connections of the query execution are
    never touched; it also works while a query is running. It runs one request at a time,
    whatever its DSN, and keeps one idle connection per DSN it was asked about, so that
    alternating between the DSNs of the tabs does not reconnect each time.

    Connection life cycle (per DSN):
        - Opened when LUCK connects to the DSN of the tab shown (openConnection), or by the
          first request of that DSN.
        - Closed after `idleSeconds` without use, and reopened by the next request.
        - Closed when no tab uses its DSN any more (keepConnections), and after a failed
          request of that DSN.
        - Closed when LUCK exits: the window drops the requests still queued (stopRequests)
          and asks the worker to close them and stop its thread (shutdown), waiting with a
          time limit; a statement already running on the server is not waited for.

    Signals:
        finished (int, str, object, object, str): Emitted for every request with the
            request id, the kind, the payload, the result (a DataFrame for 'describe' and
            'treeColumns', a list of names for 'tables' and 'treeTables', a
            ``core.queryPlan.QueryPlan`` for 'plan', None on failure) and the error ('' if
            none).

    Kinds:
        'describe' and 'tables' run `query` as it is, except the DESCRIBE of a table in a
        database that does not have it (``readDescription``). 'treeTables' (payload: a database or
        schema) and 'treeColumns' (payload: (database or schema, table)) are the requests of
        the schema tree: SHOW TABLES IN and DESCRIBE in Impala and Hive, the ODBC catalog in
        any other database (core.metadataCatalog); their `query` is not used. 'plan'
        (payload: the query and its parameters) reads the execution plan of the query with the EXPLAIN of the
        database (core.queryPlan), which does not run it.

    Methods:
        openConnection(self, dsn): Opens the connection to `dsn` if it is not open.
        runRequest(self, requestId, kind, dsn, query, payload): Runs one request.
        closeConnection(self, dsn=None): Closes the connection of `dsn`, or all of them.
        keepConnections(self, dsns): Closes the connections of the DSNs not in `dsns`.
        stopRequests(self): Drops the requests still queued; called from the interface thread.
        shutdown(self): Closes the connection and stops the thread of the worker.
    """

    finished = pyqtSignal(int, str, object, object, str)

    def __init__(self, idleSeconds: float = 300):
        """
        Initializes the AsyncMetadata worker.

        Args:
            idleSeconds (float): Seconds without use before the connection is closed (5 minutes).
        """
        super().__init__()
        self.idleSeconds = idleSeconds
        #Open connection of each DSN, and the countdown that closes it when unused
        self.connections = {}
        self.idleTimers = {}
        #DSN of the latest request
        self.dsn = None
        #Login timeout in seconds (0 = no limit), set by the window
        self.loginTimeout = 0
        #Set by the interface thread when LUCK closes: the requests still queued are dropped
        self.stopping = threading.Event()

    #Function to open the connection (or keep the open one)
    @pyqtSlot(str)
    def openConnection(self, dsn: str, *args):
        """
        Opens the connection to `dsn`, keeping the ones of the other DSNs.
        A failure is only logged: the next request tries again.

        Args:
            dsn (str): Data Source Name of the session.
        """
        try:
            self.ensureConnection(dsn)
        except Exception as e:
            logging.warning(f'Unable to open the metadata connection: {type(e).__name__}: {e}')

    #Function to run one metadata request
    @pyqtSlot(int, str, str, str, object)
    def runRequest(self, requestId: int, kind: str, dsn: str, query: str, payload, *args):
        """
        Runs one metadata request and emits its result.

        Args:
            requestId (int): Identifier given by the interface.
            kind (str): 'describe' or 'treeColumns' (return a DataFrame), 'tables' or
                'treeTables' (return the names), 'plan' (returns a QueryPlan).
            dsn (str): Data Source Name of the session.
            query (str): Query to run ('describe' and 'tables').
            payload (object): Data of the interface, returned unchanged; the database or
                schema for 'treeTables', (database or schema, table) for 'treeColumns', and
                (query, values of its parameters) for 'plan'.

        Emits:
            finished (int, str, object, object, str): The result or the error; nothing for
            a request dropped because LUCK closes (stopRequests).
        """
        if self.stopping.is_set():
            logging.debug(f'Metadata request dropped while LUCK closes ({kind})')
            return
        result, error = None, ''
        try:
            conn = self.ensureConnection(dsn)
            if kind == 'describe':
                result = readDescription(conn, query)
            elif kind == 'tables':
                cursor = conn.cursor()
                cursor.execute(query)
                result = [row[0] for row in cursor.fetchall()]
            elif kind == 'treeTables':
                result = readTables(conn, payload)
            elif kind == 'treeColumns':
                result = describeTable(conn, *payload)
            elif kind == 'plan':
                result = readPlan(conn, *payload)
            else:
                raise ValueError(f'Unknown metadata request: {kind}')
        except Exception as e:
            error = str(e.args[1]) if isinstance(e, pyodbc.Error) and len(e.args) > 1 else str(e)
            logging.warning(f'Metadata request failed ({kind}): {type(e).__name__}: {e}')
            #The connection may be broken: the next request of its DSN opens a new one
            self.closeConnection(dsn)
        self.finished.emit(requestId, kind, payload, result, error)

    #Connection of the latest request
    @property
    def conn(self):
        """The open connection of the DSN of the latest request, or None."""
        return self.connections.get(self.dsn)

    #Function to make sure the connection to the DSN is open
    def ensureConnection(self, dsn: str, *args):
        """
        Returns the open connection to `dsn`, opening it if needed, and restarts its
        idle countdown. Runs in the thread of the worker.

        Args:
            dsn (str): Data Source Name of the request.

        Returns:
            pyodbc.Connection: The connection of this worker to `dsn`.
        """
        conn = self.connections.get(dsn)
        if conn is None:
            conn = openConnection(f'DSN={dsn}', self.loginTimeout)
            self.connections[dsn] = conn
        self.dsn = dsn
        self.restartIdleTimer(dsn)
        return conn

    #Function to restart the countdown that closes an unused connection
    def restartIdleTimer(self, dsn=None, *args):
        """
        Starts (or restarts) the idle countdown of the connection of `dsn`. Created here, in
        the thread of the worker.
        """
        timer = self.idleTimers.get(dsn)
        if timer is None:
            timer = self.idleTimers[dsn] = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self.closeConnection(dsn))
        timer.start(int(self.idleSeconds * 1000))

    #Function to close a connection
    def closeConnection(self, dsn=None, *args):
        """
        Closes the connection of `dsn`, or every connection when it is None. A failure to
        close is only logged.

        Args:
            dsn (str | None): The DSN whose connection is closed; None for all of them.
        """
        dsns = list(self.connections) if dsn is None else [dsn]
        for name in dsns:
            timer = self.idleTimers.get(name)
            if timer is not None:
                timer.stop()
            conn = self.connections.pop(name, None)
            if conn is None:
                continue
            try:
                conn.close()
            except Exception as e:
                logging.warning(f'Unable to close the metadata connection: {type(e).__name__}: {e}')

    #Function to close the connections of the DSNs that are no longer used
    @pyqtSlot(object)
    def keepConnections(self, dsns, *args):
        """
        Closes the connections of the DSNs that are not in `dsns`: no tab uses them any more.

        Args:
            dsns (Iterable[str]): The DSNs in use.
        """
        for dsn in [name for name in self.connections if name not in set(dsns)]:
            self.closeConnection(dsn)

    #Function to drop the requests still queued when LUCK closes
    def stopRequests(self, *args):
        """
        Drops the requests still queued: ``runRequest`` returns without running them. Called
        from the interface thread when LUCK closes; a request already running ends normally.
        """
        self.stopping.set()

    #Function to close the connection and stop the thread of the worker
    @pyqtSlot()
    def shutdown(self, *args):
        """
        Closes every connection and stops the thread of the worker. Queued after
        ``stopRequests`` when LUCK closes, so it runs after the dropped requests, in the
        thread of the worker, where the connection was opened.
        """
        self.closeConnection()
        self.thread().quit()
