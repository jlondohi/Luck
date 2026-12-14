"""Painting and column fitting of the results table, with the real window."""
import polars as pl
import pytest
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
