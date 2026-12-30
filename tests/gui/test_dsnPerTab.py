# SPDX-License-Identifier: GPL-3.0-or-later
"""Each script tab runs its queries on its own DSN.

The real window with a fake driver manager of three DSNs, whose connections always open
(``FakeConnection``): the tabs keep their DSN, share the connection of a DSN, run on it even
when another tab is shown, close the connections no tab uses, and show the tree of their DSN.
"""
import json
from datetime import date

import pyodbc
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox, QTabBar

from helpers.fakes import FakeConnection
from MyPackages.core.settingPacks import writeInherited
from test_MainWindow import fakeDsn, userDataDir  # noqa: F401  (fixtures)
from MyPackages.core.connectionRegistry import ConnectionRegistry
from MyPackages.utils import dsn_mark_methods, execute_methods


@pytest.fixture
def driver(monkeypatch):
    """Fake driver manager of three DSNs, whose connections always open."""
    monkeypatch.setattr(pyodbc, 'dataSources', lambda: {fakeDsn: 'Fake', 'DSN_A': 'Fake', 'DSN_B': 'Fake'})
    monkeypatch.setattr(pyodbc, 'connect', lambda *args, **kwargs: FakeConnection())


@pytest.fixture(autouse=True)
def keptConnections(monkeypatch):
    """Every connection given to the registry of a window, with its DSN, in ``kept``."""
    original = ConnectionRegistry.put

    def put(registry, dsn, conn):
        registry.__dict__.setdefault('kept', []).append((dsn, conn))
        return original(registry, dsn, conn)

    monkeypatch.setattr(ConnectionRegistry, 'put', put)


def keptOf(window, dsn):
    """The connections the window kept for the queries of `dsn`, closed or not."""
    return [conn for dsnOf, conn in getattr(window.connections, 'kept', []) if dsnOf == dsn]


def openWindow(qtbot, srcPath, userDataDir):
    from MyPackages.MainWindow import MainWindow
    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: window.conn is not None and not window.asyncConnMan.isRunning(), timeout=5000)
    return window


def closeWindow(window):
    """Closes the window with the method of the class, as test_MainWindow does."""
    window.cursorIsWorking = False
    if window.isVisible():
        type(window).close(window)


@pytest.fixture
def window(qtbot, srcPath, userDataDir, driver):
    """The window connected to the fake DSN of the session."""
    window = openWindow(qtbot, srcPath, userDataDir)
    yield window
    closeWindow(window)


def chooseDsn(qtbot, window, dsn):
    """Chooses `dsn` in the DSN menu for the tab shown, and waits for its connection."""
    [action] = [action for action in window.menuSelectDSN.actions() if action.text() == dsn]
    action.trigger()
    qtbot.waitUntil(lambda: window.connections.connection(dsn) is not None
                    and not window.asyncConnMan.isRunning(), timeout=5000)


def showTab(window, tabName):
    """Shows the script tab `tabName`."""
    index = next(index for index in range(window.tabWidget.count())
                 if window.tabWidget.widget(index).objectName() == tabName)
    window.tabWidget.setCurrentIndex(index)


def twoTabs(qtbot, window):
    """The first tab on DSN_A, a second one on DSN_B (shown); returns their names."""
    first = window.current_tabName
    chooseDsn(qtbot, window, 'DSN_A')
    window.newScriptTab()
    second = window.current_tabName
    chooseDsn(qtbot, window, 'DSN_B')
    return first, second


def testTheTabsStartOnTheDefaultDsn(window):
    [tabName] = window.tabInfo
    assert window.tabInfo[tabName]['dsn'] == fakeDsn == window.dsn
    assert window.conn is window.connections.connection(fakeDsn)
    assert [action.text() for action in window.menuSelectDSN.actions() if action.isChecked()] == [fakeDsn]


def testANewTabTakesTheDsnOfTheTabShown(qtbot, window):
    first = window.current_tabName
    chooseDsn(qtbot, window, 'DSN_A')

    window.newScriptTab()

    assert window.current_tabName != first
    assert window.tabInfo[window.current_tabName]['dsn'] == 'DSN_A'
    #Its tooltip says it
    index = window.tabWidget.currentIndex()
    assert f"{window.i18nNes('tab-tooltips', 'dsn')}: DSN_A" in window.tabWidget.tabBar().tabToolTip(index)


def testEachTabUsesTheConnectionOfItsDsn(qtbot, window):
    first, second = twoTabs(qtbot, window)

    assert (window.tabInfo[first]['dsn'], window.tabInfo[second]['dsn']) == ('DSN_A', 'DSN_B')
    showTab(window, first)
    assert window.dsn == 'DSN_A' and window.conn is window.connections.connection('DSN_A')
    assert [action.text() for action in window.menuSelectDSN.actions() if action.isChecked()] == ['DSN_A']
    assert window.lbl_status.text() == window.i18nNes('status-bar', 'c-db')
    showTab(window, second)
    assert window.dsn == 'DSN_B' and window.conn is window.connections.connection('DSN_B')
    #Each DSN was connected once: going back and forth between the tabs connects nothing
    assert len(keptOf(window, 'DSN_A')) == len(keptOf(window, 'DSN_B')) == 1


def testTheTabsOfTheSameDsnShareItsConnection(qtbot, window):
    first = window.current_tabName
    window.newScriptTab()
    second = window.current_tabName

    showTab(window, first)
    firstConnection = window.conn
    showTab(window, second)

    assert window.conn is firstConnection and len(keptOf(window, fakeDsn)) == 1


def testAConnectionThatNoTabUsesIsClosed(qtbot, window):
    [sessionConnection] = keptOf(window, fakeDsn)
    first, second = twoTabs(qtbot, window)
    #The DSN of the session is used by no tab any more
    assert window.connections.connection(fakeDsn) is None and sessionConnection.closed

    dsnB = window.connections.connection('DSN_B')
    window.closeTab(window.tabWidget.currentIndex())

    assert window.current_tabName == first
    assert window.connections.connection('DSN_B') is None and dsnB.closed
    assert not window.connections.connection('DSN_A').closed


def testABlockRunsOnTheConnectionOfItsTabWhateverTheTabShown(qtbot, window, monkeypatch):
    first, second = twoTabs(qtbot, window)
    worker = window.asyncExecute
    monkeypatch.setattr(worker, 'start', lambda *args: None)
    worker.tab_name = first

    execute_methods.startAsyncExecute(window)
    showTab(window, second)

    assert worker.dsn == 'DSN_A'
    assert worker.assignedConn is window.connections.connection('DSN_A')
    assert window.conn is window.connections.connection('DSN_B')
    #The thread takes the connection it was given, not the one of the tab shown
    worker.queue = []
    worker.runQueue()
    assert worker.conn is window.connections.connection('DSN_A')
    window.cursorIsWorking = False
    window.animationTimer.stop()


def testQueriesOfAnotherDsnCannotJoinTheRunningBlock(qtbot, window, monkeypatch):
    first, second = twoTabs(qtbot, window)
    shown = []
    monkeypatch.setattr(QMessageBox, 'exec', lambda box: shown.append(box.text()))
    worker = window.asyncExecute
    monkeypatch.setattr(worker, 'prepareTask', lambda *args: shown.append('queued'))
    window.cursorIsWorking = True
    worker.dsn, worker.tab_name = 'DSN_A', first

    execute_methods.runQueries(window, 'SELECT 1')

    assert shown == [window.i18nNes('execution', 'msgs', 'other-dsn-running')]
    window.cursorIsWorking = False


def testTheHistoryKeepsTheDsnOfTheBlock(qtbot, window):
    first, second = twoTabs(qtbot, window)
    window.asyncExecute.dsn = 'DSN_A'

    window.processHistory('SELECT 1', {}, {'status': 'executed'})

    assert window.actualSession.history['dsn'][-1] == 'DSN_A'


def testTheTreeAndTheAutocompletionFollowTheTabShown(qtbot, window):
    today = date.today().strftime('%Y-%m-%d')
    window.actualSession.saveSessionTree({'date': today, 'tree': {'sales': {'orders': [None, None]}}}, 'DSN_A')
    window.actualSession.saveSessionTree({'date': today, 'tree': {'dogs': {'breeds': [None, None]}}}, 'DSN_B')
    first, second = twoTabs(qtbot, window)

    def treeNames():
        model = window.dataBaseTree.treeModel
        nodes = [model.item(row) for row in range(model.rowCount())]
        return [(node.text(), node.font().bold(), [node.child(row).text() for row in range(node.rowCount())])
                for node in nodes]

    #Each DSN of the tabs is a node, the one of the tab shown first and bold
    assert treeNames() == [('DSN_B', True, ['dogs']), ('DSN_A', False, ['sales'])]
    assert 'breeds' in window.completionWords
    showTab(window, first)
    assert treeNames() == [('DSN_A', True, ['sales']), ('DSN_B', False, ['dogs'])]
    assert 'orders' in window.completionWords and 'breeds' not in window.completionWords


def testASessionSavedBeforeEachTabHadItsDsnLoadsOnTheDefaultDsn(qtbot, srcPath, userDataDir, driver):
    window = openWindow(qtbot, srcPath, userDataDir)
    window.newScriptTab()
    window.actualSession.saveSession(window.tabInfo)
    closeWindow(window)
    path = userDataDir / 'Sessions' / 'session.json'
    stored = json.loads(path.read_text(encoding='utf-8'))
    for tab in stored['tabs']:
        del tab['dsn']
    path.write_text(json.dumps(stored), encoding='utf-8')

    window = openWindow(qtbot, srcPath, userDataDir)
    try:
        assert len(window.tabInfo) == 2
        assert [data['dsn'] for data in window.tabInfo.values()] == [fakeDsn, fakeDsn]
    finally:
        closeWindow(window)


def testTheDsnOfEachTabIsKeptInTheSession(qtbot, srcPath, userDataDir, driver):
    window = openWindow(qtbot, srcPath, userDataDir)
    first, second = twoTabs(qtbot, window)
    window.actualSession.saveSession(window.tabInfo)
    closeWindow(window)

    window = openWindow(qtbot, srcPath, userDataDir)
    try:
        assert sorted(data['dsn'] for data in window.tabInfo.values()) == ['DSN_A', 'DSN_B']
    finally:
        closeWindow(window)


#The tree of the Ecosystem tab, with every DSN of the tabs
#------------------------------------------------------------
def saveTrees(window):
    """Saves a tree of today for the DSN of the session, DSN_A and DSN_B."""
    today = date.today().strftime('%Y-%m-%d')
    window.actualSession.saveSessionTree({'date': today, 'tree': {'kennel': {'wolves': [None, None]}}}, fakeDsn)
    window.actualSession.saveSessionTree({'date': today, 'tree': {'sales': {'orders': [None, None]}}}, 'DSN_A')
    window.actualSession.saveSessionTree({'date': today, 'tree': {'dogs': {'breeds': [None, None]}}}, 'DSN_B')


def firstLevel(window) -> list:
    """The names of the first level of the tree, as shown (after the search)."""
    proxy = window.dataBaseTree.proxyModel
    return [proxy.index(row, 0).data() for row in range(proxy.rowCount())]


def proxyIndex(window, *names):
    """The index of the tree (proxy model) of the item at the path `names`."""
    proxy = window.dataBaseTree.proxyModel
    index = None
    for name in names:
        parent = index if index is not None else proxy.index(-1, -1)
        index = next(proxy.index(row, 0, parent) for row in range(proxy.rowCount(parent))
                     if proxy.index(row, 0, parent).data() == name)
    return index


def closeScriptTab(window, tabName):
    index = next(index for index in range(window.tabWidget.count())
                 if window.tabWidget.widget(index).objectName() == tabName)
    window.closeTab(index)


def testWithASingleDsnTheDatabasesAreTheFirstLevel(window):
    saveTrees(window)
    window.useDsnTree(window.dsn)

    assert firstLevel(window) == ['kennel']


def testTheTreeHasANodePerDsnOfTheTabsAndFollowsThem(qtbot, window):
    saveTrees(window)
    first, second = twoTabs(qtbot, window)
    assert firstLevel(window) == ['DSN_B', 'DSN_A']

    #A tab changes its DSN
    chooseDsn(qtbot, window, fakeDsn)
    assert firstLevel(window) == [fakeDsn, 'DSN_A']

    #A tab closes: one DSN is left, and its databases are the first level again
    closeScriptTab(window, second)
    assert firstLevel(window) == ['sales']


def testTheNodeOfTheDsnShownIsOpenAndTheOthersKeepTheirState(qtbot, window):
    saveTrees(window)
    first, second = twoTabs(qtbot, window)
    tree = window.dataBaseTree
    #The new DSN shown opens; the DSN that was the only one stays open, as it was seen
    assert tree.isExpanded(proxyIndex(window, 'DSN_B'))
    assert tree.isExpanded(proxyIndex(window, 'DSN_A'))

    tree.collapse(proxyIndex(window, 'DSN_B'))
    tree.expand(proxyIndex(window, 'DSN_A', 'sales'))
    showTab(window, first)

    assert firstLevel(window) == ['DSN_A', 'DSN_B']
    assert tree.isExpanded(proxyIndex(window, 'DSN_A'))
    assert tree.isExpanded(proxyIndex(window, 'DSN_A', 'sales'))
    assert not tree.isExpanded(proxyIndex(window, 'DSN_B'))


def testTheSearchFindsATableOfAnyDsnAndKeepsTheStateOfTheTree(qtbot, window):
    saveTrees(window)
    twoTabs(qtbot, window)
    tree = window.dataBaseTree
    tree.collapse(proxyIndex(window, 'DSN_A'))

    tree.filterTree('orders')

    assert firstLevel(window) == ['DSN_A']
    assert tree.isExpanded(proxyIndex(window, 'DSN_A'))
    assert tree.isExpanded(proxyIndex(window, 'DSN_A', 'sales'))
    tree.filterTree('')
    assert firstLevel(window) == ['DSN_B', 'DSN_A']
    assert not tree.isExpanded(proxyIndex(window, 'DSN_A'))


def testTheActionsOfAnItemRunOnItsDsn(qtbot, window):
    saveTrees(window)
    twoTabs(qtbot, window)
    tree = window.dataBaseTree
    tree.expandAll()
    sent = []
    window.sendMetadataRequest.connect(lambda requestId, kind, dsn, query, payload: sent.append((kind, dsn, payload)))

    #A click on a table of the DSN that is not shown, and the update of its database
    tree.onItemClicked(proxyIndex(window, 'DSN_A', 'sales', 'orders'))
    tree.setCurrentIndex(proxyIndex(window, 'DSN_A', 'sales'))
    tree.updateCurrentDatabase()

    requests = sent + [(kind, dsn, payload) for _, _, kind, dsn, _, payload in window.metadataQueue]
    assert ('treeColumns', 'DSN_A', ('sales', 'orders')) in requests
    assert ('treeTables', 'DSN_A', 'sales') in requests
    assert all(dsn == 'DSN_A' for kind, dsn, _ in requests if kind in ('treeColumns', 'treeTables'))


def testTheColumnsDescribedInAnotherDsnAreKeptForIt(qtbot, window):
    import polars as pl
    from MyPackages.utils.plain_text_edit_methods import completionKey
    saveTrees(window)
    twoTabs(qtbot, window)
    tree = window.dataBaseTree
    tree.expandAll()
    tree.onItemClicked(proxyIndex(window, 'DSN_A', 'sales', 'orders'))

    tree.endDescribe(None, tree.describeRequestId, pl.DataFrame({'name': ['order_id'], 'type': ['int']}), '')

    assert window.completionColumns[completionKey('DSN_A', 'sales', 'orders')] == ['order_id']
    assert 'order_id' not in window.completionWords


def testTheTreeOfEachDsnIsReadOnceItIsConnectedOneAfterAnother(qtbot, window, monkeypatch):
    started = []
    running = {'value': False}
    monkeypatch.setattr(window.asyncTree, 'start', lambda: started.append(window.asyncTree.treeDsn))
    monkeypatch.setattr(window.asyncTree, 'isRunning', lambda: running['value'])

    twoTabs(qtbot, window)
    assert started.count('DSN_A') == 1 and started.count('DSN_B') == 1

    #While a tree is read, the next one waits, and starts when the thread ends
    running['value'] = True
    window.downloadTree(force=True, dsn='DSN_A')
    assert window.treeQueue == [('DSN_A', True)] and started.count('DSN_A') == 1
    running['value'] = False
    window.startNextTree()
    assert window.treeQueue == [] and started.count('DSN_A') == 2


def testTheMetadataConnectionsOfADsnNoLongerUsedAreClosed(qtbot, window):
    kept = []
    window.keepMetadataConnections.connect(kept.append)
    first, second = twoTabs(qtbot, window)

    closeScriptTab(window, second)

    assert kept[-1] == {'DSN_A'}


def testNoConnectionNorTreeStartsWhileLuckCloses(qtbot, window, monkeypatch):
    started = []
    monkeypatch.setattr(window.asyncTree, 'start', lambda: started.append('tree'))
    monkeypatch.setattr(window.asyncConnMan, 'start', lambda: started.append('connection'))
    window.windowClosing = True
    window.treeQueue = [('DSN_A', True)]
    window.connectionQueue = ['DSN_B']

    window.startNextTree()
    window.downloadTree(force=True)
    execute_methods.requestConnection(window, 'DSN_A')
    window.startPendingConnection()

    assert started == [] and window.connectionQueue == []


#The mark of the DSN of each tab
#------------------------------------------------------------
def dotColor(icon) -> str | None:
    """
    The color at the center of a DSN square, or None for an empty icon. The square is on the
    left of the icon and as tall as it: the icon of the status bar is wider, with a gap.
    """
    if icon.isNull():
        return None
    image = icon.pixmap(icon.availableSizes()[0]).toImage()
    middle = image.height() // 2
    return image.pixelColor(middle, middle).name().upper()


def tabDots(window) -> dict:
    """The color of the square of each script tab, by its name."""
    def color(index):
        label = window.tabWidget.tabBar().tabButton(index, QTabBar.ButtonPosition.LeftSide)
        return dotColor(QIcon(label.pixmap())) if label is not None else None
    return {window.tabWidget.widget(index).objectName(): color(index)
            for index in range(window.tabWidget.count())
            if window.tabWidget.widget(index).objectName() in window.tabInfo}


def testTheStatusBarShowsTheDsnOfTheTabShownWithItsColor(qtbot, window):
    first, second = twoTabs(qtbot, window)
    button = window.bt_dsn
    assert button.isVisibleTo(window) and button.text() == 'DSN_B'
    assert dotColor(button.icon()) == window.dsnColor('DSN_B').upper()

    showTab(window, first)

    assert button.text() == 'DSN_A' and dotColor(button.icon()) == window.dsnColor('DSN_A').upper()


def testTheDsnMarkIsASquareSeparatedFromTheName(qtbot, window):
    twoTabs(qtbot, window)
    #The corners of the mark are painted, as they are not in a round mark
    image = window.dsnIcon('DSN_B').pixmap(window.dsnIcon('DSN_B').availableSizes()[0]).toImage()
    assert image.pixelColor(1, 1).alpha() > 0
    assert image.pixelColor(image.width() - 2, image.height() - 2).alpha() > 0
    #The icon of the status bar leaves a transparent gap between the square and the name
    icon = window.bt_dsn.icon()
    wide = icon.pixmap(icon.availableSizes()[0]).toImage()
    assert window.bt_dsn.iconSize().width() > window.bt_dsn.iconSize().height()
    assert wide.width() > wide.height()
    assert wide.pixelColor(wide.width() - 1, wide.height() // 2).alpha() == 0


def testAClickOnTheDsnOfTheStatusBarOpensTheDsnMenu(window, monkeypatch):
    opened = []
    monkeypatch.setattr(window.menuSelectDSN, 'exec', lambda *args: opened.append(args))

    window.bt_dsn.click()

    assert len(opened) == 1


def testTheTabsShowTheDotOfTheirDsnOnlyWhenTheyUseSeveral(qtbot, window):
    window.newScriptTab()
    #Every tab on the same DSN: no dot
    assert set(tabDots(window).values()) == {None}

    first = window.current_tabName
    chooseDsn(qtbot, window, 'DSN_A')
    dots = tabDots(window)
    assert dots[first] == window.dsnColor('DSN_A').upper()
    assert set(dots.values()) == {window.dsnColor('DSN_A').upper(), window.dsnColor(fakeDsn).upper()}

    #A new tab takes the DSN of the tab shown, and its dot
    window.newScriptTab()
    assert tabDots(window)[window.current_tabName] == window.dsnColor('DSN_A').upper()

    #The tab of the other DSN closes: every tab is on DSN_A again, and the dots go
    other = next(name for name, data in window.tabInfo.items() if data['dsn'] == fakeDsn)
    closeScriptTab(window, other)
    assert set(tabDots(window).values()) == {None}


def testTheSquareWidensItsTabOnlyByItsOwnSize(qtbot, window):
    """The name and the close button stay as close as without the square."""
    window.newScriptTab()
    tabBar = window.tabWidget.tabBar()
    index = window.tabWidget.currentIndex()

    def measure():
        QApplication.processEvents()
        rect, close = tabBar.tabRect(index), tabBar.tabButton(index, QTabBar.ButtonPosition.RightSide)
        return rect.width(), rect.right() - close.geometry().right()
    width, margin = measure()

    chooseDsn(qtbot, window, 'DSN_A')
    label = tabBar.tabButton(index, QTabBar.ButtonPosition.LeftSide)
    marked, markedMargin = measure()
    assert label is not None and width < marked <= width + 16
    assert markedMargin == margin
    #The clicks on the square are of the tab
    assert label.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    #Every tab on the same DSN again: the width is the one of before
    chooseDsn(qtbot, window, fakeDsn)
    assert tabBar.tabButton(index, QTabBar.ButtonPosition.LeftSide) is None
    assert measure() == (width, margin)


def testTheNodeOfEachDsnInTheTreeHasItsDot(qtbot, window):
    saveTrees(window)
    twoTabs(qtbot, window)
    model = window.dataBaseTree.treeModel

    colors = {model.item(row).text(): dotColor(model.item(row).icon()) for row in range(model.rowCount())}

    assert colors == {'DSN_A': window.dsnColor('DSN_A').upper(), 'DSN_B': window.dsnColor('DSN_B').upper()}


def testTheDotsComeBackWithTheSession(qtbot, srcPath, userDataDir, driver):
    window = openWindow(qtbot, srcPath, userDataDir)
    twoTabs(qtbot, window)
    window.actualSession.saveSession(window.tabInfo)
    closeWindow(window)

    window = openWindow(qtbot, srcPath, userDataDir)
    try:
        qtbot.waitUntil(lambda: None not in tabDots(window).values(), timeout=5000)
        assert sorted(tabDots(window).values()) == sorted(
            [window.dsnColor('DSN_A').upper(), window.dsnColor('DSN_B').upper()])
    finally:
        closeWindow(window)


def testAThemeWithoutColorsOfDataSourcesShowsOnlyTheName(qtbot, window, monkeypatch):
    monkeypatch.setattr(dsn_mark_methods, 'themeVariables', lambda self: {'--1st-bg-color': '#252526'})
    window.dsnIcons = {}
    twoTabs(qtbot, window)

    assert window.bt_dsn.text() == 'DSN_B' and window.bt_dsn.icon().isNull()
    assert set(tabDots(window).values()) == {None}


#The names and the colors of the pack of an organization
#------------------------------------------------------------
@pytest.fixture
def packWindow(qtbot, srcPath, userDataDir, driver):
    """The window of a user whose pack names DSN_A, and asks before its data changes."""
    writeInherited(userDataDir / 'Settings', {'pack': 'acme', 'files': {}, 'data-sources': {
        'dsn_a': {'name': 'Sales & more', 'color': '#123456', 'confirm-changes': True}}})
    window = openWindow(qtbot, srcPath, userDataDir)
    yield window
    closeWindow(window)


def testTheTabsHaveTheColorOfThePackWhenTheyUseSeveral(qtbot, packWindow):
    window = packWindow
    [action] = [action for action in window.menuSelectDSN.actions() if action.data() == 'DSN_A']
    action.trigger()
    qtbot.waitUntil(lambda: window.connections.connection('DSN_A') is not None
                    and not window.asyncConnMan.isRunning(), timeout=5000)
    window.newScriptTab()
    assert set(tabDots(window).values()) == {None}

    chooseDsn(qtbot, window, 'DSN_B')

    assert sorted(tabDots(window).values()) == sorted(['#123456', window.dsnColor('DSN_B').upper()])


def testThePackNamesADataSourceAndGivesItsColor(qtbot, packWindow):
    window, button = packWindow, packWindow.bt_dsn
    assert button.text() == fakeDsn
    [action] = [action for action in window.menuSelectDSN.actions() if action.data() == 'DSN_A']
    assert action.text() == 'Sales && more (DSN_A)'
    #Every data source is written alike: only the name and the color are of each one
    assert not any(other.font().bold() for other in window.menuSelectDSN.actions())

    action.trigger()
    qtbot.waitUntil(lambda: window.connections.connection('DSN_A') is not None
                    and not window.asyncConnMan.isRunning(), timeout=5000)

    #The DSN is used by its own name
    assert window.tabInfo[window.current_tabName]['dsn'] == 'DSN_A' and action.isChecked()
    assert window.cfg_session.index['prede_dsn'] == 'DSN_A'
    assert button.text() == 'Sales && more'
    assert button.toolTip() == 'Select DSN\nName: Sales & more\nDSN: DSN_A'
    assert dotColor(button.icon()) == '#123456'
    #Its color does not change when the tabs have their square: there is only one DSN
    assert set(tabDots(window).values()) == {None}
    assert 'Sales & more (DSN_A)' in window.buildTabTooltip(window.tabInfo[window.current_tabName])

    chooseDsn(qtbot, window, 'DSN_B')
    assert button.text() == 'DSN_B'
    assert button.toolTip() == 'Select DSN\nDSN: DSN_B'
    #The tooltip follows the language too
    window.changeLanguage('es-CO')
    assert button.toolTip() == 'Seleccionar DSN\nDSN: DSN_B'


@pytest.fixture
def names(monkeypatch):
    """Gives the window what the packs say of the data sources."""
    return lambda sources: monkeypatch.setattr(dsn_mark_methods, 'inheritedSettings', lambda window: sources)


@pytest.mark.parametrize('other', [{'dsn_b': {'name': 'sales'}}, {'sales': {'name': 'Another'}}])
def testANameOfTwoDataSourcesIsFollowedByTheDsn(window, names, other):
    """Two connections must not look the same: a query could run in the wrong one."""
    names({'data-sources': {'dsn_a': {'name': 'Sales'}, **other}})

    window.showDsnName('DSN_A')
    assert window.bt_dsn.text() == 'Sales (DSN_A)'

    names({'data-sources': {'dsn_a': {'name': 'Sales'}, 'dsn_b': {'name': 'Stock'}}})
    window.showDsnName('DSN_A')
    assert window.bt_dsn.text() == 'Sales'


def testALongNameIsCutInTheStatusBarAndWholeInItsTooltip(window, names):
    name = 'The data warehouse of the sales of every region, for the monthly reports'
    names({'data-sources': {'dsn_a': {'name': name}, 'dsn_b': {'name': name}}})
    button = window.bt_dsn

    window.showDsnName('DSN_A')

    cut = button.text().removesuffix(' (DSN_A)')
    assert '\u2026' in cut and cut != button.text()
    assert button.fontMetrics().horizontalAdvance(cut) <= dsn_mark_methods.nameWidth
    assert f'Name: {name}\nDSN: DSN_A' in button.toolTip()
    window.showDsnName(None)
    assert (button.text(), button.toolTip()) == ('', 'Select DSN')
