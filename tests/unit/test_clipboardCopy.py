# SPDX-License-Identifier: GPL-3.0-or-later
"""The copy functions of the results grid keep their text and no longer read the
cells one by one.

The methods are called with a fake table (``self``): only the attributes they use are
provided, and the clipboard is a mock. ``cellByCellText`` is the text the methods built
before the copy was built by columns (``str()`` of every cell, tabs between values, new lines between rows),
so every test checks that the copied text did not change.
"""
from datetime import date, datetime, time
from decimal import Decimal
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.MyResultTable import MyResultTable

frame = pl.DataFrame({
    'id': [1, 2, None],
    'name': ['Acme S.A.', 'ñandú', None],
    'amount': [Decimal('1.50'), None, Decimal('-3.25')],
    'ratio': [0.1 + 0.2, None, 2.0],
    'day': [date(2026, 12, 6), None, date(2024, 3, 13)],
    'moment': [datetime(2026, 12, 6, 19, 57, 1, 5), None, datetime(2024, 3, 13)],
    'hour': [time(1, 2), None, time(23, 59, 59)],
    'active': [True, False, None],
    'empty': [None, None, None],
})


def cellByCellText(data: pl.DataFrame, withHeader: bool = False) -> str:
    """The text built by the copy functions before the copy was built by columns."""
    rows = ['\t'.join(str(data[i, j]) for j in range(data.width)) for i in range(data.height)]
    text = '\n'.join(rows)
    return '\t'.join(data.columns) + '\n' + text if withHeader else text


@pytest.fixture
def table():
    fake = MagicMock(name='MyResultTable')
    fake.model.ResultDF = frame
    #A rectangular selection: every copied cell is selected
    fake.selectedCellMask.return_value = None
    return fake


def copiedText(table) -> str:
    [text] = table.app.clipboard.return_value.setText.call_args.args
    return text


def selectRow(table, row):
    index = table.selectionModel.return_value.currentIndex.return_value
    index.isValid.return_value = True
    index.row.return_value = row


def testCopyWholeTable(table):
    MyResultTable.copyWholeTable(table)

    assert copiedText(table) == cellByCellText(frame, withHeader=True)
    assert copiedText(table).splitlines()[0] == '\t'.join(frame.columns)
    assert copiedText(table).splitlines()[3].split('\t')[0] == 'None'


@pytest.mark.parametrize('selected', [frame, frame[[0, 2], [1, 4]], frame[[1], [0]]])
def testCopySelectedValue(table, selected):
    table.copySelected.return_value = selected

    MyResultTable.copySelectedValue(table)

    assert copiedText(table) == cellByCellText(selected)


@pytest.mark.parametrize('selected', [frame, frame[[0, 2], [1, 4]], frame[[1], [0]]])
def testCopySelectedValueWithHeader(table, selected):
    table.copySelected.return_value = selected

    MyResultTable.copySelectedValueH(table)

    assert copiedText(table) == cellByCellText(selected, withHeader=True)


@pytest.mark.parametrize('row', [0, 1, 2])
def testCopySelectedRow(table, row):
    selectRow(table, row)

    MyResultTable.copySelectedRow(table)

    assert copiedText(table) == cellByCellText(frame[[row]])


@pytest.mark.parametrize('row', [0, 1, 2])
def testCopySelectedRowWithHeader(table, row):
    selectRow(table, row)

    MyResultTable.copySelectedRowWithHeader(table)

    assert copiedText(table) == cellByCellText(frame[[row]], withHeader=True)


def testCopyWholeColumnIsUnchanged(table):
    MyResultTable.copyWholeColumn(table, 1)

    assert copiedText(table) == 'name\nAcme S.A.\nñandú\nNone'


def testNothingIsCopiedWithoutData(table):
    table.model.ResultDF = frame.clear()
    table.copySelected.return_value = None

    MyResultTable.copyWholeTable(table)
    MyResultTable.copySelectedValue(table)
    MyResultTable.copySelectedValueH(table)

    table.app.clipboard.return_value.setText.assert_not_called()


def testAListColumnIsCopiedOnOneLine(table):
    """Before the copy was built by columns, a cell of a list column was copied as the text of a polars
    Series, on several lines, which broke the rows of the copied table."""
    table.model.ResultDF = pl.DataFrame({'id': [1], 'values': [[1, 2]]})

    MyResultTable.copyWholeTable(table)

    assert copiedText(table) == 'id\tvalues\n1\t[1, 2]'


def testTheRowsAreNotReadCellByCell(table, monkeypatch):
    """The text is built from DataFrame.rows(), without reading single cells."""
    def cellAccess(*args, **kwargs):
        raise AssertionError('a cell was read one by one')
    monkeypatch.setattr(pl.DataFrame, '__getitem__', cellAccess)
    table.copySelected.return_value = frame
    selectRow(table, 1)

    MyResultTable.copyWholeTable(table)
    MyResultTable.copySelectedValue(table)
    MyResultTable.copySelectedValueH(table)
    MyResultTable.copySelectedRow(table)
    MyResultTable.copySelectedRowWithHeader(table)

    assert table.app.clipboard.return_value.setText.call_count == 5
