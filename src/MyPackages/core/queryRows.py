# SPDX-License-Identifier: GPL-3.0-or-later
"""
The rows of a result as a DataFrame, without Qt: shared by the window (``AsyncExecute``) and
the silent mode, so both give the same frame for the same rows.
"""
import logging
from decimal import Decimal

import polars as pl
from polars.exceptions import PanicException

#Digits that a decimal column of polars holds (128 bits): its integer part plus its scale.
##A longer value fails, stops the conversion with a panic, or is turned into a null
decimalMaxDigits = 38

#Why a column of numbers is kept as exact text instead of its type (``rowsToFrameWithNotes``)
tooManyDigits = 'too-many-digits' #More than 38 digits between the integer part and the decimals
notFinite = 'not-finite' #NaN or infinity, from a driver that gives them as Decimal (pyodbc fails on those of PostgreSQL first, see queryRunner)
notConvertible = 'not-convertible' #polars could not build the column

def uniqueColumnNames(names) -> list:
    """
    Return `names` with each repeated name numbered from its second time on ('id', 'id_2'),
    since a DataFrame cannot hold two columns with the same name.

    Args:
        names: The column names, as the cursor gives them.

    Returns:
        list: The names, all different, in the same order.
    """
    seen = set()
    unique = []
    for name in names:
        name = str(name)
        candidate, number = name, 1
        while candidate in seen:
            number += 1
            candidate = f'{name}_{number}'
        seen.add(candidate)
        unique.append(candidate)
    return unique

def decimalsProblem(values) -> str | None:
    """
    Return why polars cannot hold the decimals of a column, or None when it can (or when the
    column has no decimals).

    polars keeps a column of decimals with one scale, the largest of its values, and 38 digits
    in all: a value whose integer digits plus that scale pass 38 makes the column fail or, worse,
    becomes a null without any error (30 integer digits and another value with 10 decimals).
    NaN and infinity stop the conversion with a panic.

    Args:
        values: The values of the column.

    Returns:
        str | None: ``notFinite``, ``tooManyDigits`` or None.
    """
    integerDigits = 0
    scale = 0
    found = False
    for value in values:
        if not isinstance(value, Decimal):
            continue
        found = True
        if not value.is_finite():
            return notFinite
        _, digits, exponent = value.as_tuple()
        integerDigits = max(integerDigits, len(digits) + exponent)
        scale = max(scale, -exponent)
    if found and integerDigits + scale > decimalMaxDigits:
        return tooManyDigits
    return None

def exactText(value) -> str | None:
    """The text of a value with all its digits: a decimal without exponent (``format 'f'``)."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return format(value, 'f')
    return str(value)

def typedSeries(name: str, values) -> pl.Series:
    """
    A column with the type polars gives its values; values of several types (some drivers give
    an int and then a float) take their common type, a float or a text, instead of failing.
    """
    try:
        return pl.Series(name, values)
    except (TypeError, OverflowError):
        return pl.Series(name, values, strict=False)

def textSeries(name: str, values) -> pl.Series:
    """A column of text with the exact text of each value; nulls stay null."""
    return pl.Series(name, [exactText(value) for value in values], dtype=pl.String)

def rowsToFrameWithNotes(description, rows) -> tuple[pl.DataFrame, dict]:
    """
    Return the rows fetched from a cursor as a DataFrame, and the columns of numbers that were
    kept as exact text.

    Repeated column names (``SELECT a.id, b.id``) are numbered (``uniqueColumnNames``); before,
    the later column replaced the earlier one. A column whose values have several types (some
    drivers give an int and then a float) takes their common type, a float or a text, instead
    of failing.

    A column of decimals that polars cannot hold (``decimalsProblem``), and any column that
    polars fails to build, is kept as the exact text of its values instead of failing the
    statement or losing values: never as a float, which would lose digits. A warning names the
    column and the reason, without its values.

    Args:
        description: The ``cursor.description`` of the query.
        rows (list): The rows fetched.

    Returns:
        tuple[pl.DataFrame, dict]: The result, and the reason of each column kept as text
        (``tooManyDigits``, ``notFinite`` or ``notConvertible``), by column name.
    """
    columnNames = uniqueColumnNames(desc[0] for desc in description)
    columns = list(zip(*rows)) if rows else [()] * len(columnNames)
    series = []
    textNumbers = {}
    for name, values in zip(columnNames, columns):
        reason = decimalsProblem(values)
        if reason is None:
            try:
                series.append(typedSeries(name, values))
                continue
            except (Exception, PanicException) as exc:
                #A panic of polars is not an Exception: it would stop the execution
                logging.warning(f"Column '{name}': polars could not build it ({type(exc).__name__})")
                reason = notConvertible
        logging.warning(f"Column '{name}' is kept as exact text: {reason}")
        series.append(textSeries(name, values))
        textNumbers[name] = reason
    return pl.DataFrame(series), textNumbers
