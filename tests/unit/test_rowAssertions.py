# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of MyPackages.core.rowAssertions: the conditions on the rows of a statement written
in the comments of a script (``--#assert``), and of countRows, which counts the rows of a
statement without keeping them. No Qt and no ODBC driver."""
import pytest

from MyPackages.core.queryRunner import countRows
from MyPackages.core.rowAssertions import (AssertionSyntaxError, failedAssertions, parseAssertion,
                                           statementAssertions)
from MyPackages.core.sqlText import cleanSql, splitSqlStatements


class ConsumingCursor:
    """A cursor whose rows are consumed by fetchmany, as a database cursor."""

    def __init__(self, rows=None):
        self.description = [('n',)] if rows is not None else None
        self.rows = list(rows or [])

    def fetchmany(self, size):
        taken, self.rows = self.rows[:size], self.rows[size:]
        return taken


# --- Conditions ---------------------------------------------------------------------------

@pytest.mark.parametrize('condition, rows, expected', [
    ('empty', 0, True), ('empty', 1, False),
    ('not empty', 0, False), ('not empty', 3, True),
    ('NOT   EMPTY', 1, True),
    ('rows = 2', 2, True), ('rows == 2', 3, False),
    ('rows != 2', 3, True), ('rows <> 2', 2, False),
    ('rows < 5', 4, True), ('rows <= 5', 5, True), ('rows > 5', 5, False), ('rows >= 5', 5, True),
    ('ROWS>=10', 9, False),
])
def testTheConditionsCompareTheRows(condition, rows, expected):
    assert parseAssertion(condition).holds(rows) is expected


@pytest.mark.parametrize('condition', ['', 'rows', 'rows = ', 'rows = -1', 'rows ~ 2', 'nonempty',
                                       'rows = 2 and rows < 5', 'count > 1'])
def testAnUnknownConditionIsAnError(condition):
    with pytest.raises(AssertionSyntaxError):
        parseAssertion(condition)


def testTheTextOfAConditionIsKeptForTheMessages():
    assert parseAssertion('  rows   >=  3 ').text == 'rows >= 3'


def testFailedAssertionsAreTheOnesNotMet():
    conditions = [parseAssertion('not empty'), parseAssertion('rows < 3'), parseAssertion('rows != 4')]

    assert [condition.text for condition in failedAssertions(conditions, 4)] == ['rows < 3', 'rows != 4']
    assert failedAssertions(conditions, 1) == []


# --- Place of the assertions --------------------------------------------------------------

def texts(found):
    return [[condition.text for condition in conditions] for conditions in found]


def testAnAssertionBelongsToTheNextStatement():
    text = ('--#- Loads\n'
            '--#assert empty\n'
            'SELECT * FROM errors;\n'
            '-- an ordinary comment\n'
            'SELECT 1;\n'
            '--#assert rows >= 1\n'
            '--#assert rows < 100\n'
            'SELECT * FROM t;\n')

    found = statementAssertions(text)

    assert texts(found) == [['empty'], [], ['rows >= 1', 'rows < 100']]
    assert len(found) == len(splitSqlStatements(cleanSql(text)))


def testAnAssertionInsideAStatementBelongsToIt():
    text = 'SELECT *\n  --#assert not empty\nFROM t;\nSELECT 2;'

    assert texts(statementAssertions(text)) == [['not empty'], []]


def testAnAssertionAfterTheLastStatementBelongsToNone():
    assert texts(statementAssertions('SELECT 1;\n--#assert empty\n')) == [[]]


def testAssertionsInsideQuotesOrBlockCommentsAreNotRead():
    text = "SELECT '--#assert empty' AS x;\n/* --#assert empty */ SELECT 2;"

    assert texts(statementAssertions(text)) == [[], []]


def testAnInvalidAssertionIsAnError():
    with pytest.raises(AssertionSyntaxError):
        statementAssertions('--#assert rows about 3\nSELECT 1;')


def testAWordThatStartsLikeTheMarkIsNotAnAssertion():
    assert texts(statementAssertions('--#assertion of the team\nSELECT 1;')) == [[]]


def testTheCarriageReturnOfALineIsIgnored():
    assert texts(statementAssertions('--#assert empty\r\nSELECT 1;\r\n')) == [['empty']]


# --- Counting the rows --------------------------------------------------------------------

def testCountRowsReadsEveryRowInBatches():
    cursor = ConsumingCursor([(n,) for n in range(25)])

    assert countRows(cursor, batchSize=10) == 25
    assert cursor.rows == []


def testCountRowsOfAStatementWithoutRowsIsNone():
    assert countRows(ConsumingCursor(None)) is None


def testCountRowsOfAnEmptyResultIsZero():
    assert countRows(ConsumingCursor([])) == 0
