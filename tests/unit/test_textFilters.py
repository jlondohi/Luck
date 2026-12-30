# SPDX-License-Identifier: GPL-3.0-or-later
"""Text filters of the results grid search the typed text literally.

"Contains" and "Does not contain" used ``str.contains`` in regular expression mode:
'.' matched any character, so results were wrong without warning, and '(', '[' or
'*' raised an error. The method is called with a fake table (``self``): only the
attributes it uses are provided.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.MyResultTable import MyResultTable

names = ['Acme S.A.', 'SXAX', 'f(x)', 'list[0]', 'a*b', 'plain', None]


@pytest.fixture
def table():
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = pl.DataFrame({'id': list(range(len(names))), 'name': names})
    fake.df_bkp = None
    return fake


def shownNames(table) -> list:
    [filtered] = table.loadData.call_args.args
    return filtered['name'].to_list()


@pytest.mark.parametrize('value, expected', [
    ('S.A.', ['Acme S.A.']),
    ('(', ['f(x)']),
    ('[0]', ['list[0]']),
    ('*', ['a*b']),
    ('.', ['Acme S.A.']),
    ('s.a', ['Acme S.A.']),            #case-insensitive, as before
])
def testContainsSearchesTheTextLiterally(table, value, expected):
    MyResultTable.filterTextColumn(table, 'name', 'contains', value)

    assert shownNames(table) == expected


@pytest.mark.parametrize('value, hidden', [
    ('S.A.', 'Acme S.A.'),
    ('(', 'f(x)'),
    ('[', 'list[0]'),
    ('*', 'a*b'),
])
def testNotContainsHidesOnlyTheRowsWithTheText(table, value, hidden):
    MyResultTable.filterTextColumn(table, 'name', 'not_contains', value)

    #Null values are left out by every text filter, as before
    assert shownNames(table) == [name for name in names if name is not None and name != hidden]


def testTheOriginalDataIsKeptForRestoring(table):
    MyResultTable.filterTextColumn(table, 'name', 'contains', '(')

    assert table.df_bkp is not None
    assert table.df_bkp.height == len(names)


@pytest.mark.parametrize('filterType, value, expected', [
    ('txt_equal', 'plain', ['plain']),
    ('start_with', 'acme', ['Acme S.A.']),
    ('end_with', '(x)', ['f(x)']),
])
def testTheOtherTextFiltersAreUnchanged(table, filterType, value, expected):
    MyResultTable.filterTextColumn(table, 'name', filterType, value)

    assert shownNames(table) == expected
