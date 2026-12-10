from datetime import datetime

import polars as pl
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QHBoxLayout, QLineEdit, QMainWindow, QPushButton

from MyPackages.MyResultTable import MyResultTable
from MyPackages.MyTitleBar import MyTitleBar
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
        bt_pin (QPushButton): Keeps the copy above the windows of LUCK (LUCK-115).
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
        #The frames of the main window, so that the theme styles them alike (LUCK-114)
        layout, _ = buildWindowFrames(self, self.fm_title)

        #Note of the user
        self.qle_note = QLineEdit()
        self.qle_note.setObjectName('qle_resultNote')
        self.qle_note.setPlaceholderText(self.i18nNes('tab-result', 'copy-window', 'note'))
        self.qle_note.setClearButtonEnabled(True)
        self.qle_note.textChanged.connect(self.updateTitle)
        #Pin button, at the right end of the line of the note (LUCK-115)
        self.bt_pin = QPushButton('')
        self.bt_pin.setObjectName('bt_pinCopy')
        self.bt_pin.setIcon(QIcon(str(self.paths.iconsDir / 'pin.png')))
        self.bt_pin.setIconSize(QSize(22, 22))
        self.bt_pin.setCheckable(True)
        self.bt_pin.toggled.connect(self.pinOverLuck)
        self.bt_pin.setToolTip(self.i18nNes('tab-result', 'copy-window', 'pin'))
        noteLayout = QHBoxLayout()
        noteLayout.setContentsMargins(0, 0, 0, 0)
        noteLayout.addWidget(self.qle_note, 1)
        noteLayout.addWidget(self.bt_pin)
        layout.addLayout(noteLayout)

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

        The main window becomes the owner of the copy (its transient parent): the system
        keeps an owned window above its owner, but not above the windows of other
        applications, as ``WindowStaysOnTopHint`` would. Unpinned, it has no owner again.

        Args:
            pinned (bool): Whether the button is pinned.
        """
        #The native window must exist to change its owner
        self.winId()
        owner = self.parent.windowHandle() if pinned else None
        self.windowHandle().setTransientParent(owner)
        self.bt_pin.setToolTip(self.i18nNes('tab-result', 'copy-window', 'unpin' if pinned else 'pin'))
        if pinned:
            self.raise_()

    def updateTitle(self, text, *args):
        """Uses the note as the window title; the default title while it is empty."""
        note = text.strip()
        self.setWindowTitle(note if note else self.baseTitle)

    def mouseReleaseEvent(self, event, *args):
        """Ends a resize. The geometry of the main window in the session is not changed."""
        self.draggable = False
        self.onResizing = False
        super().mouseReleaseEvent(event)
