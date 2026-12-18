"""Test doubles shared by the LUCK test suite.

``MainWindow`` receives most of its methods from ``MyPackages.utils.*_methods``
(functions whose first argument is ``self``). Those functions, and the widgets
that read attributes from their parent, can be tested with a lightweight fake
object instead of building the whole application window.

All data here is synthetic. No real credentials, DSNs or databases are used.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pyodbc


def fakeI18n(*keys) -> str:
    """Stand-in for ``YamlHandler.getNested`` on the language file.

    Returns the dotted key path (for example ``'execution.status.failed'``), so
    tests can assert which text was requested without loading a language file.
    """
    return '.'.join(str(key) for key in keys)


class FakeConfig:
    """Minimal stand-in for a ``YamlHandler`` used as configuration."""

    def __init__(self, index: dict | None = None):
        self.index = dict(index or {})

    def getNested(self, *keys):
        nested = self.index
        for key in keys:
            if not isinstance(nested, dict) or key not in nested:
                return ''
            nested = nested[key]
        return nested


class FakeCursor:
    """In-memory replacement for a ``pyodbc`` cursor.

    Args:
        columns: column names reported in ``description`` (None means the
            statement returns no result set, as an INSERT or a DDL).
        rows: rows returned by ``fetchmany`` / ``fetchall``.
        executeError: exception raised by ``execute``, if any.
    """

    def __init__(self, columns=None, rows=None, executeError=None):
        self.description = [(name, None, None, None, None, None, True) for name in columns] \
            if columns is not None else None
        self.rows = list(rows or [])
        self.executeError = executeError
        self.executed = []
        self.closed = False
        self.cancelled = False

    def execute(self, query, *params):
        self.executed.append(query)
        if self.executeError is not None:
            raise self.executeError
        return self

    def fetchmany(self, size=1):
        return self.rows[:size]

    def fetchall(self):
        return list(self.rows)

    def cancel(self):
        self.cancelled = True

    def close(self):
        self.closed = True


class FakeConnection:
    """In-memory replacement for a ``pyodbc`` connection.

    ``getinfo`` reports `dbmsName` as the database product (Impala by default, the
    database LUCK reads with SHOW and DESCRIBE statements).
    """

    def __init__(self, cursor: FakeCursor | None = None, dbmsName: str = 'Impala'):
        self.fakeCursor = cursor or FakeCursor()
        self.closed = False
        self.dbmsName = dbmsName

    def getinfo(self, infoType):
        if infoType == pyodbc.SQL_DBMS_NAME:
            return self.dbmsName
        raise pyodbc.Error('HYC00', f'[HYC00] getinfo {infoType} not faked')

    def cursor(self):
        return self.fakeCursor

    def close(self):
        self.closed = True


def makeFakeQtParent(**attributes):
    """Build a fake ``MainWindow`` that is a real ``QObject``.

    Needed when the code under test passes its parent to a Qt constructor
    (for example ``QAbstractTableModel(parent)``). The caller must keep a
    reference to the returned object for as long as its children live.
    """
    from PyQt6.QtCore import QObject

    parent = QObject()
    for name, value in vars(makeFakeMain(**attributes)).items():
        setattr(parent, name, value)
    #The fake window is its own context (``appContext``), so the widgets built from the
    ##context read the attributes that a test sets on the fake
    if 'appContext' not in attributes:
        parent.appContext = parent
    return parent


def makeFakeMain(**attributes) -> SimpleNamespace:
    """Build a fake ``MainWindow`` exposing the attributes most methods read.

    Any attribute can be overridden or added through keyword arguments.
    """
    defaults = dict(
        i18nNes=fakeI18n,
        app=MagicMock(name='QApplication'),
        icon=None,
        dict_styledSheets={'QMessageBox': ''},
        tabInfo={},
        fetch=100,
        conn=None,
        log_file=None,
        cfg_app=FakeConfig(),
        cfg_session=FakeConfig(),
        parenthesisInFlight=None,
        pendingParentheses={},
        exportWorkers=set(),
        historyRows=100,
    )
    defaults.update(attributes)
    fake = SimpleNamespace(**defaults)
    #The fake window is its own context (``appContext``), as in makeFakeQtParent
    if 'appContext' not in attributes:
        fake.appContext = fake
    return fake

exportFunctions = ('toFile', 'toFile_save', 'toFile_excelError', 'toFile_defaultSave', 'finishExport')


def bindExportFunctions(fake):
    """Bind the export functions of ``execute_methods`` to a fake window.

    ``startExport`` writes in a worker thread in LUCK; here it writes at once, in the calling
    thread, so that a test can read the file right after the call. The worker itself is
    tested in ``tests/gui/test_asyncExport.py``.
    """
    from types import MethodType
    from MyPackages.ResultExport import exportResult
    from MyPackages.utils import execute_methods
    for name in exportFunctions:
        setattr(fake, name, MethodType(getattr(execute_methods, name), fake))

    def startExport(data, plan):
        fake.app.setOverrideCursor(None)
        fake.finishExport(exportResult(data, plan, execute_methods.openExportedFile))
    fake.startExport = startExport
    return fake
