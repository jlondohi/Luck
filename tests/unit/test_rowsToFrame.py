"""Tests of AsyncExecute.rowsToFrame: the rows of a cursor as a DataFrame."""
import datetime as dt
from decimal import Decimal

import polars as pl
import pytest

from MyPackages.AsyncExecute import rowsToFrame, uniqueColumnNames


def describe(*names):
    """A cursor description with these column names."""
    return [(name, None, None, None, None, None, True) for name in names]


def testRepeatedColumnNamesKeepEveryColumn():
    """SELECT a.id, b.id: the second column replaced the first one."""
    frame = rowsToFrame(describe('id', 'id', 'name'), [(1, 2, 'x')])

    assert frame.columns == ['id', 'id_2', 'name']
    assert frame.row(0) == (1, 2, 'x')


@pytest.mark.parametrize('names, expected', [
    (['a', 'b'], ['a', 'b']),
    (['id', 'id', 'id'], ['id', 'id_2', 'id_3']),
    (['id', 'id', 'id_2'], ['id', 'id_2', 'id_2_2']),
    ([1, 1], ['1', '1_2']),
])
def testUniqueColumnNames(names, expected):
    assert uniqueColumnNames(names) == expected


@pytest.mark.parametrize('values, dtype, expected', [
    ((1, 2.5), pl.Float64, [1.0, 2.5]),
    ((1, None, 2.5), pl.Float64, [1.0, None, 2.5]),
    ((1, 'x'), pl.String, ['1', 'x']),
])
def testAColumnWithSeveralTypesTakesTheirCommonType(values, dtype, expected):
    """It raised TypeError and the query failed."""
    frame = rowsToFrame(describe('v'), [(value,) for value in values])

    assert frame.schema['v'] == dtype
    assert frame['v'].to_list() == expected


def testAMixedValueAfterManyRowsIsKept():
    frame = rowsToFrame(describe('v'), [(1,)] * 500 + [(2.5,)])

    assert frame['v'].dtype == pl.Float64 and frame['v'][-1] == 2.5


def testAnAllNullColumnHasTheNullType():
    assert rowsToFrame(describe('a'), [(None,), (None,)]).schema['a'] == pl.Null


def testDecimalsWithSeveralScalesTakeTheLargestOne():
    frame = rowsToFrame(describe('d'), [(Decimal('1.5'),), (Decimal('2.25'),), (Decimal('3'),)])

    assert frame.schema['d'] == pl.Decimal(38, 2)
    assert frame['d'].to_list() == [Decimal('1.50'), Decimal('2.25'), Decimal('3.00')]


def testTheTypesOfTheDriverAreKept():
    row = (1, 1.5, 'a', Decimal('1.25'), dt.date(2026, 1, 1), dt.datetime(2026, 1, 1, 8), True, b'\x00')
    frame = rowsToFrame(describe(*'abcdefgh'), [row])

    assert list(frame.schema.values()) == [pl.Int64, pl.Float64, pl.String, pl.Decimal(38, 2),
                                           pl.Date, pl.Datetime('us'), pl.Boolean, pl.Binary]
    assert frame.row(0) == row


def testNoRowsGiveTheColumnsWithoutRows():
    frame = rowsToFrame(describe('a', 'a'), [])

    assert frame.columns == ['a', 'a_2'] and frame.height == 0
