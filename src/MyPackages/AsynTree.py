#Importing native packages
import logging
from datetime import datetime
from PyQt6.QtCore import QThread, pyqtSignal

#=============================================================
### Creating an update for Ecosystem Tree Tree
#=============================================================
class AsynTree(QThread):
    """
    Asynchronous worker for updating and retrieving the ecosystem tree structure from a database.

    Inherits from:
        QThread

    Signals:
        asynTreeFinished (object): Emitted when the tree retrieval is finished, passing the
            local tree dictionary, or None when the databases could not be listed.

    Attributes:
        parent (QObject): Parent object.

    Methods:
        __init__(self, parent): Initializes the AsynTree worker.
        run(self, *args): Executes the process to retrieve the tree structure and emits the result.
    """
    #object, not dict: None reports a failure (LUCK-013)
    asynTreeFinished = pyqtSignal(object)

    def __init__(self, parent):
        """
        Initializes the AsynTree worker.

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
                None when the databases could not be listed. This thread never touches
                widgets: endAsynTree shows the status on the interface thread (LUCK-013).
        """
        #Creating cursor and downloading the databases
        try:
            cursor = self.parent.conn.cursor()
            cursor.execute('SHOW DATABASES;')
            databases = [row[0] for row in cursor.fetchall()]
        except Exception as e:
            logging.warning(f'Unable to download the database tree: {type(e).__name__}: {e}')
            self.asynTreeFinished.emit(None)
            return

        #Creating objects to save locally
        tree = {}
        expanded_tree = {}

        #Downloading tables per database
        for database in databases:
            try:
                cursor.execute(f'SHOW TABLES IN {database};')
                tables = [row[0] for row in cursor.fetchall()]
            except Exception as e:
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

