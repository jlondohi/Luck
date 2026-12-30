# SPDX-License-Identifier: GPL-3.0-or-later
"""The context menu of the status table.

While a block runs, or after it, the status table of a tab has its own actions:
go to the query in the editor, stop and abandon the execution, and run rows again
with the query and the parameters that the table keeps, in the same table. The
window is a real QObject with the execution methods of LUCK bound to it, real
editors and a real tab widget; the executor is the real AsyncExecute on a QThread
with a fake connection. Dialogs are mocked.
"""
from functools import partial
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QObject
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QMessageBox, QPlainTextEdit, QTabWidget, QWidget

from MyPackages.utils import execute_methods
from helpers.fakes import FakeConfig, FakeConnection, FakeCursor, fakeI18n
from MyPackages.MainWindow import MainWindow

reParameters = MainWindow.re_parameters
executed = fakeI18n('execution', 'status', 'executed')
failed = fakeI18n('execution', 'status', 'failed')
waiting = fakeI18n('execution', 'status', 'waiting')
menuKeys = ['go-to-query', 'stop', 'abandon', 'rerun-previous', 'rerun-current', 'run-current-following']


class FailingCursor(FakeCursor):
    """Cursor whose queries fail when they contain FAIL."""

    def execute(self, query, *params):
        self.executed.append(query)
        if 'FAIL' in query:
            raise RuntimeError(f'failed: {query}')
        return self


class FakeResultTable(QWidget):
    """Results table of a tab: shows the frame that reportData loads."""

    def __init__(self):
        super().__init__()
        self.shown = pl.DataFrame()
        self.model = MagicMock()
        self.model.rowCount.side_effect = lambda: self.shown.height

    def loadData(self, data, rType, textNumbers=None):
        self.shown = data


class FakeWindow(QObject):
    """MainWindow with the execution methods of LUCK bound to it."""

    for name in ('runQueries', 'startAsyncExecute', 'verifyFilterParams', 'verifyConn', 'cleanQ',
                 'identifyQuery', 'runShortTask', 'newAsyncExecute', 'fromExecutor', 'setTabFetched', 'setTabTextNumbers',
                 'setAbandonEnabled',
                 'abandonQuery', 'endAbandonedQueries', 'endAsyncExecute', 'reportData',
                 'closeRetiredConnections', 'stopExcWorker', 'anchorQueries', 'pruneQueryAnchors',
                 'resultTabName', 'statusTasks', 'runnableStatusRows', 'rerunStatusRows',
                 'queryAnchor', 'goToQuery', 'statusMenu'):
        locals()[name] = getattr(execute_methods, name)
    del name

    def __init__(self, conn):
        super().__init__()
        self.i18nNes = fakeI18n
        #Without shortcut settings: the actions of the menu have no key
        self.appContext = None
        self.icon = None
        self.dict_styledSheets = {'QMessageBox': ''}
        self.fetch = 100
        self.conn = conn
        self.cfg_app = FakeConfig()
        self.current_paramsEtl = {}
        self.re_parameters = reParameters
        self.tabWidget = QTabWidget()
        self.tabInfo = {}
        for name in ('Script 1', 'Script 2'):
            page = QWidget()
            page.setObjectName(name)
            self.tabWidget.addTab(page, name)
            self.tabInfo[name] = {'text_editor': QPlainTextEdit(), 'result': FakeResultTable(),
                                  'fetched': False, 'rType': 'base', 'result_data': {}}
        self.selectTab('Script 1')
        self.updateTabTooltips = MagicMock(name='updateTabTooltips')
        self.actualSession = MagicMock()
        self.cursorIsWorking = False
        self.stoppingQuery = False
        self.textNumbersNotice = 0
        self.retiredConnections = []
        self.abandonedExecutions = []
        self.queryAnchors = {}
        for name in ('lbl_status', 'animationTimer', 'timerDsn', 'asyncConnMan', 'actionAbandonRun',
                     'trayAbandonAction', 'updateTrayIcon', 'tabChanged', 'processHistory',
                     'reportLog', 'logScheduledStatement', 'toFile', 'activateWindow', 'raise_'):
            setattr(self, name, MagicMock(name=name))
        self.asyncExecute = self.newAsyncExecute()

    def selectTab(self, name):
        self.current_tabName = name
        self.current_etlEditor = self.tabInfo[name]['text_editor']
        self.current_result = self.tabInfo[name]['result']


@pytest.fixture
def window(qapp, qtbot, monkeypatch):
    monkeypatch.setattr(execute_methods, 'QMessageBox', MagicMock())
    cursor = FailingCursor(columns=['n'], rows=[(1,)])
    window = FakeWindow(FakeConnection(cursor))
    window.cursorUsed = cursor
    yield window
    window.asyncExecute.wait(5000)


def runBlock(window, qtbot, text, name='Script 1'):
    """Write `text` in the editor of the tab `name` and run it all, as "Run all" does."""
    window.selectTab(name)
    editor = window.current_etlEditor
    editor.setPlainText(text)
    window.runQueries(window.cleanQ(text), origin=(editor, text, 0))
    waitForTheEnd(window, qtbot)
    return editor


def waitForTheEnd(window, qtbot):
    qtbot.waitUntil(lambda: not window.cursorIsWorking, timeout=5000)
    window.asyncExecute.wait(5000)


def statusOf(window, name='Script 1'):
    return window.tabInfo[name]['result_data']['status'].to_list()


def menuFor(window, row, name='Script 1'):
    menu = window.statusMenu(window.tabInfo[name]['result'], row)
    return {action.objectName(): action for action in menu.actions() if not action.isSeparator()}


block = 'SELECT 1;\n-- the second one\nSELECT FAIL;\n\nSELECT 3;'


def testEachRowKeepsThePlaceOfItsQuery(window, qtbot):
    editor = runBlock(window, qtbot, block)
    anchors = window.tabInfo['Script 1']['result_data']['anchor'].to_list()

    assert [window.queryAnchor(anchor).position() for anchor in anchors] == [0, 28, 42]


def testGoToQueryPutsTheCursorAtTheStartOfTheQuery(window, qtbot):
    editor = runBlock(window, qtbot, block)
    anchor = window.tabInfo['Script 1']['result_data']['anchor'][1]
    window.selectTab('Script 2')
    window.tabWidget.setCurrentIndex(1)

    assert window.goToQuery(anchor) is True

    assert window.tabWidget.currentWidget().objectName() == 'Script 1'
    assert editor.textCursor().position() == 28
    assert editor.toPlainText()[28:39] == 'SELECT FAIL'


def testThePlaceFollowsTheEditsOfTheText(window, qtbot):
    editor = runBlock(window, qtbot, block)
    anchor = window.tabInfo['Script 1']['result_data']['anchor'][2]
    cursor = QTextCursor(editor.document())
    cursor.setPosition(0)
    cursor.insertText('-- a new line\n')

    window.goToQuery(anchor)

    assert editor.toPlainText()[editor.textCursor().position():].startswith('SELECT 3')


def testTheQueryOfARunFromTheCursorIsFound(window, qtbot):
    editor = window.tabInfo['Script 1']['text_editor']
    editor.setPlainText('SELECT 1;\n  SELECT 2;')
    cursor = editor.textCursor()
    cursor.setPosition(15)
    editor.setTextCursor(cursor)

    window.runShortTask()
    waitForTheEnd(window, qtbot)
    #One query: its data is shown; the place is kept in the task of the executor
    [anchor] = window.asyncExecute.tasks['anchor'].to_list()

    assert window.queryAnchor(anchor).position() == 12


def testAClosedEditorHasNoPlace(window, qtbot):
    runBlock(window, qtbot, block)
    anchor = window.tabInfo['Script 1']['result_data']['anchor'][0]
    window.tabInfo['Script 1']['text_editor'].document().deleteLater()
    qtbot.waitUntil(lambda: window.queryAnchor(anchor) is None, timeout=10000)

    assert window.goToQuery(anchor) is False
    assert menuFor(window, 0)['go-to-query'].isEnabled() is False


def testTheMenuHasItsActionsInOrder(window, qtbot):
    runBlock(window, qtbot, block)

    actions = menuFor(window, 1)

    assert list(actions) == menuKeys
    assert [action.text() for action in actions.values()] == [f'tab-result.status-menu.{key}' for key in menuKeys]


def testAfterTheBlockTheRowsCanRunAgainButNothingStops(window, qtbot):
    runBlock(window, qtbot, block)
    assert statusOf(window) == [executed, failed, waiting]

    actions = menuFor(window, 1)

    assert actions['go-to-query'].isEnabled()
    assert not actions['stop'].isEnabled()
    assert not actions['abandon'].isEnabled()
    assert actions['rerun-previous'].isEnabled()
    assert actions['rerun-current'].isEnabled()
    assert actions['run-current-following'].isEnabled()
    assert not menuFor(window, 0)['rerun-previous'].isEnabled()


def testRunningTheFollowingRowsAgainKeepsTheTable(window, qtbot):
    editor = runBlock(window, qtbot, block)
    #The user fixes the query in the editor; the table keeps the query that ran
    window.cursorUsed.executed.clear()
    window.cursorUsed.execute = lambda query, *params: (window.cursorUsed.executed.append(query), window.cursorUsed)[1]

    menuFor(window, 1)['run-current-following'].trigger()
    waitForTheEnd(window, qtbot)

    assert window.cursorUsed.executed == ['SELECT FAIL', 'SELECT 3']
    assert statusOf(window) == [executed, executed, executed]
    assert window.tabInfo['Script 1']['rType'] == 'status'
    assert window.tabInfo['Script 1']['result'].shown.height == 3


def testRunningOneRowAgainRunsOnlyThatRow(window, qtbot):
    runBlock(window, qtbot, block)
    window.cursorUsed.executed.clear()

    menuFor(window, 0)['rerun-current'].trigger()
    waitForTheEnd(window, qtbot)

    assert window.cursorUsed.executed == ['SELECT 1']
    assert statusOf(window) == [executed, failed, waiting]


def testThePreviousRowsRunAgainWithTheParametersOfTheTable(window, qtbot):
    window.current_paramsEtl = {'{year}': '2025'}
    runBlock(window, qtbot, 'SELECT {year};\nSELECT 2;\nSELECT 3;')
    window.current_paramsEtl = {'{year}': '1999'}
    window.cursorUsed.executed.clear()

    menuFor(window, 2)['rerun-previous'].trigger()
    waitForTheEnd(window, qtbot)

    assert window.cursorUsed.executed == ['SELECT 2025', 'SELECT 2']


def testWhileTheBlockOfTheTabRunsTheActionsStopAndQueue(window, qtbot):
    runBlock(window, qtbot, block)
    window.cursorIsWorking = True
    worker = window.asyncExecute
    worker.working = True
    worker.current_task = 2
    worker.queue = []

    actions = menuFor(window, 2)

    assert actions['stop'].isEnabled()
    assert actions['abandon'].isEnabled()
    assert not actions['rerun-current'].isEnabled()
    assert actions['rerun-previous'].isEnabled()
    actions['rerun-previous'].trigger()
    assert worker.queue == [0, 1]
    assert statusOf(window) == [waiting, waiting, waiting]
    worker.working = False
    window.cursorIsWorking = False


def testWhileABlockOfAnotherTabRunsNothingCanRunAgain(window, qtbot):
    runBlock(window, qtbot, block)
    window.cursorIsWorking = True
    window.asyncExecute.tab_name = 'Script 2'

    actions = menuFor(window, 1)

    assert not any(actions[key].isEnabled() for key in menuKeys[3:])
    assert actions['stop'].isEnabled()
    window.cursorIsWorking = False


def testATableThatIsNotOfATabHasNoStatusMenu(window, qtbot):
    runBlock(window, qtbot, block)

    assert window.statusMenu(FakeResultTable(), 0) is None


def testRowsOfAnotherKindCannotRunAgain(window, qtbot):
    runBlock(window, qtbot, block)
    data = window.tabInfo['Script 1']
    data['result_data'] = data['result_data'].with_columns(pl.lit('').alias('cls'))

    assert not menuFor(window, 1)['rerun-current'].isEnabled()


def testTheAnchorsOfTablesThatAreNoLongerShownAreForgotten(window, qtbot):
    runBlock(window, qtbot, block)
    old = window.tabInfo['Script 1']['result_data']['anchor'].to_list()
    runBlock(window, qtbot, 'SELECT 7;\nSELECT 8;')
    window.pruneQueryAnchors()

    assert not set(old) & set(window.queryAnchors)
    assert len(window.queryAnchors) == 2
