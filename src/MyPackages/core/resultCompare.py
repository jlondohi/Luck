# SPDX-License-Identifier: GPL-3.0-or-later
"""
The comparison of two results, without Qt.

Two results are matched on key columns chosen by the user. A row whose key is only in the
second result is added, one only in the first is removed, and a row in both is changed
when one of the other common columns has a different value (two nulls are equal). The
differences are listed one per line: a changed row gives one line per changed column, with
its value in each result, as text.

The comparison covers the rows it is given: when a result is partial (more rows than the
fetch limit), only its fetched rows are compared, and the window says so.
"""
from dataclasses import dataclass, field

import polars as pl

#Columns of the differences, after the key columns
changeColumn = 'change'
columnColumn = 'column'
firstColumn = 'first'
secondColumn = 'second'
#The kinds of change
added, removed, changed = 'added', 'removed', 'changed'


class CompareError(ValueError):
    """The results cannot be compared on the chosen keys."""


@dataclass
class CompareResult:
    """
    The comparison of two results.

    Attributes:
        differences (pl.DataFrame): One line per difference: the change, the key columns,
            the changed column and its value in each result (text).
        firstRows (int): Rows of the first result.
        secondRows (int): Rows of the second result.
        added (int): Rows only in the second result.
        removed (int): Rows only in the first result.
        changed (int): Rows in both with a different value.
        unchanged (int): Rows in both with the same values.
        onlyFirst (list[str]): Columns only in the first result (not compared).
        onlySecond (list[str]): Columns only in the second result (not compared).
    """
    differences: pl.DataFrame
    firstRows: int
    secondRows: int
    added: int
    removed: int
    changed: int
    unchanged: int
    onlyFirst: list = field(default_factory=list)
    onlySecond: list = field(default_factory=list)


def textValues(expression: pl.Expr) -> pl.Expr:
    """Return the values of `expression` as text, as the differences show them."""
    return expression.cast(pl.String, strict=False)


def checkKeys(frame: pl.DataFrame, keys: list[str], label: str) -> None:
    """Raise CompareError when `frame` lacks a key column or repeats a key."""
    missing = [key for key in keys if key not in frame.columns]
    if missing:
        raise CompareError(f"The {label} result has no column {', '.join(missing)}")
    if frame.select(keys).is_duplicated().any():
        raise CompareError(f"The key {', '.join(keys)} is repeated in the {label} result")


def compareFrames(first: pl.DataFrame, second: pl.DataFrame, keys: list[str]) -> CompareResult:
    """
    Compare `second` with `first` on the key columns `keys`.

    Args:
        first (pl.DataFrame): The first result.
        second (pl.DataFrame): The second result.
        keys (list[str]): The columns that identify a row; present in both and unique.

    Returns:
        CompareResult: The differences and their summary.

    Raises:
        CompareError: When there is no key, a key column is missing or a key is repeated.
    """
    keys = list(keys)
    if not keys:
        raise CompareError('Choose at least one key column')
    reserved = [key for key in keys if key in (changeColumn, columnColumn, firstColumn, secondColumn)]
    if reserved:
        raise CompareError(f"A key column cannot be named {', '.join(reserved)}")
    checkKeys(first, keys, 'first')
    checkKeys(second, keys, 'second')
    common = [name for name in first.columns if name in second.columns and name not in keys]
    onlyFirst = [name for name in first.columns if name not in second.columns]
    onlySecond = [name for name in second.columns if name not in first.columns]

    #The keys as text in both results, so that an integer key matches a decimal one
    left = first.select([textValues(pl.col(key)).alias(key) for key in keys] +
                        [pl.col(name).alias(f'{name}\x00first') for name in common] +
                        [pl.lit(True).alias('\x00inFirst')])
    right = second.select([textValues(pl.col(key)).alias(key) for key in keys] +
                          [pl.col(name).alias(f'{name}\x00second') for name in common] +
                          [pl.lit(True).alias('\x00inSecond')])
    joined = left.join(right, on=keys, how='full', coalesce=True, nulls_equal=True)
    inFirst = pl.col('\x00inFirst').fill_null(False)
    inSecond = pl.col('\x00inSecond').fill_null(False)

    lines = []
    emptyText = pl.lit(None, dtype=pl.String)
    for kind, condition in ((removed, inFirst & ~inSecond), (added, ~inFirst & inSecond)):
        lines.append(joined.filter(condition).select(
            [pl.lit(kind).alias(changeColumn)] + [pl.col(key) for key in keys] +
            [pl.lit('').alias(columnColumn), emptyText.alias(firstColumn), emptyText.alias(secondColumn)]))
    both = joined.filter(inFirst & inSecond)
    changedRows = pl.Series([False] * both.height, dtype=pl.Boolean)
    for name in common:
        a, b = pl.col(f'{name}\x00first'), pl.col(f'{name}\x00second')
        #Values of the same type, or two numbers, are compared as they are; others as text
        typeA, typeB = both.schema[f'{name}\x00first'], both.schema[f'{name}\x00second']
        if typeA == typeB or (typeA.is_numeric() and typeB.is_numeric()):
            differs = both.select((~a.eq_missing(b)).alias('d'))['d']
        else:
            differs = both.select((~textValues(a).eq_missing(textValues(b))).alias('d'))['d']
        changedRows = changedRows | differs
        lines.append(both.filter(differs).select(
            [pl.lit(changed).alias(changeColumn)] + [pl.col(key) for key in keys] +
            [pl.lit(name).alias(columnColumn), textValues(a).alias(firstColumn),
             textValues(b).alias(secondColumn)]))
    differences = pl.concat(lines, how='vertical') if lines else pl.DataFrame()
    order = {removed: 0, added: 1, changed: 2}
    differences = differences.sort(
        [pl.col(changeColumn).replace_strict(order, return_dtype=pl.Int8)] + keys, nulls_last=True,
        maintain_order=True)
    changedCount = int(changedRows.sum()) if both.height else 0
    return CompareResult(
        differences=differences, firstRows=first.height, secondRows=second.height,
        added=int(joined.select((~inFirst & inSecond).sum()).item()),
        removed=int(joined.select((inFirst & ~inSecond).sum()).item()),
        changed=changedCount, unchanged=both.height - changedCount,
        onlyFirst=onlyFirst, onlySecond=onlySecond)
