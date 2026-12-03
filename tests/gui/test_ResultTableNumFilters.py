"""Tests for MyResultTable.filterNumColumn (numeric filters of the results grid, LUCK-032).

The method is called with a fake table (``self``): only the attributes it uses
are provided, so the whole MainWindow is not needed.
"""
import importlib
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.MyResultTable import MyResultTable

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
