"""Writing of a result to a CSV or Excel file, without Qt.

The interface decides where a result goes (``ExportPlan``); ``exportResult`` writes it,
falling back to the data folder as LUCK always did, and returns what happened
(``ExportOutcome``) instead of showing messages, so that it can run in a worker thread
(``AsyncExport``) while the window stays responsive.
"""
import logging
from dataclasses import dataclass

import polars as pl

#Rows that an Excel sheet holds, less the header and a margin
excelRowLimit = 999995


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
        fileType (str): ``'csv'`` or ``'excel'``.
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


def describeError(exc: BaseException) -> str:
    """Return the type and the message of an error, as LUCK writes them in its log."""
    return f'{type(exc).__name__}: {exc}'


def writeResult(data: pl.DataFrame, path: str, fileType: str = 'csv', sep: str = ';'):
    """
    Write `data` to `path`, as Excel or as a CSV with `sep` and a header.

    Args:
        data (pl.DataFrame): The result.
        path (str): The file.
        fileType (str): ``'excel'`` or ``'csv'``.
        sep (str): The separator of a CSV.
    """
    if fileType == 'excel':
        data.to_pandas().to_excel(path, index=False, engine='xlsxwriter')
    else:
        data.write_csv(file=path, separator=sep, include_header=True)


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
            writeResult(data, plan.path, 'csv', plan.sep)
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
