"""The autocompletion of the real window knows the names of the connected source.

The schema tree and the requests to the metadata worker are faked: the session tree is
set by hand and ``requestMetadata`` is replaced, so no database is needed.
"""
import polars as pl
import pytest
from PyQt6.QtCore import QStringListModel, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QCompleter

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.core.completionNames import completionWords
from MyPackages.MyPlainTextEdit import MyPlainTextEdit

sessionTree = {'date': '2026-12-17', 'tree': {
    'ventas': {'clientes': [None, None], 'pedidos': [None, None]},
    'public': {'perros': [None, None]},
}}


def describe(*names):
    return pl.DataFrame({'name': list(names), 'type': ['string'] * len(names), 'comment': [''] * len(names)})


@pytest.fixture
def window(mainWindow, monkeypatch):
    monkeypatch.setattr(mainWindow.actualSession, 'tree', sessionTree, raising=False)
    monkeypatch.setattr(mainWindow.actualSession, 'sessionTreeExists', True)
    requests = []
    monkeypatch.setattr(mainWindow, 'requestMetadata',
                        lambda kind, query, callback, payload=None: requests.append((kind, payload, callback)) or len(requests))
    mainWindow.requests = requests
    mainWindow.refreshCompletionWords()
    yield mainWindow


def editors(window):
    return window.centralWidget().findChildren(MyPlainTextEdit)


def wordsOf(editor):
    return editor.completerModel.stringList()


def testTheEditorsKnowTheDatabasesAndTablesOfTheTree(window):
    for editor in editors(window):
        words = wordsOf(editor)
        assert {'ventas', 'clientes', 'pedidos', 'public', 'perros'} <= set(words)
        assert set(window.autoCompleteList.index['levelOne']) <= set(words)
        assert words == completionWords(words)


def testANewEditorStartsWithTheSameWords(window):
    window.newScriptTab()

    assert wordsOf(window.current_etlEditor) == window.completionWords
    assert all(editor.completer.model() is window.completionModel for editor in editors(window))


def testOnlyTheFirstWordsAreMeasuredForTheWidthOfTheList(window, monkeypatch):
    from MyPackages.MyPlainTextEdit import completionWidthRows
    many = {'tree': {'db': {f'table_{index:05d}': [None, None] for index in range(2000)}}}
    monkeypatch.setattr(window.actualSession, 'tree', many, raising=False)
    window.refreshCompletionWords()
    editor = window.current_etlEditor
    measured = []
    popup = editor.completer.popup()
    original = popup.sizeHintForIndex
    monkeypatch.setattr(popup, 'sizeHintForIndex', lambda index: measured.append(index.row()) or original(index))
    editor.setPlainText('')
    editor.setFocus()

    QTest.keyClicks(editor, 'tab')

    assert editor.completer.completionCount() == 2000
    assert len(measured) == completionWidthRows
    editor.completer.popup().hide()


def testTypingTheStartOfATableOffersIt(window):
    editor = window.current_etlEditor
    editor.setPlainText('select * from ventas.')
    editor.moveCursor(editor.textCursor().MoveOperation.End)
    editor.setFocus()

    QTest.keyClicks(editor, 'ped')

    assert editor.completer.popup().isVisible()
    assert editor.completer.currentCompletion() == 'pedidos'
    editor.completer.popup().hide()


def testTheColumnsOfADescribedTableJoinTheWordsOfItsDsn(window):
    window.rememberCompletionColumns('ventas', 'clientes', describe('cliente_id', 'nombre_cliente'))

    assert {'cliente_id', 'nombre_cliente'} <= set(wordsOf(window.current_etlEditor))

    window.cfg_session.index['prede_dsn'] = 'otro_dsn'
    window.refreshCompletionWords()
    assert 'cliente_id' not in wordsOf(window.current_etlEditor)


def testTheTypingPauseAsksTheColumnsOfTheTablesOfTheQuery(window, monkeypatch):
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    editor = window.current_etlEditor
    editor.setPlainText('select * from ventas.pedidos p join perros d on 1=1; select * from ventas.clientes')
    cursor = editor.textCursor()
    cursor.setPosition(5)
    editor.setTextCursor(cursor)

    window.loadQueryColumns()

    assert [(kind, payload) for kind, payload, _ in window.requests] == [
        ('treeColumns', ('ventas', 'pedidos')), ('treeColumns', ('public', 'perros'))]

    #Each table is asked once, also before its answer arrives
    window.loadQueryColumns()
    assert len(window.requests) == 2

    #The answer gives the columns to the editors
    window.requests[0][2](1, describe('pedido_total'), '')
    assert 'pedido_total' in wordsOf(editor)


def testAFailedAnswerAddsNothingAndIsNotAskedAgain(window, monkeypatch):
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    editor = window.current_etlEditor
    editor.setPlainText('select * from perros')
    before = wordsOf(editor)

    window.loadQueryColumns()
    window.requests[0][2](1, None, 'Fake driver: no table')
    window.loadQueryColumns()

    assert wordsOf(editor) == before
    assert len(window.requests) == 1


def testOnlyAFewTablesAreAskedAtOnce(window, monkeypatch):
    many = {'tree': {'db': {f't{index}': [None, None] for index in range(6)}}}
    monkeypatch.setattr(window.actualSession, 'tree', many, raising=False)
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    window.current_etlEditor.setPlainText('select * from ' + ' join '.join(f'db.t{index}' for index in range(6)))

    window.loadQueryColumns()
    assert len(window.requests) == 3
    window.loadQueryColumns()
    assert len(window.requests) == 6


def testNothingIsAskedWithoutAConnection(window):
    assert not window.conn
    window.current_etlEditor.setPlainText('select * from perros')

    window.loadQueryColumns()

    assert window.requests == []


def testTypingStartsThePauseBeforeAsking(window):
    window.completionTimer.stop()
    QTest.keyClicks(window.current_etlEditor, 'x')

    assert window.completionTimer.isActive()


def testTheSortedSearchFindsWhatAFullReadingFinds():
    words = completionWords(['Ñandú', 'ñame', 'nada', 'İzmir', 'izquierda', 'Straße', 'strasse', 'a_b', 'aB', 'a1',
                             'ZETA', 'zeta_2', '_x', 'Año', 'ano', 'émile', 'Eme', 'ß', 'z'])
    model = QStringListModel(words)
    sortedSearch, fullReading = QCompleter(), QCompleter()
    for completer in (sortedSearch, fullReading):
        completer.setModel(model)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    sortedSearch.setModelSorting(QCompleter.ModelSorting.CaseInsensitivelySortedModel)

    for prefix in sorted({word[:length] for word in words for length in (1, 2, 3)}):
        for completer in (sortedSearch, fullReading):
            completer.setCompletionPrefix(prefix)
        assert sortedSearch.completionCount() == fullReading.completionCount(), prefix
