"""
Worker for the quick metadata queries of the interface (``DESCRIBE``, ``SHOW TABLES``),
with a connection of its own in its own thread.
"""
#Importing native packages
import logging
import pyodbc
import polars as pl
from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot
from MyPackages.ConnectionOptions import openConnection
from MyPackages.core.metadataCatalog import describeTable, readTables
from MyPackages.core.queryPlan import readPlan

#=============================================================
### Metadata queries in a second thread
#=============================================================
class AsyncMetadata(QObject):
    """
    Worker for the quick metadata queries of the interface: DESCRIBE of a table
    (tree and assistants) and SHOW TABLES of a database (tree).

    It lives in its own QThread (moveToThread) and uses its own connection, so the
    interface never waits for the server and the shared connection of the query
    execution is never touched; it also works while a query is running.

    Connection life cycle:
        - Opened when LUCK connects to the DSN of the session (openConnection).
        - Closed after `idleSeconds` without use, and reopened by the next request.
        - Reopened with the new DSN when the DSN changes, and after a failed request.
        - Closed when LUCK exits (closeConnection, once the thread has stopped).

    Signals:
        finished (int, str, object, object, str): Emitted for every request with the
            request id, the kind, the payload, the result (a DataFrame for 'describe' and
            'treeColumns', a list of names for 'tables' and 'treeTables', a
            ``core.queryPlan.QueryPlan`` for 'plan', None on failure) and the error ('' if
            none).

    Kinds:
        'describe' and 'tables' run `query` as it is. 'treeTables' (payload: a database or
        schema) and 'treeColumns' (payload: (database or schema, table)) are the requests of
        the schema tree: SHOW TABLES IN and DESCRIBE in Impala and Hive, the ODBC catalog in
        any other database (core.metadataCatalog); their `query` is not used. 'plan'
        (payload: the query) reads the execution plan of the query with the EXPLAIN of the
        database (core.queryPlan), which does not run it.

    Methods:
        openConnection(self, dsn): Opens the connection to `dsn` if it is not open.
        runRequest(self, requestId, kind, dsn, query, payload): Runs one request.
        closeConnection(self): Closes the connection, if open.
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
        self.conn = None
        self.dsn = None
        self.idleTimer = None
        #Login timeout in seconds (0 = no limit), set by the window
        self.loginTimeout = 0

    #Function to open the connection (or keep the open one)
    @pyqtSlot(str)
    def openConnection(self, dsn: str, *args):
        """
        Opens the connection to `dsn`, closing a connection to another DSN first.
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
                the query for 'plan'.

        Emits:
            finished (int, str, object, object, str): The result or the error.
        """
        result, error = None, ''
        try:
            conn = self.ensureConnection(dsn)
            if kind == 'describe':
                result = pl.read_database(query, conn)
            elif kind == 'tables':
                cursor = conn.cursor()
                cursor.execute(query)
                result = [row[0] for row in cursor.fetchall()]
            elif kind == 'treeTables':
                result = readTables(conn, payload)
            elif kind == 'treeColumns':
                result = describeTable(conn, *payload)
            elif kind == 'plan':
                result = readPlan(conn, payload)
            else:
                raise ValueError(f'Unknown metadata request: {kind}')
        except Exception as e:
            error = str(e.args[1]) if isinstance(e, pyodbc.Error) and len(e.args) > 1 else str(e)
            logging.warning(f'Metadata request failed ({kind}): {type(e).__name__}: {e}')
            #The connection may be broken: the next request opens a new one
            self.closeConnection()
        self.finished.emit(requestId, kind, payload, result, error)

    #Function to make sure the connection to the DSN is open
    def ensureConnection(self, dsn: str, *args):
        """
        Returns the open connection to `dsn`, opening it if needed, and restarts the
        idle countdown. Runs in the thread of the worker.

        Args:
            dsn (str): Data Source Name of the session.

        Returns:
            pyodbc.Connection: The connection of this worker.
        """
        if self.conn is not None and self.dsn != dsn:
            self.closeConnection()
        if self.conn is None:
            self.conn = openConnection(f'DSN={dsn}', self.loginTimeout)
            self.dsn = dsn
        self.restartIdleTimer()
        return self.conn

    #Function to restart the countdown that closes an unused connection
    def restartIdleTimer(self, *args):
        """Starts (or restarts) the idle countdown. Created here, in the thread of the worker."""
        if self.idleTimer is None:
            self.idleTimer = QTimer(self)
            self.idleTimer.setSingleShot(True)
            self.idleTimer.timeout.connect(self.closeConnection)
        self.idleTimer.start(int(self.idleSeconds * 1000))

    #Function to close the connection
    @pyqtSlot()
    def closeConnection(self, *args):
        """Closes the connection, if open. A failure to close is only logged."""
        if self.idleTimer is not None:
            self.idleTimer.stop()
        if self.conn is None:
            return
        conn, self.conn, self.dsn = self.conn, None, None
        try:
            conn.close()
        except Exception as e:
            logging.warning(f'Unable to close the metadata connection: {type(e).__name__}: {e}')
