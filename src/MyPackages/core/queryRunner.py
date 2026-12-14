"""
Running one statement on a cursor, without Qt: the step that the window (``AsyncExecute``)
and the silent mode (``SilentRun``) share, so both execute, fetch, convert the rows and report
errors the same way. Each caller keeps its own loop: the window updates its status table and
emits signals, the silent mode writes to the console and saves the rows.
"""
import time
from dataclasses import dataclass

import polars as pl
import pyodbc

from MyPackages.core.queryRows import rowsToFrame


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
    """
    ok: bool
    error: str = ''
    frame: pl.DataFrame | None = None
    truncated: bool = False
    seconds: float = 0.0


def driverError(exc: Exception) -> str:
    """The message of a database error, without the SQLSTATE prefix of pyodbc."""
    if isinstance(exc, pyodbc.Error) and len(exc.args) > 1:
        return str(exc.args[1])
    return str(exc)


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
        StatementResult: the frame (None when the statement returns no rows), or the error.
    """
    start = time.perf_counter()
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
        frame = rowsToFrame(description, rows)
    except Exception as exc:
        return StatementResult(False, driverError(exc), seconds=time.perf_counter() - start)
    return StatementResult(True, frame=frame, truncated=truncated, seconds=time.perf_counter() - start)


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
                           time.perf_counter() - start)
