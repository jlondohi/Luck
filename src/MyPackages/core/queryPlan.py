# SPDX-License-Identifier: GPL-3.0-or-later
"""
The execution plan of a query, without Qt.

The plan is asked with the ``EXPLAIN`` of the database (``EXPLAIN QUERY PLAN`` in SQLite), which
describes how the query would run without running it. Only one statement is explained, and
a statement that is already an ``EXPLAIN`` is refused: ``EXPLAIN ANALYZE`` runs the query.
Databases whose plan needs more than one statement (SQL Server, Oracle) or that have none
(the file drivers) are not supported.

For Impala the plan is also read for the usual causes of a slow query: tables without
statistics, scans that read every partition of a partitioned table, and joins that broadcast
one side to every node.
"""
import re
from dataclasses import dataclass

import polars as pl

from MyPackages.core.metadataCatalog import dbmsName
from MyPackages.core.queryRunner import backslashRule
from MyPackages.core.sqlText import applyParams, cleanSql, splitSqlStatements
from MyPackages.core.typedParameters import needsQuoteRule

#The EXPLAIN of each family of databases, by a word of its DBMS name (SQL_DBMS_NAME)
explainPrefixes = (
    ('impala', 'EXPLAIN '),
    ('hive', 'EXPLAIN '),
    ('postgres', 'EXPLAIN '),
    ('mysql', 'EXPLAIN '),
    ('mariadb', 'EXPLAIN '),
    ('sqlite', 'EXPLAIN QUERY PLAN '),
)
#Columns of the EXPLAIN QUERY PLAN of SQLite: each step names its parent step
sqliteColumns = ['id', 'parent', 'notused', 'detail']

#Lines of an Impala plan
impalaStatsWarning = re.compile(r'^\s*WARNING: The following tables are missing relevant table and/or column statistics', re.IGNORECASE)
impalaScan = re.compile(r'^[\s|]*(\d+):SCAN \w+ \[([^\]\s]+)')
impalaPartitions = re.compile(r'^[\s|]*partitions=(\d+)/(\d+)')
impalaBroadcast = re.compile(r'^[\s|-]*(\d+):EXCHANGE \[BROADCAST\]')

class PlanError(Exception):
    """
    A query whose plan is not asked.

    Attributes:
        reason (str): 'no-query', 'several' or 'explain'.
        detail (str): The first word of the query for 'explain'; otherwise empty.
    """

    def __init__(self, reason: str, detail: str = ''):
        """Keeps the reason and the detail."""
        super().__init__(f'{reason}: {detail}' if detail else reason)
        self.reason = reason
        self.detail = detail

@dataclass(frozen=True)
class QueryPlan:
    """
    The plan read from a database.

    Attributes:
        dbms (str): The DBMS name of the connection.
        lines (list[str] | None): The lines of the plan; None when the database is not
            supported.
    """
    dbms: str
    lines: list | None

def planQuery(text: str) -> str:
    """
    Return the statement of `text` whose plan is asked, without comments.

    Raises:
        PlanError: With the reason 'no-query' (nothing to explain), 'several' (more than one
            statement) or 'explain' (the statement is already an EXPLAIN).
    """
    statements = splitSqlStatements(cleanSql(text or ''))
    if not statements:
        raise PlanError('no-query')
    if len(statements) > 1:
        raise PlanError('several')
    statement = statements[0]
    firstWord = statement.split(None, 1)[0]
    if firstWord.lower() == 'explain':
        raise PlanError('explain', firstWord)
    return statement

def explainStatement(dbms: str, statement: str) -> str | None:
    """
    Return the statement that asks the plan of `statement` in the database `dbms`, or None
    when that database is not supported.
    """
    name = (dbms or '').lower()
    for word, prefix in explainPrefixes:
        if word in name:
            return prefix + statement
    return None

def planLines(data: pl.DataFrame) -> list[str]:
    """
    Return the lines of the plan read as a table.

    A plan of one column (Impala, Hive, PostgreSQL) gives one line per row; a value with line
    breaks gives several lines. The steps of SQLite are drawn as a tree, by their parent step.
    A plan of several columns (MySQL) is written as a table with aligned columns.
    """
    if data.width == 1:
        return [line for value in data.to_series() for line in str('' if value is None else value).split('\n')]
    if data.columns == sqliteColumns:
        return sqliteTree(data.rows())
    texts = [[str('' if value is None else value) for value in row] for row in data.rows()]
    widths = [max([len(name)] + [len(row[index]) for row in texts]) for index, name in enumerate(data.columns)]
    def lineOf(values):
        """Return the values of one row, each padded to the width of its column."""
        return ' | '.join(value.ljust(width) for value, width in zip(values, widths)).rstrip()
    return [lineOf(data.columns), '-+-'.join('-' * width for width in widths)] + [lineOf(row) for row in texts]

def sqliteTree(rows: list) -> list[str]:
    """Return the steps of an EXPLAIN QUERY PLAN of SQLite as an indented tree."""
    depths = {}
    lines = []
    for stepId, parent, _, detail in rows:
        depth = depths.get(parent, -1) + 1
        depths[stepId] = depth
        lines.append(f"{'   ' * depth}{'`--' if depth else ''}{detail}")
    return lines

def readPlan(conn, text: str, params: dict | None = None) -> QueryPlan:
    """
    Read the plan of the query `text` from the connection `conn`.

    Args:
        conn: An open pyodbc connection.
        text (str): The query; see ``planQuery``.
        params (dict | None): The values of its parameters, written as a run does
            (``applyParams``).

    Returns:
        QueryPlan: The DBMS name and the lines of the plan (None when not supported).

    Raises:
        PlanError: When the plan of `text` is not asked.
        ParameterValueError: When a value does not fit the type of its parameter.
    """
    statement = planQuery(text)
    dbms = dbmsName(conn)
    if explainStatement(dbms, statement) is None:
        return QueryPlan(dbms, None)
    if params:
        backslash = backslashRule(conn, conn.cursor()) if needsQuoteRule(params) else None
        #Checked again: a value with a ';' would run the statement that follows it
        statement = planQuery(applyParams(statement, params, backslash=backslash))
    explain = explainStatement(dbms, statement)
    return QueryPlan(dbms, planLines(pl.read_database(explain, conn)))

def impalaWarnings(lines: list[str]) -> list[tuple[str, tuple]]:
    """
    Return the warnings of an Impala plan, as (kind, values) pairs, in the order of the plan.

    Kinds:
        'missing-stats': a table without statistics (values: the table); the plan cannot
            estimate its rows, so joins and memory are planned blindly.
        'all-partitions': a scan that reads every partition of a table with several
            (values: the node, the table and its partitions), usually a missing filter on
            the partition columns.
        'broadcast': a join that sends one side to every node (values: the node of the
            exchange).
    """
    warnings = []
    statsTables = False
    scan = None
    for line in lines:
        if impalaStatsWarning.match(line):
            statsTables = True
            continue
        if statsTables:
            if not line.strip():
                statsTables = False
            else:
                warnings.extend(('missing-stats', (table.strip(),)) for table in line.split(',') if table.strip())
            continue
        if match := impalaScan.match(line):
            scan = match.groups()
            continue
        if scan and (match := impalaPartitions.match(line)):
            read, total = map(int, match.groups())
            if total > 1 and read == total:
                warnings.append(('all-partitions', (scan[0], scan[1], str(total))))
            scan = None
            continue
        if match := impalaBroadcast.match(line):
            warnings.append(('broadcast', (match.group(1),)))
    return warnings

def planWarnings(dbms: str, lines: list[str]) -> list[tuple[str, tuple]]:
    """Return the warnings of a plan: those of Impala (``impalaWarnings``), none for other databases."""
    return impalaWarnings(lines) if 'impala' in (dbms or '').lower() else []
