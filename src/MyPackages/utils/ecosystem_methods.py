# SPDX-License-Identifier: GPL-3.0-or-later
"""
The Ecosystem tab and its tree: reading the databases and tables with ``AsyncTree`` and
opening the tab. Its functions are bound to ``MainWindow`` as methods, so they take the
window as ``self``.
"""
#Importing native packages
from datetime import datetime, timedelta

#Importing PyQt6 packages
from PyQt6.QtWidgets import (QWidget, QVBoxLayout
    , QSplitter, QGroupBox, QLineEdit, QLabel, QTabBar)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
#Importing custom classes and methods
from MyPackages.MyTreeView import MyTreeView
from MyPackages.utils.execute_methods import activeDsn, connectionRegistry

#==================================================================
#Creating database tree and exploratory functions
#==================================================================
#Function to download the tree
def downloadTree(self, force = False, dsn = None, *args):
    """
    Reads the databases and tables of a data source for the tree, with ``AsyncTree``.

    It reads the tree of `dsn` (the DSN of the tab shown when None), when its saved tree is
    older than ``tree-update-in`` days, or when `force` is True; not without a connection.
    Without `force`, it is the automatic check of a connection (``firstConnectionSignal``)
    or of a DSN that appears in the tree, done once per DSN while LUCK runs. While a tree is
    being read, the next ones wait in a queue (``treeQueue``), read one after another.

    Args:
        force (bool): Read the tree whatever its age.
        dsn (str | None): The DSN of the tree.
    """
    #Not while LUCK closes: its threads are being stopped
    if getattr(self, 'windowClosing', False):
        return None
    #A signal may give its own value: it is not a DSN
    if not isinstance(dsn, str):
        dsn = None
    dsn = dsn or activeDsn(self)
    if dsn == activeDsn(self):
        #Veryfying connection (the user is told when there is none)
        if not self.verifyConn():
            return None
    elif connectionRegistry(self).connection(dsn) is None:
        return None
    if not force:
        checked = self.__dict__.setdefault('treeCheckedDsns', set())
        if dsn in checked:
            return None
        checked.add(dsn)
    #Do not execute two readings at once: this one waits for the running one
    if self.asyncTree.isRunning():
        queue = self.__dict__.setdefault('treeQueue', [])
        if all(queued != dsn for queued, _ in queue) and getattr(self.asyncTree, 'treeDsn', None) != dsn:
            queue.append((dsn, force))
            showDsnTrees(self)
        return None
    startTreeDownload(self, dsn, force)

#Function to start the reading of a tree
def startTreeDownload(self, dsn, force=False, *args):
    """
    Starts reading the tree of `dsn` when its saved tree is older than ``tree-update-in``
    days, or when `force` is True.

    Args:
        dsn (str): The DSN of the tree.
        force (bool): Read the tree whatever its age.
    """
    view = getattr(self, 'dataBaseTree', None)
    saved = view.sessionTrees.get(dsn) if view is not None else None
    if not (saved or {}).get('tree'):
        saved = self.actualSession.readTree(dsn)
    _date = (saved or {}).get('date') or '2024-03-13'
    last = datetime.strptime(_date, '%Y-%m-%d').date()
    now = datetime.now().date()
    days = self.cfg_app.index.get('tree-update-in')
    delta = timedelta(days=days)

    #Only runs once every so often, unless forced
    #Check if the current date is greater than one week after the saved date
    if (now > last + delta) or force:
        self.lbl_status.setText(self.i18nNes('status-bar', 'update-tree'))
        self.asyncTree.treeDsn = dsn
        self.asyncTree.start()
        showDsnTrees(self)

#Function to read the next tree that waits
def startNextTree(self, *args):
    """
    Slot of the end of the ``AsyncTree`` thread: starts reading the next tree of the queue
    whose DSN still has a connection.
    """
    if getattr(self, 'windowClosing', False):
        return
    queue = self.__dict__.setdefault('treeQueue', [])
    while queue and not self.asyncTree.isRunning():
        dsn, force = queue.pop(0)
        if dsn in treeDsns(self) and (connectionRegistry(self).connection(dsn) is not None
                                      or (dsn == activeDsn(self) and getattr(self, 'conn', None))):
            startTreeDownload(self, dsn, force)
    showDsnTrees(self)

#Function to list the DSNs of the tree
def treeDsns(self, *args) -> list:
    """
    Return the DSNs shown in the tree: the DSN of the tab shown first, then the other DSNs
    of the script tabs, in the order of the tabs.
    """
    dsns = []
    active = activeDsn(self)
    if active:
        dsns.append(active)
    tabWidget = getattr(self, 'tabWidget', None)
    names = [tabWidget.widget(index).objectName() for index in range(tabWidget.count())] if tabWidget is not None else []
    tabInfo = getattr(self, 'tabInfo', {})
    for name in names + [name for name in tabInfo if name not in names]:
        dsn = (tabInfo.get(name) or {}).get('dsn')
        if dsn and dsn not in dsns:
            dsns.append(dsn)
    return dsns

#Function to show the trees of the DSNs in use
def showDsnTrees(self, *args):
    """
    Shows in the Ecosystem tab the trees of the DSNs of the tabs (``treeDsns``): the trees
    already shown are kept, the others are read from their files; a DSN whose tree is being
    read says so. Nothing changes when the DSNs, their order and their readings are the same.
    """
    view = getattr(self, 'dataBaseTree', None)
    if view is None:
        return
    dsns = treeDsns(self)
    loading = {dsn for dsn, _ in getattr(self, 'treeQueue', [])}
    asyncTree = getattr(self, 'asyncTree', None)
    if asyncTree is not None and asyncTree.isRunning() and getattr(asyncTree, 'treeDsn', None):
        loading.add(asyncTree.treeDsn)
    active = activeDsn(self)
    if (list(view.sessionTrees) == dsns and view.activeDsn == active
            and view.loadingDsns == (loading & set(dsns))):
        return
    trees = {}
    for dsn in dsns:
        tree = view.sessionTrees.get(dsn)
        if tree is None:
            tree = self.actualSession.readTree(dsn) or {'tree': {}}
        trees[dsn] = tree
    view.showTrees(trees, active, loading & set(dsns))

#Function to show the tree of a DSN
def useDsnTree(self, dsn, *args):
    """
    Makes the tree of `dsn`, the DSN of the tab shown, the tree in use (the autocompletion
    reads it) and shows the trees of the DSNs of the tabs in the Ecosystem tab. When the
    window is connected to `dsn`, the age of its tree is checked (``downloadTree``);
    otherwise the check follows the connection.

    Args:
        dsn (str | None): The DSN of the window.
    """
    session = self.actualSession
    session.useTree(dsn)
    view = getattr(self, 'dataBaseTree', None)
    showDsnTrees(self)
    #A tree saved meanwhile for a DSN shown without one
    if (view is not None and session.sessionTreeExists and dsn in view.sessionTrees
            and not (view.sessionTrees.get(dsn) or {}).get('tree')):
        view.loadData(session.tree, dsn)
    if getattr(self, 'conn', None):
        self.downloadTree()

#Function to keep the width of a column of the history table
def rememberHistoryColumnSize(self, index, size, *args):
    """
    Keeps the width of the column `index` of the history table in the session settings.
    A column without a saved width yet (added by a later version) gets one.

    Args:
        index (int): Position of the column.
        size (int): Width in pixels.
    """
    eco = self.cfg_session.index.setdefault('eco', {})
    sizes = eco.get('history-frame')
    if not isinstance(sizes, list):
        sizes = eco['history-frame'] = []
    if index >= len(sizes):
        sizes.extend([size] * (index + 1 - len(sizes)))
    sizes[index] = size

#Function to update the tree
def endAsyncTree(self, localTree:dict, *args):
    """
    Slot of ``AsyncTree``: saves the tree read as the tree of its DSN and shows it in the
    Ecosystem tab while a tab uses that DSN; when it is the DSN of the tab shown, the
    autocompletion knows its tables. It shows an error in the status bar when nothing was
    read. The next tree of the queue starts when the thread ends (``startNextTree``).

    Args:
        localTree (dict): The databases and tables read; empty when the reading failed.
    """
    dsn = getattr(self.asyncTree, 'treeDsn', None)
    view = getattr(self, 'dataBaseTree', None)
    if view is not None:
        view.loadingDsns.discard(dsn)
    if not localTree:
        self.lbl_status.setText(self.i18nNes('status-bar', 'update-error'))
        if view is not None:
            view.rebuild()
        self.asyncTree.quit()
        return
    
    self.actualSession.saveSessionTree(localTree, dsn)
    isActive = dsn in (None, activeDsn(self))
    #Send the data to the visual tree
    if view is not None and (isActive or dsn in view.sessionTrees):
        view.loadData(localTree, dsn if dsn is not None else activeDsn(self))
    if isActive:
        #The autocompletion knows the databases and tables read
        self.refreshCompletionWords()
    self.lbl_status.setText(self.i18nNes('status-bar', 'updated-tree'))
    self.asyncTree.quit()

#Function linked to the tables of a database updated in the tree
def saveUpdatedTree(self, sessionTree:dict, dsn=None, *args):
    """
    Slot of ``MyTreeView.tablesUpdated``: saves the session tree of `dsn` after the tables of
    a database were updated, and gives the new tables to the autocompletion when it is the
    DSN of the tab shown.

    Args:
        sessionTree (dict): The session tree of the database tree.
        dsn (str | None): Its DSN; the DSN of the tab shown when None.
    """
    self.actualSession.saveSessionTree(sessionTree, dsn)
    if dsn in (None, activeDsn(self)):
        self.refreshCompletionWords()

#Function that creates a new tab in the window
def ecosystemTab(self, *args):
    """
    Opens the Ecosystem tab: the database tree with its search bar, the structure of the table
    chosen in the tree, and the query history.
    """
    #Changing mouse pointer to standby state
    self.app.setOverrideCursor(Qt.CursorShape.WaitCursor)

    self.num_Stab += 1
    tab_new = QWidget()
    #Explicit name, distinct from the script tabs; it has no entry in tabInfo
    tab_new.setObjectName('ecosystemTab')
    layoutTab = QVBoxLayout()
    layoutTab.setContentsMargins(0, 0, 0, 0)
    tab_new.setLayout(layoutTab)
    
    #Loading default font
    font = self.cfg_session.index.get('prede_font')
    internalProfile = self.cfg_session.index.get('internal_profile')
    self.styler(internalProfile)
    
    #Tree Widget
    #-----------
    groupBoxTree = QGroupBox(self.i18nNes('tab-eco', 'db'))
    treeLayout = QVBoxLayout()
    treeLayout.setContentsMargins(0, 0, 0, 0)
    #Search
    self.treeSearchBar = QLineEdit()
    self.treeSearchBar.setPlaceholderText(self.i18nNes('tab-eco', 'searh-table'))
    treeLayout.addWidget(self.treeSearchBar)
    #Tree
    self.dataBaseTree = MyTreeView(self.appContext, self.requestMetadata, self.verifyConn)
    self.dataBaseTree.setStyleSheet( self.dict_styledSheets['MyTreeView'] )
    self.dataBaseTree.applyBackground(self.profile['result-background-color'])
    #The node of each DSN shows the square of its color, as its tabs
    self.dataBaseTree.dsnIcon = getattr(self, 'dsnIcon', None)
    self.dataBaseTree.columnsDescribed.connect(self.rememberCompletionColumns)
    self.dataBaseTree.statusMessage.connect(self.lbl_status.setText)
    self.dataBaseTree.tablesUpdated.connect(self.saveUpdatedTree)
    self.dataBaseTree.updateAllRequested.connect(lambda dsn: self.downloadTree(force=True, dsn=dsn))
    self.treeSearchBar.textChanged.connect(self.dataBaseTree.scheduleFilter)
    treeLayout.addWidget(self.dataBaseTree)
    groupBoxTree.setLayout(treeLayout)
    #Loading data stored in the system: the trees of the DSNs of the tabs
    if self.actualSession.sessionTreeExists:
        self.dataBaseTree.sessionTrees[activeDsn(self)] = self.actualSession.tree
    showDsnTrees(self)
    
    #Results tab widget
    #--------------------------
    groupBoxResult = QGroupBox(self.i18nNes('tab-eco', 'table-strctr'))
    resultLayout = QVBoxLayout()
    resultLayout.setContentsMargins(0, 0, 0, 0)
    #Title
    self.tableDescribed = QLabel()
    self.tableDescribed.setObjectName('lbl_tableDescribe')
    self.tableDescribed.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard)
    resultLayout.addWidget(self.tableDescribed)
    #Tabla
    self.dbtResult = self.createResultTable()
    self.dbtResult.setStyleSheet( self.dict_styledSheets['MyResultTable'] )
    self.dbtResult.setFont( QFont(font['result-font'], font['result-size']) )
    self.dbtResult.sizeChanged.connect(lambda font: self.applyFontSize(font, 'result'))
    
    self.dataBaseTree.describeReady.connect(self.dbtResult.loadData)
    self.dataBaseTree.describedTableChanged.connect(self.tableDescribed.setText)
    resultLayout.addWidget(self.dbtResult)
    groupBoxResult.setLayout(resultLayout)

    #History Table Widget
    #-------------------------
    groupBoxHistory = QGroupBox(self.i18nNes('tab-eco', 'history', 'header'))
    historyLayout = QVBoxLayout()
    historyLayout.setContentsMargins(0, 0, 0, 0)
    self.hitoricResult = self.createResultTable()
    self.hitoricResult.setStyleSheet( self.dict_styledSheets['MyResultTable'] )
    self.hitoricResult.setFont( QFont(font['result-font'], font['result-size']) )
    self.hitoricResult.sizeChanged.connect(lambda font: self.applyFontSize(font, 'result'))
    self.hitoricResult.columnSizeChanged.connect(lambda t: rememberHistoryColumnSize(self, *t))
    #Filter of the rows, by any text of any column
    self.historyFilter = QLineEdit()
    self.historyFilter.setPlaceholderText(self.i18nNes('tab-eco', 'history', 'filter'))
    self.historyFilter.setClearButtonEnabled(True)
    self.historyFilter.textChanged.connect(self.showHistory)
    historyLayout.addWidget(self.historyFilter)
    historyLayout.addWidget(self.hitoricResult)
    groupBoxHistory.setLayout(historyLayout)
    #Loading previous results
    if self.actualSession.sessionHistoryExists:
        #Saved histories may use the names of another language
        self.actualSession.history = self.normalizeHistory(self.actualSession.history)
        self.showHistory()

        sizes = self.cfg_session.getNested('eco', 'history-frame') or []
        #Taking the size only of the active columns; a column without a saved size
        ##(added by a later version) keeps its default size
        header = self.hitoricResult.horizontalHeader()
        for i in range(min(header.count(), len(sizes))):
            header.resizeSection(i, sizes[i])
        
    #Adding objects to splitters
    #-------------------------------------
    geo = self.cfg_session.getNested('eco', 'splitter_geo_eco')
    ref = self.size().width() - 39
    self.splitter_eco = QSplitter(Qt.Orientation.Horizontal)
    self.splitter_eco.addWidget(groupBoxTree)
    self.splitter_eco.addWidget(groupBoxResult)
    self.splitter_eco.addWidget(groupBoxHistory)
    layoutTab.addWidget(self.splitter_eco)
    self.splitter_eco.splitterMoved.connect(self.saveEcoSplittersSizes)

    self.splitter_eco.setSizes([
        int(ref * geo[0]),
        int(ref * geo[1]),
        int(ref * geo[2])
    ])

    #Setting the splitter handles to hover state
    for i in range(1, self.splitter_eco.count()):
        handle = self.splitter_eco.handle(i)
        handle.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
            
    #Adding and activating the new tab
    index = self.tabWidget.addTab(tab_new, self.i18nNes('tab-eco', 'eco'))
    #This tab is never closed (closeTab): without the button that the tab bar gives to every tab.
    ##The style of the system decides its side
    for side in (QTabBar.ButtonPosition.LeftSide, QTabBar.ButtonPosition.RightSide):
        self.tabWidget.tabBar().setTabButton(index, side, None)
    self.tabWidget.setCurrentIndex(0)
    
    #Changing mouse pointer to default state
    self.app.restoreOverrideCursor()
        

