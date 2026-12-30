# SPDX-License-Identifier: GPL-3.0-or-later
"""
The databases, tables and columns of a data source, for the schema tree, without Qt.

Impala and Hive are read with their own statements (``SHOW DATABASES``, ``SHOW TABLES IN``,
``DESCRIBE``), as LUCK always did. Any other database is read with the catalog functions of
ODBC (``SQLTables`` and ``SQLColumns``, through pyodbc), which every driver offers: the
first level of the tree is then the schema of each table, or its catalog when the driver
has no schemas, or ``defaultContainer`` when it has neither (SQLite).

The drivers of files (Access, Excel) give the full path of the file as the catalog: the tree
shows the file name, and a table of a file is written without it (``qualifiedName``), as
those drivers read it.
"""
import logging
import re

import polars as pl
import pyodbc

#Words of the DBMS names that understand SHOW DATABASES, SHOW TABLES IN and DESCRIBE
showStatementDbms = ('impala', 'hive')
#Table types listed in the tree: the system tables are left out
listedTableTypes = ('TABLE', 'VIEW')
#First level of the tree for a driver without schemas or catalogs (SQLite calls it main)
defaultContainer = 'main'
#Extensions of the files that the file drivers read as a database: the catalog of their
##tables is the path of the file
fileSuffixes = ('.mdb', '.accdb', '.xls', '.xlsx', '.xlsm', '.xlsb', '.csv', '.txt', '.dbf')
#A table name that needs no quotes
plainTableName = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
#Columns of a table description, the same as those of DESCRIBE in Impala
describeColumns = ('name', 'type', 'comment')


def dbmsName(conn) -> str:
    """
    Returns the name of the database product of `conn`, as its driver reports it.

    Args:
        conn: An open pyodbc connection.

    Returns:
        str: The name, such as 'Impala' or 'SQLite', or '' when the driver does not say.
    """
    try:
        name = conn.getinfo(pyodbc.SQL_DBMS_NAME)
    except pyodbc.Error as e:
        logging.warning(f'The driver does not report the DBMS name: {type(e).__name__}: {e}')
        return ''
    return name if isinstance(name, str) else ''


def usesShowStatements(name: str) -> bool:
    """
    Returns True when the DBMS `name` is read with SHOW and DESCRIBE statements.

    Args:
        name (str): The DBMS name of the connection (dbmsName).

    Returns:
        bool: True for Impala and Hive.
    """
    name = (name or '').lower()
    return any(word in name for word in showStatementDbms)


def containerOf(schema, catalog) -> str:
    """
    Returns the first level of the tree for a table of the ODBC catalog.

    Args:
        schema: The schema of the table (TABLE_SCHEM), or None.
        catalog: The catalog of the table (TABLE_CAT), or None.

    Returns:
        str: The schema, else the catalog (the file name when the catalog is the path of a
        file), else defaultContainer.
    """
    if schema:
        return schema
    if catalog and isFilePath(catalog):
        return re.split(r'[\\/]', catalog)[-1]
    return catalog or defaultContainer


def isFilePath(catalog: str) -> bool:
    """Returns True when `catalog` is the path of a file read as a database (Access, Excel)."""
    return isinstance(catalog, str) and bool(re.search(r'[\\/]', catalog)) and isFileName(catalog)


def isFileName(container: str) -> bool:
    """Returns True when `container` ends with the extension of a file read as a database."""
    return isinstance(container, str) and container.lower().endswith(fileSuffixes)


def qualifiedName(container: str, table: str) -> str:
    """
    Returns the name that a query uses for `table` of the tree.

    A table of a file (Access, Excel) is written without the file, between brackets when it
    is not a plain name (``[dogs$]``, ``[my owners$]``): the Excel driver reports a sheet with
    spaces between single quotes, which a query does not use. Any other table is written
    after its database or schema (``container.table``).

    Args:
        container (str): The first level of the tree.
        table (str): The table, as the tree shows it.

    Returns:
        str: The name to write in a query.
    """
    if not isFileName(container):
        return f'{container}.{table}'
    if len(table) > 1 and table[0] == table[-1] == "'":
        table = table[1:-1]
    return table if plainTableName.match(table) else '[' + table.replace(']', ']]') + ']'


def isListedTable(tableType: str, tableName: str, dbms: str = '') -> bool:
    """
    Returns True when a row of the ODBC catalog is shown in the tree: the tables and views,
    and the sheets of the Excel driver, which it reports as system tables (``dogs$``).
    """
    tableType = (tableType or '').upper()
    if tableType in listedTableTypes:
        return True
    return tableType == 'SYSTEM TABLE' and 'excel' in (dbms or '').lower() and (tableName or '').endswith('$')


def catalogTree(conn, dbms: str | None = None) -> dict[str, list[str]]:
    """
    Reads the tables and views of the ODBC catalog of `conn`, by schema.

    Args:
        conn: An open pyodbc connection.
        dbms (str | None): Its DBMS name (dbmsName), read when None.

    Returns:
        dict[str, list[str]]: The table names of each schema, sorted.
    """
    if dbms is None:
        dbms = dbmsName(conn)
    tree = {}
    for row in conn.cursor().tables().fetchall():
        if not isListedTable(row.table_type, row.table_name, dbms):
            continue
        tree.setdefault(containerOf(row.table_schem, row.table_cat), []).append(row.table_name)
    return {container: sorted(tables) for container, tables in sorted(tree.items())}


def showStatementTree(cursor) -> dict[str, list[str]]:
    """
    Reads the databases and their tables with SHOW DATABASES and SHOW TABLES IN.

    A database whose tables cannot be listed is left out, and the reason is logged.

    Args:
        cursor: A cursor of an Impala or Hive connection.

    Returns:
        dict[str, list[str]]: The table names of each database.

    Raises:
        Exception: When the databases cannot be listed.
    """
    cursor.execute('SHOW DATABASES;')
    databases = [row[0] for row in cursor.fetchall()]
    tree = {}
    for database in databases:
        try:
            cursor.execute(f'SHOW TABLES IN {database};')
            tree[database] = [row[0] for row in cursor.fetchall()]
        except Exception as e:
            logging.warning(f'Unable to list the tables of the database {database}: {type(e).__name__}: {e}')
    return tree


def readTree(conn) -> dict[str, list[str]]:
    """
    Reads the databases (or schemas) of `conn` and their tables.

    Args:
        conn: An open pyodbc connection.

    Returns:
        dict[str, list[str]]: The table names of each database or schema.

    Raises:
        Exception: When nothing can be listed.
    """
    dbms = dbmsName(conn)
    if usesShowStatements(dbms):
        return showStatementTree(conn.cursor())
    return catalogTree(conn, dbms)


def readTables(conn, container: str) -> list[str]:
    """
    Reads the tables of one database or schema of `conn`.

    Args:
        conn: An open pyodbc connection.
        container (str): The name of the database or schema, as the tree shows it.

    Returns:
        list[str]: The table names.

    Raises:
        Exception: When the tables cannot be listed.
    """
    dbms = dbmsName(conn)
    if usesShowStatements(dbms):
        cursor = conn.cursor()
        cursor.execute(f'SHOW TABLES IN {container};')
        return [row[0] for row in cursor.fetchall()]
    return catalogTree(conn, dbms).get(container, [])


def catalogColumns(conn, container: str, table: str) -> pl.DataFrame:
    """
    Reads the columns of a table from the ODBC catalog of `conn`.

    Args:
        conn: An open pyodbc connection.
        container (str): The schema, catalog or defaultContainer of the table.
        table (str): The name of the table.

    Returns:
        pl.DataFrame: One row per column, with describeColumns.
    """
    cursor = conn.cursor()
    rows = []
    #The container is a schema, a catalog, or defaultContainer (neither); the arguments
    ##are search patterns ('_' matches any character), so the rows are checked by name
    for filters in ({'schema': container}, {'catalog': container}, {}):
        try:
            found = cursor.columns(table=table, **filters).fetchall()
        except pyodbc.Error as e:
            #A driver may reject a schema or a catalog argument: the next search follows
            logging.info(f'Column search {filters} rejected by the driver: {type(e).__name__}: {e}')
            continue
        rows = [row for row in found
                if row.table_name == table and containerOf(row.table_schem, row.table_cat) == container]
        if rows:
            break
    rows = sorted(rows, key=lambda row: row.ordinal_position or 0)
    return pl.DataFrame({'name': [row.column_name for row in rows],
                         'type': [row.type_name for row in rows],
                         'comment': [row.remarks for row in rows]},
                        schema={column: pl.String for column in describeColumns})


def describeTable(conn, container: str, table: str) -> pl.DataFrame:
    """
    Describes a table of the tree: DESCRIBE in Impala and Hive, the ODBC catalog otherwise.

    Args:
        conn: An open pyodbc connection.
        container (str): The database or schema of the table, as the tree shows it.
        table (str): The name of the table.

    Returns:
        pl.DataFrame: The description of the table.
    """
    if usesShowStatements(dbmsName(conn)):
        return pl.read_database(f'describe {container}.{table};', conn)
    return catalogColumns(conn, container, table)


#A DESCRIBE of one table and nothing else, as the assistants write it, and the parts of its name
describeStatement = re.compile(r'\s*DESC(?:RIBE)?\s+(\S.*?)\s*;?\s*', re.IGNORECASE | re.DOTALL)
namePart = re.compile(r'"((?:[^"]|"")*)"|`([^`]*)`|\[((?:[^\]]|\]\])*)\]|([^.\s"`\[]+)')


def splitTableName(name: str) -> list[str]:
    """
    Returns the parts of the name of a table as a query writes it, without their quotes:
    ``"my db".[orders]`` gives ``['my db', 'orders']``. An empty list when it is not a name.
    """
    parts, position = [], 0
    while position < len(name):
        match = namePart.match(name, position)
        if match is None:
            return []
        double, back, bracket, plain = match.groups()
        parts.append(plain or (double or '').replace('""', '"') or back or (bracket or '').replace(']]', ']'))
        position = match.end()
        if position < len(name):
            if name[position] != '.' or position + 1 == len(name):
                return []
            position += 1
    return parts


def describeNamedTable(conn, name: str) -> pl.DataFrame:
    """
    Describes a table by the name that a query uses, with the ODBC catalog.

    A name without its schema is looked for in all of them, and the first one that the driver
    gives is described. Databases keep the unquoted names in lower or in upper case, so both
    are tried after the name as it is written.

    Args:
        conn: An open pyodbc connection.
        name (str): The table, with or without its schema and its quotes.

    Returns:
        pl.DataFrame: One row per column, with describeColumns; empty when it is not found.
    """
    parts = splitTableName(name)
    table = parts[-1] if parts else ''
    container = parts[-2] if len(parts) > 1 else None
    for written in dict.fromkeys((table, table.lower(), table.upper(), f"'{table}'")):
        if not parts:
            break
        found = [row for row in conn.cursor().columns(table=written).fetchall() if row.table_name == written]
        containers = list(dict.fromkeys(containerOf(row.table_schem, row.table_cat) for row in found))
        chosen = next((item for item in containers if container is None or item.lower() == container.lower()), None)
        if chosen is not None:
            return catalogColumns(conn, chosen, written)
    return pl.DataFrame(schema={column: pl.String for column in describeColumns})


def readDescription(conn, query: str) -> pl.DataFrame:
    """
    Reads the answer of a metadata query. A DESCRIBE of a table, which only Impala and Hive are
    sure to understand, is answered with the ODBC catalog in the other databases.

    Args:
        conn: An open pyodbc connection.
        query (str): The query.

    Returns:
        pl.DataFrame: The rows of the query, or the description of the table.
    """
    match = describeStatement.fullmatch(query)
    name = dbmsName(conn) if match else ''
    if name and not usesShowStatements(name) and splitTableName(match[1]):
        return describeNamedTable(conn, match[1])
    return pl.read_database(query, conn)
