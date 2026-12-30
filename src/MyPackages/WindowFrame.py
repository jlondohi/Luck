# SPDX-License-Identifier: GPL-3.0-or-later
"""
The frame of the resizable frameless windows of LUCK.

The main window, the window of the unlinked results and the copy windows have no frame of
the system: LUCK draws their title bar (``MyTitleBar``) and resizes them from their edges
(``WindowEdges``). ``WindowFrame`` gives such a window what its frame needs, in one place:
the window flags, the edges and the title bar it shows.

On Windows the frame is the native frame of the system (``NativeFrame``) instead: Windows
resizes the window from its edges, moves it by its title bar, snaps it and draws its shadow,
while it keeps the look of LUCK; the window then has no ``WindowEdges``, and the move of the
title bar by LUCK is not used. The frame decides, for each point of the window, what Windows sees there: the edges,
the free area of the title bar as the caption of the window, its maximize button as the
maximize button of the system, and the client area elsewhere.
"""
import logging
from functools import partial

from PyQt6.QtCore import QEvent, QObject, QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QAbstractButton

from MyPackages.NativeFrame import (edgeHitTest, htCaption, htClient, htMaxButton, nativeFrameFilter,
                                    usesNativeFrame)
from MyPackages.WindowEdges import WindowEdges

#The flags of a resizable frameless window of LUCK: a window of its own, without the frame
##of the system, with the system menu and the minimize and maximize of the system (Windows +
##Up and Down, the menu of the taskbar)
frameFlags = (Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
              | Qt.WindowType.WindowSystemMenuHint | Qt.WindowType.WindowMinMaxButtonsHint)


class WindowFrame(QObject):
    """
    The frame of a resizable frameless window: its flags, its edges and its title bar.

    Attributes:
        window (QWidget): The frameless window.
        edges (WindowEdges | None): Resize cursor and resize from the edges and corners; None
            with the native frame, whose edges are resized by Windows.
        titleBar (MyTitleBar | None): The title bar of the window, once it is attached.
        onResizeFinished (callable | None): Called when a resize or a move ends.
        native (bool): Whether the window has the native frame of Windows.
        nativeHandle (int | None): The native window registered for the native frame.
    """

    def __init__(self, window, onResizeFinished=None):
        """
        Gives `window` the flags of a frameless window and its edges.

        Args:
            window (QWidget): The window, before it is shown.
            onResizeFinished (callable, optional): Called when a resize from the edges ends.
        """
        super().__init__(window)
        self.window = window
        self.titleBar = None
        self.onResizeFinished = onResizeFinished
        self.nativeHandle = None
        window.setWindowFlags(frameFlags)
        self.native = usesNativeFrame()
        if self.native:
            self.edges = None
            window.installEventFilter(self)
        else:
            self.edges = WindowEdges(window, onResizeFinished=onResizeFinished)

    def attachTitleBar(self, titleBar):
        """
        Keeps the title bar of the window, which the frame uses to know its areas.

        Args:
            titleBar (MyTitleBar): The title bar shown by the window.
        """
        self.titleBar = titleBar

    def reparentWindow(self, parent):
        """
        Gives the window another parent (a window that owns it), keeping the flags of the
        frame. Changing the parent creates the native window again.

        Args:
            parent (QWidget | None): The new parent, or None for a window without parent.
        """
        self.window.setParent(parent, frameFlags)


    def eventFilter(self, watched, event):
        """
        Gives the native frame to the native window of the window when it is shown, and
        again when it is created again (a new parent).

        Args:
            watched (QObject): The window.
            event (QEvent): The event.

        Returns:
            bool: False: the event goes on to the window.
        """
        if watched is self.window and event.type() in (QEvent.Type.Show, QEvent.Type.WinIdChange):
            self.attachNativeFrame()
        return False

    def attachNativeFrame(self):
        """Registers the native window of the window and gives it the native frame, once."""
        if not self.window.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
            return
        hwnd = int(self.window.winId())
        if hwnd == self.nativeHandle:
            return
        nativeFilter = nativeFrameFilter()
        self.forgetNativeHandle()
        nativeFilter.register(hwnd, self)
        self.nativeHandle = hwnd
        #The filter forgets the native window when the window is destroyed
        self.window.destroyed.connect(partial(nativeFilter.unregister, hwnd))
        nativeFilter.api.applyFrame(hwnd)

    def forgetNativeHandle(self, *args):
        """Unregisters the native window of the window from the native frame."""
        if self.nativeHandle is not None:
            nativeFrameFilter().unregister(self.nativeHandle)
            self.nativeHandle = None

    def hitTest(self, pos, maximized: bool) -> int:
        """
        What Windows sees at a point of the window: an edge or corner, which the system
        resizes; the maximize (or restore) button of the title bar; the free area of the
        title bar, the caption of the window; or the client area. The other buttons of the
        title bar, and any widget that takes the focus, belong to the client area. The thin
        border of the window around the title bar belongs to it, so that a maximized window
        is moved from the top edge of the monitor.

        Args:
            pos (QPoint): The point, in the coordinates of the window.
            maximized (bool): Whether the window is maximized (it has no edges then).

        Returns:
            int: The hit test code.
        """
        if not maximized and self.window.minimumSize() != self.window.maximumSize():
            code = edgeHitTest(self.window.width(), self.window.height(), pos)
            if code is not None:
                return code
        titleBar = self.titleBar
        if titleBar is None or not titleBar.isVisible():
            return htClient
        point = titleBar.mapFrom(self.window, pos)
        if point.y() >= titleBar.height():
            return htClient
        point = QPoint(min(max(point.x(), 0), titleBar.width() - 1), max(point.y(), 0))
        widget = titleBar.childAt(point)
        #With Alt, the icon receives its clicks (``labelTitleClicked``) instead of the system
        if widget is titleBar.lbl_title and self.altPressed():
            return htClient
        if widget is not None and widget is self.maximizeButton():
            return htMaxButton if widget.isEnabled() else htClient
        while widget is not None and widget is not titleBar:
            if isinstance(widget, QAbstractButton) or widget.focusPolicy() != Qt.FocusPolicy.NoFocus:
                return htClient
            widget = widget.parentWidget()
        return htCaption

    @staticmethod
    def altPressed() -> bool:
        """Whether only the Alt key is pressed now."""
        return QGuiApplication.queryKeyboardModifiers() == Qt.KeyboardModifier.AltModifier

    def maximizeButton(self):
        """
        The button of the title bar that maximizes or restores the window: the one shown.

        Returns:
            QPushButton | None: The maximize or the restore button, or None without a title bar.
        """
        if self.titleBar is None:
            return None
        if self.titleBar.bt_normalize.isVisibleTo(self.titleBar):
            return self.titleBar.bt_normalize
        return self.titleBar.bt_maximize

    def setMaximizeHover(self, hovered: bool):
        """
        Shows the maximize button under the pointer, or not: over it, the mouse messages are
        those of the frame, which Qt does not turn into a hover. The button then has the
        property ``frameHover``, which the style sheet draws as its hover. Leaving the button
        also cancels its press.

        Args:
            hovered (bool): Whether the pointer is over the button.
        """
        if self.titleBar is None:
            return
        shown = self.maximizeButton()
        for button in (self.titleBar.bt_maximize, self.titleBar.bt_normalize):
            under = hovered and button is shown
            if not under and button.isDown():
                button.setDown(False)
            if bool(button.property('frameHover')) != under:
                button.setProperty('frameHover', under)
                #A property of the style sheet is read again when the button is polished again
                button.style().unpolish(button)
                button.style().polish(button)
                button.update()

    def pressMaximize(self):
        """Shows the maximize button pressed: the left button went down over it."""
        button = self.maximizeButton()
        if button is not None and button.isEnabled():
            button.setDown(True)

    def releaseMaximize(self):
        """Clicks the maximize button when the left button is released over it after its press."""
        button = self.maximizeButton()
        if button is None or not button.isDown():
            return
        button.setDown(False)
        button.click()

    def moveOrResizeFinished(self):
        """Tells the window that the system finished moving or resizing it."""
        if self.onResizeFinished is None:
            return
        try:
            self.onResizeFinished()
        except Exception as exc:
            logging.warning(f'The end of a window move or resize was not handled: {exc}')
