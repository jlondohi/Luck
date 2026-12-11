"""A window with a copy of the results of a tab, kept when other queries run."""
from datetime import datetime

import polars as pl
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLineEdit, QMainWindow

from MyPackages.MyResultTable import MyResultTable
from MyPackages.MyTitleBar import MyTitleBar, TitleWindowButton
from MyPackages.utils.window_frames import buildWindowFrames

#==============================================================================
### Creating ResultCopyWindow (independent copy of a result, LUCK-111)
#==============================================================================
class ResultCopyWindow(QMainWindow):
    """
    Independent window with a copy of the results of a tab, kept when other queries run.

    It has the title bar of LUCK (without menus), a one-line note that the user writes
    to remember what the results are (also used as the window title), and a result
    table with the usual features (sort, filter, copy, cell content). The copy is a
    Polars DataFrame, which is never changed by later queries.

    The resize helpers of the main window (``window_methods``: ``mousePressEvent``,
    ``getResizingEdge``, ``changeSizeWindow``, ``leaveEvent`` and
    ``mouseMoveEvent_fmPrincipal``) are bound to this class in ``MainWindow.py``.

    Attributes:
        parent (MainWindow): The main window, which gives settings, styles and texts.
        data (pl.DataFrame): The copied results.
        baseTitle (str): Window title used while the note is empty.
        fm_title (MyTitleBar): Title bar.
        qle_note (QLineEdit): The note of the user.
        bt_pin (TitleWindowButton): Keeps the copy above the windows of LUCK (LUCK-115).
        result (MyResultTable): Table with the copied results.
    """

    def __init__(self, parent, data: pl.DataFrame, rType: str, sourceName: str):
        """
        Builds the window with a copy of `data`.

        Args:
            parent (MainWindow): The main window.
            data (pl.DataFrame): Results shown in the tab, as they are shown.
            rType (str): Type of the results ('result' or 'base').
            sourceName (str): Name of the tab the results come from.
        """
        super().__init__()
        self.parent = parent
        #Attributes that MyTitleBar reads from its window
        self.i18nNes = parent.i18nNes
        self.cfg_shortcut = parent.cfg_shortcut
        self.paths = parent.paths
        #Attributes of the resize helpers of window_methods
        self.draggable = False
        self.dragPosition = None
        self.onResizing = False
        self.resizing_edge = None
        self.parentWindow = self.window()

        #The copy is destroyed with its table when the window closes
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setWindowIcon(parent.icon)
        self.data = data.clone()
        self.baseTitle = (f"{self.i18nNes('tab-result', 'copy-window', 'title')} - {sourceName} "
                          f"({datetime.now().strftime('%H:%M')})")
        self.setWindowTitle(self.baseTitle)

        #Title bar of LUCK, without menus; the copy can be maximized
        self.fm_title = MyTitleBar(self, menus=False)
        self.fm_title.bt_file.hide()
        self.fm_title.bt_maximize.setEnabled(True)
        #Pin button, before the window buttons (LUCK-115)
        self.bt_pin = TitleWindowButton('', str(self.paths.iconsDir / 'pin.png'))
        self.bt_pin.setObjectName('bt_pinCopy')
        self.bt_pin.setCheckable(True)
        self.bt_pin.toggled.connect(self.pinOverLuck)
        self.bt_pin.setToolTip(self.i18nNes('tab-result', 'copy-window', 'pin'))
        titleLayout = self.fm_title.layout
        titleLayout.insertWidget(titleLayout.indexOf(self.fm_title.bt_minimize) - 1, self.bt_pin)
        #The frames of the main window, so that the theme styles them alike (LUCK-114)
        layout, _ = buildWindowFrames(self, self.fm_title)

        #Note of the user
        self.qle_note = QLineEdit()
        self.qle_note.setObjectName('qle_resultNote')
        self.qle_note.setPlaceholderText(self.i18nNes('tab-result', 'copy-window', 'note'))
        self.qle_note.setClearButtonEnabled(True)
        self.qle_note.textChanged.connect(self.updateTitle)
        layout.addWidget(self.qle_note)

        #Result table, with the features of the tabs
        self.result = MyResultTable(parent)
        self.result.setStyleSheet(parent.dict_styledSheets['MyResultTable'])
        font = parent.cfg_session.index.get('prede_font')
        self.result.setFont(QFont(font['result-font'], font['result-size']))
        layout.addWidget(self.result)
        self.result.loadData(self.data, rType, drop_bkp=True)

        #Size and position: two thirds of the main window, a little below its corner
        geometry = parent.geometry()
        self.resize(max(600, geometry.width() * 2 // 3), max(400, geometry.height() * 2 // 3))
        self.move(geometry.x() + 40, geometry.y() + 40)

    def pinOverLuck(self, pinned, *args):
        """
        Keeps the copy above the windows of LUCK while it is pinned (LUCK-115).

        Pinned, the copy is a window child of its pin owner (``pinOwner``: the main
        window, or the window of the unlinked results), which becomes its owner (transient
        parent): the system keeps an owned window above its owner, but not above the
        windows of other applications, as ``WindowStaysOnTopHint`` would. Unpinned, it is
        a window without owner again.

        The owner of a shown window cannot be changed in place: Windows applies the
        transient parent of a window only when it is shown, so the first version changed
        nothing. Changing the parent creates the native window again with its owner; the
        geometry is kept.

        Args:
            pinned (bool): Whether the button is pinned.
        """
        self.bt_pin.setToolTip(self.i18nNes('tab-result', 'copy-window', 'unpin' if pinned else 'pin'))
        self.followPinOwner(activate=True)

    def pinOwner(self):
        """
        Window that owns the copy while it is pinned, or None when it is not pinned.

        With the results unlinked (LUCK-112) it is the window of the results, where the
        user compares the values; otherwise the main window.
        """
        if not self.bt_pin.isChecked():
            return None
        unlinkedWindow = self.parent.unlinkedWindow
        return unlinkedWindow if unlinkedWindow is not None else self.parent

    def followPinOwner(self, activate=False, *args):
        """
        Makes the copy a window child of its pin owner, or a window without parent.

        Called when the copy is pinned or unpinned, and when the results are unlinked or
        linked again. Changing the parent creates the native window again with its new
        owner; the geometry is kept. Nothing changes if the owner is already the parent.

        Args:
            activate (bool, optional): Whether to activate the copy. Defaults to False.
        """
        owner = self.pinOwner()
        if self.parentWidget() is owner:
            return None
        geometry = self.geometry()
        wasVisible = self.isVisible()
        self.setParent(owner, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setGeometry(geometry)
        if wasVisible:
            self.show()
            self.raise_()
            if activate:
                self.activateWindow()

    def fitToResults(self, *args):
        """
        Makes the window smaller when the results need less space than it has (LUCK-120).

        Each dimension is reduced to what the table needs, plus the title bar, the note and
        the margins; a dimension where the results need more space keeps its size, and
        its scroll bar is counted in the other one. The window is never smaller than its
        minimum size (the buttons of the title bar). Called once the window is shown,
        when its layout has placed the table.
        """
        table = self.result
        frame = 2 * table.frameWidth()
        verticalHeader = table.verticalHeader()
        horizontalHeader = table.horizontalHeader()
        rowHeaderWidth = verticalHeader.width() if not verticalHeader.isHidden() else 0
        columnHeaderHeight = horizontalHeader.height() if not horizontalHeader.isHidden() else 0
        contentWidth = rowHeaderWidth + horizontalHeader.length() + frame
        contentHeight = columnHeaderHeight + verticalHeader.length() + frame
        #Space of the window that is not the table
        chromeWidth = self.width() - table.width()
        chromeHeight = self.height() - table.height()
        #A dimension where the results do not fit shows a scroll bar in the other one
        if contentWidth + chromeWidth > self.width():
            contentHeight += table.horizontalScrollBar().sizeHint().height()
        if contentHeight + chromeHeight > self.height():
            contentWidth += table.verticalScrollBar().sizeHint().width()
        minimum = self.minimumSizeHint()
        width = max(minimum.width(), min(self.width(), contentWidth + chromeWidth))
        height = max(minimum.height(), min(self.height(), contentHeight + chromeHeight))
        self.resize(width, height)

    def updateTitle(self, text, *args):
        """Uses the note as the window title; the default title while it is empty."""
        note = text.strip()
        self.setWindowTitle(note if note else self.baseTitle)

    def mouseReleaseEvent(self, event, *args):
        """Ends a resize. The geometry of the main window in the session is not changed."""
        self.draggable = False
        self.onResizing = False
        super().mouseReleaseEvent(event)
