# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of core.queryRows: the rows of a cursor as a DataFrame."""
import datetime as dt
from decimal import Decimal

import polars as pl
import pytest

from MyPackages.core import queryRows
from MyPackages.core.queryRows import rowsToFrameWithNotes, uniqueColumnNames


def rowsToFrame(description, rows):
    """The frame alone, without the columns kept as text."""
    return rowsToFrameWithNotes(description, rows)[0]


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


#Decimals that polars cannot hold are kept as exact text
#--------------------------------------------------------
reportNumber = Decimal('5321662823697237632.92372387823687236788234823')


@pytest.mark.parametrize('values, texts, reason', [
    ([reportNumber, Decimal('1.5')], ['5321662823697237632.92372387823687236788234823', '1.5'], 'too-many-digits'),
    ([Decimal('NaN'), Decimal('2')], ['NaN', '2'], 'not-finite'),
    ([Decimal('Infinity'), Decimal('-Infinity')], ['Infinity', '-Infinity'], 'not-finite'),
    ([Decimal('0.' + '0' * 40 + '1')], ['0.' + '0' * 40 + '1'], 'too-many-digits'),
    ([Decimal('1E+50')], ['1' + '0' * 50], 'too-many-digits'),
    ([Decimal('1.5'), Decimal('1E-40')], ['1.5', '0.' + '0' * 39 + '1'], 'too-many-digits'),
])
def testDecimalsThatPolarsCannotHoldAreKeptAsExactText(values, texts, reason):
    frame, textNumbers = rowsToFrameWithNotes(describe('d', 'n'), [(value, i) for i, value in enumerate(values)])

    assert frame.schema == pl.Schema({'d': pl.String, 'n': pl.Int64})
    assert frame['d'].to_list() == texts
    assert textNumbers == {'d': reason}


def testALongIntegerBesideManyDecimalsIsNotTurnedIntoANull():
    """polars kept 30 integer digits with a scale of 10 as a null, without any error."""
    frame, textNumbers = rowsToFrameWithNotes(describe('d'), [(Decimal('1' * 30),), (Decimal('0.' + '1' * 10),)])

    assert frame['d'].to_list() == ['1' * 30, '0.' + '1' * 10]
    assert textNumbers == {'d': 'too-many-digits'}


@pytest.mark.parametrize('values', [
    [Decimal('1' * 38)], [Decimal('0.' + '1' * 38)], [Decimal('1.' + '1' * 37)],
    [Decimal('1' * 28), Decimal('0.' + '1' * 10)],
])
def testDecimalsOfUpTo38DigitsStayDecimals(values):
    frame, textNumbers = rowsToFrameWithNotes(describe('d'), [(value,) for value in values])

    assert frame['d'].dtype == pl.Decimal
    assert frame['d'].to_list() == values
    assert textNumbers == {}


def testNullsStayNullInAColumnKeptAsText():
    frame, _ = rowsToFrameWithNotes(describe('d'), [(reportNumber,), (None,)])

    assert frame['d'].to_list() == [str(reportNumber), None]


def testRowsToFrameStillGivesOnlyTheFrame():
    frame = rowsToFrame(describe('d'), [(Decimal('NaN'),)])

    assert isinstance(frame, pl.DataFrame) and frame['d'].to_list() == ['NaN']


def testTheWarningNamesTheColumnWithoutItsValues(caplog):
    with caplog.at_level('WARNING'):
        rowsToFrameWithNotes(describe('amount'), [(reportNumber,)])

    assert "Column 'amount' is kept as exact text: too-many-digits" in caplog.text
    assert '5321662823697237632' not in caplog.text


def testAColumnThatPolarsCannotBuildIsKeptAsText(monkeypatch):
    """A panic of polars is not an Exception, so nothing caught it."""
    from polars.exceptions import PanicException
    realSeries = queryRows.typedSeries

    def series(name, values):
        if name == 'odd':
            raise PanicException('index out of bounds')
        return realSeries(name, values)

    monkeypatch.setattr(queryRows, 'typedSeries', series)
    frame, textNumbers = rowsToFrameWithNotes(describe('odd', 'n'), [(1, 2)])

    assert frame.row(0) == ('1', 2)
    assert textNumbers == {'odd': 'not-convertible'}
