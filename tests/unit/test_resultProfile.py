# SPDX-License-Identifier: GPL-3.0-or-later
"""The profile of a result: per column, its type, nulls, distinct values, range, most frequent
values and a histogram of the numbers, computed with Polars and without Qt."""
import datetime as dt

import polars as pl
import pytest

from MyPackages.core.resultProfile import (histogram, histogramBars, profileColumns,
                                           profileFrame, topValues)


def profileOf(frame) -> dict:
    """The profile rows, by column name."""
    return {row['column']: row for row in profileFrame(frame).to_dicts()}


def testEveryColumnIsTextAndInTheOrderOfTheResult():
    profile = profileFrame(pl.DataFrame({'b': [1], 'a': ['x']}))

    assert profile.columns == list(profileColumns)
    assert profile['column'].to_list() == ['b', 'a']
    assert all(dtype == pl.String for dtype in profile.dtypes)


def testNumbersWithNulls():
    row = profileOf(pl.DataFrame({'n': [5, None, 1, 5, None]}))['n']

    assert (row['type'], row['rows'], row['nulls'], row['null-percent'], row['distinct']) == ('Int64', '5', '2', '40.0', '2')
    assert (row['min'], row['max']) == ('1', '5')
    assert row['top-values'] == '5 (2), 1 (1)'
    assert row['histogram'] == histogramBars[4] + histogramBars[0] * 6 + histogramBars[-1]


def testFloatsLeaveNanOutOfTheRangeButCountIt():
    row = profileOf(pl.DataFrame({'f': [1.5, float('nan'), 2.25, None]}))['f']

    assert (row['min'], row['max']) == ('1.5', '2.25')
    assert row['distinct'] == '3'
    assert 'nan (1)' in row['top-values']
    assert len(row['histogram']) == 8


def testTextsDatesAndBooleans():
    profile = profileOf(pl.DataFrame({
        't': ['b', 'a', 'b', None],
        'd': [dt.date(2026, 1, 2), None, dt.date(2025, 5, 1), dt.date(2026, 1, 2)],
        'ok': [True, False, True, True]}))

    assert (profile['t']['min'], profile['t']['max'], profile['t']['top-values']) == ('a', 'b', 'b (2), a (1)')
    assert (profile['d']['min'], profile['d']['max']) == ('2025-05-01', '2026-01-02')
    assert profile['ok']['top-values'] == 'True (3), False (1)'
    assert profile['t']['histogram'] == profile['d']['histogram'] == profile['ok']['histogram'] == ''


def testNestedColumnsHaveOnlyTheirCounts():
    row = profileOf(pl.DataFrame({'l': [[1], None, [2, 3]]}))['l']

    assert (row['rows'], row['nulls']) == ('3', '1')
    assert row['distinct'] == row['min'] == row['top-values'] == row['histogram'] == ''


def testAColumnOfNullsOnly():
    row = profileOf(pl.DataFrame({'x': pl.Series([None, None], dtype=pl.Int64)}))['x']

    assert (row['nulls'], row['null-percent'], row['distinct'], row['min'], row['top-values'], row['histogram']) == \
        ('2', '100.0', '0', '', '', '')


def testAnEmptyResultKeepsItsColumns():
    profile = profileFrame(pl.DataFrame({'a': pl.Series([], dtype=pl.Int64), 'b': pl.Series([], dtype=pl.String)}))

    assert profile.select('column', 'rows', 'nulls', 'null-percent', 'distinct', 'min').rows() == [
        ('a', '0', '0', '', '0', ''), ('b', '0', '0', '', '0', '')]


def testAResultWithoutColumnsHasAnEmptyProfile():
    profile = profileFrame(pl.DataFrame())

    assert profile.is_empty() and profile.columns == list(profileColumns)


def testAPartialResultIsProfiledOnTheRowsItHas():
    full = pl.DataFrame({'n': list(range(100))})

    row = profileOf(full.head(10))['n']

    assert (row['rows'], row['max']) == ('10', '9')


def testTiesOfNumbersFollowTheirValue():
    assert topValues(pl.Series('n', [10, 2, 1, 2, 10, 1])) == '1 (2), 2 (2), 10 (2)'


def testTheMostFrequentValuesAreLimitedAndTiesFollowTheText():
    series = pl.Series('v', ['c', 'a', 'b', 'd', 'e', 'f', 'a'])

    assert topValues(series) == 'a (2), b (1), c (1), d (1), e (1)'
    assert topValues(pl.Series('v', [None], dtype=pl.String)) == ''


def testAColumnNamedLikeTheCountsIsProfiled():
    row = profileOf(pl.DataFrame({'value': [1, 1], 'count': [2, 3]}))

    assert row['value']['top-values'] == '1 (2)'
    assert row['count']['top-values'] == '2 (1), 3 (1)'


@pytest.mark.parametrize('values, expected', [
    ([], ''), ([None], ''), ([7, 7, 7], histogramBars[-1]), ([float('inf'), 1.0], histogramBars[-1]),
    ([0, 10], histogramBars[-1] + histogramBars[0] * 6 + histogramBars[-1])])
def testTheHistogram(values, expected):
    dtype = pl.Float64 if any(isinstance(value, float) for value in values) else pl.Int64
    assert histogram(pl.Series('n', values, dtype=dtype)) == expected
