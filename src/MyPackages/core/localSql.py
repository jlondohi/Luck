# SPDX-License-Identifier: GPL-3.0-or-later
"""
SQL over the results already fetched, without Qt.

The results of the tabs and of the copy windows are registered as tables of a polars
``SQLContext``, each under a name made from its title, and a query reads them there, on
this computer: nothing is sent to a database. The SQL dialect is the one of polars, not the
one of the data source, so the window says that the query is local.

Only a query that reads (``SELECT`` or ``WITH``) is run, one at a time, in a new context, so
that no statement can change what the next query sees. The table functions of polars
(``read_csv``, ``read_parquet``, ``read_json``, ``read_ipc``) read local files too.
"""
import re
import unicodedata

import polars as pl

from MyPackages.core.sqlText import cleanSql, splitSqlStatements

#Words that cannot be a table name without quotes: a result with such a title is renamed
reservedNames = {
    'all', 'and', 'as', 'between', 'by', 'case', 'create', 'delete', 'distinct', 'drop', 'else',
    'end', 'except', 'from', 'full', 'group', 'having', 'in', 'inner', 'insert', 'intersect',
    'is', 'join', 'left', 'like', 'limit', 'not', 'null', 'offset', 'on', 'or', 'order', 'outer',
    'right', 'select', 'table', 'then', 'union', 'update', 'using', 'values', 'when', 'where', 'with',
}
#The first word of a query that only reads
readingWords = ('select', 'with')


class LocalSqlError(ValueError):
    """
    A local query cannot be run.

    Attributes:
        reason (str): ``'no-query'``, ``'several'`` (more than one query), ``'not-reading'``
            (it does not start with SELECT or WITH) or ``'failed'`` (polars refused or failed
            to run it); the window shows a text for each one.
        detail (str): The number of queries, the first word, or the message of polars.
    """

    def __init__(self, reason: str, detail: str = ''):
        """Keep the reason and its detail; the message joins them, for the log."""
        super().__init__(f'{reason}: {detail}' if detail else reason)
        self.reason = reason
        self.detail = detail


def tableName(title: str, taken: set) -> str:
    """
    Return the table name of a result with `title`: lowercase letters, digits and ``_``,
    without accents, never a reserved word, never starting with a digit, and not in `taken`
    (a number is added: ``script_2``).

    Args:
        title (str): The title of the tab or of the copy window.
        taken (set): The names already given.

    Returns:
        str: The name.
    """
    asciiTitle = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode('ascii')
    name = re.sub(r'[^a-z0-9]+', '_', asciiTitle.lower()).strip('_') or 'result'
    if name[0].isdigit() or name in reservedNames:
        name = f't_{name}'
    candidate, number = name, 2
    while candidate in taken:
        candidate, number = f'{name}_{number}', number + 1
    return candidate


def localTables(results: list) -> dict:
    """
    Return the tables of the local queries, by name.

    Args:
        results (list[tuple[str, pl.DataFrame]]): The title and the rows of each result, in
            the order the user sees them.

    Returns:
        dict[str, pl.DataFrame]: The rows of each result under its table name.
    """
    tables = {}
    for title, frame in results:
        tables[tableName(title, set(tables))] = frame
    return tables


def localQuery(text: str) -> str:
    """
    Return the query of `text` without its comments, when it is one query that reads.

    Raises:
        LocalSqlError: When there is no query, more than one, or one that does not start
            with ``SELECT`` or ``WITH``.
    """
    statements = splitSqlStatements(cleanSql(text))
    if not statements:
        raise LocalSqlError('no-query')
    if len(statements) > 1:
        raise LocalSqlError('several', str(len(statements)))
    query = statements[0]
    firstWord = query.split(None, 1)[0].lower()
    if firstWord not in readingWords:
        raise LocalSqlError('not-reading', firstWord.upper())
    return query


def runLocalSql(text: str, tables: dict) -> pl.DataFrame:
    """
    Run the query of `text` over `tables`, in a new polars SQL context.

    Args:
        text (str): The query; comments are removed.
        tables (dict[str, pl.DataFrame]): The registered results, by name.

    Returns:
        pl.DataFrame: The rows of the query.

    Raises:
        LocalSqlError: When the query does not read, has an error (an unknown table or
            column, a syntax error, a missing file), or polars fails inside its own code.
    """
    query = localQuery(text)
    context = pl.SQLContext(frames=tables, eager=True)
    try:
        return context.execute(query)
    except (pl.exceptions.PolarsError, OSError) as exc:
        raise LocalSqlError('failed', str(exc).split('\n', 1)[0]) from exc
    except pl.exceptions.PanicException as exc:
        #A panic of polars is not an Exception: the window could not catch it otherwise
        raise LocalSqlError('failed', str(exc).split('\n', 1)[0]) from exc
