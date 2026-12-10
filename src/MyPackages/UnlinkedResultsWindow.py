from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow, QStackedWidget
    , QTabBar, QVBoxLayout)

from MyPackages.MyTitleBar import MyTitleBar

#==============================================================================
### Creating UnlinkedResultsWindow (results of the tabs in a second window, LUCK-112)
#==============================================================================
class UnlinkedResultsWindow(QMainWindow):
    """
    Second window that shows the results of the tabs while the main window shows the code.

    The main window moves the result table of each tab here when the user unlinks the
    results (``window_methods.unlinkResults``) and moves them back when the user links
    them again (``window_methods.relinkResults``). The tables are the same objects:
    queries, filters and the session keep working on them.

    The window has a copy of the tab bar of the main window: choosing a tab in either
    window chooses it in both. A tab without results (the ecosystem tab) shows a
    message. The expand button of the main window, and the collapse, expand, unlink and
    close buttons of this window link the results again. The other buttons of its title
    bar are those of the main window and call its functions (LUCK-117).

    It is a child of the central widget of the main window, with the ``Window`` flag:
    the theme of the main window applies to it, and the functions of the main window
    that go through the result tables of the central widget (fonts, profiles) still
    find the tables that are here.

    The resize helpers of the main window (``window_methods``) are bound to this class
    in ``MainWindow.py``.

    Attributes:
        mainWindow (MainWindow): The main window.
        tabBar (QTabBar): Copy of the tab bar of the main window.
        stack (QStackedWidget): The result tables, and the page with the message.
        lbl_message (QLabel): Message for a tab without results.
        lbl_rowsCols (QLabel): Rows and columns of the results, as in the main window.
        bt_collapse (TitleWindowButton): The collapse button (``fm_title.bt_panelize``); links the results again.
    """

    #Space around the content where the window can be resized (getResizingEdge uses 5 px)
    #Buttons of the title bar (LUCK-117): those whose state comes from the main window,
    ##those that link the results again, and the shortcut of each one
    stateButtonNames = ('bt_downloads', 'bt_baseSetter', 'bt_light', 'bt_dark', 'bt_export')
    relinkButtonNames = ('bt_panelize', 'bt_expand', 'bt_unlink')
    buttonShortcuts = {'bt_downloads': 'downloads', 'bt_baseSetter': 'styler', 'bt_light': 'lighter',
                       'bt_dark': 'darker', 'bt_export': 'export', 'bt_panelize': 'panelize',
                       'bt_expand': 'expand', 'bt_unlink': 'unlink'}
    resizeMargin = 5

    def __init__(self, mainWindow):
        """
        Builds the empty window; the main window moves the result tables into it.

        Args:
            mainWindow (MainWindow): The main window.
        """
        super().__init__(mainWindow.centralWidget())
        self.mainWindow = mainWindow
        #A window of its own, although it is a child of the central widget
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        #Attributes that MyTitleBar reads from its window
        self.i18nNes = mainWindow.i18nNes
        self.cfg_shortcut = mainWindow.cfg_shortcut
        self.paths = mainWindow.paths
        #Attributes of the resize helpers of window_methods
        self.draggable = False
        self.dragPosition = None
        self.onResizing = False
        self.resizing_edge = None
        self.parentWindow = self
        self.setWindowIcon(mainWindow.icon)
        self.setWindowTitle(f"{mainWindow.windowTitle()} - {self.i18nNes('tab-result', 'unlinked', 'title')}")

        #Content: the same frame name as the main window, so the theme styles it alike
        frame = QFrame(self)
        frame.setObjectName('fm_principal')
        frame.setMouseTracking(True)
        frame.mouseMoveEvent = self.mouseMoveEvent_fmPrincipal
        layout = QVBoxLayout(frame)
        margin = self.resizeMargin
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(4)
        self.setCentralWidget(frame)

        #Title bar of LUCK with the buttons of the main window, without menus (LUCK-117);
        ##the window can be maximized
        self.fm_title = MyTitleBar(self, menus=False, buttons=True)
        self.fm_title.setObjectName('fm_title')
        self.fm_title.bt_file.hide()
        self.fm_title.bt_maximize.setEnabled(True)
        #Collapse, expand and unlink link the results again: the three are shown
        self.bt_collapse = self.fm_title.bt_panelize
        for name in self.relinkButtonNames:
            getattr(self.fm_title, name).show()
        #The same shortcuts as in the main window, for when this window is active
        for name, shortcut in self.buttonShortcuts.items():
            getattr(self.fm_title, name).setShortcut(self.cfg_shortcut.getNested('buttons', shortcut))
        #A button of either window changes the state of the main one: this one copies it
        for name in self.stateButtonNames:
            getattr(mainWindow.fm_title, name).clicked.connect(self.syncTitleButtons)
        self.syncTitleButtons()
        layout.addWidget(self.fm_title)

        #Copy of the tab bar of the main window
        self.tabBar = QTabBar()
        self.tabBar.setObjectName('tb_unlinkedTabs')
        self.tabBar.setExpanding(False)
        self.tabBar.setDrawBase(False)
        self.tabBar.currentChanged.connect(self.chooseTab)
        layout.addWidget(self.tabBar)

        #Result tables, and the page with the message for a tab without results
        self.stack = QStackedWidget()
        self.lbl_message = QLabel(self.i18nNes('tab-result', 'unlinked', 'no-results'))
        self.lbl_message.setObjectName('lbl_unlinkedMessage')
        self.lbl_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_message.setWordWrap(True)
        self.stack.addWidget(self.lbl_message)
        layout.addWidget(self.stack, 1)

        #Rows and columns of the results, as in the status bar of the main window
        statusLayout = QHBoxLayout()
        statusLayout.setContentsMargins(6, 0, 6, 0)
        statusLayout.addStretch(1)
        self.lbl_rowsCols = QLabel(mainWindow.bt_rowsCols.text())
        self.lbl_rowsCols.setObjectName('lbl_unlinkedRowsCols')
        mainWindow.rowsColsChanged.connect(self.lbl_rowsCols.setText)
        statusLayout.addWidget(self.lbl_rowsCols)
        layout.addLayout(statusLayout)

        #Size and position: the size of the main window, a little below its corner
        geometry = mainWindow.geometry()
        self.resize(geometry.width(), geometry.height())
        self.move(geometry.x() + 40, geometry.y() + 40)

    def syncTitleButtons(self, *args):
        """Shows the buttons as in the main window: visible or not, icon, tooltip and base setter."""
        for name in self.stateButtonNames:
            source = getattr(self.mainWindow.fm_title, name)
            button = getattr(self.fm_title, name)
            button.setHidden(source.isHidden())
            button.setIcon(source.icon())
            button.setToolTip(source.toolTip())
        self.fm_title.bt_baseSetter.setProperty('baseSetter', self.mainWindow.fm_title.bt_baseSetter.property('baseSetter'))

    #Functions of the buttons of the title bar: those of the main window (LUCK-117)
    #------------------------------------------------------------------------------
    def openDownloadsFolder(self, *args):
        self.mainWindow.openDownloadsFolder()

    def baseSetter(self, *args):
        self.mainWindow.baseSetter(None)
        self.syncTitleButtons()

    def lightenFrame(self, *args):
        self.mainWindow.lightenFrame(None)
        self.syncTitleButtons()

    def darkenFrame(self, *args):
        self.mainWindow.darkenFrame(None)
        self.syncTitleButtons()

    def copyResultsToWindow(self, *args):
        return self.mainWindow.copyResultsToWindow()

    def panelizeFrame(self, *args):
        self.mainWindow.relinkResults()

    def expandFrame(self, *args):
        self.mainWindow.relinkResults()

    def unlinkResults(self, *args):
        self.mainWindow.relinkResults()

    def holdResult(self, result):
        """Takes a result table of the main window (it leaves its splitter)."""
        if self.stack.indexOf(result) == -1:
            self.stack.addWidget(result)

    def releaseResult(self, result):
        """Gives a result table back; the main window puts it in its splitter."""
        if self.stack.indexOf(result) != -1:
            self.stack.removeWidget(result)

    def syncTabs(self, *args):
        """Copies the tabs of the main window and shows the results of its current tab."""
        tabWidget = self.mainWindow.tabWidget
        self.tabBar.blockSignals(True)
        try:
            while self.tabBar.count() > tabWidget.count():
                self.tabBar.removeTab(self.tabBar.count() - 1)
            for index in range(tabWidget.count()):
                if index >= self.tabBar.count():
                    self.tabBar.addTab('')
                self.tabBar.setTabText(index, tabWidget.tabText(index))
                self.tabBar.setTabToolTip(index, tabWidget.tabToolTip(index))
            self.tabBar.setCurrentIndex(tabWidget.currentIndex())
        finally:
            self.tabBar.blockSignals(False)

        #Results of the current tab, or the message
        page = tabWidget.currentWidget()
        tabData = self.mainWindow.tabInfo.get(page.objectName()) if page is not None else None
        result = tabData.get('result') if tabData else None
        if result is not None and self.stack.indexOf(result) != -1:
            self.stack.setCurrentWidget(result)
        else:
            self.stack.setCurrentWidget(self.lbl_message)

    def chooseTab(self, index, *args):
        """A tab chosen here is chosen in the main window, which syncs this window back."""
        if 0 <= index < self.mainWindow.tabWidget.count():
            self.mainWindow.tabWidget.setCurrentIndex(index)

    def closeEvent(self, event, *args):
        """Closing the window links the results again, before the window is destroyed."""
        if self.mainWindow.unlinkedWindow is self:
            self.mainWindow.relinkResults()
        super().closeEvent(event)

    def mouseReleaseEvent(self, event, *args):
        """Ends a resize. The geometry of the main window in the session is not changed."""
        self.draggable = False
        self.onResizing = False
        super().mouseReleaseEvent(event)
