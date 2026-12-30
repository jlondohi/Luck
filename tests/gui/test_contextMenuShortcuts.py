# SPDX-License-Identifier: GPL-3.0-or-later
"""The actions of the context menus can be given a keyboard shortcut.

The shortcut file has a section for each part of the window with a context menu (the result
table, the status table, the tree of the data source and the parameter bar), with a key,
empty by default, for each action. The keys written here, in the settings of the temporary
user folder, are applied as a change of the file is (``setShortcuts`` runs again). A key acts
on the current cell, row or item of its part, and only while that part has the focus; the
menus opened with the right button keep acting on the item under the pointer.
"""
import json
from pathlib import Path

import polars as pl
import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMenu, QWidget

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.MyResultTable import statusActionKeys
from MyPackages.YamlHandler import YamlHandler

srcDir = Path(__file__).resolve().parents[2] / 'src'
contextSections = ('result-table', 'status-table', 'tree', 'params')
#Keys that LUCK and the editor do not use
freeKeys = [f'Ctrl+Alt+Shift+F{number}' for number in range(1, 13)] + \
           [f'Ctrl+Alt+Shift+{letter}' for letter in 'BCDEFGHJKLMNOPQRSTUVWXY']


def shortcutSettings():
    return YamlHandler(str(srcDir / 'resources' / 'settings' / 'config_shortcut.yaml')).index


def writeKeys(window, keys):
    """Write the keys in the shortcut settings and apply them, as after saving the file."""
    for (section, key), value in keys.items():
        window.cfg_shortcut.index.setdefault(section, {})[key] = value
    window.setShortcuts()


def press(window, widget, key):
    """Give `widget` the focus and press `key` in it."""
    window.activateWindow()
    widget.setFocus()
    sequence = QKeySequence(key)[0]
    QTest.keyClick(widget, sequence.key(), sequence.keyboardModifiers())


def spyOn(actions, triggered):
    """Replace the slots of the actions with a spy that records their names."""
    for name, action in actions.items():
        action.triggered.disconnect()
        action.triggered.connect(lambda checked=False, name=name: triggered.append(name))


def keyedActions(widget, section):
    return {name: action for (actionSection, name), action in widget.keyedActions.items()
            if actionSection == section}


@pytest.fixture
def resultTable(mainWindow):
    table = mainWindow.current_result
    table.loadData(pl.DataFrame({'id': [1, 2, 3], 'name': ['c', 'a', 'b']}), 'result')
    table.setCurrentIndex(table.model.index(1, 1))
    return table


@pytest.fixture
def dataTree(mainWindow, qtbot):
    tree = mainWindow.dataBaseTree
    tree.loadData({'tree': {'sales': {'orders': [None, None]}, 'hr': {'people': [None, None]}}})
    #The tree is in the Ecosystem tab: shown, so that it can have the focus
    showTab(mainWindow, mainWindow.tabWidget.findChild(QWidget, 'ecosystemTab'))
    qtbot.waitUntil(tree.isVisible, timeout=10000)
    return tree


def showTab(window, tab):
    """Show the tab `tab` of the window."""
    window.tabWidget.setCurrentIndex(window.tabWidget.indexOf(tab))


#The shortcut file
#-----------------
def testEveryActionOfTheContextMenusHasAnEmptyKeyInTheShortcutFile(mainWindow):
    settings = shortcutSettings()
    widgets = (mainWindow.current_result, mainWindow.dataBaseTree, mainWindow.current_pManager)
    keyed = {key for widget in widgets for key in widget.keyedActions}

    assert {section for section, name in keyed} == set(contextSections)
    for section, name in keyed:
        assert name in settings[section], (section, name)
        assert settings[section][name] is None, (section, name)
    #And the file has no key of these sections that no action looks up
    assert {(section, name) for section in contextSections for name in settings[section]} == keyed


def testTheStatusTableHasAKeyForEachActionOfItsMenu(mainWindow):
    assert set(keyedActions(mainWindow.current_result, 'status-table')) == set(statusActionKeys)


#The result table
#----------------
def testAKeyWrittenForEachActionOfTheResultTableTriggersIt(mainWindow, resultTable, qtbot):
    actions = keyedActions(resultTable, 'result-table')
    keys = dict(zip(actions, freeKeys))
    writeKeys(mainWindow, {('result-table', name): key for name, key in keys.items()})
    triggered = []
    spyOn(actions, triggered)

    for name, key in keys.items():
        assert actions[name].shortcut() == QKeySequence(key), name
        press(mainWindow, resultTable, key)
        qtbot.waitUntil(lambda: name in triggered, timeout=10000)

    assert triggered == list(actions)


def testTheKeysOfTheResultTableDoNothingWhileTheEditorHasTheFocus(mainWindow, resultTable, qtbot):
    actions = keyedActions(resultTable, 'result-table')
    keys = dict(zip(actions, freeKeys))
    writeKeys(mainWindow, {('result-table', name): key for name, key in keys.items()})
    triggered = []
    spyOn(actions, triggered)
    editor = mainWindow.current_etlEditor

    for key in keys.values():
        press(mainWindow, editor, key)
    qtbot.wait(50)

    assert triggered == []
    assert editor.toPlainText() == ''


def testTheKeysCopyTheValueAndTheRowOfTheCurrentCell(mainWindow, resultTable, qtbot):
    writeKeys(mainWindow, {('result-table', 'copy-value'): freeKeys[0],
                           ('result-table', 'copy-row'): freeKeys[1]})
    clipboard = QApplication.clipboard()
    #The current cell, selected as a click does
    resultTable.setCurrentIndex(resultTable.model.index(2, 1))

    press(mainWindow, resultTable, freeKeys[0])
    qtbot.waitUntil(lambda: clipboard.text() == 'b', timeout=10000)
    press(mainWindow, resultTable, freeKeys[1])
    qtbot.waitUntil(lambda: clipboard.text().split() == ['3', 'b'], timeout=10000)


def testTheKeysCopyAndSortTheColumnOfTheCurrentCell(mainWindow, resultTable, qtbot):
    writeKeys(mainWindow, {('result-table', 'copy-column'): freeKeys[0],
                           ('result-table', 'sort-asc'): freeKeys[1]})
    clipboard = QApplication.clipboard()

    press(mainWindow, resultTable, freeKeys[0])
    qtbot.waitUntil(lambda: clipboard.text().split() == ['name', 'c', 'a', 'b'], timeout=10000)
    press(mainWindow, resultTable, freeKeys[1])
    qtbot.waitUntil(lambda: resultTable.model.ResultDF['name'].to_list() == ['a', 'b', 'c'], timeout=10000)


def testTheHeaderMenuStillActsOnTheClickedColumn(mainWindow, resultTable, monkeypatch):
    monkeypatch.setattr(resultTable.headerMenu, 'exec', lambda *args: None)
    #The current cell is in the column name; the menu is opened on the column id
    position = QPoint(resultTable.horizontalHeader().sectionViewportPosition(0) + 5, 5)

    resultTable.headerMenuH(position)
    resultTable.copyColumnAction.trigger()

    assert QApplication.clipboard().text().split() == ['id', '1', '2', '3']


def testTheContextMenusShowTheKeys(mainWindow, resultTable, monkeypatch):
    writeKeys(mainWindow, {('result-table', 'copy-value'): freeKeys[0],
                           ('status-table', 'stop'): freeKeys[1]})

    assert resultTable.copyValueAction in resultTable.cellContextMenu.actions()
    assert resultTable.copyValueAction.shortcut() == QKeySequence(freeKeys[0])
    #The status table menu is built by the window for the clicked row
    monkeypatch.setattr(mainWindow, 'statusTasks', lambda name: pl.DataFrame({'anchor': ['']}))
    monkeypatch.setattr(mainWindow, 'runnableStatusRows', lambda name, rows: [])
    menu = mainWindow.statusMenu(resultTable, 0)
    assert menu is not None
    stop = next(action for action in menu.actions() if action.objectName() == 'stop')
    assert stop.shortcut() == QKeySequence(freeKeys[1])
    #In the menu the key only works while the menu is open
    assert stop.shortcutContext() == Qt.ShortcutContext.WidgetShortcut
    menu.deleteLater()


def testTheActionsOfTheCellMenuDoNothingInAStatusTable(mainWindow, resultTable, qtbot):
    writeKeys(mainWindow, {('result-table', 'copy-value'): freeKeys[0]})
    QApplication.clipboard().setText('before')
    resultTable.rType = 'status'

    press(mainWindow, resultTable, freeKeys[0])
    qtbot.wait(50)

    assert QApplication.clipboard().text() == 'before'


#The status table
#----------------
def testAKeyOfTheStatusTableAsksForItsActionOnTheRowOfTheCurrentCell(mainWindow, resultTable, qtbot):
    keys = dict(zip(statusActionKeys, freeKeys))
    writeKeys(mainWindow, {('status-table', name): key for name, key in keys.items()})
    asked = []
    resultTable.statusActionRequested.connect(lambda table, row, key: asked.append((table, row, key)))
    resultTable.rType = 'status'
    resultTable.setCurrentIndex(resultTable.model.index(2, 0))

    for name, key in keys.items():
        press(mainWindow, resultTable, key)
        qtbot.waitUntil(lambda: len(asked) == list(keys).index(name) + 1, timeout=10000)

    assert asked == [(resultTable, 2, name) for name in statusActionKeys]


def testAKeyOfTheStatusTableDoesNothingInATableOfResults(mainWindow, resultTable, qtbot):
    writeKeys(mainWindow, {('status-table', 'rerun-current'): freeKeys[0]})
    asked = []
    resultTable.statusActionRequested.connect(lambda *args: asked.append(args))

    press(mainWindow, resultTable, freeKeys[0])
    qtbot.wait(50)

    assert asked == []


def statusMenuOf(actions):
    """A status menu with the actions (name, enabled), each recording its name when run."""
    menu = QMenu()
    ran = []
    for name, enabled in actions:
        action = QAction(name, menu)
        action.setObjectName(name)
        action.setEnabled(enabled)
        action.triggered.connect(lambda checked=False, name=name: ran.append(name))
        menu.addAction(action)
    return menu, ran


def testTheWindowRunsTheEnabledActionOfTheStatusMenuForThatRow(mainWindow, resultTable, monkeypatch):
    menu, ran = statusMenuOf([('go-to-query', True), ('stop', False), ('rerun-current', True)])
    rows = []
    monkeypatch.setattr(mainWindow, 'statusMenu', lambda table, row: rows.append(row) or menu)

    mainWindow.runStatusAction(resultTable, 1, 'rerun-current')
    mainWindow.runStatusAction(resultTable, 1, 'stop')

    assert ran == ['rerun-current']
    assert rows == [1, 1]


def testTheWindowDoesNothingForATableWithoutStatusMenu(mainWindow, resultTable, monkeypatch):
    monkeypatch.setattr(mainWindow, 'statusMenu', lambda table, row: None)

    mainWindow.runStatusAction(resultTable, 0, 'stop')


#The tree of the data source
#---------------------------
def treeIndexOf(tree, database, table=None):
    proxy = tree.proxyModel
    for row in range(proxy.rowCount()):
        index = proxy.index(row, 0)
        if index.data() == database:
            if table is None:
                return index
            for child in range(proxy.rowCount(index)):
                if proxy.index(child, 0, index).data() == table:
                    return proxy.index(child, 0, index)
    raise LookupError((database, table))


def testAKeyWrittenForEachActionOfTheTreeTriggersIt(mainWindow, dataTree, qtbot):
    actions = keyedActions(dataTree, 'tree')
    keys = dict(zip(actions, freeKeys))
    writeKeys(mainWindow, {('tree', name): key for name, key in keys.items()})
    triggered = []
    spyOn(actions, triggered)

    for name, key in keys.items():
        press(mainWindow, dataTree, key)
        qtbot.waitUntil(lambda: name in triggered, timeout=10000)

    assert triggered == list(actions)


def testTheKeysOfTheTreeActOnTheCurrentItem(mainWindow, dataTree, qtbot):
    writeKeys(mainWindow, {('tree', 'expand-collapse'): freeKeys[0], ('tree', 'copy'): freeKeys[1],
                           ('tree', 'collapse'): freeKeys[2]})
    sales = treeIndexOf(dataTree, 'sales')
    dataTree.setCurrentIndex(sales)

    press(mainWindow, dataTree, freeKeys[0])
    qtbot.waitUntil(lambda: dataTree.isExpanded(sales), timeout=10000)
    dataTree.setCurrentIndex(treeIndexOf(dataTree, 'sales', 'orders'))
    press(mainWindow, dataTree, freeKeys[1])
    qtbot.waitUntil(lambda: QApplication.clipboard().text() == 'sales.orders', timeout=10000)
    press(mainWindow, dataTree, freeKeys[2])
    qtbot.waitUntil(lambda: not dataTree.isExpanded(sales), timeout=10000)
    assert dataTree.currentIndex() == sales


def testTheCopyKeyDoesNothingOnADatabase(mainWindow, dataTree, qtbot):
    writeKeys(mainWindow, {('tree', 'copy'): freeKeys[0]})
    QApplication.clipboard().setText('before')
    dataTree.setCurrentIndex(treeIndexOf(dataTree, 'hr'))

    press(mainWindow, dataTree, freeKeys[0])
    qtbot.wait(50)

    assert QApplication.clipboard().text() == 'before'


def testTheTreeMenuStillActsOnTheClickedItem(mainWindow, dataTree, monkeypatch):
    monkeypatch.setattr(dataTree.menu2, 'exec', lambda *args: None)
    dataTree.expandAll()
    dataTree.setCurrentIndex(treeIndexOf(dataTree, 'sales', 'orders'))
    people = treeIndexOf(dataTree, 'hr', 'people')

    dataTree.scrollTo(people)
    dataTree.showMenu(dataTree.visualRect(people).center())
    dataTree.actionCopy.trigger()

    assert QApplication.clipboard().text() == 'hr.people'


#The parameter bar
#-----------------
def testAKeyWrittenForEachActionOfTheParameterBarTriggersIt(mainWindow, qtbot):
    manager = mainWindow.current_pManager
    actions = keyedActions(manager, 'params')
    keys = dict(zip(actions, freeKeys))
    writeKeys(mainWindow, {('params', name): key for name, key in keys.items()})
    triggered = []
    spyOn(actions, triggered)

    for name, key in keys.items():
        press(mainWindow, manager, key)
        qtbot.waitUntil(lambda: name in triggered, timeout=10000)

    assert triggered == list(actions)


def testTheCopyKeyOfTheParameterBarCopiesItsParameters(mainWindow, qtbot):
    manager = mainWindow.current_pManager
    manager.params = {'{year}': '2024'}
    writeKeys(mainWindow, {('params', 'copy'): freeKeys[0]})

    press(mainWindow, manager, freeKeys[0])

    qtbot.waitUntil(lambda: QApplication.clipboard().text() == json.dumps({'{year}': '2024'}), timeout=10000)


#One key in two parts of the window
#----------------------------------
def testOneKeyInTheTreeAndTheResultTableActsOnlyInThePartWithTheFocus(mainWindow, resultTable, dataTree, qtbot):
    #The script tab of the table, current before the tree was shown
    tabs = mainWindow.tabWidget
    scriptTab = next(tabs.widget(index) for index in range(tabs.count()) if tabs.widget(index).isAncestorOf(resultTable))
    writeKeys(mainWindow, {('result-table', 'copy-value'): freeKeys[0], ('tree', 'copy'): freeKeys[0]})
    triggered = []
    spyOn({'table': resultTable.copyValueAction}, triggered)
    spyOn({'tree': dataTree.actionCopy}, triggered)

    press(mainWindow, dataTree, freeKeys[0])
    qtbot.waitUntil(lambda: triggered == ['tree'], timeout=10000)
    showTab(mainWindow, scriptTab)
    qtbot.waitUntil(resultTable.isVisible, timeout=10000)
    press(mainWindow, resultTable, freeKeys[0])
    qtbot.waitUntil(lambda: triggered == ['tree', 'table'], timeout=10000)


def testWritingTheKeysAgainGivesTheNewKeysToTheShownWidgets(mainWindow):
    writeKeys(mainWindow, {('tree', 'copy'): freeKeys[0]})
    writeKeys(mainWindow, {('tree', 'copy'): freeKeys[1]})

    assert mainWindow.dataBaseTree.actionCopy.shortcut() == QKeySequence(freeKeys[1])
    writeKeys(mainWindow, {('tree', 'copy'): None})
    assert mainWindow.dataBaseTree.actionCopy.shortcut().isEmpty()
