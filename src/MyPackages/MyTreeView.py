# SPDX-License-Identifier: GPL-3.0-or-later
"""
The database tree of the Ecosystem tab, with its filter and its context menus, which
write queries for a table (for example "Count by ingestion").
"""
#Importing native packages
import polars as pl
from functools import partial

#Importing PyQt6 packages
from PyQt6.QtWidgets import QApplication, QTreeView, QMenu
from PyQt6.QtCore import (Qt, QSortFilterProxyModel, QTimer, pyqtSignal)
from PyQt6.QtGui import (QIcon, QAction, QColor, QStandardItemModel, QStandardItem, QFont)
from MyPackages.core.metadataCatalog import qualifiedName
from MyPackages.core.settingPacks import dateColumns, dateCountQuery, defaultDateColumns, defaultTreeAssistants, onlyReads
from MyPackages.utils.icon_methods import iconPath, isHighContrast
from MyPackages.utils.set_shortcuts import addKeyedActions
#Importing local packages
from MyPackages.utils import polars_methods as pm

#Assistants of LUCK offered in the context menu of a table of the tree; the pack of an
##organization can add others
treeAssistants = defaultTreeAssistants

def ingestionCountQuery(describe, table, columns=defaultDateColumns):
    """
    Build the query of the "Count by ingestion" assistant from the DESCRIBE of `table`.

    Args:
        describe (pl.DataFrame): DESCRIBE of the table, with a 'name' column.
        table (str): Target table ('database.table').
        columns (list[str]): The date columns to look for (``core.settingPacks.dateColumns``).

    Returns:
        str | None: The query, or None if the table has none of the columns.
    """
    return dateCountQuery(describe['name'].to_list(), table, columns)

#=================================================
#Creating database tree and exploratory functions
#=================================================

#Pause (ms) of the search text after which the tree is filtered
filterPauseMs = 200
#Role of the item of a DSN that keeps its name
dsnRole = Qt.ItemDataRole.UserRole + 1

class MyTreeView(QTreeView):
    """
    Custom QTreeView for displaying and interacting with a database tree, including context menus and filtering.

    It takes its texts, icons, assistants and fetch limit from an ``AppContext``, and asks
    the metadata worker through the two functions it is given (``requestMetadata`` and
    ``verifyConn``). It changes nothing of a window: it tells what happened through its
    signals, which the window that shows it connects.

    It shows the trees of one or several DSNs (``showTrees``). With one DSN, the databases are
    the first level, as the tree of a single source; with several, each DSN is a node of the
    first level (marked bold for the DSN of the tab shown), with its databases and tables
    under it, so that the search covers every DSN. Each action of an item runs on the DSN of
    its node.

    Its signals: ``describeReady`` (pl.DataFrame) when a table description or the answer of
    an assistant is ready; ``describedTableChanged`` (str) with the title of what is being
    described; ``columnsDescribed`` (str, str, pl.DataFrame, object) with the database, the
    table, the columns of a description and its DSN, for the autocompletion;
    ``statusMessage`` (str) with a text for the status bar; ``tablesUpdated`` (dict, object)
    with the session tree after the tables of a database were updated and its DSN, to be
    saved; ``updateAllRequested`` (object) with the DSN whose databases must be downloaded
    again (None for the DSN of the tab shown).

    Attributes:
        app (QApplication): Reference to the QApplication instance.
        context (AppContext): The services of the application (i18nNes, paths, list_assist,
            cfg_session).
        requestMetadata (Callable): Sends a request to the metadata worker and returns its id;
            ``requestMetadata(kind, query, callback, payload=...)``.
        verifyConn (Callable[[], bool]): Tells whether there is a usable connection.
        updating (bool): Indicates if the tree is currently updating.
        treeAssistants (tuple): Assistants of the menu of a table, with the ones of the pack.
        describeParts (tuple): Database (or schema) and table of the latest description asked from the tree; its columns go to the autocompletion.
        tree (object): Data model for the tree (unused in this code).
        treeModel (QStandardItemModel): Model for the tree structure.
        proxyModel (QSortFilterProxyModel): Proxy model for filtering and sorting.
        icon0, icon1, icon2, icon3 (QIcon): Icons for different tree items.
        expansionState (dict): Stores expansion state for tree items while a search filters it.
        sessionTrees (dict): The session tree of each DSN shown, in the order shown.
        activeDsn (str | None): The DSN of the tab shown.
        loadingDsns (set): The DSNs whose tree is being read.
        i18nNes (callable): Internationalization function.
        _status, _error, _table (str): Localized header strings.
        _running, _failed (str): Localized status strings.
        _msg6 (str): Localized message string.
        _copy, _update, _updateAll, _expand, _expandAll, _collapse, _collapseAll (str): Localized tree action strings.
        menu1 (QMenu): Context menu for parent items (databases).
        menu2 (QMenu): Context menu for child items (tables).
        actionUpdate, actionExpColl, actionCopy, actionCollapse (QAction): Actions for context menus.

    Methods:
        __init__(self, context, requestMetadata, verifyConn, parent=None): Initializes the tree view and its models, icons, and menus.
        scheduleFilter(self, text, *args): Applies the search filter after a typing pause.
        filterTree(self, text, *args): Applies a search filter to the tree.
        expandFilteredItems(self, text, *args): Expands items matching the filter.
        saveState(self, *args): Saves the expansion state of the tree.
        restoreState(self, *args): Restores the expansion state of the tree.
        loadData(self, sessionTree:dict, dsn=None, *args): Loads the session tree of one DSN.
        showTrees(self, trees, activeDsn=None, loading=(), *args): Shows the trees of the DSNs in use.
        rebuild(self, *args) and updateDsnNodes(self, previous, previousLoading=(), *args): Build
            the model again, or only the nodes of the DSNs that changed.
        itemDsn(self, item, *args): The DSN of an item; isDsnItem(item) and isTableItem(self, item)
            tell the kind of an item.
        onItemClicked(self, index, *args): Handles item click events for expanding/collapsing or describing tables.
        onItemExpanded(self, index, *args): Changes icon when an item is expanded.
        onItemCollapsed(self, index, *args): Changes icon when an item is collapsed.
        describeOfTree(self, table, *args): Emits a description DataFrame for a table.
        createMenus(self, *args): Creates context menus for parent and child items.
        showMenu(self, position, *args): Shows the appropriate context menu at the given position.
        isDatabaseItem(item) -> bool: Tells a database (first level) from a table.
        fillAssistMenu(self, table, *args): Fills the assistants submenu for a table.
        runAssistOnTable(self, name, table, *args): Runs a table assistant in the metadata worker.
        endAssistOnTable(self, name, table, temp, requestId, result, error, *args): Shows its answer.
        updateTables(self, databaseName, *args): Updates the tables for a given database.
        updateAllTree(self, *args): Updates all databases in the tree.
        copyTableName(self, item, *args): Copies the full table name to the clipboard.
        keyPressEvent(self, event, *args): Handles key press events for shortcuts like Ctrl+C.
    """

    #Defining signals
    describeReady         = pyqtSignal(pl.DataFrame)
    describedTableChanged = pyqtSignal(str)
    columnsDescribed      = pyqtSignal(str, str, pl.DataFrame, object)
    statusMessage         = pyqtSignal(str)
    tablesUpdated         = pyqtSignal(dict, object)
    updateAllRequested    = pyqtSignal(object)

    def __init__(self, context, requestMetadata, verifyConn, parent=None):
        """
        Initializes the MyTreeView, setting up models, icons, context menus, and signals.

        Args:
            context (AppContext): The services of the application.
            requestMetadata (Callable): Sends a request to the metadata worker and returns
                its id.
            verifyConn (Callable[[], bool]): Tells whether there is a usable connection.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(parent)
        self.app = QApplication.instance()

        self.context = context
        self.requestMetadata = requestMetadata
        self.verifyConn = verifyConn
        self.updating = False
        #Last DESCRIBE requested: older answers are ignored
        self.describeRequestId = None
        #(database or schema, table) of the latest description requested from the tree, and
        ##its DSN
        self.describeParts = ()
        #The assistants of LUCK, or the ones chosen with the pack of the organization
        inherited = getattr(context, 'inheritedSettings', {})
        self.treeAssistants = tuple(inherited.get('tree-assistants') or treeAssistants)
        self.describeDsn = None
        #The trees shown: per DSN, in the order shown; the DSN of the tab shown; the DSNs
        ##whose tree is being read
        self.sessionTrees = {}
        self.activeDsn = None
        self.loadingDsns = set()
        #Gives the icon of a DSN node (the square of its color), set by the window that shows it
        self.dsnIcon = None
        #Creating the data model
        self.tree = None
        self.treeModel = QStandardItemModel()
        self.treeModel.setHorizontalHeaderLabels([''])
        self.header().setVisible(False)
        self.setModel(self.treeModel)
        #Defining the proxy model
        self.proxyModel = QSortFilterProxyModel()
        self.proxyModel.setSourceModel(self.treeModel)
        self.proxyModel.setRecursiveFilteringEnabled(True) 
        self.proxyModel.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        #Setting the model
        self.setModel(self.proxyModel)
        #Loading Icon
        self.lightIcons = False
        self.loadIcons()
        #Connecting the signals
        self.expanded.connect(self.onItemExpanded)
        self.collapsed.connect(self.onItemCollapsed)
        #Various settings
        self.setEditTriggers(QTreeView.EditTrigger.NoEditTriggers)
        self.clicked.connect(self.onItemClicked)
        self.expansionState = {}
        #The search filters after a pause, not at every key (scheduleFilter)
        self.pendingFilter = ''
        self.filterTimer = QTimer(self)
        self.filterTimer.setSingleShot(True)
        self.filterTimer.setInterval(filterPauseMs)
        self.filterTimer.timeout.connect(lambda: self.filterTree(self.pendingFilter))
        
        #Language
        self.i18nNes = context.i18nNes
        self.loadTexts()
        #Enable the personalized context menu
        self.createMenus()
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.showMenu)

    #Function to apply the search filter after a pause while typing
    def scheduleFilter(self, text, *args):
        """
        Applies the search filter when the text has not changed for ``filterPauseMs``, so that
        typing a word filters once; an empty text shows the whole tree at once.

        Args:
            text (str): The text of the search bar.
        """
        self.pendingFilter = text
        if not text:
            self.filterTimer.stop()
            self.filterTree(text)
            return
        self.filterTimer.start()

    #Function to apply the search filter to the tree
    def filterTree(self, text, *args):
        """
        Applies a search filter to the tree and expands matching items.

        Args:
            text (str): The filter text.
            *args: Additional arguments (unused).
        """
        if not text:
            #Showing every item again before restoring their state
            self.proxyModel.setFilterFixedString('')
            self.restoreState()
            self.expansionState.clear()
        else:
            self.saveState()
            self.proxyModel.setFilterFixedString(text)
            self.expandFilteredItems(text)
    
    #Expanding filtered items
    def expandFilteredItems(self, text, *args):
        """
        Expands all items in the proxy model that match the filter.

        Args:
            text (str): The filter text.
            *args: Additional arguments (unused).
        """
        #Every item left visible that has children opens: the DSNs and the databases
        for index in self.groupIndexes():
            self.expand(index)

    #Function to list the items that can open
    def groupIndexes(self, *args) -> list:
        """
        Return the indexes (of the proxy model) of the items that hold others: the DSNs and
        the databases, in the order shown.
        """
        indexes = []
        for row in range(self.proxyModel.rowCount()):
            index = self.proxyModel.index(row, 0)
            indexes.append(index)
            if self.isDsnItem(self.itemOf(index)):
                indexes.extend(self.proxyModel.index(child, 0, index)
                               for child in range(self.proxyModel.rowCount(index)))
        return indexes

    #Function to name an item that can open, for its state
    def groupKey(self, index, *args):
        """
        Return the key of the item `index` in the expansion states: its name on the first
        level, and (DSN, database) for a database under a DSN.
        """
        parent = index.parent()
        return (parent.data(), index.data()) if parent.isValid() else index.data()

    #Function to read the open items
    def expandedGroups(self, *args) -> dict:
        """Return whether each item that can open is open, by its key (``groupKey``)."""
        return {self.groupKey(index): self.isExpanded(index) for index in self.groupIndexes()}

    #Function to open the items as they were
    def applyExpandedGroups(self, states, *args):
        """Opens or closes the items that can open as `states` says; the others stay."""
        for index in self.groupIndexes():
            status = states.get(self.groupKey(index))
            if status is None:
                continue
            self.expand(index) if status else self.collapse(index)

    #Function to save state prior to filtering
    def saveState(self, *args):
        """
        Saves the current expansion state of the tree, by the names of its items: the indexes
        of the filtered model are no longer valid when the filter changes.

        Args:
            *args: Additional arguments (unused).
        """
        if not self.expansionState:
            self.expansionState.update(self.expandedGroups())
    
    #Function to restore the state before filtering
    def restoreState(self, *args):
        """
        Restores the expansion state of the tree.

        Args:
            *args: Additional arguments (unused).
        """
        self.applyExpandedGroups(self.expansionState)

    #The tree of the DSN of the tab shown
    @property
    def sessionTree(self):
        """The session tree of the DSN of the tab shown (the first one shown when it has none)."""
        if self.activeDsn in self.sessionTrees:
            return self.sessionTrees[self.activeDsn]
        return next(iter(self.sessionTrees.values()), None)

    #Function to load data to the tree
    def loadData(self, sessionTree:dict, dsn=None, *args):
        """
        Loads the session tree of one DSN into the tree, keeping the trees of the other DSNs.

        Args:
            sessionTree (dict): The session tree data.
            dsn (str | None): Its DSN; the DSN of the tab shown when None.
            *args: Additional arguments (unused).
        """
        if dsn is None:
            dsn = self.activeDsn
        previous, previousLoading = dict(self.sessionTrees), set(self.loadingDsns)
        #The node of this DSN is built again even when its tree changed in place
        if dsn in previous:
            previous[dsn] = None
        self.sessionTrees[dsn] = sessionTree
        self.loadingDsns.discard(dsn)
        #With several DSNs, only the node of this one is built again
        if len(previous) > 1 and self.showsDsnLevel() and self.treeModel.rowCount() == len(previous):
            self.updateDsnNodes(previous, previousLoading)
        else:
            self.rebuild()

    #Function to show the trees of several DSNs
    def showTrees(self, trees:dict, activeDsn=None, loading=(), *args):
        """
        Shows the trees of the DSNs in use, in the order of `trees`. The open items keep their
        state; a DSN shown for the first time is open when it is the DSN of the tab shown.

        Args:
            trees (dict): The session tree of each DSN ({'tree': {}} when it has none yet).
            activeDsn (str | None): The DSN of the tab shown.
            loading (Iterable[str]): The DSNs whose tree is being read.
        """
        previous, previousLoading = self.sessionTrees, self.loadingDsns
        self.sessionTrees = dict(trees)
        self.activeDsn = activeDsn
        self.loadingDsns = set(loading)
        #With several DSNs before and after, only the nodes that change are touched: a large
        ##tree is not built again when another tab is shown
        if len(previous) > 1 and self.showsDsnLevel() and self.treeModel.rowCount() == len(previous):
            self.updateDsnNodes(previous, previousLoading)
        else:
            self.rebuild()

    #Function to update the nodes of the DSNs without building the others again
    def updateDsnNodes(self, previous:dict, previousLoading=(), *args):
        """
        Updates the nodes of the DSNs to ``sessionTrees``: the nodes of the DSNs that left are
        removed, the ones of new DSNs, or whose tree or reading changed, are built, and the
        nodes are put in the order of ``sessionTrees``, with the DSN of the tab shown marked.
        The open items keep their state; the DSN of the tab shown opens when it is new.

        Args:
            previous (dict): The trees shown before, per DSN.
            previousLoading (Iterable[str]): The DSNs that were being read before.
        """
        states = self.expandedGroups()
        root = self.treeModel.invisibleRootItem()
        nodes = {}
        for row in reversed(range(root.rowCount())):
            item = root.child(row)
            dsn = item.data(dsnRole)
            unchanged = (dsn in self.sessionTrees and previous.get(dsn) is self.sessionTrees[dsn]
                         and (dsn in previousLoading) == (dsn in self.loadingDsns))
            row_items = root.takeRow(row)
            if unchanged:
                nodes[dsn] = row_items[0]
        for position, (dsn, sessionTree) in enumerate(self.sessionTrees.items()):
            item = nodes.get(dsn)
            if item is None:
                item = self.newDsnItem(dsn)
                self.appendDatabases(item, sessionTree, dsn in self.loadingDsns)
            font = QFont(item.font())
            font.setBold(dsn == self.activeDsn)
            item.setFont(font)
            root.insertRow(position, item)
        if str(self.activeDsn) not in states:
            states[str(self.activeDsn)] = True
        self.applyExpandedGroups(states)

    #Function to tell whether the DSNs are a level of the tree
    def showsDsnLevel(self) -> bool:
        """Whether each DSN is a node of the tree: only when there are several."""
        return len(self.sessionTrees) > 1

    #Function to build the model again from the trees
    def loadIcons(self, *args):
        """
        Loads the icons of the databases and the tables: the light ones of the high contrast, or
        the original ones.
        """
        self.icon0, self.icon1, self.icon2, self.icon3 = (
            QIcon(iconPath(self.context, name) if self.lightIcons else str(self.context.paths.iconsDir / f'{name}.png'))
            for name in ('database0', 'database1', 'database2', 'database3'))

    def applyBackground(self, background: str):
        """
        Takes the icons that are seen over `background`: with the high contrast, the light ones
        over a dark background (the one of the Classic profile is white).

        Args:
            background (str): The background of the results in the style profile, as '#RRGGBB'.
        """
        lightIcons = isHighContrast(self.context) and QColor(background).lightness() < 128
        if lightIcons != self.lightIcons:
            self.lightIcons = lightIcons
            self.loadIcons()
            self.rebuild()

    def rebuild(self, *args):
        """
        Builds the model again from ``sessionTrees``, keeping the state of the items that
        can open (by their names) and the search filter.
        """
        states = self.expandedGroups()
        #The state of the databases is kept when the DSNs become a level, or stop being one
        previousDsn = getattr(self, 'singleDsn', None)
        if self.showsDsnLevel():
            knownDsns = {key for key in states if isinstance(key, str)} if previousDsn is None else set()
            if previousDsn is not None:
                states = {(str(previousDsn), key): value for key, value in states.items()}
                states[str(previousDsn)] = True
        else:
            knownDsns = set()
            onlyDsn = str(next(iter(self.sessionTrees), None))
            states = {(key[1] if isinstance(key, tuple) else key): value
                      for key, value in states.items()
                      if not isinstance(key, tuple) or key[0] == onlyDsn}
        self.singleDsn = None if self.showsDsnLevel() else next(iter(self.sessionTrees), None)
        self.treeModel.clear()
        if self.showsDsnLevel():
            for dsn, sessionTree in self.sessionTrees.items():
                dsnItem = self.newDsnItem(dsn)
                if dsn == self.activeDsn:
                    font = QFont(dsnItem.font())
                    font.setBold(True)
                    dsnItem.setFont(font)
                self.treeModel.appendRow(dsnItem)
                self.appendDatabases(dsnItem, sessionTree, dsn in self.loadingDsns)
        else:
            dsn, sessionTree = next(iter(self.sessionTrees.items()), (None, None))
            self.appendDatabases(self.treeModel.invisibleRootItem(), sessionTree,
                                 dsn in self.loadingDsns)
        #Fit columns to content
        self.resizeColumnToContents(0)
        if self.showsDsnLevel() and self.activeDsn not in knownDsns:
            states[str(self.activeDsn)] = True
        self.applyExpandedGroups(states)

    #Function to create the node of a DSN
    def newDsnItem(self, dsn, *args):
        """Return a new node for `dsn`, with the icon given by ``dsnIcon`` when it is set."""
        item = QStandardItem(str(dsn))
        item.setData(dsn, dsnRole)
        if self.dsnIcon is not None:
            item.setIcon(self.dsnIcon(dsn))
        return item

    #Function to add the databases of a tree under an item
    def appendDatabases(self, parentItem, sessionTree, loading=False, *args):
        """
        Adds the databases of `sessionTree`, each with its tables, under `parentItem`; while
        its tree is being read and it has none yet, an item that says so.

        Args:
            parentItem (QStandardItem): The item of the DSN, or the root of the model.
            sessionTree (dict | None): The session tree of the DSN.
            loading (bool): Whether the tree of the DSN is being read.
        """
        tree = (sessionTree or {}).get('tree') or {}
        if not tree and loading:
            loadingItem = QStandardItem(self.i18nNes('tab-eco', 'tree', 'loading'))
            loadingItem.setEnabled(False)
            parentItem.appendRow(loadingItem)
            return
        for database, tables in tree.items():
            #Creating an element for the key, with the icon of a database with or without tables
            database_item = QStandardItem(database)
            database_item.setIcon(self.icon1 if tables else self.icon0)
            parentItem.appendRow(database_item)
            #Add each table as a child of the key
            for table in tables:
                table_item = QStandardItem(table)
                table_item.setIcon(self.icon3)
                database_item.appendRow(table_item)

    #Function to read the item of an index
    def itemOf(self, index, *args):
        """The item of the source model for `index` of the proxy model, or None."""
        if not index.isValid():
            return None
        return self.treeModel.itemFromIndex(self.proxyModel.mapToSource(index))

    #Function to tell the DSN of an item
    def itemDsn(self, item, *args):
        """
        Return the DSN of `item`: the one of its DSN node, or the DSN of the tab shown when
        the DSNs are not a level of the tree.
        """
        while item is not None and item.parent() is not None:
            item = item.parent()
        dsn = item.data(dsnRole) if item is not None else None
        return dsn if dsn is not None else self.activeDsn

    #Function to tell DSNs from the other items
    @staticmethod
    def isDsnItem(item) -> bool:
        """Return True if `item` is the node of a DSN (first level, with several DSNs)."""
        return item is not None and item.parent() is None and item.data(dsnRole) is not None

    #Function to tell tables from the other items
    def isTableItem(self, item) -> bool:
        """Return True if `item` is a table: neither a DSN, nor a database, nor a message."""
        return (item is not None and item.isEnabled() and not self.isDsnItem(item)
                and not self.isDatabaseItem(item))
        
    #Function to expand the show describe
    def onItemClicked(self, index, *args):
        """
        Handles item click events for expanding/collapsing or describing tables.

        Args:
            index (QModelIndex): The clicked item index.
            *args: Additional arguments (unused).
        """
        item = self.itemOf(index)
        if not item:
            return
        #Checking if it is a parent or child item
        if item.hasChildren():
            #Expand or collapse if parent; the icon of a database follows
            ##(onItemExpanded, onItemCollapsed)
            if self.isExpanded(index):
                self.collapse(index)
            else:
                self.expand(index)
        #If it is a table, its description will be searched.
        elif self.isTableItem(item):
            parent_item = item.parent()
            table = f'{parent_item.text()}.{item.text()}'
            self.describeOfTree(table, (parent_item.text(), item.text()), self.itemDsn(item))
    
    #Function to change the icon when expanding from the arrow
    def onItemExpanded(self, index, *args):
        """
        Changes the icon when an item is expanded.

        Args:
            index (QModelIndex): The expanded item index.
            *args: Additional arguments (unused).
        """
        item = self.itemOf(index)
        if item and item.hasChildren() and self.isDatabaseItem(item):
            item.setIcon(self.icon2)

    #Function to change the icon when collapsing from the arrow
    def onItemCollapsed(self, index, *args):
        """
        Changes the icon when an item is collapsed.

        Args:
            index (QModelIndex): The collapsed item index.
            *args: Additional arguments (unused).
        """
        item = self.itemOf(index)
        if item and item.hasChildren() and self.isDatabaseItem(item):
            item.setIcon(self.icon1)

    #Requesting the describe
    def describeOfTree(self, table, parts=None, dsn=None, *args):
        """
        Emits a description DataFrame for the specified table.

        Args:
            table (str): The table name in 'database.table' format.
            parts (tuple): The database (or schema) and the table name, when they are
                known apart; otherwise `table` is split at its first dot.
            dsn (str | None): The DSN of the table; the DSN of the tab shown when None.
            *args: Additional arguments (unused).

        Emits:
            describeReady (pl.DataFrame): The running status at once, then the table
                description (or the error) when the metadata worker answers.

        The DESCRIBE runs in the metadata worker with its own connection, so the
        interface does not wait and a running query does not block it.
        """
        if table:
            #Creating a temporary Dataframe while the end arrives
            temp = pl.DataFrame({
                self._status: [self._running],
                self._table: [table],
                self._error: ['']
            })
            self.describeReady.emit(temp)
            
            #Verifying connection
            msg = self.connectionReady(dsn)
            if not msg:
                temp = pm.replace_row(temp, 0, {self._status:self._failed, self._error:self._msg6})
                self.describeReady.emit(temp)
                return None
            
            #Taking the board
            #DESCRIBE in Impala and Hive, the ODBC catalog in other databases (worker)
            if parts is None:
                parts = tuple(table.split('.', 1)) if '.' in table else ('', table)
            self.describedTableChanged.emit(f'{self._table}: {table}')
            #The columns described are also given to the autocompletion (endDescribe)
            self.describeParts = tuple(parts)
            self.describeDsn = dsn if dsn is not None else self.activeDsn
            self.describeRequestId = self.requestMetadata(
                'treeColumns', '', partial(self.endDescribe, temp), payload=tuple(parts),
                **self.dsnArgument(dsn))

    #Function to tell whether an item of a DSN can ask the server
    def connectionReady(self, dsn=None, *args) -> bool:
        """
        Whether a request for `dsn` can be sent: for the DSN of the tab shown, when it is
        connected (``verifyConn``, which tells the user otherwise); for another DSN in use,
        always, since the metadata worker opens its own connection and reports its error.
        """
        if dsn is None or dsn == self.activeDsn:
            return self.verifyConn()
        return True

    #Function to tell the metadata worker the DSN of a request
    def dsnArgument(self, dsn=None, *args) -> dict:
        """The keyword argument of ``requestMetadata`` that names `dsn`; empty without a DSN."""
        if dsn is None:
            dsn = self.activeDsn
        return {'dsn': dsn} if dsn is not None else {}

    #Receiving the describe from the metadata worker
    def endDescribe(self, temp, requestId, result, error, *args):
        """
        Shows the answer of a DESCRIBE request, unless a newer one was requested.

        Args:
            temp (pl.DataFrame): Running status of the request.
            requestId (int): Identifier of the request.
            result (pl.DataFrame): Table description, or None on failure.
            error (str): Error message ('' if none).
            *args: Additional arguments (unused).
        """
        if requestId != self.describeRequestId:
            return None
        if error or result is None:
            temp = pm.replace_row(temp, 0, {self._status:self._failed, self._error:error})
            self.describeReady.emit(temp)
        else:
            self.describeReady.emit(result)
            if len(self.describeParts) == 2:
                self.columnsDescribed.emit(*self.describeParts, result, self.describeDsn)

    def loadTexts(self):
        """
        Reads the texts kept by the tree in the language of LUCK: the headers, states and message
        of its status tables and the names of its menu. Called again when the language changes.
        """
        #Headers
        self._status    = self.i18nNes('execution', 'header', 'status')
        self._error     = self.i18nNes('execution', 'header', 'error')
        self._table     = self.i18nNes('execution', 'header', 'table')
        #States
        self._running   = self.i18nNes('execution', 'status', 'running')
        self._failed    = self.i18nNes('execution', 'status', 'failed')
        #Msgs
        self._msg6      = self.i18nNes('execution', 'msgs', 'msg6')

        #Tree
        self._copy      = self.i18nNes('tab-eco', 'tree', 'copy')
        self._update    = self.i18nNes('tab-eco', 'tree', 'update')
        self._updateAll = self.i18nNes('tab-eco', 'tree', 'update-all')
        self._expand    = self.i18nNes('tab-eco', 'tree', 'expand')
        self._expandAll    = self.i18nNes('tab-eco', 'tree', 'expand-all')
        self._collapse  = self.i18nNes('tab-eco', 'tree', 'collapse')
        self._collapseAll  = self.i18nNes('tab-eco', 'tree', 'collapse-all')

    #Function to create contextual menus
    def createMenus(self, *args):
        """
        Creates context menus for parent (database) and child (table) items. Their actions act
        on the current item: the menu makes the clicked item the current one, and a key of the
        shortcut file (section ``tree``) acts on the item of the tree that has the focus.

        Args:
            *args: Additional arguments (unused).
        """
        #Menu for parent items (databases)
        self.menu1 = QMenu(self)
        self.actionUpdate = QAction(self._update, self)
        actionUpdateAll = QAction(self._updateAll, self)
        self.actionExpColl = QAction(self._expand, self)
        actionExpandAll = QAction(self._expandAll, self)
        actionCollapseAll = QAction(self._collapseAll, self)

        self.actionUpdate.triggered.connect(self.updateCurrentDatabase)
        actionUpdateAll.triggered.connect(self.updateAllTree)
        self.actionExpColl.triggered.connect(self.toggleCurrentDatabase)
        actionExpandAll.triggered.connect(self.expandAll)
        actionCollapseAll.triggered.connect(self.collapseAll)

        self.menu1.addAction(self.actionUpdate)
        self.menu1.addAction(actionUpdateAll)
        self.menu1.addSeparator()
        self.menu1.addAction(self.actionExpColl)
        self.menu1.addSeparator()
        self.menu1.addAction(actionExpandAll)
        self.menu1.addAction(actionCollapseAll)

        #Menu for child items (tables)
        self.menu2 = QMenu(self)
        self.actionCopy = QAction(self._copy, self)
        self.actionCollapse = QAction(self._collapse, self)
        self.actionCopy.triggered.connect(self.copyCurrentTable)
        self.actionCollapse.triggered.connect(self.collapseCurrentDatabase)

        self.menu2.addAction(self.actionCopy)
        #Table assistants, filled for the clicked table when the menu opens
        self.menuAssist = QMenu(self.i18nNes('sql', 'assistant'), self)
        self.menu2.addMenu(self.menuAssist)
        self.menu2.addSeparator()
        self.menu2.addAction(self.actionCollapse)
        self.menu2.addAction(actionCollapseAll)

        #Keys of the shortcut file for the actions of the menus (empty by default)
        addKeyedActions(self, 'tree', {
            'update': self.actionUpdate, 'update-all': actionUpdateAll,
            'expand-collapse': self.actionExpColl, 'expand-all': actionExpandAll,
            'collapse-all': actionCollapseAll, 'copy': self.actionCopy,
            'collapse': self.actionCollapse})

    #Function to read the current item
    def currentTreeItem(self, *args):
        """The item of the current index of the tree, or None when there is none."""
        return self.itemOf(self.currentIndex())

    #Function to read the database of the current item
    def currentDatabaseIndex(self, *args):
        """
        The index (of the proxy model) of the database of the current item: the item itself
        when it is a database or a DSN, else the database it belongs to; None when there is
        no current item.
        """
        index = self.currentIndex()
        if not index.isValid():
            return None
        while index.parent().isValid() and not self.isDatabaseItem(self.itemOf(index)):
            index = index.parent()
        return index

    #Function linked to the update action
    def updateCurrentDatabase(self, *args):
        """
        Updates the tables of the database of the current item; on a DSN, every database of
        that DSN (``updateAllTree``).
        """
        index = self.currentDatabaseIndex()
        if index is None:
            return
        item = self.itemOf(index)
        if self.isDsnItem(item):
            self.updateAllTree()
        elif item.isEnabled():
            self.updateTables(item.text(), self.itemDsn(item))

    #Function linked to the expand or collapse action
    def toggleCurrentDatabase(self, *args):
        """Expands the database of the current item, or collapses it when it is expanded."""
        index = self.currentDatabaseIndex()
        if index is None:
            return
        if self.isExpanded(index):
            self.collapse(index)
        else:
            self.expand(index)

    #Function linked to the collapse action of the table menu
    def collapseCurrentDatabase(self, *args):
        """Collapses the database of the current item and makes it the current item."""
        index = self.currentDatabaseIndex()
        if index is not None:
            self.collapse(index)
            self.setCurrentIndex(index)

    #Function linked to the copy action
    def copyCurrentTable(self, *args):
        """Copies the name of the current table (``copyTableName``); nothing on a database."""
        item = self.currentTreeItem()
        if self.isTableItem(item):
            self.copyTableName(item)
        
    #Function to show menues
    def showMenu(self, position, *args):
        """
        Shows the appropriate context menu at the given position.

        Args:
            position (QPoint): The position to show the menu.
            *args: Additional arguments (unused).
        """
        proxy_index = self.indexAt(position)
        if not proxy_index.isValid():
            return
        
        item = self.itemOf(proxy_index)
        if not item or not item.isEnabled():
            return
        #The actions act on the current item: the clicked one
        self.setCurrentIndex(proxy_index)
        #There are two menus, choosing which: one for the DSNs and the databases, also when
        ##they have no tables (a DSN has no update of a single database), one for the tables
        if self.isDsnItem(item) or self.isDatabaseItem(item):
            if self.isExpanded(proxy_index):
                self.actionExpColl.setText(self._collapse)
            else:
                self.actionExpColl.setText(self._expand)
            self.actionUpdate.setVisible(not self.isDsnItem(item))
            self.menu1.exec(self.mapToGlobal(position))
        else:
            self.fillAssistMenu(qualifiedName(item.parent().text(), item.text()), self.itemDsn(item))
            self.menu2.exec(self.mapToGlobal(position))
    
    #Function to fill the assistants submenu of a table
    def fillAssistMenu(self, table, dsn=None, *args):
        """
        Fills the assistants submenu with the tree assistants of config_assistant.yaml,
        run for `table`. The submenu is hidden if none is available.

        Args:
            table (str): The clicked table ('database.table').
            dsn (str | None): The DSN of the table; the DSN of the tab shown when None.
            *args: Additional arguments (unused).
        """
        self.menuAssist.clear()
        available = self.context.list_assist.index
        for name in self.treeAssistants:
            #Also one that the user wrote or imported: the tree runs it without the review
            if name in available and onlyReads(available[name]):
                action = self.menuAssist.addAction(name)
                action.triggered.connect(partial(self.runAssistOnTable, name, table, dsn))
        self.menuAssist.menuAction().setVisible(not self.menuAssist.isEmpty())

    #Running a table assistant from the tree
    def runAssistOnTable(self, name, table, dsn=None, *args):
        """
        Runs the assistant `name` for `table` in the metadata worker and shows its result
        in the result table of the ecosystem tab, like the DESCRIBE of a clicked table.
        It has its own connection, so a running query does not block it.

        Args:
            name (str): Assistant (key of config_assistant.yaml, one of ``self.treeAssistants``).
            table (str): Target table ('database.table').
            dsn (str | None): The DSN of the table; the DSN of the tab shown when None.
            *args: Additional arguments (unused).
        """
        #A triggered action adds its checked state: it is not a DSN
        if not isinstance(dsn, str):
            dsn = None
        query = self.context.list_assist.index.get(name)
        if name not in self.treeAssistants or query is None or not onlyReads(query):
            return None
        temp = pl.DataFrame({
            self._status: [self._running],
            self._table: [table],
            self._error: ['']
        })
        self.describeReady.emit(temp)
        #Verifying connection
        if not self.connectionReady(dsn):
            temp = pm.replace_row(temp, 0, {self._status:self._failed, self._error:self._msg6})
            self.describeReady.emit(temp)
            return None
        self.describedTableChanged.emit(f'{name} | {self._table}: {table}')
        #The assistants that need the columns start with the DESCRIBE of the table
        if name in ('Count by ingestion', 'Copy columns'):
            query = f'DESCRIBE {table};'
        else:
            query = query.replace('{table}', table)
        self.describeRequestId = self.requestMetadata(
            'describe', query, partial(self.endAssistOnTable, name, table, temp, dsn),
            **self.dsnArgument(dsn))

    #Receiving the answer of a table assistant
    def endAssistOnTable(self, name, table, temp, dsn, requestId, result, error, *args):
        """
        Shows the answer of a table assistant in the ecosystem tab, limited to the fetch
        limit, unless a newer request was made.

        Args:
            name (str): Assistant that was run.
            table (str): Target table ('database.table').
            temp (pl.DataFrame): Running status of the request.
            dsn (str | None): The DSN of the table.
            requestId (int): Identifier of the request.
            result (pl.DataFrame): Answer of the worker, or None on failure.
            error (str): Error message ('' if none).
            *args: Additional arguments (unused).
        """
        if requestId != self.describeRequestId:
            return None
        if error or result is None:
            temp = pm.replace_row(temp, 0, {self._status:self._failed, self._error:error})
            self.describeReady.emit(temp)
            return None
        if name in ('Count by ingestion', 'Copy columns', 'Describe') and result.height == 0:
            #The catalog of the data source does not have the table
            temp = pm.replace_row(temp, 0, {self._status:self._failed
                , self._error:self.i18nNes('tab-eco', 'tree', 'no-columns').format(table)})
            self.describeReady.emit(temp)
            return None
        if name == 'Count by ingestion':
            columns = dateColumns(getattr(self.context, 'inheritedSettings', None))
            query = ingestionCountQuery(result, table, columns)
            if query is None:
                temp = pm.replace_row(temp, 0, {self._status:self._failed
                    , self._error:self.i18nNes('tab-eco', 'tree', 'no-ingestion').format(', '.join(columns))})
                self.describeReady.emit(temp)
                return None
            #Second step: the count itself
            self.describeRequestId = self.requestMetadata(
                'describe', query, partial(self.endAssistOnTable, 'Count', table, temp, dsn),
                **self.dsnArgument(dsn))
            return None
        if name == 'Copy columns':
            QApplication.clipboard().setText('\n, '.join(result['name'].to_list()))
        #The fetch limit of the session, which the window keeps up to date
        self.describeReady.emit(result.head(int(self.context.cfg_session.index.get('fetch-limit', 1000))))

    #Function to tell databases from tables
    @staticmethod
    def isDatabaseItem(item) -> bool:
        """
        Return True if `item` is a database, even without tables: an item of the first level
        that is not a DSN, or an item under a DSN.

        Args:
            item (QStandardItem): An item of the tree.

        Returns:
            bool: True for a database, False for a table or a DSN.
        """
        parent = item.parent()
        if parent is None:
            return item.data(dsnRole) is None
        return parent.parent() is None and parent.data(dsnRole) is not None

    #Function to update DB
    def updateTables(self, databaseName, dsn=None, *args):
        """
        Updates the tables for the specified database.

        Args:
            databaseName (str): The name of the database to update.
            dsn (str | None): Its DSN; the DSN of the tab shown when None.
            *args: Additional arguments (unused).
        """
        if not isinstance(dsn, str):
            dsn = None
        #Do not execute twice at the same time. A running query does not block it: the
        #SHOW TABLES goes to the metadata worker with its own connection
        if self.updating:
            return
        
        #Veryfying connection
        msg = self.connectionReady(dsn)
        if not msg:
            return None

        #Requesting information from the DB
        self.statusMessage.emit(self.i18nNes('status-bar', 'update-db'))
        #Downloading tables of database
        self.updating = True
        #SHOW TABLES IN in Impala and Hive, the ODBC catalog in other databases (worker)
        self.requestMetadata('treeTables', '', partial(self.endUpdateTables, databaseName, dsn)
            , payload=databaseName, **self.dsnArgument(dsn))

    #Receiving the tables of a database from the metadata worker
    def endUpdateTables(self, databaseName, dsn, requestId, result, error, *args):
        """
        Replaces the tables of `databaseName` in the tree with the ones the server has, so
        deleted tables disappear. A failure keeps the tables as they were.

        Args:
            databaseName (str): The name of the updated database.
            dsn (str | None): Its DSN; the DSN of the tab shown when None.
            requestId (int): Identifier of the request.
            result (list): Table names, or None on failure.
            error (str): Error message ('' if none).
            *args: Additional arguments (unused).
        """
        if dsn is None or dsn not in self.sessionTrees:
            dsn = self.activeDsn
        sessionTree = self.sessionTrees.get(dsn)
        if sessionTree is None:
            #The DSN left the tree meanwhile
            self.updating = False
            return
        #Populating the rest of the information
        if not error and result is not None:
            sessionTree['tree'][databaseName] = {table: [None, None] for table in result}
        
        #Send the data to the visual tree
        self.loadData(sessionTree, dsn)
        #The window saves the tree locally and gives the new tables to the autocompletion
        self.tablesUpdated.emit(sessionTree, dsn)
        self.statusMessage.emit(self.i18nNes('status-bar', 'updated-db'))
        self.updating = False
    
    #Function to update tree (All DB)
    def updateAllTree(self, *args):
        """
        Updates all databases of the DSN of the current item (of the tab shown when there is
        no current item, or a single DSN).

        Args:
            *args: Additional arguments (unused).
        """
        item = self.currentTreeItem()
        dsn = self.itemDsn(item) if item is not None and self.showsDsnLevel() else None
        self.updateAllRequested.emit(dsn)

    #Function to copy table with DB
    def copyTableName(self, item, *args):
        """
        Copies the name of the table that a query uses to the clipboard: database.table, or
        the table alone for a file source (``metadataCatalog.qualifiedName``).

        Args:
            item (QStandardItem): The table item.
            *args: Additional arguments (unused).
        """
        parent_item = item.parent()
        if parent_item:
            table_name = qualifiedName(parent_item.text(), item.text())
            clipboard = QApplication.clipboard()
            clipboard.setText(table_name)

    #Function to execute functions depending on the keys pressed
    def keyPressEvent(self, event, *args):
        """
        Handles key press events for shortcuts like Ctrl+C to copy table names.

        Args:
            event (QKeyEvent): The key event.
            *args: Additional arguments (unused).
        """
        #Detecting Ctrl+C
        if event.key() == Qt.Key.Key_C and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            index = self.currentIndex()
            if not index.isValid():
                return

            item = self.itemOf(index)
            #Only activated if it is a table
            if self.isTableItem(item):
                self.copyTableName(item)
        else:
            #Allow default handling for other keys
            super().keyPressEvent(event)