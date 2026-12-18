"""Databases without tables, refreshed table lists and the tree search.

A real ``MyTreeView`` is built from a context and two mock functions of the metadata
worker, without a window: the worker is not run, its answer is given to
``endUpdateTables`` by hand, and its signals go to a mock window.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QPoint

from MyPackages.MyTreeView import MyTreeView, filterPauseMs
from helpers.fakes import FakeConfig, fakeI18n

iconsDir = Path(__file__).resolve().parents[2] / 'src' / 'resources' / 'icons'


@pytest.fixture
def tree(qtbot):
    context = SimpleNamespace(paths=SimpleNamespace(iconsDir=iconsDir), i18nNes=fakeI18n, list_assist=FakeConfig({}))
    view = MyTreeView(context, MagicMock(name='requestMetadata'), MagicMock(name='verifyConn'))
    qtbot.addWidget(view)
    #The window that shows the tree, which receives its signals
    window = MagicMock(name='window')
    view.window = window
    view.columnsDescribed.connect(window.rememberCompletionColumns)
    view.tablesUpdated.connect(window.saveUpdatedTree)
    view.statusMessage.connect(window.lbl_status.setText)
    view.describedTableChanged.connect(window.tableDescribed.setText)
    view.updateAllRequested.connect(window.downloadTree)
    view.loadData({'tree': {'sales': {'orders': [None, None], 'old_orders': [None, None]},
                            'empty': {},
                            'hr': {'people': [None, None]}}})
    view.resize(300, 400)
    view.show()
    qtbot.waitExposed(view)
    return view


def databaseNames(view) -> list:
    proxy = view.proxyModel
    return [proxy.index(row, 0).data() for row in range(proxy.rowCount())]


def proxyIndexOf(view, database: str, table: str | None = None):
    proxy = view.proxyModel
    for row in range(proxy.rowCount()):
        index = proxy.index(row, 0)
        if index.data() == database:
            if table is None:
                return index
            for child in range(proxy.rowCount(index)):
                childIndex = proxy.index(child, 0, index)
                if childIndex.data() == table:
                    return childIndex
    raise LookupError((database, table))


def itemOf(view, database: str, table: str | None = None):
    return view.treeModel.itemFromIndex(view.proxyModel.mapToSource(proxyIndexOf(view, database, table)))


def openMenuAt(view, index, monkeypatch) -> str:
    """Open the context menu of `index` and return which menu was shown."""
    shown = []
    monkeypatch.setattr(view.menu1, 'exec', lambda *args: shown.append('database'))
    monkeypatch.setattr(view.menu2, 'exec', lambda *args: shown.append('table'))
    view.scrollTo(index)
    view.showMenu(view.visualRect(index).center())
    assert len(shown) == 1
    return shown[0]


#Databases without tables
#------------------------
def testADatabaseWithoutTablesIsADatabase(tree):
    assert MyTreeView.isDatabaseItem(itemOf(tree, 'empty'))
    assert MyTreeView.isDatabaseItem(itemOf(tree, 'sales'))
    assert not MyTreeView.isDatabaseItem(itemOf(tree, 'sales', 'orders'))


def testADatabaseWithoutTablesOffersRefresh(tree, monkeypatch):
    assert openMenuAt(tree, proxyIndexOf(tree, 'empty'), monkeypatch) == 'database'
    tree.verifyConn.return_value = True
    tree.actionUpdate.trigger()
    call = tree.requestMetadata.call_args
    assert (call.args[0], call.kwargs) == ('treeTables', {'payload': 'empty'})


def testATableStillOpensTheTableMenu(tree, monkeypatch):
    tree.expandAll()
    assert openMenuAt(tree, proxyIndexOf(tree, 'sales', 'orders'), monkeypatch) == 'table'


#Refreshing a database
#---------------------
def refresh(view, database, result, error=''):
    view.updating = True
    view.endUpdateTables(database, 1, result, error)


def tablesOf(view, database) -> list:
    item = itemOf(view, database)
    return sorted(item.child(row).text() for row in range(item.rowCount()))


def testRefreshingRemovesTheDeletedTablesAndAddsTheNewOnes(tree):
    refresh(tree, 'sales', ['orders', 'invoices'])
    assert tablesOf(tree, 'sales') == ['invoices', 'orders']
    assert tree.sessionTree['tree']['sales'] == {'orders': [None, None], 'invoices': [None, None]}
    tree.window.saveUpdatedTree.assert_called_with(tree.sessionTree)
    #The other databases are not touched
    assert tablesOf(tree, 'hr') == ['people']


def testRefreshingGivesTheNewTablesToTheAutocompletion(tree):
    refresh(tree, 'sales', ['orders', 'invoices'])
    #The window saves the tree and refreshes the autocompletion (saveUpdatedTree)
    tree.window.saveUpdatedTree.assert_called_once_with(tree.sessionTree)
    tree.window.lbl_status.setText.assert_called_once_with('status-bar.updated-db')


def testADescribedTableGivesItsColumnsToTheAutocompletion(tree):
    import polars as pl
    tree.verifyConn.return_value = True
    tree.requestMetadata.return_value = 7
    tree.describeOfTree('sales.orders', ('sales', 'orders'))
    describe = pl.DataFrame({'name': ['order_id'], 'type': ['int'], 'comment': ['']})

    tree.endDescribe(None, 7, describe, '')

    tree.window.rememberCompletionColumns.assert_called_once_with('sales', 'orders', describe)


def testAFailedOrOlderDescriptionGivesNoColumns(tree):
    import polars as pl
    tree.verifyConn.return_value = True
    tree.requestMetadata.return_value = 7
    tree.describeOfTree('sales.orders', ('sales', 'orders'))
    temp = pl.DataFrame({'status': ['running'], 'table': ['sales.orders'], 'error': ['']})

    tree.endDescribe(temp, 7, None, 'connection lost')
    tree.endDescribe(temp, 6, pl.DataFrame({'name': ['x']}), '')

    tree.window.rememberCompletionColumns.assert_not_called()


def testADatabaseWhoseTablesWereAllDeletedBecomesEmpty(tree):
    refresh(tree, 'hr', [])
    assert tablesOf(tree, 'hr') == []
    assert MyTreeView.isDatabaseItem(itemOf(tree, 'hr'))


@pytest.mark.parametrize('result, error', [(None, 'connection lost'), (['x'], 'syntax error'), (None, '')])
def testAFailedRefreshKeepsTheTables(tree, result, error):
    refresh(tree, 'sales', result, error)
    assert tablesOf(tree, 'sales') == ['old_orders', 'orders']
    assert tree.updating is False


#Copying the name of a table
#---------------------------
@pytest.mark.parametrize('database, table, copied', [
    ('sales', 'orders', 'sales.orders'),
    ('sample.xlsx', 'dogs$', '[dogs$]'),
    ('sample.xlsx', "'my owners$'", '[my owners$]'),
    ('sample.mdb', 'dogs', 'dogs'),
])
def testCopyTableGivesTheNameAQueryUses(tree, database, table, copied):
    from PyQt6.QtWidgets import QApplication
    tree.loadData({'tree': {'sales': {'orders': [None, None]},
                            'sample.xlsx': {'dogs$': [None, None], "'my owners$'": [None, None]},
                            'sample.mdb': {'dogs': [None, None]}}})

    tree.copyTableName(itemOf(tree, database, table))

    assert QApplication.clipboard().text() == copied


#Searching
#---------
def testASearchFiltersAndClearingItShowsEverythingAgain(tree):
    tree.filterTree('peo')
    assert databaseNames(tree) == ['hr']
    tree.filterTree('')
    assert databaseNames(tree) == ['sales', 'empty', 'hr']


def testClearingTheSearchRestoresTheExpandedDatabases(tree):
    tree.expand(proxyIndexOf(tree, 'hr'))
    tree.filterTree('o')
    tree.filterTree('or')
    tree.filterTree('')
    assert tree.isExpanded(proxyIndexOf(tree, 'hr'))
    assert not tree.isExpanded(proxyIndexOf(tree, 'sales'))
    assert tree.expansionState == {}


def testTypingAWordFiltersOnceAfterThePause(tree, qtbot, monkeypatch):
    """Every letter saved the state, filtered the proxy and expanded the matches."""
    filtered = []
    filterTree = tree.filterTree
    monkeypatch.setattr(tree, 'filterTree', lambda text: (filtered.append(text), filterTree(text)))

    for text in ('p', 'pe', 'peo'):
        tree.scheduleFilter(text)
    assert filtered == []
    qtbot.waitUntil(lambda: filtered == ['peo'], timeout=2000)
    qtbot.wait(filterPauseMs + 50)

    assert filtered == ['peo']
    assert databaseNames(tree) == ['hr']


def testClearingTheSearchShowsEverythingAtOnce(tree, qtbot):
    tree.scheduleFilter('peo')
    tree.scheduleFilter('')

    assert databaseNames(tree) == ['sales', 'empty', 'hr']
    qtbot.wait(filterPauseMs + 50)
    assert databaseNames(tree) == ['sales', 'empty', 'hr']  #the pending filter was dropped


def testTheStateIsSavedByDatabaseName(tree):
    tree.expand(proxyIndexOf(tree, 'sales'))
    tree.filterTree('x')
    assert tree.expansionState == {'sales': True, 'empty': False, 'hr': False}


def testTheMenuIsNotOpenedOutsideTheItems(tree, monkeypatch):
    shown = []
    monkeypatch.setattr(tree.menu1, 'exec', lambda *args: shown.append('database'))
    monkeypatch.setattr(tree.menu2, 'exec', lambda *args: shown.append('table'))
    tree.showMenu(QPoint(5, 390))
    assert shown == []
