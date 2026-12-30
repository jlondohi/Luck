# SPDX-License-Identifier: GPL-3.0-or-later
"""The results grid reads the selection by ranges instead of by cells.

``controlC``, ``copySelected`` and ``onSelectionChanged`` are called with a fake table
(``self``) that uses a real ``QTableView`` selection model. The references are the
per-cell Qt queries the methods used before reading by ranges (``selectedIndexes``,
``selectedRows`` and ``selectedColumns``), so every test checks that the kind of copy,
the copied cells and the cell count shown in the status bar did not change.
"""
from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QAbstractTableModel, QItemSelection, QItemSelectionModel, QModelIndex, Qt
from PyQt6.QtWidgets import QTableView

from MyPackages.MyResultTable import MyResultTable
from MyPackages.utils import results_table_methods

rowTotal = 6
columnTotal = 4
frame = pl.DataFrame({
    'id': list(range(rowTotal)),
    'name': [f'name {i}' for i in range(rowTotal)],
    'amount': [i * 1.5 for i in range(rowTotal)],
    'active': [i % 2 == 0 for i in range(rowTotal)],
})
select = QItemSelectionModel.SelectionFlag.Select
deselect = QItemSelectionModel.SelectionFlag.Deselect


class FrameModel(QAbstractTableModel):
    """Minimal model with the attributes of PolarsModel that the methods use."""
    def __init__(self, df):
        super().__init__()
        self.ResultDF = df

    def rowCount(self, parent=QModelIndex()):
        return self.ResultDF.height

    def columnCount(self, parent=QModelIndex()):
        return self.ResultDF.width

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return str(self.ResultDF[index.row(), index.column()])
        return None


def selectBlock(view, top, left, bottom, right, flag=select):
    model = view.model()
    block = QItemSelection(model.index(top, left), model.index(bottom, right))
    view.selectionModel().select(block, flag)


def lastRow():
    return rowTotal - 1


def lastColumn():
    return columnTotal - 1


#Each scenario changes the selection of an empty view
scenarios = {
    'nothing': lambda view: None,
    'one cell': lambda view: selectBlock(view, 2, 1, 2, 1),
    'partial block': lambda view: selectBlock(view, 1, 1, 3, 2),
    'select all': lambda view: view.selectAll(),
    'whole row': lambda view: selectBlock(view, 2, 0, 2, lastColumn()),
    'whole column': lambda view: selectBlock(view, 0, 1, lastRow(), 1),
    'two separate columns': lambda view: (selectBlock(view, 0, 0, lastRow(), 0),
                                          selectBlock(view, 0, 2, lastRow(), 2)),
    'separate cells': lambda view: (selectBlock(view, 0, 0, 0, 0), selectBlock(view, 4, 3, 4, 3)),
    'overlapping blocks': lambda view: (selectBlock(view, 0, 0, 2, 1), selectBlock(view, 1, 1, 3, 2)),
    'row joined from two blocks': lambda view: (selectBlock(view, 1, 0, 1, 1),
                                                selectBlock(view, 1, 2, 1, lastColumn())),
    'column joined from two blocks': lambda view: (selectBlock(view, 0, 3, 2, 3),
                                                   selectBlock(view, 3, 3, lastRow(), 3)),
    'whole table from columns': lambda view: [selectBlock(view, 0, column, lastRow(), column)
                                              for column in range(columnTotal)],
    'whole table from rows': lambda view: [selectBlock(view, row, 0, row, lastColumn())
                                           for row in range(rowTotal)],
    'all but one cell': lambda view: (view.selectAll(), selectBlock(view, 3, 2, 3, 2, deselect)),
    'rows and a column': lambda view: (selectBlock(view, 1, 0, 2, lastColumn()),
                                       selectBlock(view, 0, 3, lastRow(), 3)),
}


@pytest.fixture
def view(qtbot):
    tableView = QTableView()
    qtbot.addWidget(tableView)
    tableView.setModel(FrameModel(frame))
    return tableView


@pytest.fixture
def table(view):
    fake = MagicMock(name='MyResultTable')
    fake.model = view.model()
    fake.selectionModel = view.selectionModel
    fake.selectionBlocks = partial(MyResultTable.selectionBlocks, fake)
    fake.selectionSummary = partial(MyResultTable.selectionSummary, fake)
    fake.selectedCellMask = partial(MyResultTable.selectedCellMask, fake)
    fake.copySelected = partial(MyResultTable.copySelected, fake)
    fake.i18nNes = lambda *keys: ('rows', 'cols') if keys[-1] == 'rows-cols' else '.'.join(keys)
    #The window that shows the table writes its status bar from the counts the table emits
    fake.window = SimpleNamespace(i18nNes=fake.i18nNes, current_fetched=False,
                                  bt_rowsCols=MagicMock(name='bt_rowsCols'),
                                  rowsColsChanged=MagicMock(name='rowsColsChanged'))
    fake.selectionCounted.emit.side_effect = partial(results_table_methods.showRowsCols, fake.window)
    return fake


def shownCount(table) -> str:
    """The text of the status bar, written once, without the totals of the numbers."""
    table.window.bt_rowsCols.setText.assert_called_once()
    return table.window.bt_rowsCols.setText.call_args.args[0].split('   ')[0]


def previousCopyKind(view) -> str:
    """The kind of copy chosen by controlC before reading by ranges."""
    selection = view.selectionModel()
    rowCount, columnCount = view.model().rowCount(), view.model().columnCount()
    if rowCount == columnCount == 1:
        return 'copySelectedValue'
    columns = {index.column() for index in selection.selectedColumns()}
    rows = {index.row() for index in selection.selectedRows()}
    if len(columns) == columnCount and len(rows) == rowCount:
        return 'copyWholeTable'
    if columns or rows:
        return 'copySelectedValueH'
    return 'copySelectedValue'


def previousSelectedData(view):
    """The data returned by copySelected before reading by ranges."""
    indexes = view.selectionModel().selectedIndexes()
    if not indexes:
        return None
    rows = sorted({index.row() for index in indexes})
    columns = sorted({index.column() for index in indexes})
    return view.model().ResultDF[rows, columns]


def previousStatusText(view) -> str:
    """The status bar text set by onSelectionChanged before reading by ranges."""
    count = len(view.selectionModel().selectedIndexes())
    if count <= 1:
        return f'rows: {rowTotal:,}, cols: {columnTotal:,}'
    return f'status-bar.cells: {count:,}'


@pytest.mark.parametrize('scenario', scenarios)
def testCopyKindDoesNotChange(view, table, scenario):
    scenarios[scenario](view)

    MyResultTable.controlC(table)

    expected = previousCopyKind(view)
    for kind in ('copyWholeTable', 'copySelectedValueH', 'copySelectedValue'):
        called = getattr(table, kind).call_count
        assert called == (1 if kind == expected else 0), (kind, expected)


@pytest.mark.parametrize('scenario', scenarios)
def testSelectedDataDoesNotChange(view, table, scenario):
    scenarios[scenario](view)

    data = MyResultTable.copySelected(table)

    expected = previousSelectedData(view)
    if expected is None:
        assert data is None
    else:
        assert data.equals(expected)
        assert data.columns == expected.columns


@pytest.mark.parametrize('scenario', scenarios)
def testStatusBarCountDoesNotChange(view, table, scenario):
    scenarios[scenario](view)

    MyResultTable.onSelectionChanged(table, None, None)

    assert shownCount(table) == previousStatusText(view)


@pytest.mark.parametrize('scenario', scenarios)
def testSummaryMatchesQtQueries(view, table, scenario):
    scenarios[scenario](view)
    selection = view.selectionModel()
    indexes = selection.selectedIndexes()

    summary = MyResultTable.selectionSummary(table)

    assert summary.cellCount == len(indexes)
    assert summary.rows() == sorted({index.row() for index in indexes})
    assert summary.columns() == sorted({index.column() for index in indexes})
    assert summary.fullRowCount == len(selection.selectedRows())
    assert summary.fullColumnCount == len(selection.selectedColumns())


def testOneCellTableIsCopiedAsAValue(qtbot, table):
    oneCell = QTableView()
    qtbot.addWidget(oneCell)
    oneCell.setModel(FrameModel(pl.DataFrame({'id': [7]})))
    oneCell.selectAll()
    table.model = oneCell.model()
    table.selectionModel = oneCell.selectionModel

    MyResultTable.controlC(table)

    table.copySelectedValue.assert_called_once()
    table.copyWholeTable.assert_not_called()


class CellQueryGuard:
    """Selection model that fails if the selection is read cell by cell."""
    def __init__(self, selectionModel):
        self.selectionModel = selectionModel

    def selection(self):
        return self.selectionModel.selection()

    def __getattr__(self, name):
        if name in ('selectedIndexes', 'selectedRows', 'selectedColumns'):
            raise AssertionError(f'{name}() reads the selection cell by cell')
        return getattr(self.selectionModel, name)


def testSelectionIsNotReadCellByCell(view, table):
    view.selectAll()
    guard = CellQueryGuard(view.selectionModel())
    table.selectionModel = lambda: guard

    MyResultTable.controlC(table)
    data = MyResultTable.copySelected(table)
    MyResultTable.onSelectionChanged(table, None, None)

    table.copyWholeTable.assert_called_once()
    assert data.equals(frame)
    assert shownCount(table) == f'status-bar.cells: {rowTotal * columnTotal:,}'


#Selections that are not a rectangle: the copied text leaves empty the cells
##that were not selected, and "copy as filter" only uses the selected values, with the
##single quotes doubled.
def referenceText(view, withHeader=False) -> str:
    """The copied text built cell by cell from Qt's selected indexes."""
    indexes = view.selectionModel().selectedIndexes()
    selected = {(index.row(), index.column()) for index in indexes}
    rows = sorted({row for row, _ in selected})
    columns = sorted({column for _, column in selected})
    df = view.model().ResultDF
    lines = ['\t'.join(str(df[row, column]) if (row, column) in selected else '' for column in columns)
             for row in rows]
    if withHeader:
        lines.insert(0, '\t'.join(df.columns[column] for column in columns))
    return '\n'.join(lines)


def copiedText(table) -> str:
    [text] = table.app.clipboard.return_value.setText.call_args.args
    return text


@pytest.mark.parametrize('scenario', [name for name in scenarios if name != 'nothing'])
def testOnlyTheSelectedCellsAreCopied(view, table, scenario):
    scenarios[scenario](view)

    MyResultTable.copySelectedValue(table)
    assert copiedText(table) == referenceText(view)

    MyResultTable.copySelectedValueH(table)
    assert copiedText(table) == referenceText(view, withHeader=True)


def testAnLShapedSelectionLeavesTheOtherCellsEmpty(view, table):
    #Rows 1 and 2 of the first two columns, and the whole column 'name'
    selectBlock(view, 1, 0, 2, 1)
    selectBlock(view, 0, 1, lastRow(), 1)

    MyResultTable.copySelectedValue(table)

    assert copiedText(table).split('\n') == ['\tname 0', '1\tname 1', '2\tname 2', '\tname 3', '\tname 4', '\tname 5']


@pytest.mark.parametrize('scenario', ['one cell', 'partial block', 'select all', 'whole row'])
def testARectangleNeedsNoMask(view, table, scenario):
    scenarios[scenario](view)

    assert MyResultTable.selectedCellMask(table) is None


@pytest.fixture
def filterTable(qtbot, table):
    quoted = QTableView()
    qtbot.addWidget(quoted)
    quoted.setModel(FrameModel(pl.DataFrame({
        'name': ["O'Brien", "D'Arcy", 'Plain'],
        'id': [1, 2, 3],
    })))
    table.model = quoted.model()
    table.selectionModel = quoted.selectionModel
    return quoted


def testCopyAsFilterDoublesTheSingleQuotes(filterTable, table):
    selectBlock(filterTable, 0, 0, 0, 0)

    MyResultTable.copyAsFilter(table)

    assert copiedText(table) == "name = 'O''Brien'"


def testCopyAsFilterDoublesTheQuotesOfEveryValue(filterTable, table):
    selectBlock(filterTable, 0, 0, 2, 0)

    MyResultTable.copyAsFilter(table)

    assert copiedText(table) == "name IN ('O''Brien', 'D''Arcy', 'Plain')"


def testCopyAsFilterOnlyUsesTheSelectedCells(filterTable, table):
    #L shape: 'name' of the first row, and 'id' of the three rows
    selectBlock(filterTable, 0, 0, 0, 0)
    selectBlock(filterTable, 0, 1, 2, 1)

    MyResultTable.copyAsFilter(table)

    assert copiedText(table) == "name = 'O''Brien'\nAND id IN (1, 2, 3)"

