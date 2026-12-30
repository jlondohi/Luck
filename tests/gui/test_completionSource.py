# SPDX-License-Identifier: GPL-3.0-or-later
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
from MyPackages.core.completionNames import completionWords, sortKey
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
                        lambda kind, query, callback, payload=None, background=False:
                        requests.append((kind, payload, callback)) or len(requests))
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

    #The window moves to another DSN (the one of another tab)
    window.dsn = 'otro_dsn'
    window.refreshCompletionWords()
    assert 'cliente_id' not in wordsOf(window.current_etlEditor)



def testTheColumnsOfANewTableAreInsertedWithoutResettingTheModel(window):
    resets = []
    window.completionModel.modelReset.connect(lambda: resets.append(True))

    window.rememberCompletionColumns('ventas', 'clientes', describe('cliente_id', 'nombre_cliente', 'Ventas'))

    assert resets == []
    assert wordsOf(window.current_etlEditor) == window.completionWords == window.buildCompletionWords()
    assert window.completionKeys == [sortKey(word) for word in window.completionWords]


def openGlobalList(editor, prefix):
    """Types a prefix after a keyword, which opens the list of the shared words."""
    editor.setPlainText('select ')
    editor.moveCursor(editor.textCursor().MoveOperation.End)
    editor.setFocus()
    QTest.keyClicks(editor, prefix)
    popup = editor.completer.popup()
    assert popup.isVisible() and editor.completer.model() is editor.completerModel
    return popup


@pytest.mark.parametrize('change', ['insert', 'rebuild'])
def testAnOpenSuggestionListKeepsItsSelectedWordWhenTheWordsChange(window, change):
    editor = window.current_etlEditor
    popup = openGlobalList(editor, 'cli')
    assert popup.currentIndex().data() == 'clientes'

    if change == 'insert':
        window.rememberCompletionColumns('ventas', 'pedidos', describe('clia', 'clix'))
    else:
        window.rememberCompletionColumns('ventas', 'pedidos', describe('clia'))
        window.rememberCompletionColumns('ventas', 'pedidos', describe('clia', 'clix'))

    assert popup.isVisible()
    assert editor.completer.completionCount() == 3
    assert popup.currentIndex().data() == 'clientes'
    popup.hide()


def testChangedColumnsOfAKnownTableBuildTheListAgain(window):
    window.rememberCompletionColumns('ventas', 'clientes', describe('cliente_id', 'viejo'))

    window.rememberCompletionColumns('ventas', 'clientes', describe('cliente_id', 'nuevo'))

    assert 'viejo' not in window.completionWords and 'nuevo' in window.completionWords
    assert wordsOf(window.current_etlEditor) == window.buildCompletionWords()


def testTheColumnsOfAnotherDsnWaitForIt(window):
    before = list(window.completionWords)

    window.rememberCompletionColumns('ventas', 'clientes', describe('otra_columna'), dsn='otro_dsn')

    assert window.completionWords == before
    window.dsn = 'otro_dsn'
    window.refreshCompletionWords()
    assert 'otra_columna' in wordsOf(window.current_etlEditor)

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
    #Nothing new is asked while the round is not answered
    window.loadQueryColumns()
    assert len(window.requests) == 3
    for requestId, (_, _, callback) in enumerate(window.requests, start=1):
        callback(requestId, None, 'no table')
    window.loadQueryColumns()
    assert len(window.requests) == 6


def testTheTablesLeftAreAskedInTheNextRoundsWithoutWritingAgain(window, monkeypatch, qtbot):
    many = {'tree': {'db': {f't{index}': [None, None] for index in range(5)}}}
    monkeypatch.setattr(window.actualSession, 'tree', many, raising=False)
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    window.current_etlEditor.setPlainText('select * from db.t0 a, db.t1 b, db.t2 c, db.t3 d, db.t4 e')
    window.completionTimer.stop()

    window.loadQueryColumns()
    assert len(window.requests) == 3
    assert not window.completionTimer.isActive()

    #The last answer of the round starts the next one
    for requestId, (_, _, callback) in enumerate(window.requests, start=1):
        callback(requestId, describe(f'c{requestId}'), '')
    assert window.completionTimer.isActive()
    qtbot.waitUntil(lambda: len(window.requests) == 5, timeout=5000)
    for requestId, (_, _, callback) in enumerate(window.requests[3:], start=4):
        callback(requestId, describe(f'c{requestId}'), '')
    assert sorted(payload for _, payload, _ in window.requests) == [('db', f't{index}') for index in range(5)]
    assert not window.completionTimer.isActive()


def testTheColumnRequestsAreBackgroundRequests(window, monkeypatch):
    kinds = []
    monkeypatch.setattr(window, 'requestMetadata',
                        lambda kind, query, callback, payload=None, background=False: kinds.append(background) or 1)
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    window.current_etlEditor.setPlainText('select * from perros')

    window.loadQueryColumns()

    assert kinds == [True]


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


# --- Names after a dot ----------------------------------------------------------------------

def typeAt(editor, text, position, keys):
    """Writes `text`, puts the cursor at `position` and types `keys` there."""
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.setPosition(position)
    editor.setTextCursor(cursor)
    editor.setFocus()
    QTest.keyClicks(editor, keys)


def listedNames(editor):
    model = editor.completer.completionModel()
    return [model.index(row, 0).data() for row in range(model.rowCount())]


@pytest.fixture
def known(window):
    """The columns of two tables are known."""
    window.rememberCompletionColumns('ventas', 'pedidos', describe('pedido_id', 'total', 'fecha'))
    window.rememberCompletionColumns('ventas', 'clientes', describe('cliente_id', 'nombre'))
    return window


def testAfterAnAliasAndADotTheListHasOnlyTheColumnsOfItsTable(known):
    editor = known.current_etlEditor

    typeAt(editor, 'select  from ventas.pedidos p', 7, 'p.')

    assert editor.completer.popup().isVisible()
    assert listedNames(editor) == ['fecha', 'pedido_id', 'total']
    QTest.keyClicks(editor, 'to')
    assert listedNames(editor) == ['total']
    editor.insertCompletion('total')
    assert editor.toPlainText() == 'select p.total from ventas.pedidos p'
    editor.completer.popup().hide()


def testAfterATableNameAndADotTheListHasItsColumns(known):
    editor = known.current_etlEditor

    typeAt(editor, 'select  from ventas.clientes', 7, 'clientes.')

    assert listedNames(editor) == ['cliente_id', 'nombre']
    editor.completer.popup().hide()


def testAfterASchemaAndADotTheListHasItsTables(known):
    editor = known.current_etlEditor

    typeAt(editor, 'select * from ', 14, 'ventas.')

    assert listedNames(editor) == ['clientes', 'pedidos']
    editor.completer.popup().hide()


def testAnUnknownNameKeepsTheUsualList(known):
    editor = known.current_etlEditor

    typeAt(editor, 'select  from ventas.pedidos p', 7, 'x.')
    assert not editor.completer.popup().isVisible()

    QTest.keyClicks(editor, 'tot')
    assert editor.completer.model() is known.completionModel
    assert editor.completer.popup().isVisible()
    editor.completer.popup().hide()


def testTheUsualListComesBackAfterTheNamesOfADot(known):
    editor = known.current_etlEditor
    typeAt(editor, 'select  from ventas.pedidos p', 7, 'p.')
    assert editor.completer.model() is editor.qualifiedModel

    QTest.keyClicks(editor, 'total, sel')

    assert editor.completer.model() is known.completionModel
    assert editor.completer.currentCompletion().lower().startswith('sel')
    editor.completer.popup().hide()


def testTheColumnsNotKnownAreAskedAndShownWhenTheyArrive(window, monkeypatch):
    monkeypatch.setattr(window, 'conn', object(), raising=False)
    editor = window.current_etlEditor
    window.requests.clear()

    typeAt(editor, 'select  from public.perros d', 7, 'd.')

    assert [(kind, payload) for kind, payload, _ in window.requests] == [('treeColumns', ('public', 'perros'))]
    assert not editor.completer.popup().isVisible()
    window.requests[0][2](1, describe('raza', 'nombre'), '')
    assert editor.completer.popup().isVisible()
    assert listedNames(editor) == ['nombre', 'raza']
    editor.completer.popup().hide()


# --- Undo after a completion ------------------------------------------------------------------

def testUndoAfterACompletionLeavesTheLettersTyped(window):
    editor = window.current_etlEditor
    openGlobalList(editor, 'gro')
    editor.insertCompletion('group')
    editor.completer.popup().hide()
    assert editor.toPlainText() == 'select group'

    editor.undo()
    assert editor.toPlainText() == 'select gro'
    editor.undo()
    assert editor.toPlainText() == 'select '
    editor.redo()
    editor.redo()
    assert editor.toPlainText() == 'select group'


def testUndoAfterANameAfterADotLeavesTheLettersTyped(known):
    editor = known.current_etlEditor
    typeAt(editor, 'select  from ventas.pedidos p', 7, 'p.to')
    editor.insertCompletion('total')
    editor.completer.popup().hide()
    assert editor.toPlainText() == 'select p.total from ventas.pedidos p'

    editor.undo()

    assert editor.toPlainText() == 'select p.to from ventas.pedidos p'
