"""
Worker that reads the databases and tables of the data source for the tree of the
Ecosystem tab, in its own thread.
"""
#Importing native packages
import logging
from datetime import datetime
import pyodbc
from PyQt6.QtCore import QThread, pyqtSignal
from MyPackages.ConnectionOptions import openConnection

#=============================================================
### Creating an update for Ecosystem Tree Tree
#=============================================================
class AsyncTree(QThread):
    """
    Asynchronous worker for updating and retrieving the ecosystem tree structure from a database.

    Inherits from:
        QThread

    Signals:
        asynTreeFinished (object): Emitted when the tree retrieval is finished, passing the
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
        downloadTree(self, cursor): Retrieves the tree structure with the given cursor and emits it.
    """
    #object, not dict: None reports a failure
    asynTreeFinished = pyqtSignal(object)

    def __init__(self, parent):
        """
        Initializes the AsyncTree worker.

        Args:
            parent (QObject): The parent QObject.
        """
        super().__init__()
        self.parent = parent

    def run(self, *args):
        """
        Executes the process to retrieve the ecosystem tree structure from the database.

        Args:
            *args: Additional arguments (unused).

        Emits:
            asynTreeFinished (object): The local tree when the retrieval is complete, or
                None when the connection failed or the databases could not be listed. This
                thread never touches widgets: endAsynTree shows the status on the interface
                thread.
        """
        dsn = self.parent.cfg_session.index.get('prede_dsn')
        conn = None
        try:
            #Own connection of this thread, never the shared parent.conn
            conn = openConnection(f'DSN={dsn}', getattr(self.parent, 'loginTimeout', 0))
            self.downloadTree(conn.cursor())
        except Exception as e:
            logging.warning(f'Unable to download the database tree: {type(e).__name__}: {e}')
            self.asynTreeFinished.emit(None)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception as e:
                    logging.warning(f'Unable to close the tree connection: {type(e).__name__}: {e}')

    def downloadTree(self, cursor, *args):
        """
        Retrieves the databases, their tables and their statistics with `cursor`.

        Args:
            cursor: Cursor of the connection of this thread.
            *args: Additional arguments (unused).

        Raises:
            Exception: When the databases cannot be listed (handled by run).

        Emits:
            asynTreeFinished (object): The local tree when the retrieval is complete.
        """
        #Downloading the databases
        cursor.execute('SHOW DATABASES;')
        databases = [row[0] for row in cursor.fetchall()]

        #Creating objects to save locally
        tree = {}
        expanded_tree = {}

        #Downloading tables per database
        for database in databases:
            try:
                cursor.execute(f'SHOW TABLES IN {database};')
                tables = [row[0] for row in cursor.fetchall()]
            except Exception as e:
                #The database is left out of the tree; the reason is logged
                logging.warning(f'Unable to list the tables of the database {database}: {type(e).__name__}: {e}')
                tables = []
            else:
                tree[database] = tables

        #Downloading statistics by table
        for database, tables in tree.items():
            if not tables:
                continue
            for table in tables:
                try:
                    result = None
                    if result:
                        rows = result[0][1]  #Rows
                        size = result[0][2]  #Size
                    else:
                        rows, size = None, None
                except Exception as e:
                    rows, size = None, None
                finally:
                    if database not in expanded_tree:
                        expanded_tree[database] = {}
                    expanded_tree[database][table] = [rows, size]

        #Save the tree locally
        now = datetime.now().date()
        localTree = {
            'date': now.strftime('%Y-%m-%d'),
            'tree': expanded_tree,
        }
        #Emitting
        self.asynTreeFinished.emit(localTree)

