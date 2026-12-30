# SPDX-License-Identifier: GPL-3.0-or-later
"""Metadata queries in a second thread with their own connection.

AsyncMetadata runs the DESCRIBE of the tree and of the assistants and the SHOW
TABLES of a database. pyodbc and polars' read_database are mocked: no database is
needed. The shared connection of the query execution must never be used.
"""
import importlib
import threading
import time
from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pyodbc
import pytest
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal

from MyPackages.AsyncMetadata import AsyncMetadata
from MyPackages.MyTreeView import MyTreeView
from MyPackages.MainWindow import MainWindow
from MyPackages.utils import execute_methods
from helpers.fakes import FakeConfig, FakeConnection, makeFakeMain

#The package re-exports the class under the module name, so the module is loaded by path
metadataModule = importlib.import_module('MyPackages.AsyncMetadata')
describeResult = pl.DataFrame({'name': ['id', 'ingestion_year', 'name'], 'type': ['int', 'int', 'string']})


class SharedConnection:
    """The shared connection of the query execution: any use is a failure."""

    def __getattr__(self, name):
        raise AssertionError(f'The shared connection was used ({name})')


class TablesCursor:
    def __init__(self, tables):
        self.tables = tables

    def execute(self, query, *params):
        return self

    def fetchall(self):
        return [(name,) for name in self.tables]


@pytest.fixture
def server(monkeypatch):
    """Mocked pyodbc.connect and read_database; records the opened connections."""
    opened = []

    def connect(connectionString, **kwargs):
        connection = FakeConnection(TablesCursor(['luck_dogs', 'luck_owners']))
        connection.connectionString = connectionString
        opened.append(connection)
        return connection
    state = SimpleNamespace(opened=opened, delay=0.0, describeError=None, threads=[], queries=[])

    def readDatabase(query, connection):
        state.threads.append(threading.get_ident())
        state.queries.append(query)
        time.sleep(state.delay)
        if state.describeError is not None:
            raise state.describeError
        assert not connection.closed
        return describeResult
    monkeypatch.setattr(pyodbc, 'connect', connect)
    monkeypatch.setattr(pl, 'read_database', readDatabase)
    return state


def runWorker(worker, *requests) -> list:
    """Run requests synchronously on the worker; return the emitted answers."""
    answers = []
    worker.finished.connect(lambda *answer: answers.append(answer))
    for requestId, kind, dsn, query in requests:
        worker.runRequest(requestId, kind, dsn, query, None)
    return answers


#------------------------------------------------------------
# Worker
#------------------------------------------------------------
def testDescribeReturnsTheTableDescription(server):
    answers = runWorker(AsyncMetadata(), (1, 'describe', 'DSN_A', 'DESCRIBE t;'))

    [(requestId, kind, payload, result, error)] = answers
    assert (requestId, kind, error) == (1, 'describe', '')
    assert result.equals(describeResult)


def testShowTablesReturnsTheNames(server):
    [(_, kind, _, result, error)] = runWorker(AsyncMetadata(), (1, 'tables', 'DSN_A', 'SHOW TABLES IN db;'))

    assert (kind, result, error) == ('tables', ['luck_dogs', 'luck_owners'], '')


def testTheTreeRequestsOfImpalaGiveTheTablesAndTheDescription(server):
    worker = AsyncMetadata()
    answers = []
    worker.finished.connect(lambda *answer: answers.append(answer))

    worker.runRequest(1, 'treeTables', 'DSN_A', '', 'default')
    worker.runRequest(2, 'treeColumns', 'DSN_A', '', ('default', 'luck_dogs'))

    (_, kind1, payload1, tables, error1), (_, kind2, payload2, described, error2) = answers
    assert (kind1, payload1, tables, error1) == ('treeTables', 'default', ['luck_dogs', 'luck_owners'], '')
    assert (kind2, payload2, error2) == ('treeColumns', ('default', 'luck_dogs'), '')
    assert described.equals(describeResult)


def testThePlanIsReadInTheWorker(server, monkeypatch):
    from MyPackages.core.queryPlan import QueryPlan
    readings = []
    monkeypatch.setattr(metadataModule, 'readPlan',
                        lambda conn, text, params: readings.append((conn.connectionString, text, params)) or QueryPlan('Impala', ['PLAN-ROOT SINK']))
    worker = AsyncMetadata()
    answers = []
    worker.finished.connect(lambda *answer: answers.append(answer))

    worker.runRequest(1, 'plan', 'DSN_A', '', ('select 1', {'{n}': '1'}))

    assert readings == [('DSN=DSN_A', 'select 1', {'{n}': '1'})]
    assert answers == [(1, 'plan', ('select 1', {'{n}': '1'}), QueryPlan('Impala', ['PLAN-ROOT SINK']), '')]


def testTheConnectionIsReused(server):
    runWorker(AsyncMetadata(), (1, 'describe', 'DSN_A', 'q'), (2, 'tables', 'DSN_A', 'q'), (3, 'describe', 'DSN_A', 'q'))

    assert [c.connectionString for c in server.opened] == ['DSN=DSN_A']


def testOpenConnectionAtStartIsUsedByTheFirstRequest(server):
    worker = AsyncMetadata()
    worker.openConnection('DSN_A')

    runWorker(worker, (1, 'describe', 'DSN_A', 'q'))

    assert len(server.opened) == 1


def testEachDsnKeepsItsConnectionWhenTheRequestsAlternate(server):
    worker = AsyncMetadata()
    runWorker(worker, (1, 'describe', 'DSN_A', 'q'), (2, 'describe', 'DSN_B', 'q'),
              (3, 'describe', 'DSN_A', 'q'), (4, 'describe', 'DSN_B', 'q'))

    first, second = server.opened
    assert [first.connectionString, second.connectionString] == ['DSN=DSN_A', 'DSN=DSN_B']
    assert not first.closed and not second.closed
    assert worker.dsn == 'DSN_B' and worker.conn is second


def testTheConnectionsOfTheDsnsNoLongerUsedAreClosed(server):
    worker = AsyncMetadata()
    runWorker(worker, (1, 'describe', 'DSN_A', 'q'), (2, 'describe', 'DSN_B', 'q'))
    first, second = server.opened

    worker.keepConnections({'DSN_B'})

    assert first.closed and not second.closed
    assert list(worker.connections) == ['DSN_B']
    worker.closeConnection()
    assert second.closed and worker.connections == {}


def testFailedRequestReportsTheErrorAndReopensNextTime(server):
    server.describeError = pyodbc.Error('42S02', 'Table not found')
    worker = AsyncMetadata()

    [(_, _, _, result, error)] = runWorker(worker, (1, 'describe', 'DSN_A', 'q'))
    server.describeError = None
    runWorker(worker, (2, 'describe', 'DSN_A', 'q'))

    assert result is None and error == 'Table not found'
    assert server.opened[0].closed and len(server.opened) == 2


def testFailingConnectionAtStartIsOnlyLogged(monkeypatch, caplog):
    def refuse(*args, **kwargs):
        raise pyodbc.Error('08001', 'unreachable')
    monkeypatch.setattr(pyodbc, 'connect', refuse)

    AsyncMetadata().openConnection('DSN_A')  #does not raise

    assert 'Unable to open the metadata connection' in caplog.text


def testUnusedConnectionIsClosedAfterTheIdleTimeAndReopenedOnDemand(qtbot, server):
    worker = AsyncMetadata(idleSeconds=0.2)
    worker.openConnection('DSN_A')
    first = server.opened[0]

    qtbot.waitUntil(lambda: first.closed, timeout=10000)
    assert worker.conn is None
    runWorker(worker, (1, 'describe', 'DSN_A', 'q'))

    assert len(server.opened) == 2 and not server.opened[1].closed


def testEveryUseRestartsTheIdleTime(qtbot, server):
    worker = AsyncMetadata(idleSeconds=0.4)
    worker.openConnection('DSN_A')
    for requestId in range(4):  #used every 0.2 s, before the 0.4 s run out
        qtbot.wait(200)
        runWorker(worker, (requestId, 'describe', 'DSN_A', 'q'))

    assert not server.opened[0].closed and len(server.opened) == 1


#------------------------------------------------------------
# Interface thread and worker thread (MainWindow wiring)
#------------------------------------------------------------
class Window(QObject):
    """Stands in for MainWindow: same signals, same request helpers."""
    sendMetadataRequest = pyqtSignal(int, str, str, str, object)
    openMetadataConnection = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.conn = SharedConnection()
        self.cfg_session = FakeConfig({'prede_dsn': 'DSN_A'})
        self.metadataRequestId = 0
        self.metadataCallbacks = {}
        self.metadataQueue = []
        self.metadataInFlight = None

    requestMetadata = execute_methods.requestMetadata
    endMetadataRequest = execute_methods.endMetadataRequest


@pytest.fixture
def wiredWindow(qtbot, server):
    window = Window()
    thread = QThread()
    worker = AsyncMetadata()
    worker.moveToThread(thread)
    window.sendMetadataRequest.connect(worker.runRequest)
    window.openMetadataConnection.connect(worker.openConnection)
    worker.finished.connect(window.endMetadataRequest)
    thread.start()
    yield window
    thread.quit()
    thread.wait(5000)


def testSlowDescribeDoesNotFreezeTheInterface(qtbot, server, wiredWindow):
    server.delay = 0.6
    answers, ticks = [], []
    ticker = QTimer()
    ticker.timeout.connect(lambda: ticks.append(time.monotonic()))
    ticker.start(50)

    wiredWindow.requestMetadata('describe', 'DESCRIBE t;',
                                lambda *answer: answers.append((threading.get_ident(),) + answer))
    qtbot.waitUntil(lambda: bool(answers), timeout=5000)
    ticker.stop()

    [(thread, requestId, result, error)] = answers
    assert thread == threading.get_ident()             #answered on the interface thread
    assert server.threads[0] != threading.get_ident()  #queried on the worker thread
    assert result.equals(describeResult) and error == ''
    assert len(ticks) >= 5                             #the interface kept running meanwhile


def testCallbacksAreMatchedToTheirRequests(qtbot, server, wiredWindow):
    answers = []
    first = wiredWindow.requestMetadata('describe', 'q1', lambda *a: answers.append(('first',) + a))
    second = wiredWindow.requestMetadata('tables', 'q2', lambda *a: answers.append(('second',) + a))
    qtbot.waitUntil(lambda: len(answers) == 2, timeout=5000)

    assert [(name, requestId) for name, requestId, *_ in answers] == [('first', first), ('second', second)]
    assert wiredWindow.metadataCallbacks == {}


def testARequestOfTheUserRunsBeforeTheQueuedBackgroundRequests(qtbot, server, wiredWindow):
    server.delay = 0.2
    answers = []
    for index in range(3):
        wiredWindow.requestMetadata('describe', f'background {index}', lambda *a: answers.append(a), background=True)
    wiredWindow.requestMetadata('describe', 'user', lambda *a: answers.append(a))
    qtbot.waitUntil(lambda: len(answers) == 4, timeout=10000)

    #The first background request was already sent; the request of the user runs next
    assert server.queries == ['background 0', 'user', 'background 1', 'background 2']
    assert wiredWindow.metadataQueue == [] and wiredWindow.metadataInFlight is None
    assert wiredWindow.metadataCallbacks == {}


def testOneRequestAtATimeIsSentToTheWorker(qtbot, server, wiredWindow):
    sent = []
    wiredWindow.sendMetadataRequest.connect(lambda requestId, *rest: sent.append(requestId))
    answers = []
    first = wiredWindow.requestMetadata('describe', 'q1', lambda *a: answers.append(a))
    second = wiredWindow.requestMetadata('describe', 'q2', lambda *a: answers.append(a))

    assert sent == [first] and wiredWindow.metadataInFlight == first
    qtbot.waitUntil(lambda: len(answers) == 2, timeout=5000)
    assert sent == [first, second]


def testErrorsStillReachTheirCallbacksAndTheNextRequestIsSent(qtbot, server, wiredWindow):
    server.describeError = RuntimeError('no table')
    answers = []
    wiredWindow.requestMetadata('describe', 'q1', lambda *a: answers.append(a), background=True)
    wiredWindow.requestMetadata('describe', 'q2', lambda *a: answers.append(a))
    qtbot.waitUntil(lambda: len(answers) == 2, timeout=5000)

    assert [(result, error) for _, result, error in answers] == [(None, 'no table'), (None, 'no table')]
    assert wiredWindow.metadataInFlight is None


#------------------------------------------------------------
# Tree: DESCRIBE and SHOW TABLES
#------------------------------------------------------------
def makeTreeView(cursorIsWorking=True):
    """MyTreeView methods bound to a light fake; a query is running by default.

    The tree only knows the two functions of the metadata worker; its signals are mocks."""
    #The window: a query is running on its connection, which the tree never uses
    window = SimpleNamespace(cursorIsWorking=cursorIsWorking, conn=SharedConnection())
    view = SimpleNamespace(
        window=window, verifyConn=lambda: True, requestMetadata=MagicMock(side_effect=range(1, 100)),
        describeReady=MagicMock(), describedTableChanged=MagicMock(), columnsDescribed=MagicMock(),
        statusMessage=MagicMock(), tablesUpdated=MagicMock(),
        describeRequestId=None, describeParts=(), describeDsn=None, updating=False, activeDsn=None,
        _status='status', _table='table', _error='error', _running='running', _failed='failed', _msg6='msg6',
        loadData=MagicMock(), i18nNes=lambda *keys: '.'.join(keys))
    #The tree of a single source, without a DSN
    view.sessionTrees = {None: {'tree': {'default': {}}}}
    view.sessionTree = view.sessionTrees[None]
    for name in ('describeOfTree', 'endDescribe', 'updateTables', 'endUpdateTables',
                 'connectionReady', 'dsnArgument'):
        setattr(view, name, partial(getattr(MyTreeView, name), view))
    return view


def emittedFrames(view) -> list:
    return [call.args[0] for call in view.describeReady.emit.call_args_list]


def testDescribeWorksWhileAQueryIsRunning():
    view = makeTreeView(cursorIsWorking=True)

    view.describeOfTree('default.luck_dogs')

    kind, query, callback = view.requestMetadata.call_args.args
    assert (kind, view.requestMetadata.call_args.kwargs) == ('treeColumns', {'payload': ('default', 'luck_dogs')})
    callback(view.describeRequestId, describeResult, '')
    running, described = emittedFrames(view)
    assert running['status'].to_list() == ['running']
    assert described.equals(describeResult)


def testOnlyTheLastDescribeIsShown():
    view = makeTreeView()
    view.describeOfTree('default.first')
    firstCallback = view.requestMetadata.call_args.args[2]
    view.describeOfTree('default.second')
    secondCallback = view.requestMetadata.call_args.args[2]

    firstCallback(1, describeResult, '')   #older answer arrives late
    secondCallback(2, describeResult, '')

    shown = [frame for frame in emittedFrames(view) if 'name' in frame.columns]
    assert len(shown) == 1


def testFailedDescribeShowsTheError():
    view = makeTreeView()
    view.describeOfTree('default.missing')
    callback = view.requestMetadata.call_args.args[2]

    callback(view.describeRequestId, None, 'Table not found')

    failed = emittedFrames(view)[-1]
    assert failed['status'].to_list() == ['failed'] and failed['error'].to_list() == ['Table not found']


def testUpdateTablesWorksWhileAQueryIsRunning():
    view = makeTreeView(cursorIsWorking=True)

    view.updateTables('default')
    assert view.updating
    kind, query, callback = view.requestMetadata.call_args.args
    callback(1, ['luck_dogs', 'luck_owners'], '')

    assert (kind, view.requestMetadata.call_args.kwargs) == ('treeTables', {'payload': 'default'})
    assert view.sessionTree['tree']['default'] == {'luck_dogs': [None, None], 'luck_owners': [None, None]}
    view.tablesUpdated.emit.assert_called_once_with(view.sessionTree, None)
    view.loadData.assert_called_once()
    assert not view.updating
    view.statusMessage.emit.assert_called_with('status-bar.updated-db')


def testFailedUpdateTablesAddsNothing():
    view = makeTreeView()
    view.updateTables('default')
    view.requestMetadata.call_args.args[2](1, None, 'denied')

    assert view.sessionTree['tree']['default'] == {}
    assert not view.updating


#------------------------------------------------------------
# Assistants
#------------------------------------------------------------
def makeAssistWindow(actionText):
    window = makeFakeMain(
        tabWidget=MagicMock(), cursorIsWorking=True, conn=SharedConnection(),
        verifyConn=lambda: True, identifyTable=lambda: 'default.luck_dogs',
        list_assist=FakeConfig({actionText: 'SELECT * FROM {table}'}),
        requestMetadata=MagicMock(return_value=1), runQueries=MagicMock(),
        current_result=MagicMock(), current_paramsEtl={}, re_parameters=MainWindow.re_parameters)
    window.menuAction = SimpleNamespace(text=lambda: actionText)
    window.finishAssist = partial(execute_methods.finishAssist, window)
    return window


@pytest.mark.parametrize('actionText', ['Count by ingestion', 'Copy columns'])
def testAssistantDescribeGoesToTheWorkerEvenWhileAQueryIsRunning(actionText):
    window = makeAssistWindow(actionText)

    execute_methods.runAssist(window, window.menuAction)

    kind, query, callback = window.requestMetadata.call_args.args
    assert (kind, query) == ('describe', 'DESCRIBE default.luck_dogs;')
    window.runQueries.assert_not_called()


def testCountByIngestionQueuesTheBuiltQuery():
    window = makeAssistWindow('Count by ingestion')
    execute_methods.runAssist(window, window.menuAction)

    window.requestMetadata.call_args.args[2](1, describeResult, '')

    window.runQueries.assert_called_once_with(
        'SELECT ingestion_year, COUNT(1) FROM default.luck_dogs GROUP BY 1 ORDER BY 1 DESC')


def testCopyColumnsCopiesTheNames():
    window = makeAssistWindow('Copy columns')
    execute_methods.runAssist(window, window.menuAction)

    window.requestMetadata.call_args.args[2](1, describeResult, '')

    window.app.clipboard.return_value.setText.assert_called_once_with('id\n, ingestion_year\n, name')
    window.current_result.loadData.assert_called_once()


def testFailedAssistantDescribeDoesNothing():
    window = makeAssistWindow('Count by ingestion')
    execute_methods.runAssist(window, window.menuAction)

    window.requestMetadata.call_args.args[2](1, None, 'denied')

    window.runQueries.assert_not_called()


def testOtherAssistantsAreQueuedWhileAQueryIsRunning():
    window = makeAssistWindow('Select all')

    execute_methods.runAssist(window, window.menuAction)

    window.runQueries.assert_called_once_with('SELECT * FROM default.luck_dogs')
    window.requestMetadata.assert_not_called()


#------------------------------------------------------------
# Opening at start
#------------------------------------------------------------
def makeConnectedWindow(dsn):
    window = makeFakeMain(
        cfg_session=FakeConfig({'prede_dsn': dsn}), lbl_status=MagicMock(), bt_connect=MagicMock(),
        firstConnectionSignal=MagicMock(), recordingLog=False, metadataDsn=None,
        openMetadataConnection=MagicMock(), cursorIsWorking=False, retiredConnections=[])
    #connectedDSN closes the replaced connection
    window.retireConnection = partial(execute_methods.retireConnection, window)
    return window


def testMetadataConnectionOpensOnFirstConnectionAndOnDsnChangeOnly():
    window = makeConnectedWindow('DSN_A')

    execute_methods.connectedDSN(window, FakeConnection())   #start
    execute_methods.connectedDSN(window, FakeConnection())   #periodic reconnection
    window.dsn = 'DSN_B'
    execute_methods.connectedDSN(window, FakeConnection())   #DSN change

    assert [c.args for c in window.openMetadataConnection.emit.call_args_list] == [('DSN_A',), ('DSN_B',)]


def testARequestAfterStopRequestsIsDroppedWithoutConnecting(server, caplog):
    """When LUCK closes, the requests still queued must not reach the server."""
    worker = AsyncMetadata()
    worker.stopRequests()

    with caplog.at_level('DEBUG'):
        answers = runWorker(worker, (1, 'describe', 'DSN_A', 'DESCRIBE t;'))

    assert answers == [] and server.opened == [] and server.threads == []
    assert 'Metadata request dropped while LUCK closes (describe)' in caplog.text


def assistStatus(window):
    """The status table shown in the results of the tab, as a dictionary."""
    data, kind = window.current_result.loadData.call_args.args
    assert kind == 'status'
    return data.row(0, named=True)


@pytest.mark.parametrize('actionText', ['Copy columns', 'Count by ingestion', 'Describe'])
@pytest.mark.parametrize('describe, error, shown', [
    (None, 'no such table', 'no such table'),
    (pl.DataFrame({'name': []}, schema={'name': pl.String}), '', 'tab-eco.tree.no-columns')])
def testAFailedAssistantIsToldInTheResults(actionText, describe, error, shown):
    window = makeAssistWindow(actionText)

    window.finishAssist(actionText, 'dogs', 'q', 1, describe, error)

    row = assistStatus(window)
    assert (row['status'], row['error']) == ('execution.status.failed', shown)
    assert row['query'] == f'{actionText}: dogs'
    window.runQueries.assert_not_called()


def testATableWithoutTheDateColumnsIsTold():
    window = makeAssistWindow('Count by ingestion')

    window.finishAssist('Count by ingestion', 'dogs', 'q', 1, pl.DataFrame({'name': ['id']}), '')

    assert assistStatus(window)['error'] == 'tab-eco.tree.no-ingestion'


@pytest.mark.parametrize('dbms, withCatalog', [('SQLite', True), ('PostgreSQL', True), ('Impala', False), ('', False), (None, False)])
def testDescribeUsesTheCatalogOnlyWhereTheStatementDoesNotExist(dbms, withCatalog):
    window = makeAssistWindow('Describe')
    window.dsn = 'DSN_A'
    window.dbmsNames = {'DSN_A': dbms}

    execute_methods.runAssist(window, window.menuAction)

    assert window.requestMetadata.called is withCatalog
    assert window.runQueries.called is not withCatalog
    if withCatalog:
        window.requestMetadata.call_args.args[2](1, describeResult, '')
        window.current_result.loadData.assert_called_once_with(describeResult, 'result')


# --- The parameters of an assistant ----------------------------------------------------------

@pytest.fixture
def countBy(monkeypatch):
    """The assistant that counts by a column, with the answers of the user to its questions."""
    window = makeAssistWindow('Count by {input}')
    window.list_assist = FakeConfig({'Count by {input}': 'SELECT {input}, COUNT(1) FROM {table} GROUP BY 1'})
    window.asked, window.answers = [], [('breed', True)]

    def getText(parent, title, label, mode, text):
        window.asked.append((title, label, text))
        return window.answers.pop(0)
    monkeypatch.setattr(execute_methods.QInputDialog, 'getText', getText)
    return window


def testAnAssistantAsksForItsParameter(countBy):
    execute_methods.runAssist(countBy, countBy.menuAction)

    assert countBy.asked == [('Count by {input}', '{input}:', '')]
    countBy.runQueries.assert_called_once_with('SELECT breed, COUNT(1) FROM default.luck_dogs GROUP BY 1')


def testAParameterWithAValueInTheTabIsNotAsked(countBy):
    countBy.current_paramsEtl = {'{input}': 'name'}

    execute_methods.runAssist(countBy, countBy.menuAction)

    assert countBy.asked == []
    countBy.runQueries.assert_called_once_with('SELECT {input}, COUNT(1) FROM default.luck_dogs GROUP BY 1')


@pytest.mark.parametrize('answer', [('breed', False), ('', True), ('  ', True)])
def testWithoutAnAnswerNothingRuns(countBy, answer):
    countBy.answers = [answer]

    execute_methods.runAssist(countBy, countBy.menuAction)

    countBy.runQueries.assert_not_called()


def testATypedParameterIsWrittenAsItsTypeAndAWrongValueIsTold(countBy):
    countBy.list_assist = FakeConfig({'Count by {input}': 'SELECT * FROM {table} WHERE kg > {kg:num=5} AND breed = {b:str}'})
    countBy.answers = [('20', True), ('Husky', True), ('many', True), ('Husky', True)]

    execute_methods.runAssist(countBy, countBy.menuAction)
    assert [label for _, label, _ in countBy.asked] == ['{kg:num=5}:', '{b:str}:'] and countBy.asked[0][2] == '5'
    countBy.runQueries.assert_called_once_with("SELECT * FROM default.luck_dogs WHERE kg > 20 AND breed = 'Husky'")

    execute_methods.runAssist(countBy, countBy.menuAction)
    assert countBy.runQueries.call_count == 1
    assert assistStatus(countBy)['status'] == 'execution.status.failed'
