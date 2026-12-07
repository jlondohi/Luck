"""The cell context menu of MyResultTable keeps its method and its menu apart (LUCK-018).

A real MyResultTable is built with a fake QObject parent and the real language file.
``QMenu.exec`` is replaced on the menu instance, so no menu is really shown.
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
    table = MyResultTable(parent)
    qtbot.addWidget(table)
    table.fakeParent = parent  #keeps the QObject parent alive
    table.texts = {key: i18n('tab-result', 'cell-menu', key)
                   for key in ('copy-value', 'copy-value-header', 'copy-vale-filter', 'copy-table')}
    return table


def testTheMethodIsNotReplacedByTheMenu(resultTable):
    assert inspect.ismethod(resultTable.cellMenu)
    assert isinstance(resultTable.cellContextMenu, QMenu)


def testTheMenuHasItsFourActions(resultTable):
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
