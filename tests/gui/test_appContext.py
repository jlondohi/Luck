# SPDX-License-Identifier: GPL-3.0-or-later
"""The About window, the syntax highlighting and the search window are built from an AppContext.

The context of the first test is made by hand from the distributed settings: no
``MainWindow`` exists, which is the point of giving widgets a context.
"""
import dataclasses
from decimal import Decimal

import pytest

from MyPackages.AboutWidget import AboutWidget
from MyPackages.AppContext import AppContext
from MyPackages.AppPaths import AppPaths
from MyPackages.YamlHandler import YamlHandler
from MyPackages.core.selectionTotals import SelectionTotals
from helpers.fakes import fakeI18n
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def context(srcPath):
    paths = AppPaths(srcPath)
    version = YamlHandler(str(paths.settingsDir / 'version.yaml'))
    version.index['version'] = '9.8.7'
    return AppContext(i18nNes=fakeI18n, paths=paths,
                      cfg_shortcut=YamlHandler(str(paths.settingsDir / 'config_shortcut.yaml')), version=version,
                      cfg_app=None, cfg_session=None, dict_profiles={}, list_assist=None,
                      dict_styledSheets={})


def testTheAboutWindowNeedsOnlyAContext(qtbot, context):
    about = AboutWidget(context)
    qtbot.addWidget(about)

    assert about.context is context
    assert about.parent is None
    assert about.lbl_status.text() == '<b>Version:</b> 9.8.7'
    assert about.windowTitle() == 'Luck'
    assert about.qtb_description.toPlainText().strip()
    #The title bar reads the services from the About window, which takes them from the context
    assert (about.i18nNes, about.paths, about.cfg_shortcut) == (context.i18nNes, context.paths, context.cfg_shortcut)


def testTheFieldsOfAContextCannotBeReplaced(context):
    with pytest.raises(dataclasses.FrozenInstanceError):
        context.version = None


def testTheMainWindowGivesItsServicesToTheContext(mainWindow):
    context = mainWindow.appContext

    assert (context.i18nNes, context.paths, context.cfg_shortcut, context.version) == (
        mainWindow.i18nNes, mainWindow.paths, mainWindow.cfg_shortcut, mainWindow.version)
    assert context.cfg_app is mainWindow.cfg_app
    assert context.cfg_session is mainWindow.cfg_session
    assert context.dict_profiles is mainWindow.dict_profiles
    assert context.list_assist is mainWindow.list_assist
    assert context.dict_styledSheets is mainWindow.dict_styledSheets


def testShowAboutOpensItFromTheMainWindow(mainWindow):
    mainWindow.showAbout()
    about = mainWindow.aboutOfWindow

    assert about.isVisible()
    assert about.context is mainWindow.appContext
    assert about.parent is mainWindow
    assert mainWindow.version.index.get('version') in about.lbl_status.text()
    about.close()


#The syntax highlighting of the editors takes the context too
#------------------------------------------------------------
def testTheEditorsColorWithTheContextOfTheWindow(mainWindow):
    from MyPackages.MyPlainTextEdit import MyPlainTextEdit
    editors = mainWindow.centralWidget().findChildren(MyPlainTextEdit)

    assert editors
    assert all(editor.highlighter.context is mainWindow.appContext for editor in editors)


def testChangingTheProfileRecolorsThroughTheContext(mainWindow):
    from MyPackages.MyPlainTextEdit import MyPlainTextEdit
    current = mainWindow.cfg_session.index.get('internal_profile')
    other = next(name for name in mainWindow.dict_profiles if name != current)

    mainWindow.applyProfileFormat(other)

    for editor in mainWindow.centralWidget().findChildren(MyPlainTextEdit):
        assert editor.highlighter.profiles is mainWindow.appContext.dict_profiles[other]


#The search window of the editor takes the context too
#-----------------------------------------------------
@pytest.fixture
def searchWindow(qtbot, context):
    from PyQt6.QtWidgets import QPlainTextEdit
    from MyPackages.MySearchWidget import MySearchWidget
    editor = QPlainTextEdit()
    editor.searchedWord = None
    qtbot.addWidget(editor)
    search = MySearchWidget(context, editor)
    qtbot.addWidget(search)
    return search, editor


def testTheSearchWindowNeedsOnlyAContextAndAnEditor(searchWindow, context):
    search, editor = searchWindow

    assert search.context is context
    assert search.textWidget is editor
    #parent() is the method of Qt again: no Qt parent until the window anchors it to its editor
    assert search.parent() is None

    search.qle_textSearch.setText('luck')

    assert editor.searchedWord == 'luck'


def testTheButtonsOfTheSearchWindowEmitItsSignals(searchWindow):
    search, _ = searchWindow
    emitted = []
    for name in ('upBoton', 'downBoton', 'reemOne', 'reemAll'):
        getattr(search, name).connect(lambda name=name: emitted.append(name))

    for button in (search.bt_up, search.bt_down, search.bt_replaceO, search.bt_replaceA):
        button.click()

    assert emitted == ['upBoton', 'downBoton', 'reemOne', 'reemAll']


def testReplaceShowsItsFieldAndClosingForgetsTheWord(searchWindow):
    search, editor = searchWindow
    ended = []
    search.endSearching.connect(lambda: ended.append(True))
    search.show()
    search.qle_textSearch.setText('luck')

    search.bt_showReplace.click()
    assert search.fm_replace.isVisible()
    assert not search.bt_showReplace.isEnabled()

    search.close()
    assert editor.searchedWord is None
    assert ended == [True]


def testTheSearchWindowOfTheMainWindowTakesItsContext(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(1)
    mainWindow.searchText()
    editor = mainWindow.current_etlEditor
    search = mainWindow.dict_MySearchWidget[editor.objectName()]

    assert search.context is mainWindow.appContext
    #Its Qt parent is the editor it is anchored to, no longer hidden by an attribute
    assert search.parent() is editor
    search.close()


#The title bar takes the context, and its buttons emit signals
#-------------------------------------------------------------
titleButtonSignals = {'bt_downloads': 'downloadsRequested', 'bt_baseSetter': 'baseSetterRequested',
                      'bt_light': 'lighterRequested', 'bt_dark': 'darkerRequested', 'bt_export': 'exportRequested',
                      'bt_panelize': 'panelizeRequested', 'bt_expand': 'expandRequested', 'bt_unlink': 'unlinkRequested'}


@pytest.fixture
def titleBar(qtbot, context):
    from PyQt6.QtWidgets import QMainWindow
    from MyPackages.MyTitleBar import MyTitleBar
    window = QMainWindow()
    qtbot.addWidget(window)
    bar = MyTitleBar(context, window, menus=False, buttons=True)
    window.setMenuWidget(bar)
    return bar, window


def testTheTitleBarNeedsOnlyAContextAndAWindow(titleBar, context):
    bar, window = titleBar

    assert bar.context is context
    assert bar.parentWindow is window
    assert bar.parent() is window
    assert bar.bt_downloads.toolTip() == 'tooltips.tb9'


def testTheTooltipsOfTheTitleBarShowTheShortcutsOfTheContext(qtbot, context):
    from PyQt6.QtWidgets import QMainWindow
    from MyPackages.MyTitleBar import MyTitleBar
    context.cfg_shortcut.index.setdefault('buttons', {})['downloads'] = 'Ctrl+Alt+J'
    window = QMainWindow()
    qtbot.addWidget(window)

    bar = MyTitleBar(context, window, menus=False, buttons=True)

    assert bar.bt_downloads.toolTip() == 'tooltips.tb9 (Ctrl+Alt+J)'


def testEachButtonOfTheTitleBarEmitsItsSignal(titleBar):
    bar, _ = titleBar
    emitted = []
    for signal in titleButtonSignals.values():
        getattr(bar, signal).connect(lambda checked, signal=signal: emitted.append((signal, checked)))

    for button in titleButtonSignals:
        getattr(bar, button).click()

    assert emitted == [(signal, getattr(bar, button).isChecked()) for button, signal in titleButtonSignals.items()]


def testTheWindowButtonsActOnTheWindowOfTheBar(titleBar, qtbot):
    bar, window = titleBar
    window.show()
    qtbot.waitExposed(window)

    bar.maximizeWindow()
    assert window.isMaximized()
    bar.restoreWindow()
    assert not window.isMaximized()

    bar.bt_close.click()
    assert not window.isVisible()


def testTheMainWindowAnswersEverySignalOfItsTitleBar(mainWindow):
    bar = mainWindow.fm_title

    assert bar.context is mainWindow.appContext
    for signal in titleButtonSignals.values():
        assert bar.receivers(getattr(bar, signal)) == 1, signal


#The parameter bar takes the context, and the window applies what it emits
#--------------------------------------------------------------------------
@pytest.fixture
def parameterTab(mainWindow):
    """The current tab of the real window, with the parameters {year} and {city} drawn."""
    tabData = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]
    mainWindow.paramSearcher('select {year}, {city}', tabData)
    tabData['dict_paramsEtl']['{year}'] = '2024'
    mainWindow.updatePManager((tabData['params_manager'], tabData['dict_paramsEtl']))
    return tabData


def testTheParameterBarOfTheWindowIsBuiltFromItsContext(mainWindow, parameterTab):
    bar = parameterTab['params_manager']

    assert bar.context is mainWindow.appContext
    assert bar.params is parameterTab['dict_paramsEtl']
    for signal in ('openRequested', 'saveRequested', 'paramsChanged'):
        assert bar.receivers(getattr(bar, signal)) == 1, signal


def testPastingInTheBarChangesItsTabAndItsFields(mainWindow, parameterTab):
    from PyQt6.QtWidgets import QApplication, QLineEdit
    bar = parameterTab['params_manager']
    QApplication.clipboard().setText('{"{city}": "Cali"}')

    bar.actionPaste()

    assert parameterTab['dict_paramsEtl'] == {'{year}': '2024', '{city}': 'Cali'}
    assert mainWindow.current_paramsEtl is parameterTab['dict_paramsEtl']
    assert bar.params is parameterTab['dict_paramsEtl']
    assert 'Cali' in [field.text() for field in bar.findChildren(QLineEdit)]


def testDeletingAllInTheBarEmptiesItsTab(mainWindow, parameterTab):
    bar = parameterTab['params_manager']

    bar.actionDelAll()

    assert parameterTab['dict_paramsEtl'] == {'{year}': '', '{city}': ''}
    assert mainWindow.current_paramsEtl is parameterTab['dict_paramsEtl']
    assert not bar.parameterBag.get('{year}')


def testTheMenuOfTheBarOpensAndSavesThroughTheWindow(mainWindow, monkeypatch):
    from MyPackages.MainWindow import MainWindow
    calls = []
    #The connections hold the functions of the window as they were when the tab was built
    monkeypatch.setattr(MainWindow, 'savingChangesP', lambda self, *args: calls.append(('save',) + args))
    monkeypatch.setattr(MainWindow, 'openFileP', lambda self, *args: calls.append(('open',) + args))
    mainWindow.newScriptTab()
    newBar = mainWindow.current_pManager

    newBar.saveRequested.emit('saveAs')
    newBar.openRequested.emit()

    assert calls == [('save', '', 'saveAs'), ('open', True)]


#The database tree takes the context and two functions of the metadata worker
#----------------------------------------------------------------------------
@pytest.fixture
def treeAlone(qtbot, context):
    """A tree built from a context and plain functions, without a window, with its signals recorded."""
    import polars as pl
    from helpers.fakes import FakeConfig
    from MyPackages.MyTreeView import MyTreeView
    context = dataclasses.replace(context, cfg_session=FakeConfig({'fetch-limit': 2}),
                                  list_assist=FakeConfig({'Describe': 'DESCRIBE {table}'}))
    requests = []

    def requestMetadata(kind, query, callback, payload=None):
        requests.append((kind, query, callback, payload))
        return len(requests)

    tree = MyTreeView(context, requestMetadata, lambda: True)
    qtbot.addWidget(tree)
    tree.requests = requests
    tree.emitted = []
    for name in ('describedTableChanged', 'columnsDescribed', 'statusMessage', 'tablesUpdated', 'updateAllRequested'):
        getattr(tree, name).connect(lambda *args, name=name: tree.emitted.append((name,) + args))
    tree.shown = []
    tree.describeReady.connect(tree.shown.append)
    tree.loadData({'tree': {'sales': {'orders': [None, None]}}})
    tree.frame = pl.DataFrame({'name': ['id', 'total', 'day'], 'type': ['int', 'double', 'date']})
    return tree


def testTheTreeNeedsOnlyAContextAndTheFunctionsOfTheWorker(treeAlone, context):
    assert treeAlone.context.i18nNes is context.i18nNes
    assert treeAlone.parent() is None
    assert treeAlone.proxyModel.index(0, 0).data() == 'sales'


def testADescriptionTellsItsTitleAndItsColumns(treeAlone):
    treeAlone.describeOfTree('sales.orders', ('sales', 'orders'))
    kind, _, callback, payload = treeAlone.requests[-1]
    callback(1, treeAlone.frame, '')

    assert (kind, payload) == ('treeColumns', ('sales', 'orders'))
    assert treeAlone.emitted == [('describedTableChanged', 'execution.header.table: sales.orders'),
                                 ('columnsDescribed', 'sales', 'orders', treeAlone.frame, None)]
    assert treeAlone.shown[-1] is treeAlone.frame


def testUpdatingADatabaseTellsTheStatusAndGivesTheTreeToSave(treeAlone):
    treeAlone.updateTables('sales')
    kind, _, callback, payload = treeAlone.requests[-1]
    callback(1, ['orders', 'invoices'], '')

    assert (kind, payload) == ('treeTables', 'sales')
    assert treeAlone.emitted == [('statusMessage', 'status-bar.update-db'),
                                 ('tablesUpdated', treeAlone.sessionTree, None),
                                 ('statusMessage', 'status-bar.updated-db')]
    assert set(treeAlone.sessionTree['tree']['sales']) == {'orders', 'invoices'}


def testUpdatingEveryDatabaseIsAskedToTheWindow(treeAlone):
    treeAlone.updateAllTree()
    assert treeAlone.emitted == [('updateAllRequested', None)]


def testTheAssistantsShowTheFetchLimitOfTheSession(treeAlone):
    treeAlone.runAssistOnTable('Describe', 'sales.orders')
    treeAlone.requests[-1][2](1, treeAlone.frame, '')
    assert treeAlone.shown[-1].height == 2

    #The window changes the limit of the session when the user changes it
    treeAlone.context.cfg_session.index['fetch-limit'] = 3
    treeAlone.runAssistOnTable('Describe', 'sales.orders')
    treeAlone.requests[-1][2](2, treeAlone.frame, '')
    assert treeAlone.shown[-1].height == 3


def testTheMainWindowAnswersEverySignalOfItsTree(mainWindow):
    tree = mainWindow.dataBaseTree

    assert tree.context is mainWindow.appContext
    assert (tree.requestMetadata, tree.verifyConn) == (mainWindow.requestMetadata, mainWindow.verifyConn)
    for signal in ('describeReady', 'describedTableChanged', 'columnsDescribed', 'statusMessage',
                   'tablesUpdated', 'updateAllRequested'):
        assert tree.receivers(getattr(tree, signal)) == 1, signal


def testTheSignalsOfTheTreeReachTheWindow(mainWindow, monkeypatch):
    from unittest.mock import MagicMock
    tree = mainWindow.dataBaseTree
    monkeypatch.setattr(mainWindow.actualSession, 'saveSessionTree', MagicMock(name='saveSessionTree'))
    monkeypatch.setattr(mainWindow, 'refreshCompletionWords', MagicMock(name='refreshCompletionWords'))
    monkeypatch.setattr(mainWindow, 'downloadTree', MagicMock(name='downloadTree'))
    sessionTree = {'tree': {'sales': {'orders': [None, None]}}}

    tree.describedTableChanged.emit('table: sales.orders')
    tree.statusMessage.emit('updated')
    tree.tablesUpdated.emit(sessionTree, None)
    tree.updateAllRequested.emit(None)

    assert mainWindow.tableDescribed.text() == 'table: sales.orders'
    assert mainWindow.lbl_status.text() == 'updated'
    mainWindow.actualSession.saveSessionTree.assert_called_once_with(sessionTree, None)
    mainWindow.refreshCompletionWords.assert_called_once_with()
    mainWindow.downloadTree.assert_called_once_with(force=True, dsn=None)


#The model and the delegate of the result table take the context
#----------------------------------------------------------------
@pytest.fixture
def tableContext(context):
    """A context with the bundled style profiles and settings, without a window."""
    from helpers.fakes import FakeConfig
    from MyPackages.utils.window_methods import loadProfiles
    return dataclasses.replace(context, dict_profiles=loadProfiles(str(context.paths.profilesDir)),
                               cfg_app=FakeConfig({'truncate-after': 5}), cfg_session=FakeConfig({}))


def testTheModelOfTheResultsNeedsOnlyAContext(tableContext):
    import polars as pl
    from MyPackages.MyResultTable import PolarsModel

    model = PolarsModel(pl.DataFrame({'text': ['a long text']}), tableContext)

    assert model.context is tableContext
    assert model.parent() is None
    assert model.data(model.index(0, 0)) == 'a lon ' + tableContext.i18nNes('tab-result', 'cell', 'truncated')


def testTheDelegateOfTheResultsPaintsWithTheProfilesOfTheContext(tableContext):
    from MyPackages.MyResultTable import CustomDelegate
    first, second = list(tableContext.dict_profiles)[:2]

    delegate = CustomDelegate(tableContext)
    delegate.updatePaint(first)
    assert delegate.context is tableContext
    assert delegate.backgroundColor == tableContext.dict_profiles[first]['result-background-color']

    delegate.updatePaint(second)
    assert delegate.profile is tableContext.dict_profiles[second]


def testTheResultTablesOfTheWindowGiveItsContextToTheirModelAndDelegate(mainWindow):
    tables = [mainWindow.current_result, mainWindow.dbtResult, mainWindow.hitoricResult]

    for table in tables:
        assert table.model.context is mainWindow.appContext
        assert table.delegate.context is mainWindow.appContext
        #The table owns them, so closing it frees them
        assert (table.model.parent(), table.delegate.parent()) == (table, table)


#The result table takes the context, and the window connects its signals
#-----------------------------------------------------------------------
@pytest.fixture
def tableAlone(qtbot, tableContext):
    """A result table built from a context, without a window, with its signals recorded."""
    import polars as pl
    from helpers.fakes import FakeConfig
    from MyPackages.MyResultTable import MyResultTable
    profileName = list(tableContext.dict_profiles)[0]
    context = dataclasses.replace(tableContext, cfg_session=FakeConfig({'internal_profile': profileName}),
                                  dict_styledSheets={'MyTooltip': '', 'QMessageBox': ''})
    table = MyResultTable(context)
    qtbot.addWidget(table)
    table.emitted = []
    table.selectionCounted.connect(lambda *args: table.emitted.append(('selectionCounted',) + args))
    table.statusMenuRequested.connect(lambda *args: table.emitted.append(('statusMenuRequested',) + args))
    table.profileRequested.connect(lambda source: table.emitted.append(('profileRequested', source)))
    table.compareRequested.connect(lambda source: table.emitted.append(('compareRequested', source)))
    table.loadData(pl.DataFrame({'id': [1, 2, 3], 'name': ['a', 'b', 'c']}), 'result')
    table.resize(400, 300)
    table.show()
    qtbot.waitExposed(table)
    return table


def testTheResultTableNeedsOnlyAContext(tableAlone):
    assert tableAlone.context.dict_styledSheets == {'MyTooltip': '', 'QMessageBox': ''}
    assert tableAlone.tooltipHost is None
    assert tableAlone.model.ResultDF.shape == (3, 2)


def testTheSelectionOfTheTableEmitsItsCounts(tableAlone):
    tableAlone.emitted.clear()
    tableAlone.selectAll()

    assert tableAlone.emitted[-1] == ('selectionCounted', 3, 2, 6, SelectionTotals(6, Decimal(2), 3))


def testTheProfileAndCompareActionsEmitTheirTable(tableAlone):
    tableAlone.emitted.clear()
    tableAlone.profileAction.trigger()
    tableAlone.compareAction.trigger()

    assert tableAlone.emitted == [('profileRequested', tableAlone), ('compareRequested', tableAlone)]


def testAStatusTableAsksTheWindowForItsMenu(tableAlone):
    from PyQt6.QtCore import QPoint
    tableAlone.emitted.clear()
    tableAlone.rType = 'status'
    position = QPoint(5, 5)

    tableAlone.cellMenu(position)

    assert tableAlone.emitted == [('statusMenuRequested', tableAlone, tableAlone.indexAt(position).row(),
                                   tableAlone.mapToGlobal(position))]


def testWithoutAHostTheWindowOfACellIsAWindowOfItsOwn(tableAlone):
    tableAlone.showCellInfo(0, 1)

    assert tableAlone.tooltip.parent() is None
    assert tableAlone.tooltip.context is tableAlone.context
    assert tableAlone.tooltip.text == 'a'
    tableAlone.tooltip.close()


resultTableSignals = ('selectionCounted', 'statusMenuRequested', 'profileRequested', 'compareRequested')


def testTheWindowConnectsEveryResultTableItCreates(mainWindow):
    tables = [mainWindow.current_result, mainWindow.dbtResult, mainWindow.hitoricResult]

    for table in tables:
        assert table.context is mainWindow.appContext
        assert table.tooltipHost is mainWindow.tabWidget
        for signal in resultTableSignals:
            assert table.receivers(getattr(table, signal)) == 1, signal


def testTheRowsAndColumnsOfATableReachTheStatusBar(mainWindow):
    shown = []
    mainWindow.rowsColsChanged.connect(shown.append)
    _rows, _cols = mainWindow.i18nNes('status-bar', 'rows-cols')

    mainWindow.current_fetched = False
    mainWindow.current_result.selectionCounted.emit(1500, 3, 1, None)
    assert mainWindow.bt_rowsCols.text() == f'{_rows}: 1,500, {_cols}: 3'
    mainWindow.current_fetched = True
    mainWindow.current_result.selectionCounted.emit(1500, 3, 0, None)
    assert mainWindow.bt_rowsCols.text() == f'{_rows}: >1,500, {_cols}: 3'
    mainWindow.current_result.selectionCounted.emit(1500, 3, 12, None)
    assert mainWindow.bt_rowsCols.text() == f"{mainWindow.i18nNes('status-bar', 'cells')}: 12"
    assert shown == [f'{_rows}: 1,500, {_cols}: 3', f'{_rows}: >1,500, {_cols}: 3',
                     f"{mainWindow.i18nNes('status-bar', 'cells')}: 12"]


def testTheStatusMenuOfATabIsShownByTheWindow(mainWindow, monkeypatch):
    from unittest.mock import MagicMock
    from PyQt6.QtCore import QPoint
    menu = MagicMock(name='menu')
    monkeypatch.setattr(mainWindow, 'statusMenu', MagicMock(return_value=menu))
    table = mainWindow.current_result

    table.statusMenuRequested.emit(table, 2, QPoint(30, 40))

    mainWindow.statusMenu.assert_called_once_with(table, 2)
    menu.exec.assert_called_once_with(QPoint(30, 40))


def testACopyOfResultsProfilesAndComparesThroughTheWindow(mainWindow, monkeypatch):
    import polars as pl
    from unittest.mock import MagicMock
    from MyPackages.ResultCopyWindow import ResultCopyWindow
    calls = []
    #The connections hold the functions of the window as they were when the table was built
    from MyPackages.MainWindow import MainWindow
    monkeypatch.setattr(MainWindow, 'profileResults', lambda self, table: calls.append(('profile', table)))
    monkeypatch.setattr(MainWindow, 'compareResults', lambda self, table: calls.append(('compare', table)))
    copy = ResultCopyWindow(mainWindow, pl.DataFrame({'n': [1]}), 'result', 'source')

    copy.result.profileAction.trigger()
    copy.result.compareAction.trigger()

    assert calls == [('profile', copy.result), ('compare', copy.result)]
    assert copy.result.tooltipHost is mainWindow.tabWidget
    copy.close()


#The editor takes the context, and the window connects its signals
#-----------------------------------------------------------------
@pytest.fixture
def editorAlone(qtbot, context):
    """An editor built from a context with the bundled settings, without a window, with its signals recorded."""
    from helpers.fakes import FakeConfig
    from MyPackages.MyPlainTextEdit import MyPlainTextEdit
    from MyPackages.utils.window_methods import loadProfiles
    settingsDir = context.paths.settingsDir
    #The real texts: the editor reads pairs of them (line and column)
    texts = YamlHandler(str(context.paths.i18nDir / 'en-US.yaml')).getNested
    context = dataclasses.replace(context, i18nNes=texts,
                                  dict_profiles=loadProfiles(str(context.paths.profilesDir)),
                                  cfg_app=FakeConfig({}),
                                  cfg_session=YamlHandler(str(settingsDir / 'config_session.yaml')))
    editor = MyPlainTextEdit(YamlHandler(str(settingsDir / 'config_syntax_list.yaml')),
                             YamlHandler(str(settingsDir / 'config_autocomplete_list.yaml')), context)
    qtbot.addWidget(editor)
    editor.emitted = []
    editor.textModified.connect(lambda source: editor.emitted.append(('textModified', source)))
    editor.totalLinesText.connect(lambda text: editor.emitted.append(('totalLinesText', text)))
    editor.lineBlockText.connect(lambda text: editor.emitted.append(('lineBlockText', text)))
    return editor


def testTheEditorNeedsOnlyAContext(editorAlone):
    assert editorAlone.parent() is None
    assert editorAlone.highlighter.context is editorAlone.context
    assert editorAlone.tabSpaces == editorAlone.context.cfg_session.index.get('tab-spaces')


def testTheEditorTellsItsChangesAndItsLines(editorAlone):
    editorAlone.setPlainText('select 1\nfrom dual\nwhere 1 = 1')

    names = [event[0] for event in editorAlone.emitted]
    assert ('textModified', editorAlone) in editorAlone.emitted
    lines = editorAlone.i18nNes('status-bar', 'lines')
    assert ('totalLinesText', f'{lines} 3') in editorAlone.emitted
    assert 'lineBlockText' in names


def testASuppressedChangeIsNotTold(editorAlone):
    editorAlone.suppressTextChanged = True
    editorAlone.setPlainText('select 1')

    assert ('textModified', editorAlone) not in editorAlone.emitted


def testTheWindowConnectsTheSignalsOfItsEditors(mainWindow):
    tabData = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]
    editor = tabData['text_editor']

    assert editor.context is mainWindow.appContext
    for signal in ('textModified', 'totalLinesText', 'lineBlockText'):
        assert editor.receivers(getattr(editor, signal)) == 1, signal


def testWritingInAnEditorMarksItsTabAndShowsItsLines(mainWindow):
    tabData = mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]
    editor = tabData['text_editor']
    tabData['saved'] = True

    editor.setPlainText('select 1\nfrom dual\nwhere 1 = 1\nlimit 5')

    assert tabData['saved'] is False
    assert mainWindow.bt_totalLines.text().endswith(' 4')
    cursor = editor.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    editor.setTextCursor(cursor)
    line, column = mainWindow.i18nNes('status-bar', 'line-block')
    assert mainWindow.bt_lineBlock.text() == f'{line}: 4, {column}: 8'


def testTheStatusBarShowsTheSumAndTheAverageOfTheSelection(mainWindow):
    import polars as pl
    mainWindow.tabWidget.setCurrentIndex(1)
    table = mainWindow.current_result
    table.loadData(pl.DataFrame({'id': [1, 2, 6], 'name': ['a', 'b', 'c']}), 'result')

    table.selectAll()
    assert mainWindow.bt_rowsCols.text() == 'Num. cells: 6   Sum: 9   Average: 3'
    table.selectColumn(1)
    assert mainWindow.bt_rowsCols.text() == 'Num. cells: 3'
    table.setCurrentIndex(table.model.index(0, 0))
    assert mainWindow.bt_rowsCols.text() == 'Rows: 3, Columns: 2'
