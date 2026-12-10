from datetime import datetime

import polars as pl
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QLineEdit, QMainWindow, QVBoxLayout

from MyPackages.MyResultTable import MyResultTable
from MyPackages.MyTitleBar import MyTitleBar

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
        result (MyResultTable): Table with the copied results.
    """

    #Space around the content where the window can be resized (getResizingEdge uses 5 px)
    resizeMargin = 5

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

        #Title bar of LUCK, without menus; the copy can be maximized
        self.fm_title = MyTitleBar(self, menus=False)
        self.fm_title.setObjectName('fm_title')
        self.fm_title.bt_file.hide()
        self.fm_title.bt_maximize.setEnabled(True)
        layout.addWidget(self.fm_title)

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

    def updateTitle(self, text, *args):
        """Uses the note as the window title; the default title while it is empty."""
        note = text.strip()
        self.setWindowTitle(note if note else self.baseTitle)

    def mouseReleaseEvent(self, event, *args):
        """Ends a resize. The geometry of the main window in the session is not changed."""
        self.draggable = False
        self.onResizing = False
        super().mouseReleaseEvent(event)
