# SPDX-License-Identifier: GPL-3.0-or-later
"""Integration test: SQL preparation -> execution (mocked pyodbc) -> results model.

Chains the real components the way MainWindow does, without building the
window: cleanQ prepares the text, AsyncExecute runs it against a fake
connection, and the emitted DataFrame is shown by PolarsModel.
"""
from types import SimpleNamespace

import polars as pl

from MyPackages.AsyncExecute import AsyncExecute
from MyPackages.MyResultTable import PolarsModel
from MyPackages.utils import execute_methods
from helpers.fakes import FakeConnection, FakeCursor, makeFakeQtParent


def testQueryResultReachesTheResultsModel(qtbot):
    cursor = FakeCursor(columns=['id', 'name'], rows=[(1, 'Luck'), (2, 'Wolf')])
    parent = makeFakeQtParent(conn=FakeConnection(cursor), tabInfo={'tab_1': {'fetched': None}})
    #The model takes the texts and settings of the fake window as its context
    model = PolarsModel(pl.DataFrame(), SimpleNamespace(i18nNes=parent.i18nNes, cfg_app=parent.cfg_app))

    def showResult(data, tabName, kind):
        if kind == 'result':
            model.setDataFrame(data)

    executor = AsyncExecute('tab_1', parent)
    executor.status.connect(showResult)
    query = execute_methods.cleanQ(parent, 'SELECT id, name -- columns\nFROM dogs')
    executor.prepareTask(pl.DataFrame([{
        'status': '', 'query': query, 'params': '{}', 'shape': '', 'time': '',
        'resources': '', 'error': '', 'cls': 'console', 'saveAs': False,
    }]))

    executor.run()

    assert cursor.executed == ['SELECT id, name \nFROM dogs']
    assert (model.rowCount(), model.columnCount()) == (2, 2)
    assert [model.data(model.index(row, 1)) for row in range(2)] == ['Luck', 'Wolf']
