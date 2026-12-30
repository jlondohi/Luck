# SPDX-License-Identifier: GPL-3.0-or-later
"""The cell context menu of MyResultTable keeps its method and its menu apart.

A real MyResultTable is built from a fake context (a QObject) and the real language file,
and its signals are connected as ``createResultTable`` does, to the functions of that fake
window. ``QMenu.exec`` is replaced on the menu instance, so no menu is really shown.
"""
import inspect
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QMenu

from MyPackages.AppPaths import AppPaths
from MyPackages.MyResultTable import MyResultTable
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import results_table_methods
from helpers.fakes import FakeConfig, makeFakeQtParent


@pytest.fixture
def resultTable(qtbot, srcPath):
    profile = MagicMock(name='profile')
    profile.__getitem__.side_effect = lambda key: (['#111111', '#222222', '#333333']
                                                   if key == 'result-trafficlight' else '#444444')
    i18n = YamlHandler(str(AppPaths(srcPath).i18nDir / 'en-US.yaml')).getNested
    parent = makeFakeQtParent(i18nNes=i18n,
                              cfg_session=FakeConfig({'internal_profile': 'test'}),
                              dict_profiles={'test': profile})
    table = MyResultTable(parent.appContext)
    qtbot.addWidget(table)
    table.fakeParent = parent  #keeps the fake window alive
    #As createResultTable connects them; the functions of the fake are read when called
    table.statusMenuRequested.connect(
        lambda *args: results_table_methods.showStatusMenu(parent, *args))
    table.profileRequested.connect(lambda source: parent.profileResults(source))
    table.texts = {key: i18n('tab-result', 'cell-menu', key)
                   for key in ('copy-value', 'copy-value-header', 'copy-vale-filter', 'copy-table', 'profile', 'compare')}
    return table


def testTheMethodIsNotReplacedByTheMenu(resultTable):
    assert inspect.ismethod(resultTable.cellMenu)
    assert isinstance(resultTable.cellContextMenu, QMenu)


def testTheMenuHasItsSixActions(resultTable):
    texts = [action.text() for action in resultTable.cellContextMenu.actions() if not action.isSeparator()]

    assert texts == list(resultTable.texts.values())
    assert all(text.strip() for text in texts)


def testRightClickShowsTheMenuAtTheClickPosition(resultTable):
    shown = MagicMock(name='exec')
    resultTable.cellContextMenu.exec = shown
    position = QPoint(12, 7)

    resultTable.customContextMenuRequested.emit(position)

    shown.assert_called_once_with(resultTable.mapToGlobal(position))


def testCopyTableActionCopiesTheWholeTable(resultTable):
    resultTable.model.setDataFrame(pl.DataFrame({'id': [1, 2], 'name': ['a', 'b']}))
    resultTable.app = MagicMock(name='QApplication')
    [copyTable] = [action for action in resultTable.cellContextMenu.actions()
                   if action.text() == resultTable.texts['copy-table']]

    copyTable.trigger()

    copied = resultTable.app.clipboard.return_value.setText.call_args.args[0]
    assert copied.splitlines() == ['id\tname', '1\ta', '2\tb']


#Status tables

def testAStatusTableOfATabShowsOnlyTheStatusMenu(resultTable, monkeypatch):
    statusMenu = QMenu()
    statusMenu.addAction('Go to query')
    resultTable.fakeParent.statusMenu = MagicMock(return_value=statusMenu)
    shown = MagicMock(name='exec')
    monkeypatch.setattr(statusMenu, 'exec', shown)
    cellMenuShown = MagicMock(name='cellExec')
    resultTable.cellContextMenu.exec = cellMenuShown
    resultTable.rType = 'status'
    position = QPoint(12, 7)

    resultTable.customContextMenuRequested.emit(position)

    resultTable.fakeParent.statusMenu.assert_called_once_with(resultTable, -1)
    shown.assert_called_once_with(resultTable.mapToGlobal(position))
    #The copy actions are only for tables of results
    assert [action.text() for action in statusMenu.actions()] == ['Go to query']
    cellMenuShown.assert_not_called()


def testAStatusTableThatIsNotOfATabHasNoMenu(resultTable):
    #A copy of a status table
    resultTable.fakeParent.statusMenu = MagicMock(return_value=None)
    resultTable.rType = 'status'
    shown = MagicMock(name='exec')
    resultTable.cellContextMenu.exec = shown

    resultTable.customContextMenuRequested.emit(QPoint(3, 3))

    shown.assert_not_called()


def testATableOfResultsShowsTheCopyMenu(resultTable):
    resultTable.fakeParent.statusMenu = MagicMock()
    resultTable.rType = 'result'
    shown = MagicMock(name='exec')
    resultTable.cellContextMenu.exec = shown

    resultTable.customContextMenuRequested.emit(QPoint(3, 3))

    shown.assert_called_once()
    resultTable.fakeParent.statusMenu.assert_not_called()


def testTheProfileActionProfilesThisTable(resultTable):
    resultTable.fakeParent.profileResults = MagicMock(name='profileResults')

    resultTable.profileAction.trigger()

    resultTable.fakeParent.profileResults.assert_called_once_with(resultTable)
