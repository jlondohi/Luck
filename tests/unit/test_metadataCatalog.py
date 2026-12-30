# SPDX-License-Identifier: GPL-3.0-or-later
"""The schema tree reads Impala and Hive with SHOW statements and other databases with ODBC.

A fake connection answers ``getinfo``, the SHOW statements and the ODBC catalog functions
(``tables`` and ``columns``), so no database is needed.
"""
import logging
from types import SimpleNamespace

import polars as pl
import pyodbc
import pytest

from MyPackages.core import metadataCatalog as catalog


def tableRow(name, schema=None, catalogName=None, tableType='TABLE'):
    return SimpleNamespace(table_cat=catalogName, table_schem=schema, table_name=name, table_type=tableType)


def columnRow(table, name, typeName, position, schema=None, catalogName=None, remarks=None):
    return SimpleNamespace(table_cat=catalogName, table_schem=schema, table_name=table, column_name=name,
                           type_name=typeName, ordinal_position=position, remarks=remarks)


class CatalogCursor:
    """A cursor with the SHOW statements and the ODBC catalog functions of pyodbc."""

    def __init__(self, owner):
        self.owner = owner
        self.rows = []

    def execute(self, query, *params):
        self.owner.executed.append(query)
        if query in self.owner.failing:
            raise pyodbc.Error('HY000', '[HY000] simulated failure')
        if query == 'SHOW DATABASES;':
            self.rows = [(name,) for name in self.owner.databases]
        else:
            database = query.removeprefix('SHOW TABLES IN ').removesuffix(';')
            self.rows = [(name,) for name in self.owner.databases[database]]
        return self

    def tables(self, **filters):
        self.owner.catalogCalls.append(('tables', filters))
        self.rows = list(self.owner.tableRows)
        return self

    def columns(self, table=None, **filters):
        self.owner.catalogCalls.append(('columns', table, filters))
        if tuple(filters) in self.owner.rejected:
            raise pyodbc.Error('HYC00', '[HYC00] optional feature not implemented')
        #A driver may ignore the filters: the fake returns every column of the name pattern
        self.rows = [row for row in self.owner.columnRows
                     if pattern(table, row.table_name) and all(
                         getattr(row, {'schema': 'table_schem', 'catalog': 'table_cat'}[key]) == value
                         for key, value in filters.items() if self.owner.honorsFilters)]
        return self

    def fetchall(self):
        return list(self.rows)


def pattern(search: str, name: str) -> bool:
    """The search patterns of ODBC: '_' matches any one character."""
    return len(search) == len(name) and all(s == '_' or s == n for s, n in zip(search, name))


class CatalogConnection:
    def __init__(self, dbms, databases=None, tableRows=(), columnRows=(), failing=(),
                 honorsFilters=True, rejected=()):
        self.dbms = dbms
        self.databases = databases or {}
        self.tableRows = list(tableRows)
        self.columnRows = list(columnRows)
        self.failing = set(failing)
        self.honorsFilters = honorsFilters
        self.rejected = set(rejected)
        self.executed = []
        self.catalogCalls = []

    def getinfo(self, infoType):
        assert infoType == pyodbc.SQL_DBMS_NAME
        if isinstance(self.dbms, Exception):
            raise self.dbms
        return self.dbms

    def cursor(self):
        return CatalogCursor(self)


@pytest.mark.parametrize('name, expected', [
    ('Impala', True), ('Apache Hive', True), ('HIVE', True), ('SQLite', False),
    ('Microsoft SQL Server', False), ('PostgreSQL', False), ('', False), (None, False)])
def testOnlyImpalaAndHiveUseShowStatements(name, expected):
    assert catalog.usesShowStatements(name) is expected


def testADriverWithoutTheDbmsNameIsReadWithTheCatalog(caplog):
    conn = CatalogConnection(pyodbc.Error('HYC00', 'not supported'), tableRows=[tableRow('dogs')])

    with caplog.at_level(logging.WARNING):
        assert catalog.dbmsName(conn) == ''
        assert catalog.readTree(conn) == {'main': ['dogs']}
    assert 'does not report the DBMS name' in caplog.text
    assert conn.executed == []


def testImpalaIsReadWithShowStatementsAsBefore():
    conn = CatalogConnection('Impala', databases={'default': ['b', 'a'], 'sales': []})

    assert catalog.readTree(conn) == {'default': ['b', 'a'], 'sales': []}
    assert conn.executed == ['SHOW DATABASES;', 'SHOW TABLES IN default;', 'SHOW TABLES IN sales;']
    assert conn.catalogCalls == []


def testAnImpalaDatabaseWhoseTablesFailIsLeftOut(caplog):
    conn = CatalogConnection('Impala', databases={'ok': ['t'], 'denied': ['x']},
                             failing={'SHOW TABLES IN denied;'})

    with caplog.at_level(logging.WARNING):
        assert catalog.readTree(conn) == {'ok': ['t']}
    assert 'Unable to list the tables of the database denied' in caplog.text


def testOtherDatabasesAreGroupedBySchemaWithTablesAndViews():
    conn = CatalogConnection('Microsoft SQL Server', tableRows=[
        tableRow('orders', 'sales', 'shop'), tableRow('customers', 'sales', 'shop'),
        tableRow('v_totals', 'sales', 'shop', 'VIEW'), tableRow('sysobjects', 'sys', 'shop', 'SYSTEM TABLE'),
        tableRow('dogs', 'dbo', 'shop'), tableRow('tmp', 'dbo', 'shop', 'GLOBAL TEMPORARY')])

    assert catalog.readTree(conn) == {'dbo': ['dogs'], 'sales': ['customers', 'orders', 'v_totals']}
    assert conn.executed == []


def testWithoutSchemasTheCatalogOrMainIsTheFirstLevel():
    conn = CatalogConnection('ACCESS', tableRows=[
        tableRow('a', catalogName='C:/data/file.accdb'), tableRow('b'), tableRow('c', catalogName='sales')])

    assert catalog.readTree(conn) == {'file.accdb': ['a'], 'main': ['b'], 'sales': ['c']}


#Files read as databases (Access, Excel)
#---------------------------------------
excelPath = 'C:\\Users\\JS-TOR~1\\AppData\\Local\\Temp\\luck211\\sample.xlsx'


@pytest.mark.parametrize('schema, catalogName, container', [
    (None, 'C:\\data\\sample.mdb', 'sample.mdb'),
    (None, '/home/me/data/Book.XLSX', 'Book.XLSX'),
    (None, 'C:\\data\\notes', 'C:\\data\\notes'),
    (None, 'sample.mdb', 'sample.mdb'),
    ('dbo', 'C:\\data\\sample.mdb', 'dbo'),
    (None, None, 'main'),
])
def testTheFileNameIsTheFirstLevelOfAFileSource(schema, catalogName, container):
    assert catalog.containerOf(schema, catalogName) == container


@pytest.mark.parametrize('container, table, name', [
    ('sample.mdb', 'dogs', 'dogs'),
    ('sample.mdb', 'my owners', '[my owners]'),
    ('sample.xlsx', 'dogs$', '[dogs$]'),
    ('sample.xlsx', "'my owners$'", '[my owners$]'),
    ('sample.xlsx', 'a]b$', '[a]]b$]'),
    ('public', 'perros', 'public.perros'),
    ('default', 'luck_dogs', 'default.luck_dogs'),
    ('main', 'dogs', 'main.dogs'),
])
def testATableOfAFileIsWrittenWithoutTheFile(container, table, name):
    assert catalog.qualifiedName(container, table) == name


def testTheSheetsOfExcelAreListed():
    conn = CatalogConnection('EXCEL', tableRows=[
        tableRow('dogs$', catalogName=excelPath, tableType='SYSTEM TABLE'),
        tableRow("'my owners$'", catalogName=excelPath),
        tableRow('Print_Area', catalogName=excelPath, tableType='SYSTEM TABLE')])

    assert catalog.readTree(conn) == {'sample.xlsx': ["'my owners$'", 'dogs$']}
    assert catalog.readTables(conn, 'sample.xlsx') == ["'my owners$'", 'dogs$']


@pytest.mark.parametrize('dbms', ['Oracle', 'Microsoft SQL Server', 'ACCESS'])
def testTheSystemTablesOfOtherDatabasesAreLeftOut(dbms):
    conn = CatalogConnection(dbms, tableRows=[tableRow('OBJ$', 'SYS', tableType='SYSTEM TABLE'),
                                              tableRow('MSysObjects', catalogName='C:/a.mdb', tableType='SYSTEM TABLE'),
                                              tableRow('t', 'app')])

    assert catalog.readTree(conn) == {'app': ['t']}


def testTheColumnsOfATableOfAFile():
    conn = CatalogConnection('ACCESS', tableRows=[tableRow('dogs', catalogName='C:/data/sample.mdb')],
                             columnRows=[columnRow('dogs', 'name', 'VARCHAR', 2, catalogName='C:/data/sample.mdb'),
                                         columnRow('dogs', 'id', 'INTEGER', 1, catalogName='C:/data/sample.mdb'),
                                         columnRow('dogs', 'x', 'INTEGER', 1, catalogName='C:/data/other.mdb')])

    described = catalog.describeTable(conn, 'sample.mdb', 'dogs')

    assert described['name'].to_list() == ['id', 'name']


def testTheTablesOfOneSchema():
    impala = CatalogConnection('Impala', databases={'default': ['t1']})
    other = CatalogConnection('PostgreSQL', tableRows=[tableRow('t1', 'public'), tableRow('t2', 'audit')])

    assert catalog.readTables(impala, 'default') == ['t1']
    assert impala.executed == ['SHOW TABLES IN default;']
    assert catalog.readTables(other, 'public') == ['t1']
    assert catalog.readTables(other, 'missing') == []


def testImpalaIsDescribedWithDescribe(monkeypatch):
    queries = []
    monkeypatch.setattr(catalog.pl, 'read_database', lambda query, conn: queries.append(query) or 'frame')

    assert catalog.describeTable(CatalogConnection('Impala'), 'default', 'dogs') == 'frame'
    assert queries == ['describe default.dogs;']


def testOtherDatabasesAreDescribedWithTheCatalogInColumnOrder():
    conn = CatalogConnection('PostgreSQL', columnRows=[
        columnRow('dogs', 'name', 'text', 2, 'public', remarks='The name'),
        columnRow('dogs', 'id', 'int4', 1, 'public'),
        columnRow('dogs', 'other', 'text', 1, 'audit')])

    frame = catalog.describeTable(conn, 'public', 'dogs')

    assert frame.columns == list(catalog.describeColumns)
    assert frame.rows() == [('id', 'int4', None), ('name', 'text', 'The name')]


def testColumnsOfASchemalessDatabaseAndOfAPatternName():
    conn = CatalogConnection('SQLite', columnRows=[
        columnRow('a_b', 'x', 'INTEGER', 1), columnRow('aXb', 'y', 'TEXT', 1)])

    frame = catalog.describeTable(conn, catalog.defaultContainer, 'a_b')

    assert frame['name'].to_list() == ['x']
    assert [call[2] for call in conn.catalogCalls] == [{'schema': 'main'}, {'catalog': 'main'}, {}]


def testADriverThatIgnoresOrRejectsTheFiltersIsCheckedByName():
    conn = CatalogConnection('Other', honorsFilters=False, rejected={('catalog',)}, columnRows=[
        columnRow('t', 'a', 'int', 1, 's1'), columnRow('t', 'b', 'int', 1, 's2')])

    assert catalog.describeTable(conn, 's2', 't')['name'].to_list() == ['b']
    rejecting = CatalogConnection('Other', rejected={('catalog',)}, columnRows=[
        columnRow('t', 'c', 'int', 1, catalogName='cat')])
    assert catalog.describeTable(rejecting, 'cat', 't')['name'].to_list() == ['c']


def testAnUnknownTableHasAnEmptyDescription():
    frame = catalog.describeTable(CatalogConnection('SQLite'), 'main', 'missing')

    assert frame.is_empty() and frame.columns == list(catalog.describeColumns)
    assert frame.schema == pl.Schema({column: pl.String for column in catalog.describeColumns})


# --- The DESCRIBE of the assistants ------------------------------------------------------

@pytest.mark.parametrize('name, parts', [
    ('dogs', ['dogs']), ('main.dogs', ['main', 'dogs']), ('"my db"."a""b"', ['my db', 'a"b']),
    ('[dogs$]', ['dogs$']), ('`db`.`t`', ['db', 't']), ('a.b.c', ['a', 'b', 'c']), ('a b', []), ('a.', []), ('', [])])
def testATableNameIsSplitWithoutItsQuotes(name, parts):
    assert catalog.splitTableName(name) == parts


@pytest.mark.parametrize('written', ['ORDERS', 'orders', 'sales.orders', '"sales"."orders"', 'Sales.Orders'])
def testTheAssistantsDescribeATableWithTheCatalogOutsideImpala(written):
    connection = CatalogConnection('PostgreSQL', columnRows=[
        columnRow('orders', 'id', 'int4', 1, 'sales'), columnRow('orders', 'amount', 'numeric', 2, 'sales')])

    described = catalog.readDescription(connection, f'DESCRIBE {written};')

    assert described['name'].to_list() == ['id', 'amount']
    assert connection.executed == []


def testATableThatIsNotThereGivesNoColumns():
    described = catalog.readDescription(CatalogConnection('SQLite'), 'DESCRIBE other;')

    assert described.height == 0 and described.columns == list(catalog.describeColumns)


@pytest.mark.parametrize('dbms, query', [('Impala', 'DESCRIBE a.b;'), ('Apache Hive', 'DESCRIBE a.b;'), ('', 'DESCRIBE a.b;'),
                                         ('SQLite', 'SELECT 1'), ('SQLite', 'DESCRIBE FORMATTED a.b')])
def testOtherQueriesGoToTheDatabaseAsTheyAre(monkeypatch, dbms, query):
    sent = []
    monkeypatch.setattr(catalog.pl, 'read_database', lambda text, conn: sent.append(text) or 'answer')

    assert catalog.readDescription(CatalogConnection(dbms), query) == 'answer'
    assert sent == [query]
