# SPDX-License-Identifier: GPL-3.0-or-later
"""
Worker that opens the ODBC connection to a DSN in its own thread, so the interface does
not wait for the database.
"""
import pyodbc
import logging
from PyQt6.QtCore import QThread, pyqtSignal
from MyPackages.ConnectionOptions import openConnection

#=============================================================
### Creating a connection manager (Execution in second thread)
#=============================================================
#Try to open the connection (only validation)  
class AsyncConnectionManager(QThread):
    """
    Manages asynchronous database connection attempts in a separate thread.

    Inherits From:
        QThread

    Signals:
        conManFinished (object, object): Emitted when the connection attempt finishes, with the connection object (None on failure) and the DSN that was tried.
        conManWorking (): Emitted when the connection attempt starts.
        conManError (str): Emitted before conManFinished when the connection fails, with the entry for the recorded log. The interface thread writes it.

    Attributes:
        parent (QObject): The parent object, expected to have a `cfg_session` attribute.

    Methods:
        __init__(self, parent):
            Initializes the AsyncConnectionManager with the given parent.

        run(self, *args):
            Attempts to connect to the database using the DSN from the parent configuration.
            Emits signals to indicate progress and result.

        dsn_exists(self, dsn: str) -> bool:
            Checks if the given DSN exists in the system.
    """

    conManFinished = pyqtSignal(object, object)
    conManWorking = pyqtSignal()
    conManError = pyqtSignal(str)

    def __init__(self, parent):
        """
        Initializes the AsyncConnectionManager.

        Args:
            parent (QObject): The parent object, expected to have a `cfg_session` attribute.
        """
        super().__init__()
        self.parent = parent
        #The DSN to connect, set by the window before each start; the default DSN of the
        ##session settings when None
        self.targetDsn = None

    def run(self, *args):
        """
        Attempts to establish a database connection to ``targetDsn``, or to the default DSN of the
        parent configuration when it is None.

        Emits:
            conManWorking: When the connection attempt starts.
            conManError: With the log entry, when the connection fails.
            conManFinished: With the connection object on success, or None on failure, and the DSN tried (it may have been changed while the attempt was running).

        Args:
            *args: Additional arguments (unused).
        """
        dsn = self.targetDsn if self.targetDsn is not None else self.parent.cfg_session.index.get('prede_dsn')
        self.conManWorking.emit()

        #Early Exit if the DSN does not exist
        if not self.dsn_exists(dsn):
            self.conManFinished.emit(None, dsn)
            return

        #Try to open connection directly in this thread
        try:
            conn = openConnection(f'DSN={dsn}', getattr(self.parent, 'loginTimeout', 0))
        except Exception as e:
            #Failure when connecting
            logging.error(f'Error in connection: {e}')
            #The recorded log is written only on the interface thread (reportLog), and only
            ##while it is being recorded: the file copied when LUCK started was always None,
            ##and writing it here would race with the interface thread.
            ##Same shape as the other entries: a leading line break and no trailing one
            self.conManError.emit(f'\n[DSN]: Error in connection: {e}')
            self.conManFinished.emit(None, dsn)
        else:
            #Success: return connection
            self.conManFinished.emit(conn, dsn)

    def dsn_exists(self, dsn: str) -> bool:
        """
        Checks if the given DSN exists in the system.

        Args:
            dsn (str): The Data Source Name to check.

        Returns:
            bool: True if the DSN exists, False otherwise.
        """
        return dsn in pyodbc.dataSources()