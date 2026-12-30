# SPDX-License-Identifier: GPL-3.0-or-later
"""
The second window that shows the results of the tabs while the main window shows the
code.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QMainWindow, QStackedWidget, QTabBar

from MyPackages.MyTitleBar import MyTitleBar, usesSystemWindowMoves
from MyPackages.WindowFrame import WindowFrame
from MyPackages.utils.screen_placement import keepInsideScreen, secondWindowGeometry
from MyPackages.utils.window_frames import buildWindowFrames

#==============================================================================
### Creating UnlinkedResultsWindow (results of the tabs in a second window)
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
    message. The collapse button of either window and the close button of this one link the
    results again. The other buttons of its title
    bar are those of the main window and call its functions.

    It is a child of the central widget of the main window, with the ``Window`` flag:
    the theme of the main window applies to it, and the functions of the main window
    that go through the result tables of the central widget (fonts, profiles) still
    find the tables that are here.

    Its edges and corners resize it (``WindowEdges``, or Windows with the native frame of
    ``WindowFrame``); the geometry of the main window in the session is not changed.

    Attributes:
        mainWindow (MainWindow): The main window.
        tabBar (QTabBar): Copy of the tab bar of the main window.
        stack (QStackedWidget): The result tables, and the page with the message.
        lbl_message (QLabel): Message for a tab without results.
        lbl_rowsCols (QLabel): Rows and columns of the results, as in the main window.
        bt_collapse (TitleWindowButton): The collapse button (``fm_title.bt_panelize``); links the results again.
        windowFrame (WindowFrame): The frame of LUCK: window flags, edges and title bar.
        windowEdges (WindowEdges | None): Resize cursor and resize from the edges and corners
            (None on Windows, whose native frame resizes the window).
    """

    #Buttons of the title bar: those whose state comes from the main window,
    ##those not shown here, and the shortcut of each one
    stateButtonNames = ('bt_downloads', 'bt_baseSetter', 'bt_light', 'bt_dark', 'bt_export')
    hiddenButtonNames = ('bt_expand', 'bt_unlink')
    buttonShortcuts = {'bt_downloads': 'downloads', 'bt_baseSetter': 'styler', 'bt_light': 'lighter',
                       'bt_dark': 'darker', 'bt_export': 'export', 'bt_panelize': 'panelize'}

    def __init__(self, mainWindow):
        """
        Builds the empty window; the main window moves the result tables into it.

        Args:
            mainWindow (MainWindow): The main window.
        """
        super().__init__(mainWindow.centralWidget())
        self.mainWindow = mainWindow
        #A window of its own, although it is a child of the central widget: the frame of LUCK
        ##(flags and edges); the edges and corners resize the window
        self.windowFrame = WindowFrame(self)
        self.windowEdges = self.windowFrame.edges
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        #Texts, shortcuts and folders of the application, used by this window
        self.i18nNes = mainWindow.i18nNes
        self.cfg_shortcut = mainWindow.cfg_shortcut
        self.paths = mainWindow.paths
        self.parentWindow = self
        self.setWindowIcon(mainWindow.icon)
        self.setWindowTitle(f"{mainWindow.windowTitle()} - {self.i18nNes('tab-result', 'unlinked', 'title')}")

        #Title bar of LUCK with the buttons of the main window, without menus;
        ##the window can be maximized
        self.fm_title = MyTitleBar(mainWindow.appContext, self, menus=False, buttons=True)
        self.fm_title.bt_file.hide()
        self.windowFrame.attachTitleBar(self.fm_title)
        #Its buttons answer with the functions of this window, which use the main one
        self.fm_title.downloadsRequested.connect(self.openDownloadsFolder)
        self.fm_title.baseSetterRequested.connect(self.baseSetter)
        self.fm_title.lighterRequested.connect(self.lightenFrame)
        self.fm_title.darkerRequested.connect(self.darkenFrame)
        self.fm_title.exportRequested.connect(self.copyResultsToWindow)
        self.fm_title.panelizeRequested.connect(self.panelizeFrame)
        self.fm_title.bt_maximize.setEnabled(True)
        #Only the collapse button links the results again
        self.bt_collapse = self.fm_title.bt_panelize
        self.bt_collapse.show()
        for name in self.hiddenButtonNames:
            getattr(self.fm_title, name).hide()
        #The same shortcuts as in the main window, for when this window is active
        for name, shortcut in self.buttonShortcuts.items():
            getattr(self.fm_title, name).setShortcut(self.cfg_shortcut.getNested('buttons', shortcut))
        #A button of either window changes the state of the main one: this one copies it
        for name in self.stateButtonNames:
            getattr(mainWindow.fm_title, name).clicked.connect(self.syncTitleButtons)
        self.syncTitleButtons()
        #The frames of the main window, with its status bar, so that the theme styles
        ##them alike
        layout, statusLayout = buildWindowFrames(self, self.fm_title, statusBar=True)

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
        statusLayout.addStretch(1)
        self.lbl_rowsCols = QLabel(mainWindow.bt_rowsCols.text())
        self.lbl_rowsCols.setObjectName('lbl_unlinkedRowsCols')
        mainWindow.rowsColsChanged.connect(self.lbl_rowsCols.setText)
        statusLayout.addWidget(self.lbl_rowsCols)

        #Size and position: a little below the corner of the main window, made smaller where
        ##it would leave the free area of the screen, so that the main window stays visible; on
        ##Wayland, where the compositor places the window, smaller on every side
        screen = mainWindow.screen()
        keepInsideScreen(self, secondWindowGeometry(mainWindow.geometry(), screen.availableGeometry(),
                                                    usesSystemWindowMoves()), screen)

    def syncTitleButtons(self, *args):
        """Shows the buttons as in the main window: visible or not, icon, tooltip and base setter."""
        for name in self.stateButtonNames:
            source = getattr(self.mainWindow.fm_title, name)
            button = getattr(self.fm_title, name)
            button.setHidden(source.isHidden())
            button.setIcon(source.icon())
            button.setToolTip(source.toolTip())
        self.fm_title.bt_baseSetter.setProperty('baseSetter', self.mainWindow.fm_title.bt_baseSetter.property('baseSetter'))

    #Functions of the buttons of the title bar: those of the main window
    #------------------------------------------------------------------------------
    def openDownloadsFolder(self, *args):
        """Opens the downloads folder, as the button of the main window does."""
        self.mainWindow.openDownloadsFolder()

    def baseSetter(self, *args):
        """
        Switches the results between styled and basic mode, as the button of the main window does,
        and shows the buttons of this window as those of the main window.
        """
        self.mainWindow.baseSetter(None)
        self.syncTitleButtons()

    def lightenFrame(self, *args):
        """
        Highlights the results with the light profile, as the button of the main window does, and
        shows the buttons of this window as those of the main window.
        """
        self.mainWindow.lightenFrame(None)
        self.syncTitleButtons()

    def darkenFrame(self, *args):
        """
        Shows the results with the profile of the session again, as the button of the main window
        does, and shows the buttons of this window as those of the main window.
        """
        self.mainWindow.darkenFrame(None)
        self.syncTitleButtons()

    def copyResultsToWindow(self, *args):
        """
        Copies the results of the current tab to an independent window, as the button of the main
        window does.

        Returns:
            What ``copyResultsToWindow`` of the main window returns.
        """
        return self.mainWindow.copyResultsToWindow()

    def panelizeFrame(self, *args):
        """
        In this window it shows the results next to their code again: it links them back to the main window (``relinkResults``).
        """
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
