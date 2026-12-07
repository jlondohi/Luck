"""PyQt6 model tests for MyResultTable.PolarsModel (results grid data model)."""
import polars as pl
import pytest
from PyQt6.QtCore import QModelIndex, Qt

from MyPackages.MyResultTable import PolarsModel
from helpers.fakes import FakeConfig, fakeI18n, makeFakeQtParent


def makeModel(df: pl.DataFrame, truncateAfter=None) -> PolarsModel:
    parent = makeFakeQtParent(cfg_app=FakeConfig({'truncate-after': truncateAfter}))
    return PolarsModel(df, parent)


@pytest.fixture
def sampleData() -> pl.DataFrame:
    return pl.DataFrame({'id': [1, 2, 3], 'text': ['short', 'a much longer value', None]})


def testModelPassesQtConsistencyChecks(qtmodeltester, sampleData):
    """LUCK-055: rowCount/columnCount ignored the parent index."""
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


def testSetDataFrameResetsTheModel(qtbot, sampleData):
    model = makeModel(sampleData)

    with qtbot.waitSignal(model.modelReset, timeout=1000):
        model.setDataFrame(pl.DataFrame({'only': [10]}))

    assert (model.rowCount(), model.columnCount()) == (1, 1)
    assert model.data(model.index(0, 0)) == '10'
