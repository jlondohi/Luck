"""A status table is not sorted nor filtered (LUCK-122).

Sorting a status table loaded it again as a status table with the columns already
renamed to their translated names, and LUCK raised ColumnNotFoundError; the text
filters and "Restore" failed the same way. The rows of a status table are in the
order they run, which its menu uses (LUCK-121), and each change of status loads it
again, so a status table is not sorted nor filtered: its column menu only copies the
column. Tables of results keep sorting and filters. A real MyResultTable is built
with the real language file and the real status_frame of config_session.yaml.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
import yaml
from PyQt6.QtCore import QPoint, Qt

from MyPackages.AppPaths import AppPaths
from MyPackages.MyResultTable import MyResultTable
from MyPackages.YamlHandler import YamlHandler
from helpers.fakes import FakeConfig, makeFakeQtParent


@pytest.fixture
def table(qtbot, srcPath):
    profile = MagicMock(name='profile')
    profile.__getitem__.side_effect = lambda key: (['#111111', '#222222', '#333333']
                                                   if key == 'result-trafficlight' else '#444444')
    paths = AppPaths(srcPath)
    i18n = YamlHandler(str(paths.i18nDir / 'en-US.yaml')).getNested
    with open(paths.settingsDir / 'config_session.yaml', encoding='utf-8') as file:
        statusFrame = yaml.safe_load(file)['status_frame']
    parent = makeFakeQtParent(i18nNes=i18n,
                              cfg_session=FakeConfig({'internal_profile': 'test', 'status_frame': statusFrame}),
                              dict_profiles={'test': profile},
                              bt_rowsCols=MagicMock(name='bt_rowsCols'),
                              rowsColsChanged=MagicMock(name='rowsColsChanged'))
    table = MyResultTable(parent)
    qtbot.addWidget(table)
    table.fakeParent = parent  #keeps the QObject parent alive
    table.i18n = i18n
    return table


def loadStatus(table):
    tasks = pl.DataFrame([
        {'status': status, 'query': query, 'params': '{}', 'shape': '', 'time': '1 s', 'resources': '',
         'error': '', 'cls': 'console', 'saveAs': False, 'anchor': ''}
        for query, status in (('SELECT 2', 'Executed'), ('SELECT 1', 'Failed'), ('SELECT 3', 'Waiting'))
    ])
    table.loadData(tasks, 'status')
    return table.model.ResultDF.clone()


def shownHeaderMenu(table, monkeypatch, column=1):
    """Open the column menu without showing it; return the texts of its actions."""
    monkeypatch.setattr(table.headerMenu, 'exec', MagicMock(name='exec'))
    x = table.columnViewportPosition(column) + 2
    table.headerMenuH(QPoint(x, 2))
    table.headerMenu.exec.assert_called_once()
    texts = []
    for action in table.headerMenu.actions():
        if action.menu() is not None:
            texts.append(action.menu().title())
        elif not action.isSeparator() and action.isVisible():
            texts.append(action.text())
    return texts


def testTheColumnMenuOfAStatusTableOnlyCopiesTheColumn(table, monkeypatch):
    loadStatus(table)

    assert shownHeaderMenu(table, monkeypatch) == [table.menuTexts['copy_column']]


def testTheColumnMenuOfATableOfResultsKeepsSortingAndFilters(table, monkeypatch):
    table.loadData(pl.DataFrame({'id': [2, 1], 'name': ['b', 'a']}), 'result')

    texts = shownHeaderMenu(table, monkeypatch)

    assert texts == [table.menuTexts['copy_column'], table.menuTexts['sort_asc'],
                     table.menuTexts['sort_des'], table.menuTexts['texts_filter']]


@pytest.mark.parametrize('action', [
    lambda table: table.sortByColumn(1, Qt.SortOrder.AscendingOrder),
    lambda table: table.filterTextColumn(table.model.ResultDF.columns[1], 'contains', '1'),
    lambda table: table.filterNumColumn(table.model.ResultDF.columns[1], 'greater', '1'),
    lambda table: table.restoreTable(),
], ids=['sort', 'text filter', 'number filter', 'restore'])
def testAStatusTableIsNotSortedNorFiltered(table, action):
    shown = loadStatus(table)
    table.df_bkp = shown.head(1)

    action(table)

    assert table.model.ResultDF.equals(shown)
    assert table.rType == 'status'


def testATableOfResultsIsStillSortedAndFiltered(table):
    table.loadData(pl.DataFrame({'id': [2, 1, 3], 'name': ['b', 'a', 'c']}), 'result')

    table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
    assert table.model.ResultDF['id'].to_list() == [1, 2, 3]

    table.filterTextColumn('name', 'contains', 'b')
    assert table.model.ResultDF['name'].to_list() == ['b']

    table.restoreTable()
    assert table.model.ResultDF['id'].to_list() == [1, 2, 3]
