# SPDX-License-Identifier: GPL-3.0-or-later
"""The command line of LUCK in a process of its own, on a simulated ODBC driver.

``python simulatedCommandLine.py [arguments of LUCK]`` runs the real ``Luck.main`` with
``pyodbc.connect`` and ``pyodbc.dataSources`` replaced: the data sources of ``dataSources``
are empty SQLite databases in memory. A statement that contains ``WAIT_FOR_STOP`` writes
``waiting`` to stderr and waits until it is interrupted or cancelled. No ODBC driver is used.

The process uses the user folder named by ``LOCALAPPDATA`` or ``XDG_DATA_HOME``: point them
to a temporary folder, as ``tests/conftest.py`` does.
"""
import sqlite3
import sys
import threading
from pathlib import Path

import pyodbc

srcDir = Path(__file__).resolve().parents[2] / 'src'
#The simulated data sources and their drivers; the second name is not in the usual code pages
dataSources = {'LUCK_DEMO': 'Simulated driver', 'LUCK_\u540d': 'Simulated driver'}


class SimulatedCursor:
    """The part of a pyodbc cursor that the silent mode uses, on a cursor of sqlite3."""

    def __init__(self, cursor):
        self.cursor = cursor
        self.cancelled = threading.Event()

    @property
    def description(self):
        """The columns of the result with the seven values of pyodbc, or None without rows."""
        columns = self.cursor.description
        return [(column[0], str, None, None, None, None, True) for column in columns] if columns else None

    def execute(self, query):
        """Run ``query``; its errors are those of pyodbc."""
        if 'WAIT_FOR_STOP' in query:
            print('waiting', file=sys.stderr, flush=True)
            self.cancelled.clear()
            if self.cancelled.wait(60):
                raise pyodbc.OperationalError('HY008', '[HY008] The query was cancelled')
        try:
            self.cursor.execute(query)
        except sqlite3.Error as exc:
            raise pyodbc.ProgrammingError('42000', str(exc)) from exc
        return self

    def fetchall(self):
        """Return the rows left."""
        return self.cursor.fetchall()

    def fetchmany(self, size):
        """Return up to ``size`` rows."""
        return self.cursor.fetchmany(size)

    def cancel(self):
        """Wake the statement that waits; called from another thread."""
        self.cancelled.set()

    def close(self):
        """Close the cursor."""
        self.cursor.close()


class SimulatedConnection:
    """A connection to an empty database in memory."""

    def __init__(self):
        self.database = sqlite3.connect(':memory:')

    def cursor(self):
        """Return a new cursor."""
        return SimulatedCursor(self.database.cursor())

    def close(self):
        """Close the database, which is lost."""
        self.database.close()


def connect(text, *args, **options):
    """Open a simulated data source, or fail as the ODBC manager does for an unknown name."""
    if text.removeprefix('DSN=') not in dataSources:
        raise pyodbc.InterfaceError('IM002', 'Data source name not found')
    return SimulatedConnection()


if __name__ == '__main__':
    pyodbc.connect = connect
    pyodbc.dataSources = lambda: dict(dataSources)
    sys.path.insert(0, str(srcDir))
    import Luck
    Luck.main()
