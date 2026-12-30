# SPDX-License-Identifier: GPL-3.0-or-later
"""
The sum and the average of the numbers of a selection of cells, without Qt.

Whole numbers and decimals are added exactly; the total is a float only when a column of the
selection is. Texts, dates, true or false, empty cells and NaN are ignored.
"""
import math
from decimal import Decimal, localcontext
from typing import NamedTuple

import polars as pl

#Decimals shown of a sum or an average, and the digits kept while they are calculated
shownDecimals = 2
exactDigits = 80


class SelectionTotals(NamedTuple):
    """The totals of a selection.

    Attributes:
        total (int | Decimal | float): The sum of its numbers.
        average (Decimal | float): Their average.
        count (int): How many numbers were added.
    """
    total: object
    average: object
    count: int


def columnTotal(series: pl.Series) -> tuple:
    """
    Return the sum of the numbers of `series` and how many they are.

    Args:
        series (pl.Series): A column of numbers.

    Returns:
        tuple: (sum, count).
    """
    series = series.drop_nulls()
    if series.dtype.is_float():
        series = series.drop_nans()
        return series.sum() or 0.0, series.len()
    if series.dtype.is_integer():
        #A sum of 64 bits would wrap around without an error
        return int(series.cast(pl.Int128).sum() or 0), series.len()
    #Added by Python: a sum of polars holds only 38 digits
    return sum(series.to_list(), Decimal(0)), series.len()


def selectionTotals(frame: pl.DataFrame, bands) -> SelectionTotals | None:
    """
    Return the sum and the average of the numbers of the selected cells.

    Args:
        frame (pl.DataFrame): The data of the table.
        bands (iterable): (first row, last row, column intervals) of the selection, where each
            cell is only once.

    Returns:
        SelectionTotals | None: The totals; None when no selected cell has a number.
    """
    totals, count = [], 0
    with localcontext() as context:
        context.prec = exactDigits
        for first, last, columnSpans in bands:
            for spanFirst, spanLast in columnSpans:
                for series in frame[first:last + 1, spanFirst:spanLast + 1].get_columns():
                    if not series.dtype.is_numeric():
                        continue
                    total, numbers = columnTotal(series)
                    if numbers:
                        totals.append(total)
                        count += numbers
        if not count:
            return None
        if any(isinstance(total, float) for total in totals):
            total = math.fsum(float(total) for total in totals)
            return SelectionTotals(total, total / count, count)
        total = sum(totals)
        return SelectionTotals(total, Decimal(total) / count, count)


def totalText(number) -> str:
    """
    Return `number` for the status bar: with separators of thousands and at most two decimals,
    without the last zeros. One that would look like zero keeps its first two digits, and a float
    too large for its decimals is written with its exponent.
    """
    if isinstance(number, int):
        return f'{number:,}'
    if isinstance(number, float) and not math.isfinite(number):
        return str(number)
    size = abs(number)
    if isinstance(number, float) and size >= 1e15:
        return f'{number:.6g}'
    if number and round(size, shownDecimals) == 0:
        return f'{number:.2g}'
    text = f'{number:,.{shownDecimals}f}'.rstrip('0').rstrip('.')
    return '0' if text == '-0' else text
