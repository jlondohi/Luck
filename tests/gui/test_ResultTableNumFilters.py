# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for MyResultTable.filterNumColumn (numeric filters of the results grid).

The method is called with a fake table (``self``): only the attributes it uses
are provided, so the whole MainWindow is not needed.
"""
import importlib
from decimal import Decimal
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.AppPaths import AppPaths
from MyPackages.MyResultTable import MyResultTable
from MyPackages.YamlHandler import YamlHandler
from helpers.fakes import FakeConfig, makeFakeQtParent

#The package exports a class with the module's name, so take the module itself
resultTableModule = importlib.import_module('MyPackages.MyResultTable')


@pytest.fixture
def table():
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = pl.DataFrame({'id': [123456789, 123456790, 123456791], 'name': ['a', 'b', 'c']})
    fake.df_bkp = None
    return fake


def shownIds(table) -> list:
    [filtered] = table.loadData.call_args.args
    return filtered['id'].to_list()


def testEqualFilterOnLargeIdsReturnsOneRow(table):
    MyResultTable.filterNumColumn(table, 'id', 'num_equal', '123456789')

    assert shownIds(table) == [123456789]
    assert table.df_bkp is not None


def testGreaterFilterOnLargeIds(table):
    MyResultTable.filterNumColumn(table, 'id', 'greater', '123456789')

    assert shownIds(table) == [123456790, 123456791]


@pytest.mark.parametrize('text', ['abc', '1,5', ''])
def testInvalidValueWarnsAndDoesNotFilter(table, text):
    MyResultTable.filterNumColumn(table, 'id', 'num_equal', text)

    table.showInvalidNumber.assert_called_once_with(text)
    table.loadData.assert_not_called()
    assert table.df_bkp is None


def testInvalidNumberMessage(qtbot, monkeypatch):
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(resultTableModule, 'QMessageBox', messageBox)
    fake = MagicMock(name='MyResultTable')
    fake.i18nNes = lambda *keys: '.'.join(keys)

    MyResultTable.showInvalidNumber(fake, 'abc')

    shown = messageBox.return_value
    shown.setText.assert_called_once_with('tab-result.filter-value-num.invalid')
    shown.setInformativeText.assert_called_once_with('abc')
    shown.exec.assert_called_once()


#------------------------------------------------------------------
# Between, top 10 and averages
#------------------------------------------------------------------
@pytest.fixture
def withNulls():
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = pl.DataFrame({
        'id': [5, None, 1, 12, 3, None, 8, 2, 11, 7, 4, 10, 9, 6],
        'amount': [Decimal('1.25'), None, Decimal('3.50'), Decimal('0.10'), None, Decimal('2.00'),
                   Decimal('9.99'), Decimal('1.00'), None, Decimal('4.75'), Decimal('3.49'),
                   Decimal('3.51'), Decimal('0.00'), Decimal('5.00')],
    })
    fake.df_bkp = None
    return fake


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testTheFourFiltersHaveMenuTexts(qtbot, srcPath, language):
    """Without a text the action was taken as a separator and never shown."""
    profile = MagicMock(name='profile')
    profile.__getitem__.side_effect = lambda key: (['#111111', '#222222', '#333333']
                                                   if key == 'result-trafficlight' else '#444444')
    parent = makeFakeQtParent(i18nNes=YamlHandler(str(AppPaths(srcPath).i18nDir / f'{language}.yaml')).getNested,
                              cfg_session=FakeConfig({'internal_profile': 'test'}),
                              dict_profiles={'test': profile})
    resultTable = MyResultTable(parent.appContext)
    qtbot.addWidget(resultTable)

    texts = dict((kind, text) for text, kind in resultTable.numFilterActions if kind)

    for kind in ('between', 'top_10', 'above_avg', 'below_avg'):
        assert isinstance(texts[kind], str) and texts[kind].strip(), kind


def testBetweenIncludesBothLimits(table):
    MyResultTable.filterNumColumn(table, 'id', 'between', ('123456789', '123456790'))

    assert shownIds(table) == [123456789, 123456790]
    assert table.df_bkp is not None


def testBetweenKeepsTheFullPrecisionOfLargeIntegers():
    big = 2 ** 53
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = pl.DataFrame({'id': [big, big + 1, big + 2]})
    fake.df_bkp = None

    MyResultTable.filterNumColumn(fake, 'id', 'between', (str(big + 1), str(big + 1)))

    assert shownIds(fake) == [big + 1]


def testBetweenOnDecimalsLeavesTheNullsOut(withNulls):
    MyResultTable.filterNumColumn(withNulls, 'amount', 'between', ('3.49', '3.51'))

    [filtered] = withNulls.loadData.call_args.args
    assert filtered['amount'].to_list() == [Decimal('3.50'), Decimal('3.49'), Decimal('3.51')]


@pytest.mark.parametrize('limits', [('abc', '5'), ('1', ''), ('1,5', '9')])
def testBetweenWithAnInvalidLimitWarnsAndDoesNotFilter(table, limits):
    MyResultTable.filterNumColumn(table, 'id', 'between', limits)

    [invalid] = [limit for limit in limits if limit in ('abc', '', '1,5')]
    table.showInvalidNumber.assert_called_once_with(invalid)
    table.loadData.assert_not_called()
    assert table.df_bkp is None


def testTopTenLeavesTheNullsOut(withNulls):
    MyResultTable.filterNumColumn(withNulls, 'id', 'top_10', None)

    assert shownIds(withNulls) == [12, 11, 10, 9, 8, 7, 6, 5, 4, 3]


def testTopTenWithFewerValuesShowsThemAll(withNulls):
    MyResultTable.filterNumColumn(withNulls, 'amount', 'top_10', None)

    [filtered] = withNulls.loadData.call_args.args
    assert filtered.height == 10
    assert filtered['amount'].null_count() == 0
    assert filtered['amount'].to_list()[0] == Decimal('9.99')


def testAboveAndBelowAverageLeaveTheNullsOut(withNulls):
    #Average of the 12 ids that are not null: 6.5
    MyResultTable.filterNumColumn(withNulls, 'id', 'above_avg', None)
    above = shownIds(withNulls)
    MyResultTable.filterNumColumn(withNulls, 'id', 'below_avg', None)
    below = shownIds(withNulls)

    assert sorted(above) == [7, 8, 9, 10, 11, 12]
    assert sorted(below) == [1, 2, 3, 4, 5, 6]


def testRestoreReturnsToTheOriginalTable(withNulls):
    original = withNulls.model.ResultDF

    MyResultTable.filterNumColumn(withNulls, 'id', 'top_10', None)
    MyResultTable.restoreTable(withNulls)

    [restored] = withNulls.loadData.call_args.args
    assert restored.equals(original)
    assert withNulls.loadData.call_args.kwargs == {'drop_bkp': True}


def testBetweenAsksForTextLimits(monkeypatch):
    """The limits are typed as text: getDouble allowed one decimal and about 2*10**9 at most."""
    dialog = MagicMock(name='QInputDialog')
    dialog.getText.side_effect = [('2.25', True), ('9007199254740993', True)]
    monkeypatch.setattr(resultTableModule, 'QInputDialog', dialog)
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = pl.DataFrame({'id': [1]})
    fake.i18nNes = lambda *keys: '.'.join(keys)

    MyResultTable.showNumFilterInput(fake, 0, 'between')

    dialog.getDouble.assert_not_called()
    fake.filterNumColumn.assert_called_once_with('id', 'between', ('2.25', '9007199254740993'))
