"""
The title bar of the frameless windows of LUCK: menu buttons, window buttons, and moving
the window, done by the system on Wayland. The edges resize the window (``WindowEdges``).
"""
import ctypes
from functools import partial
from pathlib import Path
from PyQt6.QtWidgets import (QFrame, QHBoxLayout
    , QPushButton, QSpacerItem, QSizePolicy, QLabel)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import (QGuiApplication, QIcon
    , QPixmap)

#==================================================================
### Moving frameless windows through the system
#==================================================================
#On Wayland an application cannot place its windows: move() is ignored and setGeometry()
##can only change the size. The compositor moves the window when it is asked to. On
##Windows and X11 the windows keep being moved by LUCK itself.
def usesSystemWindowMoves() -> bool:
    """Return True when the windows must be moved by the system (Wayland)."""
    return QGuiApplication.platformName().startswith('wayland')

def startSystemMove(widget) -> bool:
    """
    Ask the system to move the window of `widget` with the mouse.

    Args:
        widget (QWidget): Any widget of the window to move.

    Returns:
        bool: True if the system moves the window; False if LUCK must move it.
    """
    handle = widget.window().windowHandle()
    return usesSystemWindowMoves() and handle is not None and handle.startSystemMove()

#==================================================================
### Creating a custom QFrame class to serve as a title bar
#==================================================================
#Directed class to create custom window manipulation buttons
class TitleWindowButton(QPushButton):
    """
    Custom QPushButton for window manipulation (minimize, maximize, close, etc.).

    Attributes:
        None (inherits QPushButton attributes).

    Methods:
        __init__(self, text='', iconPath=None, parent=None): Initializes the button with optional text and icon.
    """
    def __init__(self, text='', iconPath=None, parent=None):
        """
        Initializes the window button with optional text and icon.

        Args:
            text (str, optional): Button text. Defaults to ''.
            iconPath (str, optional): Path to the icon. Defaults to None.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(text, parent)
        self.setMinimumSize(30, 30)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        self.adjustSize()
        self.setIconSize(QSize(25, 25))

        if iconPath:
            self.setIcon(QIcon(iconPath))

#Directed class to create custom menu buttons
class TitleMenuButton(QPushButton):
    """
    Custom QPushButton for menu actions in the title bar.

    Attributes:
        None (inherits QPushButton attributes).

    Methods:
        __init__(self, text='', iconPath=None, parent=None): Initializes the button with optional text and icon.
    """
    def __init__(self, text='', iconPath=None, parent=None):
        """
        Initializes the menu button with optional text and icon.

        Args:
            text (str, optional): Button text. Defaults to ''.
            iconPath (str, optional): Path to the icon. Defaults to None.
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(text, parent)
        self.setMinimumSize(30, 30)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        self.adjustSize()
        self.setIconSize(QSize(25, 25))

        if iconPath:
            self.setIcon(QIcon(iconPath))

#Directed class to create separator bars
class Bar(QLabel):
    """
    Custom QLabel used as a separator bar in the title bar.

    Attributes:
        None (inherits QLabel attributes).

    Methods:
        __init__(self, parent=None): Initializes the separator bar.
    """
    def __init__(self, parent=None):
        """
        Initializes the separator bar with a fixed size and icon.

        Args:
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(parent)
        self.setMaximumSize(20, 30)
        self.setScaledContents(True)
        self.setPixmap(QPixmap(str(parent.context.paths.iconsDir / 'divider.png')))

#Directed class to create the title bar
class MyTitleBar(QFrame):
    """
    Custom QFrame that serves as a window title bar with custom buttons and menu actions.

    It takes the texts, the shortcuts and the folders of the application from an
    ``AppContext``, and acts only on its own window (``parentWindow``): moving, minimizing,
    maximizing and closing it. The buttons of the main window emit signals, which the window
    that has them connects to its functions; the bar calls no function of a window by name.

    Signals:
        The signals downloadsRequested, baseSetterRequested, lighterRequested, darkerRequested,
        exportRequested, panelizeRequested, expandRequested and unlinkRequested (bool) are
        emitted when the button of the same name (bt_downloads, bt_baseSetter, bt_light,
        bt_dark, bt_export, bt_panelize, bt_expand, bt_unlink) is clicked, with its checked state.

    Attributes:
        context (AppContext): The services of the application (i18nNes, cfg_shortcut, paths).
        i18nNes (callable): Internationalization function.
        shc (callable): Shortcut configuration getter.
        parentWindow (QWidget): Reference to the parent window.
        dragPosition (QPoint or None): Position for window dragging.
        gui (QGuiApplication): Reference to the application instance.
        layout (QHBoxLayout): Layout for the title bar.
        lbl_title (QLabel): LUCK icon, at the center of the title bar (not in the layout).
        bt_file, bt_edit, bt_select, bt_view, bt_go, bt_sql, bt_ai, bt_help (TitleMenuButton): Menu buttons.
        bt_downloads, bt_baseSetter, bt_light, bt_dark, bt_panelize, bt_expand, bt_minimize, bt_normalize, bt_maximize, bt_close (TitleWindowButton): Window control buttons.

    Methods:
        __init__(self, context, parent=None, menus=True, buttons=None): Initializes the title bar and its buttons.
        mousePressEvent(self, event): Handles mouse press events for dragging or showing the system menu.
        showSystemMenu(self, pos): Shows the Windows system menu at the given position.
        mouseDoubleClickEvent(self, event): Handles double-click events for maximizing/restoring the window.
        mouseMoveEvent(self, event): Handles mouse movement for dragging the window.
        updateMaximizeRestoreButtons(self, *args): Updates the visibility of maximize/restore buttons.
        minimizeWindow(self, *args): Minimizes the window.
        restoreWindow(self, *args): Restores the window from maximized state.
        maximizeWindow(self, *args): Maximizes the window.
        creatingBottons(self, menus, *args): Creates and arranges the title bar buttons and menus.
    """
    #Signals of the buttons of the main window, with the checked state of the click
    downloadsRequested  = pyqtSignal(bool)
    baseSetterRequested = pyqtSignal(bool)
    lighterRequested    = pyqtSignal(bool)
    darkerRequested     = pyqtSignal(bool)
    exportRequested     = pyqtSignal(bool)
    panelizeRequested   = pyqtSignal(bool)
    expandRequested     = pyqtSignal(bool)
    unlinkRequested     = pyqtSignal(bool)

    def __init__(self, context, parent=None, menus=True, buttons=None):
        """
        Initializes the custom title bar, sets up buttons, menus, and window flags.

        Args:
            context (AppContext): The texts, shortcuts and folders of the application.
            parent (QWidget, optional): The window of the bar. Defaults to None.
            menus (bool, optional): Whether to include menu buttons. Defaults to True.
            buttons (bool, optional): Whether to include the buttons of the main window (downloads,
                base setter, light and dark, export, collapse and expand, unlink). Defaults to
                `menus`; the window of the unlinked results has them without the menus.
        """
        super().__init__(parent)
        self.context = context
        self.i18nNes = context.i18nNes
        self.shc = context.cfg_shortcut.getNested
        self.parentWindow = self.window()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setMouseTracking(True)
        self.setFixedHeight(30)
        self.creatingBottons(menus, menus if buttons is None else buttons)
        self.dragPosition = None
        self.gui = QGuiApplication.instance()
        #Restoring windows (default)
        self.updateMaximizeRestoreButtons()   
        
    #Function to capture the mouse click
    def mousePressEvent(self, event):
        """
        Handles mouse press events for dragging the window or showing the system menu.

        Args:
            event (QMouseEvent): The mouse press event.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragPosition = event.globalPosition().toPoint() - self.parentWindow.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            #Showing the Windows system menu
            self.showSystemMenu(event.globalPosition().toPoint())
            event.accept()
        else:
            super().mousePressEvent(event)
    
    def showSystemMenu(self, pos):
        """
        Shows the Windows system menu at the given position.

        Args:
            pos (QPoint): The position to show the system menu.
        """
        #It only works in Windows
        if hasattr(ctypes, 'windll'):
            hwnd = int(self.parentWindow.winId())
            # 0x313 is the command to show the system menu
            ctypes.windll.user32.PostMessageW(hwnd, 0x313, 0, (pos.y() << 16) | pos.x())

    #Function to capture the double mouse click
    def mouseDoubleClickEvent(self, event):
        """
        Handles double-click events to maximize or restore the window.

        Args:
            event (QMouseEvent): The mouse double-click event.
        """
        if event.button() == Qt.MouseButton.LeftButton and event.modifiers() == Qt.KeyboardModifier.NoModifier:
            #We check if the window is maximized
            if self.parentWindow.isMaximized():
                self.restoreWindow()
            else:
                self.maximizeWindow()
        else:
            super().mouseDoubleClickEvent(event)

    #Function to move or stop when the window is moved
    def mouseMoveEvent(self, event):
        """
        Handles mouse movement for dragging the window.

        Args:
            event (QMouseEvent): The mouse move event.
        """
        if event.buttons() == Qt.MouseButton.LeftButton:
            if self.parentWindow.isMaximized():
                #Restoring the window to its normal size
                self.parentWindow.showNormal()
                return

            if self.dragPosition:
                #On Wayland the system moves the window until the button is released
                if startSystemMove(self):
                    self.dragPosition = None
                else:
                    self.parentWindow.move(event.globalPosition().toPoint() - self.dragPosition)
                event.accept()

    #Size of the LUCK icon of the title bar
    titleIconSize = 30

    def centerTitleIcon(self, *args):
        """
        Places the LUCK icon at the center of the title bar, that is, of the window.

        In the layout, between two equal spacers, the icon was centered between the last
        menu and the first button, which have different widths on each side. The center
        depends only on the width of the bar, so it is placed again when the bar is
        resized. The icon is hidden while it would cover a button of the bar (a very
        narrow window).
        """
        size = min(self.titleIconSize, self.height())
        self.lbl_title.setFixedSize(size, size)
        self.lbl_title.move((self.width() - size) // 2, (self.height() - size) // 2)
        iconArea = self.lbl_title.geometry()
        covers = any(child.isVisible() and child.geometry().intersects(iconArea)
                     for child in self.findChildren(QPushButton, options=Qt.FindChildOption.FindDirectChildrenOnly))
        self.lbl_title.setHidden(covers)
        self.lbl_title.raise_()

    def resizeEvent(self, event):
        """Keeps the LUCK icon at the center when the title bar changes its size."""
        super().resizeEvent(event)
        self.centerTitleIcon()

    #Function to handle the bar buttons
    def updateMaximizeRestoreButtons(self, *args):
        """
        Updates the visibility of maximize and restore buttons based on window state.

        Args:
            *args: Additional arguments (unused).
        """
        if self.parentWindow.isMaximized():
            self.bt_normalize.show()
            self.bt_maximize.hide()
        else:
            self.bt_normalize.hide()
            self.bt_maximize.show()     
    
    #Function that minimizes the window
    def minimizeWindow(self, *args):
        """
        Minimizes the parent window.

        Args:
            *args: Additional arguments (unused).
        """
        self.parentWindow.showMinimized()
    
    #Function to restore the window (from maximized to normal size)
    def restoreWindow(self, *args):
        """
        Restores the parent window from maximized to normal size.

        Args:
            *args: Additional arguments (unused).
        """
        self.parentWindow.showNormal()
        self.updateMaximizeRestoreButtons()
    
    # #Function that maximazes the window   
    def maximizeWindow(self, *args):
        """
        Maximizes the parent window.

        Args:
            *args: Additional arguments (unused).
        """
        self.parentWindow.showMaximized()
        self.updateMaximizeRestoreButtons()
    
    #Function to create taskbar menus and buttons
    def creatingBottons(self, menus, buttons=None, *args):
        """
        Creates and arranges the title bar buttons and menus.

        Args:
            menus (bool): Whether to include menu buttons.
            buttons (bool, optional): Whether to include the buttons of the main window. Defaults to `menus`.
            *args: Additional arguments (unused).
        """
        _ResourcesPath = self.context.paths.iconsDir
        if buttons is None:
            buttons = menus
        
        #Creating the layout
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(10,0,10,0)
        self.layout.setSpacing(1)

        #Spacers
        spacer1 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        spacer2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        
        #Labels
        #The icon is not in the layout: it is placed at the center of the title bar, which is
        ##the center of the window, by centerTitleIcon
        self.lbl_title = QLabel(self)
        self.lbl_title.setFixedSize(self.titleIconSize, self.titleIconSize)
        self.lbl_title.setScaledContents(True)
        self.lbl_title.setPixmap(QPixmap(str(self.context.paths.appIconsDir / 'icon.png')))
        self.lbl_title.setToolTip(self.i18nNes('tooltips', 'tb10'))

        #Creating bottons
        #----------------
        self.bt_file = TitleMenuButton(self.i18nNes('header', 'file'))
        self.layout.addWidget(self.bt_file)
        
        if menus:
            self.bt_edit = TitleMenuButton(self.i18nNes('header', 'edit'))
            self.layout.addWidget(self.bt_edit)
            self.bt_select = TitleMenuButton(self.i18nNes('header', 'select'))
            self.layout.addWidget(self.bt_select)
            self.bt_view = TitleMenuButton(self.i18nNes('header', 'view'))
            self.layout.addWidget(self.bt_view)
            self.bt_go = TitleMenuButton(self.i18nNes('header', 'go'))
            self.layout.addWidget(self.bt_go)
            self.bt_sql = TitleMenuButton(self.i18nNes('header', 'sql'))
            self.layout.addWidget(self.bt_sql)
            self.bt_ai = TitleMenuButton(self.i18nNes('header', 'ai'))
            self.bt_ai.setEnabled(False) #At some point, It'll be true.
            self.layout.addWidget(self.bt_ai)
            #Hidden until the AI features exist; the AI menu is kept
            self.bt_ai.hide()
            self.bt_help = TitleMenuButton(self.i18nNes('header', 'help'))
            self.layout.addWidget(self.bt_help)
        
        self.layout.addSpacerItem(spacer1)
        self.layout.addSpacerItem(spacer2)
  
        if buttons:
            #Button
            self.layout.addWidget(Bar(self))
            self.bt_downloads = TitleWindowButton('', str(_ResourcesPath / 'folder.png'))
            self.bt_downloads.setObjectName('bt_downloads')
            self.bt_downloads.clicked.connect(self.downloadsRequested)
            self.layout.addWidget(self.bt_downloads)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb9')
            sc = self.shc('buttons', 'downloads')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_downloads.setToolTip(tootip)
            
            self.layout.addWidget(Bar(self))
            
            #Button
            self.bt_baseSetter = TitleWindowButton('', str(_ResourcesPath / 'baseSetter.png'))
            self.bt_baseSetter.setObjectName('bt_baseSetter')
            self.bt_baseSetter.setProperty('baseSetter', False)
            self.bt_baseSetter.clicked.connect(self.baseSetterRequested)
            self.layout.addWidget(self.bt_baseSetter)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb7')
            sc = self.shc('buttons', 'styler')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_baseSetter.setToolTip(tootip)
            
            #Button
            self.bt_light = TitleWindowButton('', str(_ResourcesPath / 'light.png'))
            self.bt_light.setObjectName('bt_light')
            self.bt_light.clicked.connect(self.lighterRequested)
            self.layout.addWidget(self.bt_light)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb5')
            sc = self.shc('buttons', 'lighter')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_light.setToolTip(tootip)
            
            #Button
            self.bt_dark = TitleWindowButton('', str(_ResourcesPath / 'dark.png'))
            self.bt_dark.setObjectName('bt_dark')
            self.bt_dark.hide()
            self.bt_dark.clicked.connect(self.darkerRequested)
            self.layout.addWidget(self.bt_dark)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb6')
            sc = self.shc('buttons', 'darker')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_dark.setToolTip(tootip)
            
            #Button
            self.layout.addWidget(Bar(self))
            self.bt_export = TitleWindowButton('', str(_ResourcesPath / 'export.png'))
            self.bt_export.setObjectName('bt_export')
            self.layout.addWidget(self.bt_export)
            #Copies the results of the current tab to an independent window
            self.bt_export.clicked.connect(self.exportRequested)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb11')
            sc = self.shc('buttons', 'export')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_export.setToolTip(tootip)
            
            #Button
            self.bt_panelize = TitleWindowButton('', str(_ResourcesPath / 'panelize.png'))
            self.bt_panelize.setObjectName('bt_panelize')
            self.bt_panelize.clicked.connect(self.panelizeRequested)
            self.layout.addWidget(self.bt_panelize)
            self.bt_panelize.hide()
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb3')
            sc = self.shc('buttons', 'panelize')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_panelize.setToolTip(tootip)
            
            #Button
            self.bt_expand = TitleWindowButton('', str(_ResourcesPath / 'expand.png'))
            self.bt_expand.clicked.connect(self.expandRequested)
            self.layout.addWidget(self.bt_expand)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb4')
            sc = self.shc('buttons', 'expand')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_expand.setToolTip(tootip)

            #Button
            self.bt_unlink = TitleWindowButton('', str(_ResourcesPath / 'unlink.png'))
            self.bt_unlink.setObjectName('bt_unlink')
            self.layout.addWidget(self.bt_unlink)
            #Shows the results of the tabs in a second window
            self.bt_unlink.clicked.connect(self.unlinkRequested)
            #Tooltip
            tootip = self.i18nNes('tooltips', 'tb12')
            sc = self.shc('buttons', 'unlink')
            tootip = tootip if not sc else tootip + f' ({sc})'
            self.bt_unlink.setToolTip(tootip)
        
        self.layout.addWidget(Bar(self))
        self.bt_minimize = TitleWindowButton('', str(_ResourcesPath / 'minimize.png'))
        self.bt_minimize.setObjectName('bt_minimize')
        self.bt_minimize.setToolTip(self.i18nNes('tooltips', 'tb2'))
        self.bt_minimize.clicked.connect(self.minimizeWindow)
        self.layout.addWidget(self.bt_minimize)

        self.bt_normalize= TitleWindowButton('', str(_ResourcesPath / 'normal.png'))
        self.bt_normalize.setObjectName('bt_normalize')
        self.bt_normalize.clicked.connect(self.restoreWindow)
        self.layout.addWidget(self.bt_normalize)
        self.bt_normalize.hide()
        
        self.bt_maximize = TitleWindowButton('', str(_ResourcesPath / 'maximize.png'))
        self.bt_maximize.setObjectName('bt_maximize')
        self.bt_maximize.clicked.connect(self.maximizeWindow)
        self.layout.addWidget(self.bt_maximize)
        
        self.bt_close = TitleWindowButton('', str(_ResourcesPath / 'close.png'))
        self.bt_close.setObjectName('bt_close')
        self.bt_close.setToolTip(self.i18nNes('tooltips', 'tb1'))
        self.bt_close.clicked.connect(partial(self.parentWindow.close))
        self.layout.addWidget(self.bt_close)

        if not menus:
            self.bt_maximize.setEnabled(False)