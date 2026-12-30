# SPDX-License-Identifier: GPL-3.0-or-later
"""Writing of a result to a CSV, Excel, Parquet or NDJSON file, without Qt.

The interface decides where a result goes (``ExportPlan``); ``exportResult`` writes it,
falling back to the data folder as LUCK always did, and returns what happened
(``ExportOutcome``) instead of showing messages, so that it can run in a worker thread
(``AsyncExport``) while the window stays responsive.
"""
import logging
import math
from dataclasses import dataclass

import polars as pl
import xlsxwriter

#Rows that an Excel sheet holds, less the header and a margin
excelRowLimit = 999995

#Options of the Excel workbook: rows go to disk as they are written (constant memory), and
##a text is always written as a text, never turned into a formula, a link or a number
excelOptions = {'constant_memory': True, 'strings_to_formulas': False, 'strings_to_urls': False,
                'strings_to_numbers': False, 'nan_inf_to_errors': True, 'remove_timezone': True}
#The header of the sheet, as pandas wrote it
excelHeaderFormat = {'bold': True, 'border': 1, 'align': 'center', 'valign': 'top'}
#Excel keeps every number as a float with this many significant digits
excelDigits = 15
excelLargestWhole = 10**excelDigits - 1
#Number formats of the columns of dates and times
excelDateFormats = {pl.Date: 'yyyy-mm-dd', pl.Datetime: 'yyyy-mm-dd hh:mm:ss',
                    pl.Time: 'hh:mm:ss', pl.Duration: '[h]:mm:ss'}
#A text that Excel would read as a formula when it opens a CSV, and a text that is a number,
##which Excel reads as a number and is left as it is
formulaStart = r'^[=+\-@\t\r]'
numberText = r'^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$'


@dataclass(frozen=True)
class ExportPlan:
    """
    Where and how a result is written.

    Attributes:
        kind (str): ``'quick'`` (CSV in the data folder, then opened), ``'save'`` (the file the
            user chose), ``'excelTooLarge'`` (an Excel file with more rows than Excel holds,
            written as a CSV with ``;`` and the same name) or ``'default'`` (CSV with ``;`` in the
            data folder, after a cancelled dialog).
        path (str): The file to write.
        fallbackPath (str): The file of the data folder used when `path` cannot be written for
            lack of permission (``'save'`` and ``'excelTooLarge'``).
        fileType (str): ``'csv'``, ``'excel'``, ``'parquet'`` or ``'ndjson'``.
        sep (str): The separator of a CSV.
        title (str): The title of the message shown after a save to the data folder (the plan
            ``'default'``, or a fallback).
    """
    kind: str
    path: str
    fallbackPath: str = ''
    fileType: str = 'csv'
    sep: str = ';'
    title: str = ''


@dataclass(frozen=True)
class ExportOutcome:
    """
    What an export did.

    Attributes:
        kind (str): ``'opened'`` (quick export written and opened), ``'openFailed'`` (written, but
            the system could not open it), ``'saved'`` (written where the user chose),
            ``'savedAsCsv'`` (too many rows for Excel: written as CSV), ``'savedDefault'`` (written
            to the data folder) or ``'failed'`` (not written).
        path (str): The file written, or the one that could not be written.
        title (str): The title of the message of a save to the data folder (``plan.title``).
        error (str): The error, for ``'openFailed'`` and ``'failed'``.
    """
    kind: str
    path: str
    title: str = ''
    error: str = ''


class ResultWriteError(Exception):
    """A result could not be written because polars failed inside its own code."""


def describeError(exc: BaseException) -> str:
    """Return the type and the message of an error, as LUCK writes them in its log."""
    return f'{type(exc).__name__}: {exc}'


def writeResult(data: pl.DataFrame, path: str, fileType: str = 'csv', sep: str = ';'):
    """
    Write `data` to `path`, as Excel, Parquet (with the types of its columns), NDJSON (one
    JSON object per line) or a CSV with `sep` and a header.

    Args:
        data (pl.DataFrame): The result.
        path (str): The file.
        fileType (str): ``'excel'``, ``'parquet'``, ``'ndjson'`` or ``'csv'``.
        sep (str): The separator of a CSV.

    Raises:
        ResultWriteError: When polars fails inside its own code (a panic, such as a date
            whose time zone is not known). Its ``PanicException`` is not an ``Exception``,
            so without this the callers could not catch it and it would end their thread.
    """
    try:
        if fileType == 'excel':
            writeExcel(data, path)
        elif fileType == 'parquet':
            data.write_parquet(path)
        elif fileType == 'ndjson':
            data.write_ndjson(path)
        else:
            data.write_csv(file=path, separator=sep, include_header=True)
    except pl.exceptions.PanicException as exc:
        raise ResultWriteError(f'polars could not write the result: {exc}') from exc


def writeExcel(data: pl.DataFrame, path: str):
    """
    Write `data` to `path` as an Excel workbook with one sheet: a header and one row per
    row of the result.

    The rows are written one by one and go to disk as they are written, so the memory does
    not grow with the size of the result. Each column is written by its type: numbers,
    booleans, dates and times as such (with a date or time format), texts as texts (a text
    that starts with ``=`` stays a text), and other types (binary, lists) as their text. A
    null is an empty cell, like a NaN; an infinite number is the text ``inf`` or ``-inf``.
    A column of whole numbers or decimals with a value that Excel cannot hold whole (more
    than 15 digits, ``longNumberColumns``) is written as texts, every value of it, so that
    no digit is lost and the column keeps one type.

    Args:
        data (pl.DataFrame): The result.
        path (str): The file.
    """
    data = data.with_columns(pl.col(pl.Float32, pl.Float64).fill_nan(None))
    workbook = xlsxwriter.Workbook(path, excelOptions)
    try:
        sheet = workbook.add_worksheet()
        sheet.write_row(0, 0, data.columns, workbook.add_format(excelHeaderFormat))
        longColumns = longNumberColumns(data)
        writers = [writeAsText(sheet) if name in longColumns else excelColumnWriter(sheet, workbook, dataType)
                   for name, dataType in data.schema.items()]
        for rowIndex, row in enumerate(data.iter_rows(), start=1):
            for columnIndex, value in enumerate(row):
                if value is not None:
                    writers[columnIndex](rowIndex, columnIndex, value)
    finally:
        workbook.close()


def longNumberColumns(data: pl.DataFrame) -> set[str]:
    """
    Return the columns of whole numbers or decimals of `data` with a value of more than
    ``excelDigits`` significant digits: Excel keeps every number as a float of 15 digits, so
    such a value (an identifier, a ``BIGINT`` such as 9223372036854775807) would lose its
    last digits.
    """
    names = set()
    for name, dataType in data.schema.items():
        column = data.get_column(name)
        if dataType.is_integer():
            #Compared as numbers of Python: an unsigned column cannot hold the negative limit
            largest, smallest = column.max(), column.min()
            tooLong = largest is not None and (largest > excelLargestWhole or smallest < -excelLargestWhole)
        elif isinstance(dataType, pl.Decimal) and (dataType.precision is None or dataType.precision > excelDigits):
            #The digits of each value, without its sign, its point, the zeros before it and
            ##the zeros at the end of its decimals
            text = column.cast(pl.String)
            text = pl.select(pl.when(text.str.contains('.', literal=True))
                             .then(text.str.strip_chars_end('0')).otherwise(text)).to_series()
            digits = text.str.replace_all(r'[-+.]', '').str.strip_chars_start('0').str.len_chars()
            tooLong = (digits > excelDigits).any()
        else:
            continue
        if tooLong:
            names.add(name)
    return names


def writeAsText(sheet):
    """Return the function that writes a value to the sheet as its text."""
    return lambda row, column, value: sheet.write_string(row, column, str(value))


def excelColumnWriter(sheet, workbook, dataType):
    """
    Return the function that writes a value of a column of type `dataType` to the sheet:
    ``write(row, column, value)``.
    """
    if dataType.is_float():
        def writeFloat(row, column, value):
            """Write a float as a number, or an infinite one as its text."""
            if math.isinf(value):
                sheet.write_string(row, column, str(value))
            else:
                sheet.write_number(row, column, value)
        return writeFloat
    if dataType.is_numeric():
        return sheet.write_number
    if dataType == pl.Boolean:
        return sheet.write_boolean
    if dataType in (pl.String, pl.Categorical, pl.Enum):
        return sheet.write_string
    for temporalType, numberFormat in excelDateFormats.items():
        if dataType == temporalType:
            cellFormat = workbook.add_format({'num_format': numberFormat})
            return lambda row, column, value: sheet.write_datetime(row, column, value, cellFormat)
    return lambda row, column, value: sheet.write_string(row, column, str(value))


def protectFormulas(data: pl.DataFrame) -> pl.DataFrame:
    """
    Return `data` with a ``'`` before each text that Excel would run as a formula when it
    opens the CSV: one that starts with ``=``, ``+``, ``-``, ``@``, a tab or a carriage return.
    A text that is a number (``-5``, ``+1.5e3``) and the columns that are not texts do not
    change. Used by the quick export, which opens its CSV with the program of the system.
    """
    texts = [name for name, dataType in data.schema.items() if dataType == pl.String]
    return data.with_columns(
        pl.when(pl.col(name).str.contains(formulaStart) & ~pl.col(name).str.contains(numberText))
        .then(pl.lit("'") + pl.col(name)).otherwise(pl.col(name)).alias(name)
        for name in texts)


def saveToDataFolder(data: pl.DataFrame, path: str, title: str) -> ExportOutcome:
    """
    Write `data` as a CSV with ``;`` to `path`, a file of the data folder.

    Returns:
        ExportOutcome: ``'savedDefault'`` with `title`, or ``'failed'``.
    """
    try:
        writeResult(data, path, 'csv', ';')
    except Exception as exc:
        logging.error(f'Unable to save the result to {path}: {describeError(exc)}')
        return ExportOutcome('failed', path, error=str(exc))
    return ExportOutcome('savedDefault', path, title=title)


def exportResult(data: pl.DataFrame, plan: ExportPlan, opener=None) -> ExportOutcome:
    """
    Write `data` as `plan` says and tell what happened.

    A file the user chose that cannot be written for lack of permission is saved to the data
    folder instead (``plan.fallbackPath``); any other error ends the export as ``'failed'``.

    Args:
        data (pl.DataFrame): The result.
        plan (ExportPlan): Where and how.
        opener (callable): Opens a file with the application of the system; raises an error
            when it cannot. Used by the quick export.

    Returns:
        ExportOutcome: What happened.
    """
    if plan.kind == 'default':
        return saveToDataFolder(data, plan.path, plan.title)
    if plan.kind == 'quick':
        try:
            #The file is opened at once, usually in Excel: its texts must not run as formulas
            writeResult(protectFormulas(data), plan.path, 'csv', plan.sep)
        except Exception as exc:
            logging.error(f'Unable to save the result to {plan.path}: {describeError(exc)}')
            return ExportOutcome('failed', plan.path, error=str(exc))
        if opener is not None:
            try:
                opener(plan.path)
            except Exception as exc:
                #The file is saved; the user is told where, to open it by hand
                return ExportOutcome('openFailed', plan.path, error=describeError(exc))
        return ExportOutcome('opened', plan.path)
    if plan.kind == 'excelTooLarge':
        target = plan.path[:-5] + '.csv'
        fileType, sep, done = 'csv', ';', 'savedAsCsv'
    else:
        target, fileType, sep, done = plan.path, plan.fileType, plan.sep, 'saved'
    try:
        writeResult(data, target, fileType, sep)
    except PermissionError as exc:
        logging.warning(f'Unable to write {target}, saving to the data folder: {describeError(exc)}')
        return saveToDataFolder(data, plan.fallbackPath, plan.title)
    except Exception as exc:
        logging.error(f'Unable to save the result to {target}: {describeError(exc)}')
        return ExportOutcome('failed', target, error=str(exc))
    return ExportOutcome(done, target)
