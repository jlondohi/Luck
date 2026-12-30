# SPDX-License-Identifier: GPL-3.0-or-later
"""The history table of the real window: the filter box and the widths of its columns.

The user folder is the one of test_MainWindow. A session saved by a previous version has
four columns and four saved widths; it loads with the new columns empty.
"""
import polars as pl
import pytest

from MyPackages.MainWindow import MainWindow
from MyPackages.SessionHandler import SessionHandler
from MyPackages.YamlHandler import YamlHandler
from helpers.fakes import FakeConfig, makeFakeMain
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

formerHistory = pl.DataFrame({'Type': ['Single', 'Block'], 'Time': ['2026-12-05 10:00:00', '2026-12-05 09:00:00'],
                              'Query': ['SELECT 1 FROM dogs', 'SELECT 2; SELECT 3'], 'Parameters': ['{}', '{}']})


def saveFormerSession(userDataDir):
    """A history and column widths saved by a previous version."""
    parent = makeFakeMain(version=FakeConfig({'version': '1.2.0'}), UserDataDir=userDataDir)
    handler = SessionHandler(parent)
    handler.history = formerHistory
    handler.saveSessionHistory()
    session = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
    session.index['eco']['history-frame'] = [71, 72, 301, 73]
    assert session.save()


@pytest.fixture
def window(qtbot, srcPath, userDataDir, connectCalls):
    saveFormerSession(userDataDir)
    built = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and built.asyncConnMan.isFinished(), timeout=5000)
    yield built
    built.close()


def shownQueries(window) -> list:
    return window.hitoricResult.model.ResultDF['Query'].to_list()


def testAFormerSessionLoadsWithItsWidthsAndTheNewColumns(window):
    header = window.hitoricResult.horizontalHeader()
    assert header.count() == 8
    assert [header.sectionSize(i) for i in range(4)] == [71, 72, 301, 73]
    assert shownQueries(window) == ['SELECT 1 FROM dogs', 'SELECT 2; SELECT 3']


def testTheFilterBoxFiltersTheRows(window):
    window.historyFilter.setText('dogs')
    assert shownQueries(window) == ['SELECT 1 FROM dogs']

    window.historyFilter.setText('BLOCK')
    assert shownQueries(window) == ['SELECT 2; SELECT 3']

    window.historyFilter.clear()
    assert len(shownQueries(window)) == 2


def testANewRowRespectsTheFilter(window):
    window.historyFilter.setText('dogs')

    window.processHistory('SELECT 4', {}, {'seconds': '0.2', 'status': 'executed', 'rows': '1'})

    assert shownQueries(window) == ['SELECT 1 FROM dogs']
    assert window.actualSession.history['query'].to_list()[0] == 'SELECT 4'


def testTheWidthOfANewColumnIsKept(window):
    window.hitoricResult.columnSizeChanged.emit((6, 95))

    assert window.cfg_session.index['eco']['history-frame'] == [71, 72, 301, 73, 95, 95, 95]
