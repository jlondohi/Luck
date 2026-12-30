# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of MyPackages.core.resultCompare: two results matched on key columns give their
added, removed and changed rows. No Qt."""
import polars as pl
import pytest

from MyPackages.core.resultCompare import CompareError, compareFrames

before = pl.DataFrame({'id': [1, 2, 3, 4], 'amount': [10.0, 20.0, None, 40.0],
                       'name': ['a', 'b', 'c', 'd'], 'old': [0, 0, 0, 0]})
after = pl.DataFrame({'id': [2, 3, 4, 5], 'amount': [20.0, 30.0, 40.0, 50.0],
                      'name': ['b', 'c', 'D', 'e'], 'new': [1, 1, 1, 1]})


def testTheSummaryCountsEachKindOfRow():
    result = compareFrames(before, after, ['id'])

    assert (result.firstRows, result.secondRows) == (4, 4)
    assert (result.added, result.removed, result.changed, result.unchanged) == (1, 1, 2, 1)
    assert (result.onlyFirst, result.onlySecond) == (['old'], ['new'])


def testTheDifferencesListRemovedAddedAndEachChangedColumn():
    result = compareFrames(before, after, ['id'])

    assert result.differences.columns == ['change', 'id', 'column', 'first', 'second']
    assert result.differences.rows() == [
        ('removed', '1', '', None, None),
        ('added', '5', '', None, None),
        ('changed', '3', 'amount', None, '30.0'),
        ('changed', '4', 'name', 'd', 'D'),
    ]


def testTwoNullsAreEqualAndANullKeyMatchesANullKey():
    first = pl.DataFrame({'k': [None, 'x'], 'v': [None, 1]})
    second = pl.DataFrame({'k': [None, 'x'], 'v': [None, 1]})

    result = compareFrames(first, second, ['k'])

    assert (result.added, result.removed, result.changed, result.unchanged) == (0, 0, 0, 2)
    assert result.differences.height == 0


def testSeveralKeyColumnsIdentifyARow():
    first = pl.DataFrame({'year': [2025, 2025, 2026], 'month': [1, 2, 1], 'n': [1, 2, 3]})
    second = pl.DataFrame({'year': [2025, 2026, 2026], 'month': [1, 1, 2], 'n': [1, 4, 5]})

    result = compareFrames(first, second, ['year', 'month'])

    assert result.differences.rows() == [
        ('removed', '2025', '2', '', None, None),
        ('added', '2026', '2', '', None, None),
        ('changed', '2026', '1', 'n', '3', '4'),
    ]


def testKeysAndValuesOfDifferentTypesAreComparedAsText():
    first = pl.DataFrame({'id': [1, 2], 'v': [1, 2]})
    second = pl.DataFrame({'id': ['1', '2'], 'v': ['1', '3']})

    result = compareFrames(first, second, ['id'])

    assert result.differences.rows() == [('changed', '2', 'v', '2', '3')]


def testEqualResultsHaveNoDifference():
    result = compareFrames(before, before, ['id', 'name'])

    assert (result.added, result.removed, result.changed, result.unchanged) == (0, 0, 0, 4)


def testEmptyResultsCanBeCompared():
    empty = before.clear()

    result = compareFrames(empty, before, ['id'])

    assert (result.added, result.removed) == (4, 0)


@pytest.mark.parametrize('keys, message', [
    ([], 'at least one key'),
    (['missing'], 'has no column missing'),
    (['id', 'old'], 'second result has no column old'),
    (['change'], 'cannot be named change'),
])
def testInvalidKeysAreAnError(keys, message):
    with pytest.raises(CompareError, match=message):
        compareFrames(before, after, keys)


def testARepeatedKeyIsAnError():
    repeated = pl.DataFrame({'id': [1, 1], 'v': [1, 2]})

    with pytest.raises(CompareError, match='repeated in the first result'):
        compareFrames(repeated, after, ['id'])
