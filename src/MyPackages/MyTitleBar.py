# SPDX-License-Identifier: GPL-3.0-or-later
"""
The title bar of the frameless windows of LUCK: menu buttons, window buttons, and moving
the window, done by the system on Wayland. The edges resize the window (``WindowEdges``).
On Windows the native frame of the window (``WindowFrame``) makes the free area of the bar
the caption of the system, which moves the window, maximizes it with a double click and
opens the system menu, so the bar does not receive those clicks there.

When the window is too narrow for every menu, the menus that do not fit leave the bar
whole, from the right, and the last button of the menus (``bt_overflow``) holds them.
"""
import ctypes
from functools import partial
from pathlib import Path
from PyQt6.QtWidgets import (QFrame, QHBoxLayout
    , QPushButton, QSpacerItem, QSizePolicy, QLabel, QMenu)
from PyQt6.QtCore import QEvent, QPoint, Qt, QSize, pyqtSignal
from PyQt6.QtGui import (QAction, QGuiApplication, QIcon
    , QPixmap, QKeySequence)

from MyPackages.utils.icon_methods import iconNameProperty, refreshIcons, setNamedIcon
from MyPackages.utils.screen_placement import restoreKeepsGeometry

#The menu buttons of the title bar: the key of each menu under ``header`` (of the texts, of
##``header-keys`` and of the shortcut file) and its attribute
menuButtons = (('file', 'bt_file'), ('edit', 'bt_edit'), ('select', 'bt_select'), ('view', 'bt_view'),
               ('go', 'bt_go'), ('sql', 'bt_sql'), ('settings', 'bt_settings'), ('ai', 'bt_ai'),
               ('help', 'bt_help'))

def menuMnemonic(title: str, letter: str) -> str:
    """
    Return the text of a menu button with `letter` marked as its mnemonic (``&``, shown
    underlined by Qt): the first occurrence of the letter in `title`, without regard to case.
    A ``&`` of the title is kept as text; without the letter, the title has no mark.

    Args:
        title (str): The translated title of the menu.
        letter (str): The letter of the menu (``header-keys``).
    """
    escaped = title.replace('&', '&&')
    position = title.lower().find(letter.lower()) if letter else -1
    if position < 0:
        return escaped
    position += title[:position].count('&')
    return escaped[:position] + '&' + escaped[position:]

#Events of a button of the title bar after which the LUCK icon is placed again
buttonPlacementEvents = (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.Show)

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
            #Its name, to load it again in the look of the high contrast
            self.setProperty(iconNameProperty, Path(iconPath).stem)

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
        setNamedIcon(self, parent.context, 'divider')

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
        bt_file, bt_edit, bt_select, bt_view, bt_go, bt_sql, bt_settings, bt_ai, bt_help (TitleMenuButton): Menu buttons.
        bt_overflow (TitleMenuButton | None): The button of the menus that do not fit, shown
            only then; None without the menus.
        overflowCandidates (list): The name and the button of each menu that can go into
            ``bt_overflow``, in their order.
        overflowMenus (dict): The menu of each menu button, by its name (``setOverflowMenus``).
        overflowShortcuts (dict): An action of the bar for each menu button, which keeps its
            shortcut working while the button is hidden.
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
        setShortcutTooltip(self, button, tipKey, shortcutName): Gives a button its tooltip with its shortcut.
        applyMenuShortcuts(self): Gives each menu button its Alt shortcut and underlined letter.
        fitMenus(self): Hides the menus that do not fit, from the right, into the overflow button.
        menuPosition(self, button): Where the menu of a menu button opens.
        updateShortcutTooltips(self): Writes again the tooltips of the buttons with the current shortcuts.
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
        #The buttons follow the state of the window, also when the system maximizes or restores it
        if self.parentWindow is not self:
            self.parentWindow.installEventFilter(self)
        #The LUCK icon follows the buttons when the layout moves them without a resize of the
        ##bar: a button shown or hidden (the buttons of the main window shown again in the
        ##unlinked results window, the overflow button of the menus) moves the others
        self.iconWatchedButtons = tuple(self.findChildren(QPushButton, options=Qt.FindChildOption.FindDirectChildrenOnly))
        for button in self.iconWatchedButtons:
            button.installEventFilter(self)
        #Restoring windows (default)
        self.updateMaximizeRestoreButtons()   

    def eventFilter(self, watched, event):
        """
        Updates the maximize and restore buttons when the state of the window of the bar
        changes, whoever changed it: the bar itself, the system (Windows + Up, the snap of
        Windows) or the window manager. Places the LUCK icon again when a button of the bar
        is moved, resized or shown, so that it never covers one. The event goes on.

        Args:
            watched (QObject): The object of the event.
            event (QEvent): The event.

        Returns:
            bool: False: the event is not consumed.
        """
        if watched is self.parentWindow and event.type() == QEvent.Type.WindowStateChange:
            self.updateMaximizeRestoreButtons()
        elif event.type() in buttonPlacementEvents and watched in self.iconWatchedButtons:
            self.centerTitleIcon()
        return super().eventFilter(watched, event)
        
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
                self.restoreNormalGeometry()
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
        """Fits the menus and keeps the LUCK icon at the center when the title bar changes its size."""
        super().resizeEvent(event)
        self.fitMenus()
        self.centerTitleIcon()

    def fitMenus(self, *args):
        """
        Shows each menu button whole or not at all: when the bar is too narrow for every menu
        at its natural width, the menus that do not fit are hidden, from the right, and the
        overflow button, which holds them, is shown after the last visible one. The space of
        the menus is the width of the bar without its margins and its other visible widgets,
        as the layout sizes them (a separator is narrower than its image); the spacers can
        shrink to nothing.
        """
        if not self.overflowCandidates:
            return
        margins = self.layout.contentsMargins()
        spacing = self.layout.spacing()
        menuWidgets = {button for name, button in self.overflowCandidates}
        menuWidgets.add(self.bt_overflow)
        others = 0
        for index in range(self.layout.count()):
            item = self.layout.itemAt(index)
            widget = item.widget()
            if widget is None:
                others += spacing
            elif widget not in menuWidgets and not widget.isHidden():
                others += item.sizeHint().width() + spacing
        available = self.width() - margins.left() - margins.right() - others
        #A visible menu keeps the width of its name: the layout shrinks the spacers instead
        for button in menuWidgets:
            button.setMinimumWidth(button.sizeHint().width())
        widths = [button.sizeHint().width() + spacing for name, button in self.overflowCandidates]
        shown = len(widths)
        if sum(widths) > available:
            used = self.bt_overflow.sizeHint().width() + spacing
            shown = 0
            while shown < len(widths) and used + widths[shown] <= available:
                used += widths[shown]
                shown += 1
        for index, (name, button) in enumerate(self.overflowCandidates):
            button.setHidden(index >= shown)
        self.bt_overflow.setHidden(shown == len(widths))
        self.updateOverflowShortcuts()

    def updateOverflowShortcuts(self, *args):
        """
        Keeps the shortcut of each hidden menu working: a hidden button takes no shortcut, so
        an action of the bar has it while the button is hidden, and opens its menu.
        """
        for name, button in self.overflowCandidates:
            action = self.overflowShortcuts.get(name)
            if action is None:
                action = QAction(self)
                action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
                action.triggered.connect(partial(self.openHiddenMenu, button))
                self.addAction(action)
                self.overflowShortcuts[name] = action
            action.setShortcut(button.shortcut())
            #Only while hidden: the same shortcut on the visible button would be ambiguous
            action.setEnabled(button.isHidden())

    def openHiddenMenu(self, button, *args):
        """Opens the menu of a hidden menu button, below the overflow button."""
        button.click()

    def setOverflowMenus(self, menus: dict):
        """
        Keeps the menu of each menu button, which the overflow button shows as a submenu.

        Args:
            menus (dict): The menu (QMenu) of each menu button, by its name under ``header``.
        """
        self.overflowMenus = dict(menus)

    def overflowMenu(self) -> QMenu:
        """
        The menu of the overflow button: the menus whose buttons are hidden, in their order,
        each one as a submenu with the name of its button.

        Returns:
            QMenu: The menu, child of the bar.
        """
        menu = QMenu(self)
        for name, button in self.overflowCandidates:
            submenu = self.overflowMenus.get(name)
            if button.isHidden() and submenu is not None:
                menu.addMenu(submenu).setText(button.text())
        return menu

    def showOverflowMenu(self, *args):
        """Shows the menus that do not fit in the bar, below the overflow button."""
        menu = self.overflowMenu()
        menu.exec(self.menuPosition(self.bt_overflow))
        menu.deleteLater()

    def menuPosition(self, button) -> QPoint:
        """
        Where the menu of a menu button opens: below the button, or below the overflow button
        while the button is hidden in it.

        Args:
            button (QPushButton): The menu button.

        Returns:
            QPoint: The position, in the coordinates of the screen.
        """
        anchor = button
        if button.isHidden() and self.bt_overflow is not None and not self.bt_overflow.isHidden():
            anchor = self.bt_overflow
        return anchor.mapToGlobal(anchor.rect().bottomLeft())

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
        self.restoreNormalGeometry()
        self.updateMaximizeRestoreButtons()
    
    # #Function that maximazes the window   
    def maximizeWindow(self, *args):
        """
        Maximizes the parent window.

        Args:
            *args: Additional arguments (unused).
        """
        self.geometryBeforeMaximized = self.parentWindow.geometry()
        self.parentWindow.showMaximized()
        self.updateMaximizeRestoreButtons()

    def restoreNormalGeometry(self):
        """
        Puts back the geometry the window had before the title bar maximized it, on Windows,
        which moves a restored frameless window by the size of the taskbar. The geometry is
        used once: a window maximized in another way keeps the place given by the system.
        """
        geometry = getattr(self, 'geometryBeforeMaximized', None)
        self.geometryBeforeMaximized = None
        if restoreKeepsGeometry and geometry is not None and not self.parentWindow.isMaximized():
            self.parentWindow.setGeometry(geometry)
    
    #Function to give a button its tooltip with its shortcut
    def setShortcutTooltip(self, button, tipKey, shortcutName, *args):
        """
        Gives `button` the tooltip `tipKey` followed by its shortcut in parentheses, when it has
        one, and keeps both keys in the button so ``updateShortcutTooltips`` can write it again.

        Args:
            button (QPushButton): The button of the bar.
            tipKey (str): The key of the text under ``tooltips``.
            shortcutName (str): The name of the shortcut under ``buttons`` in the shortcut file.
        """
        button.setProperty('tipKey', tipKey)
        button.setProperty('shortcutName', shortcutName)
        tooltip = self.i18nNes('tooltips', tipKey)
        shortcut = self.shc('buttons', shortcutName)
        button.setToolTip(tooltip if not shortcut else tooltip + f' ({shortcut})')

    def updateShortcutTooltips(self, *args):
        """
        Writes again the tooltips of the buttons that show a shortcut, and the shortcuts of the
        menus, after the shortcut file changed.
        """
        for button in self.findChildren(QPushButton):
            tipKey = button.property('tipKey')
            if tipKey:
                self.setShortcutTooltip(button, tipKey, button.property('shortcutName'))
        self.applyMenuShortcuts()

    def applyMenuShortcuts(self, *args):
        """
        Gives each menu button its shortcut: the pattern of the menu under ``header`` in the
        shortcut file (``Alt+{}``), whose ``{}`` is the letter of the menu in the language of
        LUCK (``header-keys`` of the texts). The letter is shown underlined when the shortcut is
        ``Alt`` and that letter, and the tooltip of the button shows the shortcut. An empty
        pattern, or a menu without a letter, gives no shortcut.
        """
        for name, attribute in menuButtons:
            button = getattr(self, attribute, None)
            if button is None:
                continue
            title = self.i18nNes('header', name) or ''
            letter = str(self.i18nNes('header-keys', name) or '').strip()
            pattern = str(self.shc('header', name) or '').strip()
            if '{}' in pattern:
                shortcut = pattern.replace('{}', letter) if letter else ''
            else:
                shortcut = pattern
            underlined = bool(letter) and shortcut.replace(' ', '').lower() == f'alt+{letter.lower()}'
            #The text first: setText gives the button the shortcut of its mark, replaced next
            button.setText(menuMnemonic(title, letter) if underlined else title.replace('&', '&&'))
            button.setShortcut(QKeySequence(shortcut))
            button.setToolTip(f'{title} ({shortcut})' if shortcut else '')
        #The names may have another width, and the hidden menus keep their new shortcuts
        self.fitMenus()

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
        self.bt_overflow = None
        self.overflowCandidates = []
        self.overflowMenus = {}
        self.overflowShortcuts = {}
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
            self.bt_settings = TitleMenuButton(self.i18nNes('header', 'settings'))
            self.layout.addWidget(self.bt_settings)
            self.bt_ai = TitleMenuButton(self.i18nNes('header', 'ai'))
            self.bt_ai.setEnabled(False) #At some point, It'll be true.
            self.layout.addWidget(self.bt_ai)
            #Hidden until the AI features exist; the AI menu is kept
            self.bt_ai.hide()
            self.bt_help = TitleMenuButton(self.i18nNes('header', 'help'))
            self.layout.addWidget(self.bt_help)
            #The menus that do not fit in a narrow window go into this button
            self.bt_overflow = TitleMenuButton('…')
            self.bt_overflow.setObjectName('bt_overflow')
            self.bt_overflow.setToolTip(self.i18nNes('tooltips', 'tb13'))
            self.bt_overflow.clicked.connect(self.showOverflowMenu)
            self.layout.addWidget(self.bt_overflow)
            self.bt_overflow.hide()
            #The menus shown now (not the menu of the AI, hidden until it exists)
            self.overflowCandidates = [(name, getattr(self, attribute)) for name, attribute in menuButtons
                                       if not getattr(self, attribute).isHidden()]
            #The Alt shortcut of each menu, with its letter underlined
            self.applyMenuShortcuts()
        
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
            self.setShortcutTooltip(self.bt_downloads, 'tb9', 'downloads')
            
            self.layout.addWidget(Bar(self))
            
            #Button
            self.bt_baseSetter = TitleWindowButton('', str(_ResourcesPath / 'baseSetter.png'))
            self.bt_baseSetter.setObjectName('bt_baseSetter')
            self.bt_baseSetter.setProperty('baseSetter', False)
            self.bt_baseSetter.clicked.connect(self.baseSetterRequested)
            self.layout.addWidget(self.bt_baseSetter)
            #Tooltip
            self.setShortcutTooltip(self.bt_baseSetter, 'tb7', 'styler')
            
            #Button
            self.bt_light = TitleWindowButton('', str(_ResourcesPath / 'light.png'))
            self.bt_light.setObjectName('bt_light')
            self.bt_light.clicked.connect(self.lighterRequested)
            self.layout.addWidget(self.bt_light)
            #Tooltip
            self.setShortcutTooltip(self.bt_light, 'tb5', 'lighter')
            
            #Button
            self.bt_dark = TitleWindowButton('', str(_ResourcesPath / 'dark.png'))
            self.bt_dark.setObjectName('bt_dark')
            self.bt_dark.hide()
            self.bt_dark.clicked.connect(self.darkerRequested)
            self.layout.addWidget(self.bt_dark)
            #Tooltip
            self.setShortcutTooltip(self.bt_dark, 'tb6', 'darker')
            
            #Button
            self.layout.addWidget(Bar(self))
            self.bt_export = TitleWindowButton('', str(_ResourcesPath / 'export.png'))
            self.bt_export.setObjectName('bt_export')
            self.layout.addWidget(self.bt_export)
            #Copies the results of the current tab to an independent window
            self.bt_export.clicked.connect(self.exportRequested)
            #Tooltip
            self.setShortcutTooltip(self.bt_export, 'tb11', 'export')
            
            #Button
            self.bt_panelize = TitleWindowButton('', str(_ResourcesPath / 'panelize.png'))
            self.bt_panelize.setObjectName('bt_panelize')
            self.bt_panelize.clicked.connect(self.panelizeRequested)
            self.layout.addWidget(self.bt_panelize)
            self.bt_panelize.hide()
            #Tooltip
            self.setShortcutTooltip(self.bt_panelize, 'tb3', 'panelize')
            
            #Button
            self.bt_expand = TitleWindowButton('', str(_ResourcesPath / 'expand.png'))
            self.bt_expand.clicked.connect(self.expandRequested)
            self.layout.addWidget(self.bt_expand)
            #Tooltip
            self.setShortcutTooltip(self.bt_expand, 'tb4', 'expand')

            #Button
            self.bt_unlink = TitleWindowButton('', str(_ResourcesPath / 'unlink.png'))
            self.bt_unlink.setObjectName('bt_unlink')
            self.layout.addWidget(self.bt_unlink)
            #Shows the results of the tabs in a second window
            self.bt_unlink.clicked.connect(self.unlinkRequested)
            #Tooltip
            self.setShortcutTooltip(self.bt_unlink, 'tb12', 'unlink')
        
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
        refreshIcons(self, self.context)

        if not menus:
            self.bt_maximize.setEnabled(False)