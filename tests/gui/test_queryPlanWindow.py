# SPDX-License-Identifier: GPL-3.0-or-later
"""The execution plan of the query of the cursor opens in an independent window.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC); the
request to the metadata worker is replaced and its answer is given by hand.
"""
from unittest.mock import MagicMock

import pytest
from PyQt6.QtGui import QFontDatabase, QTextCursor
from PyQt6.QtWidgets import QMessageBox

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.core.queryPlan import QueryPlan
from MyPackages.utils import execute_methods, window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

impalaPlan = ['WARNING: The following tables are missing relevant table and/or column statistics.',
              'default.luck_dogs', '', 'PLAN-ROOT SINK', '|', '00:SCAN HDFS [default.luck_dogs]',
              '   partitions=1/1 files=2 size=954B']


@pytest.fixture
def window(mainWindow, monkeypatch):
    requests = []
    monkeypatch.setattr(mainWindow, 'requestMetadata',
                        lambda kind, query, callback, payload=None: requests.append((kind, payload, callback)) or len(requests))
    monkeypatch.setattr(mainWindow, 'conn', object(), raising=False)
    mainWindow.requests = requests
    mainWindow.tabWidget.setCurrentIndex(1)
    yield mainWindow
    for copyWindow in list(mainWindow.resultCopyWindows):
        copyWindow.close()


@pytest.fixture
def messages(monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon = QMessageBox.Icon
    monkeypatch.setattr(window_methods, 'QMessageBox', box)
    return box


def writeQuery(window, text, position=0, select=False):
    editor = window.current_etlEditor
    editor.setPlainText(text)
    cursor = editor.textCursor()
    if select:
        cursor.select(QTextCursor.SelectionType.Document)
    else:
        cursor.setPosition(position)
    editor.setTextCursor(cursor)


def messageText(messages):
    return messages.return_value.setText.call_args.args[0]


def testTheMenuOffersThePlan(mainWindow):
    assert mainWindow.actionQueryPlan in mainWindow.menuSQL.actions()
    assert mainWindow.actionQueryPlan.text() == mainWindow.i18nNes('sql', 'query-plan')


def testThePlanOfTheQueryOfTheCursorIsAsked(window):
    writeQuery(window, 'select 1;\nselect count(*) from default.luck_dogs;', position=15)

    window.showQueryPlan()

    assert [(kind, payload) for kind, payload, _ in window.requests] == [
        ('plan', ('select count(*) from default.luck_dogs', {}))]
    assert window.lbl_status.text() == window.i18nNes('tab-result', 'plan', 'reading')


def testTheSelectionIsExplainedInsteadOfTheQueryOfTheCursor(window):
    writeQuery(window, 'select a from t', select=True)

    window.showQueryPlan()

    assert window.requests[0][1] == ('select a from t', {})


@pytest.mark.parametrize('text, reason', [('', 'no-query'), ('explain select 1', 'explain')])
def testARefusedQueryIsNotAsked(window, messages, text, reason):
    writeQuery(window, text)

    window.showQueryPlan()

    assert window.requests == []
    expected = window.i18nNes('tab-result', 'plan', 'error', reason).format('explain')
    assert messageText(messages) == expected


def testSeveralSelectedQueriesAreNotAsked(window, messages):
    writeQuery(window, 'select 1; select 2', select=True)

    window.showQueryPlan()

    assert window.requests == []
    assert messageText(messages) == window.i18nNes('tab-result', 'plan', 'error', 'several')


def testTheParametersGoWithTheirValues(window):
    writeQuery(window, 'select * from t where kg > {kg} and day = {d:date=2026-01-31}')
    window.current_paramsEtl.update({'{kg}': '20', '{d:date=2026-01-31}': '', '{other}': '1'})

    window.showQueryPlan()

    assert window.requests[0][1] == ('select * from t where kg > {kg} and day = {d:date=2026-01-31}',
                                     {'{kg}': '20', '{d:date=2026-01-31}': '2026-01-31'})


def testAParameterWithoutAValueIsToldAndNothingIsAsked(window, monkeypatch):
    box = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', box)
    writeQuery(window, 'select * from t where kg > {kg}')
    window.current_paramsEtl['{kg}'] = ''

    window.showQueryPlan()

    assert window.requests == []
    assert '{kg}' in box.return_value.setText.call_args.args[0]


def testWithoutAConnectionNothingIsAsked(window, monkeypatch):
    monkeypatch.setattr(window, 'conn', None)
    monkeypatch.setattr(window, 'verifyConn', lambda: False)
    writeQuery(window, 'select 1')

    window.showQueryPlan()

    assert window.requests == []


def testThePlanOpensInAWindowWithItsWarningsFirst(window):
    writeQuery(window, 'select count(*) from default.luck_dogs')
    window.showQueryPlan()
    callback = window.requests[0][2]

    planWindow = callback(1, QueryPlan('Impala', impalaPlan), '')

    assert isinstance(planWindow, ResultCopyWindow)
    assert planWindow in window.resultCopyWindows
    lines = planWindow.data.to_series().to_list()
    warning = window.i18nNes('tab-result', 'plan', 'warning', 'missing-stats').format('default.luck_dogs')
    assert lines == [warning, ''] + impalaPlan
    assert planWindow.data.columns == [window.i18nNes('tab-result', 'plan', 'column')]
    assert window.i18nNes('tab-result', 'plan', 'title') in planWindow.windowTitle()
    assert 'Impala' in planWindow.windowTitle()
    fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
    assert planWindow.result.font().family() == fixed
    assert window.lbl_status.text() == ''


def testAPlanOfAnotherDatabaseHasNoWarnings(window):
    writeQuery(window, 'select 1')
    window.showQueryPlan()

    planWindow = window.requests[0][2](1, QueryPlan('PostgreSQL', ['Result  (cost=0.00..0.01 rows=1 width=4)']), '')

    assert planWindow.data.to_series().to_list() == ['Result  (cost=0.00..0.01 rows=1 width=4)']


def testAnUnsupportedDatabaseOrAFailureIsTold(window, messages):
    writeQuery(window, 'select 1')
    window.showQueryPlan()
    callback = window.requests[0][2]

    assert callback(1, QueryPlan('Microsoft SQL Server', None), '') is None
    assert messageText(messages) == window.i18nNes('tab-result', 'plan', 'error', 'unsupported').format('Microsoft SQL Server')

    assert callback(1, None, 'Fake driver: syntax error') is None
    assert messageText(messages) == window.i18nNes('tab-result', 'plan', 'error', 'failed').format('Fake driver: syntax error')
    assert window.resultCopyWindows == []


def testTheExplainAssistantShowsThePlan(window, monkeypatch):
    shown = []
    monkeypatch.setattr(window, 'showQueryPlan', lambda: shown.append(True))
    action = MagicMock()
    action.text.return_value = 'Explain'
    monkeypatch.setattr(window, 'runQueries', lambda *args: pytest.fail('the query was run'))

    window.runAssist(action)

    assert shown == [True]
