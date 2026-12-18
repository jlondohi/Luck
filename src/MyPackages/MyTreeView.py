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
from PyQt6.QtGui import (QIcon, QAction, QStandardItemModel, QStandardItem)
from MyPackages.core.metadataCatalog import qualifiedName
#Importing local packages
from MyPackages.utils import polars_methods as pm

#Assistants offered in the context menu of a table of the tree: the ones whose results
##have few columns and that do not change the table (a design decision)
treeAssistants = ('Count', 'Count by ingestion', 'Count by f_analisis', 'Copy columns'
    , 'Describe', 'Show create table')

def ingestionCountQuery(describe, table):
    """
    Build the query of the "Count by ingestion" assistant from the DESCRIBE of `table`.

    Args:
        describe (pl.DataFrame): DESCRIBE of the table, with a 'name' column.
        table (str): Target table ('database.table').

    Returns:
        str | None: The query, or None if the table has no ingestion columns.
    """
    #Getting the ingestions names
    allowed_elements = ['ingestion_year', 'ingestion_month', 'ingestion_day']
    filtered_list = [element for element in describe['name'].to_list() if element in allowed_elements]
    #Modifying the final list
    ingestions = sorted(filtered_list, reverse=True)
    if not ingestions:
        return None
    nums1 = [str(var+1) for var in range(len(ingestions))]
    nums2 = [str(var+1)+' DESC' for var in range(len(ingestions))]
    return f'SELECT {', '.join(ingestions)}, COUNT(1) FROM {table} GROUP BY {', '.join(nums1)} ORDER BY {', '.join(nums2)}'

#=================================================
#Creating database tree and exploratory functions
#=================================================

#Pause (ms) of the search text after which the tree is filtered
filterPauseMs = 200

class MyTreeView(QTreeView):
    """
    Custom QTreeView for displaying and interacting with a database tree, including context menus and filtering.

    It takes its texts, icons, assistants and fetch limit from an ``AppContext``, and asks
    the metadata worker through the two functions it is given (``requestMetadata`` and
    ``verifyConn``). It changes nothing of a window: it tells what happened through its
    signals, which the window that shows it connects.

    Its signals: ``describeReady`` (pl.DataFrame) when a table description or the answer of
    an assistant is ready; ``describedTableChanged`` (str) with the title of what is being
    described; ``columnsDescribed`` (str, str, pl.DataFrame) with the database, the table and
    the columns of a description, for the autocompletion; ``statusMessage`` (str) with a text
    for the status bar; ``tablesUpdated`` (dict) with the session tree after the tables of a
    database were updated, to be saved; ``updateAllRequested`` when every database must be
    downloaded again.

    Attributes:
        app (QApplication): Reference to the QApplication instance.
        context (AppContext): The services of the application (i18nNes, paths, list_assist,
            cfg_session).
        requestMetadata (Callable): Sends a request to the metadata worker and returns its id;
            ``requestMetadata(kind, query, callback, payload=...)``.
        verifyConn (Callable[[], bool]): Tells whether there is a usable connection.
        updating (bool): Indicates if the tree is currently updating.
        describeParts (tuple): Database (or schema) and table of the latest description asked from the tree; its columns go to the autocompletion.
        tree (object): Data model for the tree (unused in this code).
        treeModel (QStandardItemModel): Model for the tree structure.
        proxyModel (QSortFilterProxyModel): Proxy model for filtering and sorting.
        icon0, icon1, icon2, icon3 (QIcon): Icons for different tree items.
        expansionState (dict): Stores expansion state for tree items.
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
        loadData(self, sessionTree:dict, *args): Loads data into the tree from a session tree dictionary.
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
    columnsDescribed      = pyqtSignal(str, str, pl.DataFrame)
    statusMessage         = pyqtSignal(str)
    tablesUpdated         = pyqtSignal(dict)
    updateAllRequested    = pyqtSignal()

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
        #(database or schema, table) of the latest description requested from the tree
        self.describeParts = ()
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
        self.icon0 = QIcon(str(self.context.paths.iconsDir / 'database0.png'))
        self.icon1 = QIcon(str(self.context.paths.iconsDir / 'database1.png'))
        self.icon2 = QIcon(str(self.context.paths.iconsDir / 'database2.png'))
        self.icon3 = QIcon(str(self.context.paths.iconsDir / 'database3.png'))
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
        #Cycle through all the elements visible in the proxy and expand the ones that contain the text

        for row in range(self.proxyModel.rowCount()):
            index = self.proxyModel.index(row, 0)
            self.expand(index)

    #Function to save state prior to filtering
    def saveState(self, *args):
        """
        Saves the current expansion state of the tree, by database name: the indexes
        of the filtered model are no longer valid when the filter changes.

        Args:
            *args: Additional arguments (unused).
        """
        if not self.expansionState:
            for row in range(self.proxyModel.rowCount()):
                index = self.proxyModel.index(row, 0)
                self.expansionState[index.data()] = self.isExpanded(index)
    
    #Function to restore the state before filtering
    def restoreState(self, *args):
        """
        Restores the expansion state of the tree.

        Args:
            *args: Additional arguments (unused).
        """
        for row in range(self.proxyModel.rowCount()):
            index = self.proxyModel.index(row, 0)
            status = self.expansionState.get(index.data())
            if status is None:
                continue
            self.expand(index) if status else self.collapse(index)

    #Function to load data to the tree
    def loadData(self, sessionTree:dict, *args):
        """
        Loads data into the tree from a session tree dictionary.

        Args:
            sessionTree (dict): The session tree data.
            *args: Additional arguments (unused).
        """
        #Deleting previous model
        self.treeModel.clear()

        #Copying info
        self.sessionTree = sessionTree
        tree = self.sessionTree.get('tree')

        #Going through each key
        for database, tables in tree.items():
            #Defining the corresponding icon
            icon = self.icon1 if tables else self.icon0

            #Creating an element for the key
            database_item = QStandardItem(database)
            database_item.setIcon(icon)
            self.treeModel.appendRow(database_item)
            
            #Add each table as a child of the key
            for table, stats in tables.items():
                table_item = QStandardItem(table)
                #Setting icon
                table_item.setIcon(self.icon3)
                #Adding the item to the tree
                database_item.appendRow(table_item)

        #Fit columns to content
        self.resizeColumnToContents(0)
        
    #Function to expand the show describe
    def onItemClicked(self, index, *args):
        """
        Handles item click events for expanding/collapsing or describing tables.

        Args:
            index (QModelIndex): The clicked item index.
            *args: Additional arguments (unused).
        """
        source_index = self.proxyModel.mapToSource(index)
        item = self.treeModel.itemFromIndex(source_index)
        if not item:
            return
        #Checking if it is a parent or child item
        if item.hasChildren():
            #Expand or collapse if parent
            if self.isExpanded(index):
                self.collapse(index)
                item.setIcon(self.icon1)
            else:
                self.expand(index)
                item.setIcon(self.icon2)
        #If it is a son, your description will be searched.
        else:
            parent_item = item.parent()
            if parent_item is not None:
                table = f'{parent_item.text()}.{item.text()}'
                self.describeOfTree(table, (parent_item.text(), item.text()))
    
    #Function to change the icon when expanding from the arrow
    def onItemExpanded(self, index, *args):
        """
        Changes the icon when an item is expanded.

        Args:
            index (QModelIndex): The expanded item index.
            *args: Additional arguments (unused).
        """
        source_index = self.proxyModel.mapToSource(index)
        item = self.treeModel.itemFromIndex(source_index)
        if item and item.hasChildren():
            item.setIcon(self.icon2)

    #Function to change the icon when collapsing from the arrow
    def onItemCollapsed(self, index, *args):
        """
        Changes the icon when an item is collapsed.

        Args:
            index (QModelIndex): The collapsed item index.
            *args: Additional arguments (unused).
        """
        source_index = self.proxyModel.mapToSource(index)
        item = self.treeModel.itemFromIndex(source_index)
        if item and item.hasChildren():
            item.setIcon(self.icon1)

    #Requesting the describe
    def describeOfTree(self, table, parts=None, *args):
        """
        Emits a description DataFrame for the specified table.

        Args:
            table (str): The table name in 'database.table' format.
            parts (tuple): The database (or schema) and the table name, when they are
                known apart; otherwise `table` is split at its first dot.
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
            msg = self.verifyConn()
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
            self.describeRequestId = self.requestMetadata(
                'treeColumns', '', partial(self.endDescribe, temp), payload=tuple(parts))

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
                self.columnsDescribed.emit(*self.describeParts, result)
    
    #Function to create contextual menus
    def createMenus(self, *args):
        """
        Creates context menus for parent (database) and child (table) items.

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

        actionUpdateAll.triggered.connect(self.updateAllTree)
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
        actionCopy = QAction(self._copy, self)
        self.actionCollapse = QAction(self._collapse, self)

        self.menu2.addAction(self.actionCopy)
        #Table assistants, filled for the clicked table when the menu opens
        self.menuAssist = QMenu(self.i18nNes('sql', 'assistant'), self)
        self.menu2.addMenu(self.menuAssist)
        self.menu2.addSeparator()
        self.menu2.addAction(self.actionCollapse)
        self.menu2.addAction(actionCollapseAll)
        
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
        
        source_index = self.proxyModel.mapToSource(proxy_index)
        item = self.treeModel.itemFromIndex(source_index)

        if not item:
            return
        #There are two menus, choosing which: databases are the items of the first level,
        ##also when they have no tables
        if self.isDatabaseItem(item):
            try:
                self.actionUpdate.triggered.disconnect()
                self.actionExpColl.triggered.disconnect()
            except TypeError:
                pass
            #Connect the action with the current item
            self.actionUpdate.triggered.connect(partial(self.updateTables, item.text()))
            if self.isExpanded(proxy_index):
                self.actionExpColl.triggered.connect(partial(self.collapse, proxy_index))
                self.actionExpColl.setText(self._collapse)
            else:
                self.actionExpColl.triggered.connect(partial(self.expand, proxy_index))
                self.actionExpColl.setText(self._expand)
            self.menu1.exec(self.mapToGlobal(position))
        else:
            try:
                self.actionCopy.triggered.disconnect()
                self.actionCollapse.triggered.disconnect()
            except TypeError:
                pass
            #Connect the action with the current item
            self.actionCopy.triggered.connect(partial(self.copyTableName, item))
            self.fillAssistMenu(qualifiedName(item.parent().text(), item.text()))
            parent_proxy_index = proxy_index.parent()
            self.actionCollapse.triggered.connect(partial(self.collapse, parent_proxy_index))
            self.menu2.exec(self.mapToGlobal(position))
    
    #Function to fill the assistants submenu of a table
    def fillAssistMenu(self, table, *args):
        """
        Fills the assistants submenu with the tree assistants of config_assistant.yaml,
        run for `table`. The submenu is hidden if none is available.

        Args:
            table (str): The clicked table ('database.table').
            *args: Additional arguments (unused).
        """
        self.menuAssist.clear()
        available = self.context.list_assist.index
        for name in treeAssistants:
            if name in available:
                action = self.menuAssist.addAction(name)
                action.triggered.connect(partial(self.runAssistOnTable, name, table))
        self.menuAssist.menuAction().setVisible(not self.menuAssist.isEmpty())

    #Running a table assistant from the tree
    def runAssistOnTable(self, name, table, *args):
        """
        Runs the assistant `name` for `table` in the metadata worker and shows its result
        in the result table of the ecosystem tab, like the DESCRIBE of a clicked table.
        It has its own connection, so a running query does not block it.

        Args:
            name (str): Assistant (key of config_assistant.yaml, one of treeAssistants).
            table (str): Target table ('database.table').
            *args: Additional arguments (unused).
        """
        query = self.context.list_assist.index.get(name)
        if name not in treeAssistants or query is None:
            return None
        temp = pl.DataFrame({
            self._status: [self._running],
            self._table: [table],
            self._error: ['']
        })
        self.describeReady.emit(temp)
        #Verifying connection
        if not self.verifyConn():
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
            'describe', query, partial(self.endAssistOnTable, name, table, temp))

    #Receiving the answer of a table assistant
    def endAssistOnTable(self, name, table, temp, requestId, result, error, *args):
        """
        Shows the answer of a table assistant in the ecosystem tab, limited to the fetch
        limit, unless a newer request was made.

        Args:
            name (str): Assistant that was run.
            table (str): Target table ('database.table').
            temp (pl.DataFrame): Running status of the request.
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
        if name == 'Count by ingestion':
            query = ingestionCountQuery(result, table)
            if query is None:
                temp = pm.replace_row(temp, 0, {self._status:self._failed
                    , self._error:self.i18nNes('tab-eco', 'tree', 'no-ingestion')})
                self.describeReady.emit(temp)
                return None
            #Second step: the count itself
            self.describeRequestId = self.requestMetadata(
                'describe', query, partial(self.endAssistOnTable, 'Count', table, temp))
            return None
        if name == 'Copy columns':
            QApplication.clipboard().setText('\n, '.join(result['name'].to_list()))
        #The fetch limit of the session, which the window keeps up to date
        self.describeReady.emit(result.head(int(self.context.cfg_session.index.get('fetch-limit', 1000))))

    #Function to tell databases from tables
    @staticmethod
    def isDatabaseItem(item) -> bool:
        """
        Return True if `item` is a database (first level of the tree), even without tables.

        Args:
            item (QStandardItem): An item of the tree.

        Returns:
            bool: True for a database, False for a table.
        """
        return item.parent() is None

    #Function to update DB
    def updateTables(self, databaseName, *args):
        """
        Updates the tables for the specified database.

        Args:
            databaseName (str): The name of the database to update.
            *args: Additional arguments (unused).
        """
        #Do not execute twice at the same time. A running query does not block it: the
        #SHOW TABLES goes to the metadata worker with its own connection
        if self.updating:
            return
        
        #Veryfying connection
        msg = self.verifyConn()
        if not msg:
            return None

        #Requesting information from the DB
        self.statusMessage.emit(self.i18nNes('status-bar', 'update-db'))
        #Downloading tables of database
        self.updating = True
        #SHOW TABLES IN in Impala and Hive, the ODBC catalog in other databases (worker)
        self.requestMetadata('treeTables', '', partial(self.endUpdateTables, databaseName)
            , payload=databaseName)

    #Receiving the tables of a database from the metadata worker
    def endUpdateTables(self, databaseName, requestId, result, error, *args):
        """
        Replaces the tables of `databaseName` in the tree with the ones the server has, so
        deleted tables disappear. A failure keeps the tables as they were.

        Args:
            databaseName (str): The name of the updated database.
            requestId (int): Identifier of the request.
            result (list): Table names, or None on failure.
            error (str): Error message ('' if none).
            *args: Additional arguments (unused).
        """
        #Populating the rest of the information
        if not error and result is not None:
            self.sessionTree['tree'][databaseName] = {table: [None, None] for table in result}
        
        #Send the data to the visual tree
        self.loadData(self.sessionTree)
        #The window saves the tree locally and gives the new tables to the autocompletion
        self.tablesUpdated.emit(self.sessionTree)
        self.statusMessage.emit(self.i18nNes('status-bar', 'updated-db'))
        self.updating = False
    
    #Function to update tree (All DB)
    def updateAllTree(self, *args):
        """
        Updates all databases in the tree.

        Args:
            *args: Additional arguments (unused).
        """
        self.updateAllRequested.emit()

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

            source_index = self.proxyModel.mapToSource(index)
            item = self.treeModel.itemFromIndex(source_index)
            
            #Only activated if it is a table
            if item and not self.isDatabaseItem(item):
                self.copyTableName(item)
        else:
            #Allow default handling for other keys
            super().keyPressEvent(event)