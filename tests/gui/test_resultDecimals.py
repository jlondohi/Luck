# SPDX-License-Identifier: GPL-3.0-or-later
"""Decimal columns are shown as numbers, and a large scale without its last zeros.

A column of exact decimals (``pl.Decimal``) is aligned and colored as the floats. With a scale
larger than 4, such as ``DECIMAL(38, 15)``, a cell shows its value without the zeros after its
last decimal; with a scale of 4 or less, it shows its scale. The header gives the type of each
column, so the scale can still be read. The tooltip of a cell, the copies, sorting and filters
keep the exact value. The real MainWindow of test_MainWindow is used (temporary user folder,
mocked ODBC).
"""
from decimal import Decimal

import polars as pl
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from test_resultTablePaint import cellOption


@pytest.fixture
def decimals(mainWindow):
    """A result with a large scale, a small scale and a float."""
    table = mainWindow.current_result
    frame = pl.DataFrame(
        {'rate': [Decimal('1.5'), Decimal('0'), Decimal('1234567.25'), None],
         'price': [Decimal('1500.50'), Decimal('20'), Decimal('3.1'), Decimal('0')],
         'ratio': [0.5, 1.25, 2.0, 3.5]},
        schema={'rate': pl.Decimal(38, 15), 'price': pl.Decimal(10, 2), 'ratio': pl.Float64})
    table.loadData(frame, 'result')
    return table


def shown(table, row, column, role=Qt.ItemDataRole.DisplayRole):
    return table.model.data(table.model.index(row, column), role)


def testALargeScaleIsShownWithoutItsLastZeros(decimals):
    assert [shown(decimals, row, 0) for row in range(4)] == ['1.5', '0', '1234567.25', 'None']


def testASmallScaleIsShownAsTheDatabaseDefinesIt(decimals):
    assert [shown(decimals, row, 1) for row in range(4)] == ['1500.50', '20.00', '3.10', '0.00']


def testTheTooltipOfACellKeepsTheExactValue(decimals):
    assert shown(decimals, 0, 0, Qt.ItemDataRole.ToolTipRole) == '1.500000000000000'
    assert shown(decimals, 1, 0, Qt.ItemDataRole.ToolTipRole) == '0E-15'


def testTheHeaderGivesTheTypeOfEachColumn(decimals):
    header = decimals.model.headerData

    assert [header(column, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole) for column in range(3)] == \
        ['Decimal(38, 15)', 'Decimal(10, 2)', 'Float64']
    assert header(0, Qt.Orientation.Horizontal) == 'rate'


def testADecimalColumnIsAlignedAndColoredAsTheFloats(decimals, monkeypatch):
    delegate = decimals.delegate
    painted = {}
    original = type(delegate).__mro__[1].paint

    def record(self, painter, option, index):
        painted[index.column()] = (option.displayAlignment, option.palette.color(option.palette.ColorRole.Text))
        return original(self, painter, option, index)

    monkeypatch.setattr(type(delegate).__mro__[1], 'paint', record)
    decimals.viewport().update()
    decimals.viewport().grab()

    assert painted[0] == painted[1] == painted[2]
    assert painted[0][0] == delegate.alignLeft
    assert painted[0][1] == QColor(delegate.profile['result-color_float'])
    assert delegate.typeColor(pl.Decimal(38, 15)) == QColor(delegate.profile['result-color_float'])


def testTheCopyKeepsTheExactValue(decimals):
    decimals.selectionModel().select(decimals.model.index(0, 0),
                                     decimals.selectionModel().SelectionFlag.Select)

    decimals.copySelectedValue()

    assert QApplication.clipboard().text().strip() == '1.500000000000000'


def testANarrowDecimalIsShortenedFromItsCompactText(decimals):
    table = decimals
    table.loadData(pl.DataFrame({'big': [Decimal('5321662823697237632.92372387823600')]},
                                schema={'big': pl.Decimal(38, 14)}), 'result')
    table.setColumnWidth(0, 70)

    text = table.delegate.shortNumberText(*cellOption(table, 0, 0))

    assert text.startswith('5') and '…' in text and not text.endswith('0')


def testSortingKeepsTheDecimalsAndTheirScale(decimals):
    decimals.loadData(decimals.model.ResultDF.sort('rate', descending=True, nulls_last=True))

    assert [shown(decimals, row, 0) for row in range(4)] == ['1234567.25', '1.5', '0', 'None']
    assert decimals.model.ResultDF.schema['rate'] == pl.Decimal(38, 15)
