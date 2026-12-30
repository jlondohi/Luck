# SPDX-License-Identifier: GPL-3.0-or-later
"""Table assistants in the context menu of the tree.

The developer chose the assistants with few result columns that do not change the
table. They run in the metadata worker, like the DESCRIBE of a clicked table, and their
result is shown in the result table of the ecosystem tab, limited to the fetch limit; a
running query does not block them. A real ``MyTreeView`` is built from a context and two
mock functions of the metadata worker, without a window; the answers of the worker are
given by hand, and its signals go to a mock window.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pytest
import yaml
from PyQt6.QtWidgets import QApplication

from MyPackages.MyTreeView import MyTreeView, ingestionCountQuery, treeAssistants
from helpers.fakes import FakeConfig, fakeI18n

srcDir = Path(__file__).resolve().parents[2] / 'src'
status, table, error = 'execution.header.status', 'execution.header.table', 'execution.header.error'


def genericAssistants() -> dict:
    """The assistants of a new installation."""
    with open(srcDir / 'resources' / 'settings' / 'config_assistant.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)


def bundledAssistants() -> dict:
    """The assistants of a new installation with the default pack."""
    with open(srcDir / 'resources' / 'packs' / 'default' / 'config_assistant.yaml', encoding='utf-8') as file:
        return {**genericAssistants(), **yaml.safe_load(file)}


@pytest.fixture
def tree(qtbot):
    #A mutable stand-in for the context, so a test can give other assistants
    context = SimpleNamespace(paths=SimpleNamespace(iconsDir=srcDir / 'resources' / 'icons'), i18nNes=fakeI18n,
                              list_assist=FakeConfig(bundledAssistants()),
                              cfg_session=FakeConfig({'fetch-limit': 25}))
    verifyConn = MagicMock(name='verifyConn', return_value=True)
    requestMetadata = MagicMock(name='requestMetadata')
    requestMetadata.side_effect = lambda *args: requestMetadata.call_count
    view = MyTreeView(context, requestMetadata, verifyConn)
    qtbot.addWidget(view)
    #The window that shows the tree, which receives its signals; no query is running
    window = MagicMock(name='window', cursorIsWorking=False)
    view.window = window
    view.describedTableChanged.connect(window.tableDescribed.setText)
    view.loadData({'tree': {'sales': {'orders': [None, None]}}})
    view.resize(300, 300)
    view.show()
    qtbot.waitExposed(view)
    view.expandAll()
    view.shown = []
    view.describeReady.connect(view.shown.append)
    return view


def openTableMenu(view, monkeypatch):
    monkeypatch.setattr(view.menu2, 'exec', lambda *args: None)
    index = view.proxyModel.index(0, 0, view.proxyModel.index(0, 0))
    view.showMenu(view.visualRect(index).center())


def submenuTexts(view) -> list:
    return [action.text() for action in view.menuAssist.actions()]


def lastRequest(view):
    """(query, answer) of the last request sent to the metadata worker."""
    call = view.requestMetadata.call_args
    kind, query, callback = call.args
    assert kind == 'describe'
    requestId = view.requestMetadata.call_count
    return query, lambda result, error='': callback(requestId, result, error)


#The submenu
#-----------
def testTheDeveloperChoseTheseAssistants():
    assert treeAssistants == ('Count', 'Count by ingestion', 'Copy columns',
                              'Describe', 'Show create table')
    assert set(treeAssistants) <= set(bundledAssistants())


def testANewInstallationOffersTheGenericTreeAssistants(tree, monkeypatch):
    tree.context.list_assist = FakeConfig(genericAssistants())
    openTableMenu(tree, monkeypatch)
    assert submenuTexts(tree) == ['Count', 'Copy columns', 'Describe', 'Show create table']


def testTheTableMenuOffersOnlyTheChosenAssistants(tree, monkeypatch):
    openTableMenu(tree, monkeypatch)
    assert submenuTexts(tree) == list(treeAssistants)
    assert tree.menuAssist.menuAction().isVisible()
    assert tree.menuAssist.menuAction() in tree.menu2.actions()


def testAnAssistantRunsForTheClickedTable(tree, monkeypatch):
    openTableMenu(tree, monkeypatch)
    tree.menuAssist.actions()[0].trigger()
    query, answer = lastRequest(tree)
    assert query == 'SELECT COUNT(*) FROM sales.orders'


def testAssistantsMissingFromTheSettingsAreNotOffered(tree, monkeypatch):
    tree.context.list_assist = FakeConfig({'Count': 'SELECT COUNT(*) FROM {table}',
                                          'Select all': 'SELECT * FROM {table}'})
    openTableMenu(tree, monkeypatch)
    assert submenuTexts(tree) == ['Count']


def testWithoutAnyChosenAssistantTheSubmenuIsHidden(tree, monkeypatch):
    tree.context.list_assist = FakeConfig({'Select all': 'SELECT * FROM {table}'})
    openTableMenu(tree, monkeypatch)
    assert submenuTexts(tree) == []
    assert not tree.menuAssist.menuAction().isVisible()


def testOpeningTheMenuAgainDoesNotRepeatTheAssistants(tree, monkeypatch):
    openTableMenu(tree, monkeypatch)
    openTableMenu(tree, monkeypatch)
    assert submenuTexts(tree) == list(treeAssistants)


def testThePackOfTheOrganizationChoosesTheAssistants(qtbot, tree, monkeypatch):
    tree.context.inheritedSettings = {'tree-assistants': ['Count', 'Sales']}
    tree.context.list_assist = FakeConfig({**genericAssistants(), 'Sales': 'SELECT * FROM {table} LIMIT 5'})
    view = MyTreeView(tree.context, tree.requestMetadata, tree.verifyConn)
    qtbot.addWidget(view)
    view.fillAssistMenu('sales.orders')
    assert submenuTexts(view) == ['Count', 'Sales']
    view.runAssistOnTable('Sales', 'sales.orders')
    assert tree.requestMetadata.call_args.args[1] == 'SELECT * FROM sales.orders LIMIT 5'


#Running an assistant
#--------------------
def testTheResultGoesToTheEcosystemTableLimitedToTheFetchLimit(tree):
    tree.runAssistOnTable('Count', 'sales.orders')
    assert tree.shown[0][status].to_list() == ['execution.status.running']
    assert tree.shown[0][table].to_list() == ['sales.orders']
    query, answer = lastRequest(tree)
    assert query == bundledAssistants()['Count'].replace('{table}', 'sales.orders')
    answer(pl.DataFrame({'count': list(range(40))}))
    assert tree.shown[-1].height == 25
    tree.window.tableDescribed.setText.assert_called_once()
    assert 'sales.orders' in tree.window.tableDescribed.setText.call_args.args[0]
    #Nothing is sent to the editor execution
    tree.window.runQueries.assert_not_called()


def testARunningQueryDoesNotBlockTheAssistants(tree):
    tree.window.cursorIsWorking = True
    tree.runAssistOnTable('Describe', 'sales.orders')
    query, answer = lastRequest(tree)
    assert query == 'DESCRIBE sales.orders'
    answer(pl.DataFrame({'name': ['id'], 'type': ['int']}))
    assert tree.shown[-1]['name'].to_list() == ['id']


def testCountByIngestionDescribesTheTableAndThenCounts(tree):
    tree.runAssistOnTable('Count by ingestion', 'sales.orders')
    query, answer = lastRequest(tree)
    assert query == 'DESCRIBE sales.orders;'
    answer(pl.DataFrame({'name': ['id', 'ingestion_year', 'ingestion_month']}))
    query, answer = lastRequest(tree)
    assert query == ingestionCountQuery(pl.DataFrame({'name': ['ingestion_year', 'ingestion_month']}), 'sales.orders')
    assert query.startswith('SELECT ingestion_year, ingestion_month, COUNT(1) FROM sales.orders')
    answer(pl.DataFrame({'ingestion_year': [2026], 'ingestion_month': [12], 'count': [5]}))
    assert tree.shown[-1]['count'].to_list() == [5]


def testCountByIngestionUsesTheDateColumnsOfThePack(tree):
    tree.context.inheritedSettings = {'date-columns': ['load_date']}
    tree.runAssistOnTable('Count by ingestion', 'sales.orders')
    query, answer = lastRequest(tree)
    answer(pl.DataFrame({'name': ['ingestion_year', 'load_date']}))
    assert lastRequest(tree)[0].startswith('SELECT load_date, COUNT(1) FROM sales.orders')


def testCountByIngestionWithoutIngestionColumnsIsReported(tree):
    tree.runAssistOnTable('Count by ingestion', 'sales.orders')
    query, answer = lastRequest(tree)
    answer(pl.DataFrame({'name': ['id']}))
    assert tree.shown[-1][status].to_list() == ['execution.status.failed']
    assert tree.shown[-1][error].to_list() == ['tab-eco.tree.no-ingestion']
    assert tree.requestMetadata.call_count == 1


def testCopyColumnsCopiesTheNamesAndShowsTheColumns(tree):
    tree.runAssistOnTable('Copy columns', 'sales.orders')
    query, answer = lastRequest(tree)
    assert query == 'DESCRIBE sales.orders;'
    answer(pl.DataFrame({'name': ['id', 'amount'], 'type': ['int', 'double']}))
    assert QApplication.clipboard().text() == 'id\n, amount'
    assert tree.shown[-1]['name'].to_list() == ['id', 'amount']


def testAFailedAssistantShowsTheError(tree):
    tree.runAssistOnTable('Count', 'sales.orders')
    query, answer = lastRequest(tree)
    answer(None, 'table not found')
    assert tree.shown[-1][status].to_list() == ['execution.status.failed']
    assert tree.shown[-1][error].to_list() == ['table not found']


def testOnlyTheLastRequestIsShown(tree):
    tree.runAssistOnTable('Count', 'sales.orders')
    firstQuery, firstAnswer = lastRequest(tree)
    tree.runAssistOnTable('Describe', 'sales.orders')
    firstAnswer(pl.DataFrame({'count': [7]}))
    assert tree.shown[-1][status].to_list() == ['execution.status.running']


def testWithoutAConnectionTheFailureIsShown(tree):
    tree.verifyConn.return_value = False
    tree.runAssistOnTable('Count', 'sales.orders')
    tree.requestMetadata.assert_not_called()
    assert tree.shown[-1][status].to_list() == ['execution.status.failed']


@pytest.mark.parametrize('name', ['Select all', 'Compute stats', 'Unknown'])
def testOtherAssistantsAreNotRunFromTheTree(tree, name):
    tree.runAssistOnTable(name, 'sales.orders')
    tree.requestMetadata.assert_not_called()
    assert tree.shown == []


def testWithoutIngestionColumnsThereIsNoQuery():
    assert ingestionCountQuery(pl.DataFrame({'name': ['id']}), 'sales.orders') is None


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testTheNoIngestionMessageHasATextInEveryLanguage(language):
    with open(srcDir / 'resources' / 'i18n' / f'{language}.yaml', encoding='utf-8') as file:
        texts = yaml.safe_load(file)
    assert texts['tab-eco']['tree']['no-ingestion']
    assert 'assist-busy' not in texts['tab-eco']['tree']
