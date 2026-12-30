# SPDX-License-Identifier: GPL-3.0-or-later
"""The sum and the average of the numbers of a selection."""
import datetime as dt
import time
from decimal import Decimal

import polars as pl
import pytest

from MyPackages.core.selectionTotals import selectionTotals, totalText

everything = [(0, 10**9, [(0, 10**6)])]


def totals(values, dtype=None):
    result = selectionTotals(pl.DataFrame({'v': pl.Series(values, dtype=dtype)}), everything)
    return result and tuple(result)


@pytest.mark.parametrize('values, dtype, expected', [
    ([1, 2, 6], pl.Int64, (9, Decimal(3), 3)),
    ([1, None, 2], pl.Int8, (3, Decimal('1.5'), 2)),
    ([100, 100], pl.Int8, (200, Decimal(100), 2)),
    ([2**63 - 1, 2**63 - 1], pl.Int64, (2**64 - 2, Decimal(2**63 - 1), 2)),
    ([0.5, 1.0, None], pl.Float64, (1.5, 0.75, 2)),
    ([1.0, float('nan')], pl.Float64, (1.0, 1.0, 1)),
    ([Decimal('0.10'), Decimal('0.20')], pl.Decimal(10, 2), (Decimal('0.30'), Decimal('0.15'), 2)),
    ([Decimal('9' * 38), Decimal('9' * 38)], pl.Decimal(38, 0), (Decimal(2 * (10**38 - 1)), Decimal('9' * 38), 2))])
def testNumbersAreAddedWithoutLosingDigits(values, dtype, expected):
    assert totals(values, dtype) == expected


@pytest.mark.parametrize('values', [['1', '2'], [dt.date(2026, 1, 1)] * 2, [True, False], [None, None], []])
def testWithoutNumbersThereAreNoTotals(values):
    assert totals(values) is None


def testEachCellOfSeparateRangesIsCountedOnce():
    frame = pl.DataFrame({'id': [1, 2, 3], 'name': ['a', 'b', 'c'], 'kg': [10.5, 20.5, 30.0]})

    #The first row whole, and the weight of the last one
    assert tuple(selectionTotals(frame, [(0, 0, [(0, 2)]), (2, 2, [(2, 2)])])) == (41.5, 41.5 / 3, 3)


def testWholeNumbersAndDecimalsGiveAnExactTotal():
    frame = pl.DataFrame({'a': [1], 'b': pl.Series([Decimal('0.1')], dtype=pl.Decimal(5, 1))})

    assert tuple(selectionTotals(frame, everything)) == (Decimal('1.1'), Decimal('0.55'), 2)


def testALargeSelectionIsFast():
    frame = pl.DataFrame({f'c{i}': pl.Series(range(10_000), dtype=pl.Decimal(38, 4)) for i in range(20)})
    start = time.perf_counter()

    assert selectionTotals(frame, everything).count == 200_000
    assert time.perf_counter() - start < 2


@pytest.mark.parametrize('number, text', [
    (1234567, '1,234,567'), (-5, '-5'), (Decimal('1234.500'), '1,234.5'), (Decimal(1) / 3, '0.33'),
    (0.1 + 0.2, '0.3'), (0.0, '0'), (1234.5678, '1,234.57'), (0.004, '0.004'),
    (Decimal('-0.0021'), '-0.0021'), (0.007, '0.01'), (1.23456789e17, '1.23457e+17'), (1e20, '1e+20'), (Decimal('0.00000012'), '1.2e-7'), (float('inf'), 'inf')])
def testTheTotalsAreWrittenShort(number, text):
    assert totalText(number) == text
