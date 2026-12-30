# SPDX-License-Identifier: GPL-3.0-or-later
"""
Worker that reads the databases and tables of the data source for the tree of the
Ecosystem tab, in its own thread: with SHOW statements in Impala and Hive, with the
ODBC catalog in any other database (``core.metadataCatalog``).
"""
#Importing native packages
import logging
from datetime import datetime
from PyQt6.QtCore import QThread, pyqtSignal
from MyPackages.ConnectionOptions import openConnection
from MyPackages.core.metadataCatalog import readTree

#=============================================================
### Creating an update for Ecosystem Tree Tree
#=============================================================
class AsyncTree(QThread):
    """
    Asynchronous worker for updating and retrieving the ecosystem tree structure from a database.

    Inherits from:
        QThread

    Signals:
        asyncTreeFinished (object): Emitted when the tree retrieval is finished, passing the
            local tree dictionary, or None when the databases could not be listed.

    Attributes:
        parent (QObject): Parent object.

    Connection:
        The tree uses its own short-lived connection to the DSN of the session, opened
        and closed in this thread. The shared parent.conn belongs to the query execution
        (AsyncExecute) and to the interface thread, which take turns through
        parent.cursorIsWorking; a pyodbc connection must not be used by two threads at
        the same time.

    Methods:
        __init__(self, parent): Initializes the AsyncTree worker.
        run(self, *args): Opens the connection, retrieves the tree structure and emits the result.
        downloadTree(self, conn): Retrieves the tree structure with the given connection and emits it.
    """
    #object, not dict: None reports a failure
    asyncTreeFinished = pyqtSignal(object)

    def __init__(self, parent):
        """
        Initializes the AsyncTree worker.

        Args:
            parent (QObject): The parent QObject.
        """
        super().__init__()
        self.parent = parent
        #The DSN whose tree is read, set by the window before each start
        self.treeDsn = None

    def run(self, *args):
        """
        Executes the process to retrieve the ecosystem tree structure from the database.

        Args:
            *args: Additional arguments (unused).

        Emits:
            asyncTreeFinished (object): The local tree when the retrieval is complete, or
                None when the connection failed or the databases could not be listed. This
                thread never touches widgets: endAsyncTree shows the status on the interface
                thread.
        """
        #The DSN given by the window when it started the reading; the default DSN without one
        dsn = self.treeDsn or self.parent.cfg_session.index.get('prede_dsn')
        conn = None
        try:
            #Own connection of this thread, never the shared parent.conn
            conn = openConnection(f'DSN={dsn}', getattr(self.parent, 'loginTimeout', 0))
            self.downloadTree(conn)
        except Exception as e:
            logging.warning(f'Unable to download the database tree: {type(e).__name__}: {e}')
            self.asyncTreeFinished.emit(None)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception as e:
                    logging.warning(f'Unable to close the tree connection: {type(e).__name__}: {e}')

    def downloadTree(self, conn, *args):
        """
        Retrieves the databases (or schemas) and their tables with `conn`.

        Args:
            conn: Connection of this thread.
            *args: Additional arguments (unused).

        Raises:
            Exception: When the databases cannot be listed (handled by run).

        Emits:
            asyncTreeFinished (object): The local tree when the retrieval is complete.
        """
        tree = readTree(conn)
        #The statistics of each table (rows, size) are not read
        expanded_tree = {database: {table: [None, None] for table in tables}
                         for database, tables in tree.items() if tables}

        #Save the tree locally
        now = datetime.now().date()
        localTree = {
            'date': now.strftime('%Y-%m-%d'),
            'tree': expanded_tree,
        }
        #Emitting
        self.asyncTreeFinished.emit(localTree)
