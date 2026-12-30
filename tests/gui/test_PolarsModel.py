# SPDX-License-Identifier: GPL-3.0-or-later
"""PyQt6 model tests for MyResultTable.PolarsModel (results grid data model)."""
import polars as pl
import pytest
from PyQt6.QtCore import QModelIndex, Qt

from MyPackages.MyResultTable import PolarsModel
from types import SimpleNamespace

from helpers.fakes import FakeConfig, fakeI18n


def makeModel(df: pl.DataFrame, truncateAfter=None) -> PolarsModel:
    """The model built from a context, without a window."""
    context = SimpleNamespace(i18nNes=fakeI18n, cfg_app=FakeConfig({'truncate-after': truncateAfter}))
    return PolarsModel(df, context)


@pytest.fixture
def sampleData() -> pl.DataFrame:
    return pl.DataFrame({'id': [1, 2, 3], 'text': ['short', 'a much longer value', None]})


def testModelPassesQtConsistencyChecks(qtmodeltester, sampleData):
    """rowCount/columnCount ignored the parent index."""
    qtmodeltester.check(makeModel(sampleData), force_py=True)


def testCellsHaveNoChildren(sampleData):
    model = makeModel(sampleData)
    cell = model.index(0, 0)

    assert (model.rowCount(cell), model.columnCount(cell)) == (0, 0)


def testTheTopLevelCountsDoNotChange(sampleData):
    model = makeModel(sampleData)

    assert (model.rowCount(QModelIndex()), model.columnCount(QModelIndex())) == (3, 2)


def testEmptyResultPassesQtConsistencyChecks(qtmodeltester):
    qtmodeltester.check(makeModel(pl.DataFrame({'id': []}, schema={'id': pl.Int64})), force_py=True)


def testDimensionsAndHeaders(sampleData):
    model = makeModel(sampleData)

    assert (model.rowCount(), model.columnCount()) == (3, 2)
    assert model.headerData(1, Qt.Orientation.Horizontal) == 'text'
    assert model.headerData(2, Qt.Orientation.Vertical) == '2'


def testLongValuesAreTruncatedOnlyForDisplay(sampleData):
    model = makeModel(sampleData, truncateAfter=6)
    index = model.index(1, 1)

    assert model.data(index) == f"a much {fakeI18n('tab-result', 'cell', 'truncated')}"
    assert model.data(index, Qt.ItemDataRole.ToolTipRole) == 'a much longer value'


class UnreadableFrame:
    """Stands in for the DataFrame of the model: reading a cell fails."""
    def __getitem__(self, key):
        raise AssertionError('the cell was read')


@pytest.mark.parametrize('role', [Qt.ItemDataRole.FontRole, Qt.ItemDataRole.TextAlignmentRole,
                                  Qt.ItemDataRole.BackgroundRole, Qt.ItemDataRole.ForegroundRole,
                                  Qt.ItemDataRole.CheckStateRole, Qt.ItemDataRole.DecorationRole,
                                  Qt.ItemDataRole.SizeHintRole])
def testRolesWithoutAValueDoNotReadTheCell(sampleData, role):
    """Qt asks for about eight roles per painted cell; each one converted the value to text."""
    model = makeModel(sampleData)
    index = model.index(0, 0)
    model.ResultDF = UnreadableFrame()

    assert model.data(index, role) is None


def testSetDataFrameResetsTheModel(qtbot, sampleData):
    model = makeModel(sampleData)

    with qtbot.waitSignal(model.modelReset, timeout=10000):
        model.setDataFrame(pl.DataFrame({'only': [10]}))

    assert (model.rowCount(), model.columnCount()) == (1, 1)
    assert model.data(model.index(0, 0)) == '10'


def testNumbersAreNotTruncatedByLength():
    """A number cut by length lost its decimals; its cell shortens it keeping its scale."""
    model = makeModel(pl.DataFrame({'small': [0.023424234878801023], 'whole': [1234567890123]}), truncateAfter=6)

    assert model.data(model.index(0, 0)) == str(0.023424234878801023)
    assert model.data(model.index(0, 1)) == '1234567890123'
