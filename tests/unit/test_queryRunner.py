# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of MyPackages.core.queryRunner: one statement on a cursor, as the window and the
silent mode run it. A fake cursor stands for the database: no Qt and no ODBC driver."""
import decimal

import polars as pl
import pyodbc
import pytest

from MyPackages.core.queryRunner import (StatementResult, driverError, executeStatement,
                                         fetchResult, runStatement, unreadableNumberColumns)
from helpers.fakes import UnreadableNumberCursor


class FakeCursor:
    """A cursor that returns `rows` for any statement, or raises `error`."""

    def __init__(self, rows=None, names=('n',), error=None, fetchError=None):
        self.rows = rows
        self.names = names
        self.error = error
        self.fetchError = fetchError
        self.executed = []
        self.description = None

    def execute(self, query):
        self.executed.append(query)
        if self.error:
            raise self.error
        self.description = [(name,) for name in self.names] if self.rows is not None else None

    def fetchall(self):
        if self.fetchError:
            raise self.fetchError
        return list(self.rows)

    def fetchmany(self, size):
        if self.fetchError:
            raise self.fetchError
        return list(self.rows[:size])


def testAStatementWithRowsGivesItsFrame():
    cursor = FakeCursor(rows=[(1, 'a'), (2, 'b')], names=('id', 'name'))

    result = runStatement(cursor, 'SELECT id, name FROM t')

    assert result.ok and result.error == '' and not result.truncated
    assert result.frame.equals(pl.DataFrame({'id': [1, 2], 'name': ['a', 'b']}))
    assert cursor.executed == ['SELECT id, name FROM t']
    assert result.seconds >= 0


def testAStatementWithoutRowsGivesNoFrame():
    result = runStatement(FakeCursor(rows=None), 'CREATE TABLE t (n INT)')

    assert result == StatementResult(True, seconds=result.seconds)


def testWithoutFetchTheRowsAreNotRead():
    cursor = FakeCursor(rows=[(1,)], fetchError=AssertionError('fetched'))

    result = runStatement(cursor, 'SELECT 1', fetch=False)

    assert result.ok and result.frame is None


@pytest.mark.parametrize('rows, truncated, kept', [(3, False, 3), (4, False, 4), (5, True, 4)])
def testTheLimitKeepsItsRowsAndTellsWhenThereAreMore(rows, truncated, kept):
    cursor = FakeCursor(rows=[(number,) for number in range(rows)])

    result = runStatement(cursor, 'SELECT n FROM t', limit=4)

    assert result.truncated is truncated
    assert result.frame.height == kept


def testAnErrorOfTheDatabaseGivesItsMessage():
    error = pyodbc.ProgrammingError('42000', '[42000] Syntax error near FROM (1) (SQLExecDirectW)')

    result = runStatement(FakeCursor(error=error), 'SELEC 1')

    assert not result.ok and result.frame is None
    assert result.error == '[42000] Syntax error near FROM (1) (SQLExecDirectW)'


def testAnErrorWhileFetchingIsAFailure():
    result = runStatement(FakeCursor(rows=[(1,)], fetchError=RuntimeError('connection lost')), 'SELECT 1')

    assert (result.ok, result.error, result.frame) == (False, 'connection lost', None)


def testTheStepsCanRunApart():
    cursor = FakeCursor(rows=[(7,)])

    assert executeStatement(cursor, 'SELECT 7').ok
    assert fetchResult(cursor).frame.item() == 7


def testAnInterruptionIsNotCaught():
    with pytest.raises(KeyboardInterrupt):
        runStatement(FakeCursor(error=KeyboardInterrupt()), 'SELECT 1')


@pytest.mark.parametrize('error, text', [
    (pyodbc.Error('HY000', 'the message'), 'the message'),
    (pyodbc.Error('only one argument'), 'only one argument'),
    (ValueError('plain'), 'plain'),
])
def testTheTextOfAnError(error, text):
    assert driverError(error) == text


def testDecimalsKeptAsTextAreToldInTheResult():
    """A NaN of a numeric column stopped the conversion with a panic of polars."""
    from decimal import Decimal
    cursor = FakeCursor(rows=[(Decimal('NaN'), 1)], names=('amount', 'n'))

    result = runStatement(cursor, 'SELECT amount, n FROM t')

    assert result.ok and result.frame['amount'].to_list() == ['NaN']
    assert result.textNumbers == {'amount': 'not-finite'}


def testAResultWithoutTextNumbersHasNone():
    assert runStatement(FakeCursor(rows=[(1,)]), 'SELECT n').textNumbers == {}


# --- Decimals that pyodbc cannot read ---------------------------------------------------

def testADecimalThatCannotBeReadGivesAClearMessage():
    """pyodbc raises decimal.InvalidOperation for a NaN of PostgreSQL: its own message says nothing."""
    cursor = UnreadableNumberCursor(['amount', 'name', 'rate'], decimals={'amount', 'rate'})

    result = runStatement(cursor, 'SELECT amount, name, rate FROM t')

    assert not result.ok and result.frame is None
    assert result.unreadableNumbers == ('amount', 'rate')
    assert 'NaN or infinity' in result.error and 'Numeric columns: amount, rate.' in result.error
    assert 'CAST(amount AS VARCHAR)' in result.error
    assert 'ConversionSyntax' not in result.error


def testTheQueryIsNotChangedNorRunAgain():
    cursor = UnreadableNumberCursor(['amount'], decimals={'amount'})

    fetchResult(cursor.execute('SELECT amount FROM t'), limit=10)
    runStatement(cursor, 'SELECT amount FROM u')

    assert cursor.executed == ['SELECT amount FROM t', 'SELECT amount FROM u']


@pytest.mark.parametrize('error, description', [
    (ValueError('other'), [('amount', decimal.Decimal)]),
    (decimal.InvalidOperation([decimal.ConversionSyntax]), [('name', str)]),
    (decimal.InvalidOperation([decimal.ConversionSyntax]), None),
])
def testOtherErrorsKeepTheirMessage(error, description):
    assert unreadableNumberColumns(error, description) is None
    assert driverError(error, description) == str(error)


def testAnErrorWithoutTheDescriptionKeepsItsMessage():
    error = decimal.InvalidOperation([decimal.ConversionSyntax])

    assert driverError(error) == "[<class 'decimal.ConversionSyntax'>]"
    assert 'Numeric columns: amount.' in driverError(error, [('amount', decimal.Decimal)])


def testOtherResultsHaveNoUnreadableNumbers():
    assert runStatement(FakeCursor(rows=[(1,)]), 'SELECT n').unreadableNumbers == ()
