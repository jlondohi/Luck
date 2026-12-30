# SPDX-License-Identifier: GPL-3.0-or-later
"""
Running one statement on a cursor, without Qt: the step that the window (``AsyncExecute``)
and the silent mode (``SilentRun``) share, so both execute, fetch, convert the rows and report
errors the same way. Each caller keeps its own loop: the window updates its status table and
emits signals, the silent mode writes to the console and saves the rows.

A decimal that pyodbc cannot read (``NaN`` or infinity, which PostgreSQL allows in
``numeric``) makes the reading of the rows fail with ``decimal.InvalidOperation``, whose own
message (``[<class 'decimal.ConversionSyntax'>]``) says nothing. The error is reported with a
clear message instead (``unreadableNumbersError``); the query is not changed or run again:
the user decides how to read those values.
"""
import decimal
import logging
import time
from dataclasses import dataclass, field

import polars as pl
import pyodbc

from MyPackages.core.metadataCatalog import dbmsName
from MyPackages.core.queryRows import rowsToFrameWithNotes
from MyPackages.core.typedParameters import escapesBackslash


@dataclass(frozen=True)
class StatementResult:
    """
    What happened to one statement.

    Attributes:
        ok (bool): True when the statement ran (and its rows were fetched, if asked).
        error (str): The message of the error; empty when ``ok``.
        frame (pl.DataFrame | None): The rows, when they were fetched and the statement
            returns rows.
        truncated (bool): True when the statement returned more rows than the limit.
        seconds (float): The time it took.
        textNumbers (dict): The columns of numbers kept as exact text, with the reason of each
            one (see ``rowsToFrameWithNotes``).
        unreadableNumbers (tuple): When the rows could not be read because of a decimal that
            pyodbc does not convert, the decimal columns of the result (see
            ``unreadableNumberColumns``); otherwise empty.
    """
    ok: bool
    error: str = ''
    frame: pl.DataFrame | None = None
    truncated: bool = False
    seconds: float = 0.0
    textNumbers: dict = field(default_factory=dict)
    unreadableNumbers: tuple = ()


def unreadableNumberColumns(exc: BaseException, description) -> tuple | None:
    """
    Return the decimal columns of a result whose rows failed with `exc` because pyodbc could
    not read one of its decimals (``NaN`` or infinity).

    Args:
        exc: The error raised while the rows were read.
        description: The ``cursor.description`` of the result, or None.

    Returns:
        tuple | None: The names of the decimal columns (the value is in one of them); None
        when `exc` is another error or the result has no decimal column.
    """
    if not isinstance(exc, decimal.InvalidOperation) or not description:
        return None
    columns = tuple(str(column[0]) for column in description if column[1] is decimal.Decimal)
    return columns or None


def unreadableNumbersError(columns) -> str:
    """The message, in English, of a result that failed on a decimal pyodbc cannot read."""
    return ('A numeric value could not be read, probably NaN or infinity, which the ODBC '
            f'library of LUCK does not convert. Numeric columns: {", ".join(columns)}. '
            f'To see the rows, convert them to text in the query, for example CAST({columns[0]} AS VARCHAR).')


def driverError(exc: Exception, description=None) -> str:
    """
    The message of a database error, without the SQLSTATE prefix of pyodbc. With the
    `description` of the result, a decimal that pyodbc cannot read gets a clear message
    (``unreadableNumbersError``).
    """
    columns = unreadableNumberColumns(exc, description)
    if columns:
        return unreadableNumbersError(columns)
    if isinstance(exc, pyodbc.Error) and len(exc.args) > 1:
        return str(exc.args[1])
    return str(exc)


#A text whose length says how the connection reads a backslash: 3 when it is an escape, 4 when not.
##It is valid, and closes, in both cases
backslashProbe = r"SELECT length('a\\b')"


def backslashRule(conn, cursor) -> bool | None:
    """
    Return whether the connection reads a backslash as an escape in a quoted text; None when it
    is not known.

    The name of the engine is enough for the ones of standard SQL. The others are asked, with a
    query that only measures a literal text: with the same Impala, it depends on whether the
    ODBC driver translates the queries.

    Args:
        conn: The connection.
        cursor: A cursor of it, free to run the query.
    """
    if not escapesBackslash(dbmsName(conn)):
        return escapesBackslash(dbmsName(conn))
    try:
        cursor.execute(backslashProbe)
        length = int(cursor.fetchall()[0][0])
    except Exception as exc:
        logging.warning(f'How the data source reads a backslash is not known: {type(exc).__name__}: {exc}')
        return None
    return {3: True, 4: False}.get(length)


def executeStatement(cursor, query: str) -> StatementResult:
    """
    Execute `query` on `cursor` without fetching its rows.

    Returns:
        StatementResult: ``ok``, or the error of the database.
    """
    start = time.perf_counter()
    try:
        cursor.execute(query)
    except Exception as exc:
        return StatementResult(False, driverError(exc), seconds=time.perf_counter() - start)
    return StatementResult(True, seconds=time.perf_counter() - start)


def fetchResult(cursor, limit: int | None = None) -> StatementResult:
    """
    Fetch the rows of the statement just executed on `cursor`, as a DataFrame.

    Args:
        cursor: A cursor whose statement was executed.
        limit (int | None): The most rows to keep; one more is fetched to know whether the
            result has more (``truncated``). None fetches every row.

    Returns:
        StatementResult: the frame (None when the statement returns no rows), or the error;
        ``unreadableNumbers`` names the decimal columns when a decimal could not be read.
    """
    start = time.perf_counter()
    description = None
    try:
        description = cursor.description
        if not description:
            return StatementResult(True, seconds=time.perf_counter() - start)
        if limit is None:
            rows = cursor.fetchall()
            truncated = False
        else:
            rows = cursor.fetchmany(int(limit) + 1)
            truncated = len(rows) > limit
            if truncated:
                rows = rows[:limit]
        frame, textNumbers = rowsToFrameWithNotes(description, rows)
    except Exception as exc:
        return StatementResult(False, driverError(exc, description), seconds=time.perf_counter() - start,
                               unreadableNumbers=unreadableNumberColumns(exc, description) or ())
    return StatementResult(True, frame=frame, truncated=truncated, seconds=time.perf_counter() - start,
                           textNumbers=textNumbers)


#Rows read at a time when they are only counted
countBatchSize = 10000


def countRows(cursor, batchSize: int = countBatchSize) -> int | None:
    """
    Count the rows left in the statement just executed on `cursor`, without keeping them.

    Args:
        cursor: A cursor whose statement was executed (its rows may be partly fetched).
        batchSize (int): Rows read at a time.

    Returns:
        int | None: The rows; None when the statement returns no rows.

    Raises:
        Exception: The error of the driver while the rows are read.
    """
    if not cursor.description:
        return None
    count = 0
    while True:
        rows = cursor.fetchmany(batchSize)
        if not rows:
            return count
        count += len(rows)


def runStatement(cursor, query: str, fetch: bool = True, limit: int | None = None) -> StatementResult:
    """
    Execute `query` on `cursor` and, if `fetch`, fetch its rows (see ``fetchResult``). A
    ``KeyboardInterrupt`` is not caught: the caller decides how to stop.

    Returns:
        StatementResult: the result of the statement; ``seconds`` covers both steps.
    """
    start = time.perf_counter()
    result = executeStatement(cursor, query)
    if result.ok and fetch:
        result = fetchResult(cursor, limit)
    return StatementResult(result.ok, result.error, result.frame, result.truncated,
                           time.perf_counter() - start, result.textNumbers, result.unreadableNumbers)
