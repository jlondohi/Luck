# SPDX-License-Identifier: GPL-3.0-or-later
"""Painting and column fitting of the results table, with the real window."""
from decimal import Decimal

import polars as pl
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

from MyPackages.MyResultTable import resizeContentsRows


def testFittingTheColumnsMeasuresALimitedNumberOfRows(mainWindow):
    """Measuring 1000 rows per column took most of the load time of a wide result."""
    assert mainWindow.current_result.horizontalHeader().resizeContentsPrecision() == resizeContentsRows


def testAColumnIsFittedToALongValueInTheMeasuredRows(mainWindow):
    table = mainWindow.current_result
    values = ['a'] * resizeContentsRows
    values[resizeContentsRows - 1] = 'a value much longer than the others'

    table.loadData(pl.DataFrame({'n': values}), 'result')
    longWidth = table.columnWidth(0)
    table.loadData(pl.DataFrame({'n': ['a'] * resizeContentsRows}), 'result')

    assert longWidth > table.columnWidth(0)


@pytest.mark.parametrize('dataType, colorKey', [
    (pl.Int64, 'result-color_number'), (pl.UInt8, 'result-color_number'),
    (pl.Float64, 'result-color_float'), (pl.Boolean, 'result-color_bolean'),
    (pl.String, 'result-color_string'), (pl.Datetime('us'), 'result-color_date'),
    (pl.Date, 'result-color_date'), (pl.Categorical, 'result-color_cat'),
    (pl.List(pl.Int64), 'result-color_text'),
])
def testEachDataTypeTakesTheColorOfTheProfile(mainWindow, dataType, colorKey):
    delegate = mainWindow.current_result.delegate

    assert delegate.typeColor(dataType) == QColor(delegate.profile[colorKey])


def testTheStatusBrushesFollowTheTrafficLightOfTheProfile(mainWindow):
    delegate = mainWindow.current_result.delegate
    executed, running, failed = delegate.profile['result-trafficlight']

    assert [delegate.statusBrushes[state].color() for state in
            (delegate._executed, delegate._running, delegate._failed)] == [
        QColor(executed), QColor(running), QColor(failed)]


#Numbers that do not fit their cell keep their scale
#---------------------------------------------------
def cellOption(table, row, column):
    """The style options the view gives the delegate to paint a cell."""
    from PyQt6.QtWidgets import QStyleOptionViewItem
    option = QStyleOptionViewItem()
    table.initViewItemOption(option)
    index = table.model.index(row, column)
    option.rect = table.visualRect(index)
    return option, index


@pytest.fixture
def numbers(mainWindow):
    """The results table with long numbers, a text and a null, in narrow columns."""
    table = mainWindow.current_result
    frame = pl.DataFrame({'small': [0.023424234878801023], 'whole': [-1234567890123456789],
                          'large': [Decimal('5321662823697237632.923723878236872')],
                          'text': ['a text much longer than its cell'], 'null': pl.Series([None], dtype=pl.Float64)})
    table.loadData(frame, 'result')
    for column in range(frame.width):
        table.setColumnWidth(column, 70)
    return table


def testANarrowNumberKeepsItsDecimalsAndFitsItsCell(numbers):
    option, index = cellOption(numbers, 0, 0)
    text = numbers.delegate.shortNumberText(option, index)

    assert text.startswith('0.0') and text.endswith('\u2026')
    assert option.fontMetrics.horizontalAdvance(text) < option.rect.width()


@pytest.mark.parametrize('column, start, end', [(1, '-1', '789'), (2, '5', '\u2026')])
def testALongIntegerPartIsCutInItsMiddle(numbers, column, start, end):
    option, index = cellOption(numbers, 0, column)
    text = numbers.delegate.shortNumberText(option, index)
    head, cut, rest = text.partition('\u2026')

    assert cut and head.startswith(start) and text.endswith(end)
    assert ('.' in text) == (column == 2)


def testANumberThatFitsAndANullAreNotChanged(numbers):
    numbers.setColumnWidth(0, 400)

    assert numbers.delegate.shortNumberText(*cellOption(numbers, 0, 0)) is None
    assert numbers.delegate.shortNumberText(*cellOption(numbers, 0, 4)) is None


def testOnlyTheNumbersOfAResultArePaintedShortened(numbers, monkeypatch):
    painted = []
    original = numbers.delegate.paintNumber

    def record(painter, option, index, text=None, *args):
        result = original(painter, option, index, text)
        painted.append((index.column(), result))
        return result

    monkeypatch.setattr(numbers.delegate, 'paintNumber', record)
    numbers.viewport().grab()

    assert {column for column, done in painted if done} == {0, 1, 2}
    assert all(column != 3 for column, _ in painted)


def testTheTooltipKeepsTheWholeNumber(numbers):
    assert numbers.model.data(numbers.model.index(0, 2), Qt.ItemDataRole.ToolTipRole) == \
        '5321662823697237632.923723878236872'


#Columns of numbers kept as exact text
#-------------------------------------
@pytest.fixture
def textNumbers(mainWindow):
    """A result with a column of numbers kept as text, shown as the execution shows it."""
    tabName = next(iter(mainWindow.tabInfo))
    frame = pl.DataFrame({'amount': ['5321662823697237632.92372387823687236788234823', 'NaN'], 'n': [1, 2]})
    mainWindow.setTabTextNumbers(tabName, {'amount': 'too-many-digits'})
    mainWindow.reportData(frame, tabName, 'result')
    return mainWindow, mainWindow.tabInfo[tabName]['result']


def testTheHeaderOfANumberKeptAsTextWarnsAndSaysWhy(textNumbers):
    window, table = textNumbers
    header = table.model.headerData

    assert not header(0, Qt.Orientation.Horizontal, Qt.ItemDataRole.DecorationRole).isNull()
    #The tooltip gives the type of the column, then why it is kept as text
    assert header(0, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole) == \
        'String\n' + window.i18nNes('tab-result', 'text-number', 'too-many-digits')
    assert header(1, Qt.Orientation.Horizontal, Qt.ItemDataRole.DecorationRole) is None
    assert header(1, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole) == 'Int64'
    assert header(0, Qt.Orientation.Horizontal) == 'amount'


def testTheStatusBarTellsTheNumbersKeptAsTextAtTheEnd(textNumbers):
    window, _ = textNumbers

    window.endAsyncExecute(window.i18nNes('execution', 'status', 'executed'))

    assert window.lbl_status.text() == window.i18nNes('status-bar', 'text-numbers').format(1)
    window.endAsyncExecute(window.i18nNes('execution', 'status', 'executed'))
    assert window.lbl_status.text() == window.i18nNes('status-bar', 'end')


def testTheMarksStayWhileTheResultIsSortedAndGoWithTheNextResult(textNumbers):
    window, table = textNumbers
    tabName = next(iter(window.tabInfo))

    table.loadData(table.model.ResultDF.sort('n', descending=True))
    assert table.model.textNumbers == {'amount': 'too-many-digits'}

    window.reportData(pl.DataFrame({'amount': [1]}), tabName, 'result')
    assert table.model.textNumbers == {} and table.delegate.textNumbers == {}


def testANumberKeptAsTextIsShortenedAsANumber(textNumbers):
    _, table = textNumbers
    table.setColumnWidth(0, 70)
    option, index = cellOption(table, 0, 0)

    text = table.delegate.shortNumberText(option, index)

    assert '…' in text and '.' in text and text.startswith('5')


def testTheCopyOfAResultKeepsTheMarks(textNumbers):
    window, table = textNumbers
    tabName = next(iter(window.tabInfo))
    tabs = window.tabWidget
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if tabs.widget(i).objectName() == tabName))

    copy = window.copyResultsToWindow()

    assert copy.result.textNumbers == {'amount': 'too-many-digits'}
    assert copy.result.model.headerData(0, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole)
    copy.close()
