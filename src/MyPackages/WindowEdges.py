# SPDX-License-Identifier: GPL-3.0-or-later
"""
Resizing the frameless windows of LUCK from their edges and corners.

``WindowEdges`` watches the mouse events of the native window (``QWindow``) of a frameless
window, which receives them before any of its widgets: the resize cursor is shown only
while the pointer is in the edge zone, whatever widget is under it, and a press in that
zone asks the system to resize the window, with a resize done by LUCK as the fallback.
"""
import logging

from PyQt6.QtCore import QEvent, QObject, QPoint, QRect, Qt

#Width of the edge zone, and length of the corner zone along each edge, in pixels
edgeMargin = 5
cornerSize = 10
#Smallest size of a window resized by LUCK, when the window sets none
defaultMinimumWidth = 400
defaultMinimumHeight = 300

#Resize cursor of each edge or corner
edgeCursors = {
    Qt.Edge.LeftEdge: Qt.CursorShape.SizeHorCursor,
    Qt.Edge.RightEdge: Qt.CursorShape.SizeHorCursor,
    Qt.Edge.TopEdge: Qt.CursorShape.SizeVerCursor,
    Qt.Edge.BottomEdge: Qt.CursorShape.SizeVerCursor,
    Qt.Edge.TopEdge | Qt.Edge.LeftEdge: Qt.CursorShape.SizeFDiagCursor,
    Qt.Edge.BottomEdge | Qt.Edge.RightEdge: Qt.CursorShape.SizeFDiagCursor,
    Qt.Edge.TopEdge | Qt.Edge.RightEdge: Qt.CursorShape.SizeBDiagCursor,
    Qt.Edge.BottomEdge | Qt.Edge.LeftEdge: Qt.CursorShape.SizeBDiagCursor,
}

def edgesAt(rect: QRect, pos: QPoint):
    """
    The edges of `rect` that a pointer at `pos` grabs: one edge, two for a corner, or None
    outside the edge zone. Near a corner (``cornerSize``) the edge zone grabs the corner.

    Args:
        rect (QRect): The rectangle of the window, in its own coordinates.
        pos (QPoint): The position of the pointer, in the same coordinates.

    Returns:
        Qt.Edge | None: The edges, combined with | for a corner.
    """
    x, y, width, height = pos.x(), pos.y(), rect.width(), rect.height()
    if not (0 <= x < width and 0 <= y < height):
        return None
    if not (x < edgeMargin or x >= width - edgeMargin or y < edgeMargin or y >= height - edgeMargin):
        return None
    edges = []
    if x < cornerSize:
        edges.append(Qt.Edge.LeftEdge)
    elif x >= width - cornerSize:
        edges.append(Qt.Edge.RightEdge)
    if y < cornerSize:
        edges.append(Qt.Edge.TopEdge)
    elif y >= height - cornerSize:
        edges.append(Qt.Edge.BottomEdge)
    if len(edges) == 2:
        return edges[0] | edges[1]
    return edges[0] if edges else None

def resizedGeometry(start: QRect, edges, delta: QPoint, minimumWidth: int, minimumHeight: int) -> QRect:
    """
    The geometry of a window after the pointer that holds `edges` moved by `delta`. The
    opposite edges stay where they are, and the size is never below the minimum.

    Args:
        start (QRect): The geometry when the resize started.
        edges (Qt.Edge): The edges being moved.
        delta (QPoint): The move of the pointer since the resize started.
        minimumWidth (int): The smallest width.
        minimumHeight (int): The smallest height.

    Returns:
        QRect: The new geometry.
    """
    left, top, right, bottom = start.left(), start.top(), start.right(), start.bottom()
    if edges & Qt.Edge.LeftEdge:
        left = min(left + delta.x(), right - minimumWidth + 1)
    elif edges & Qt.Edge.RightEdge:
        right = max(right + delta.x(), left + minimumWidth - 1)
    if edges & Qt.Edge.TopEdge:
        top = min(top + delta.y(), bottom - minimumHeight + 1)
    elif edges & Qt.Edge.BottomEdge:
        bottom = max(bottom + delta.y(), top + minimumHeight - 1)
    return QRect(QPoint(left, top), QPoint(right, bottom))

#==================================================================
### Edges of a frameless window
#==================================================================
class WindowEdges(QObject):
    """
    Resize cursor and resize from the edges and corners of a frameless window.

    It filters the events of the native window (``QWindow``) of the window, which receives
    every mouse event before the widgets: the cursor of the window is the resize cursor only
    while the pointer is in the edge zone, and it is removed as soon as the pointer leaves
    it (into a widget or out of the window), when the window is maximized, hidden or
    deactivated, and when a resize ends. A left press in the edge zone is not given to the
    widgets: it asks the system to resize the window (``QWindow.startSystemResize``) and,
    when the system refuses, LUCK resizes it while the button is held, never below the
    minimum size.

    Attributes:
        window (QWidget): The frameless window.
        onResizeFinished (callable | None): Called with no arguments when a resize ends.
        handle (QWindow | None): The native window being filtered.
        cursorEdges (Qt.Edge | None): The edges whose cursor is shown.
        manualResize (tuple | None): (edges, starting geometry, starting global position)
            of a resize done by LUCK.
        systemResizing (bool): Whether the system is resizing the window.
    """
    def __init__(self, window, onResizeFinished=None):
        """
        Starts watching `window`; its native window is filtered as soon as it exists.

        Args:
            window (QWidget): The frameless window.
            onResizeFinished (callable, optional): Called when a resize ends.
        """
        super().__init__(window)
        self.window = window
        self.onResizeFinished = onResizeFinished
        self.handle = None
        self.cursorEdges = None
        self.manualResize = None
        self.systemResizing = False
        window.installEventFilter(self)
        self.attachHandle()

    def attachHandle(self, *args):
        """Filters the native window of the window, also after it is created again."""
        handle = self.window.windowHandle()
        if handle is self.handle:
            return
        if self.handle is not None:
            self.handle.removeEventFilter(self)
        self.handle = handle
        if handle is not None:
            handle.installEventFilter(self)

    def canResize(self, *args) -> bool:
        """Whether the window can be resized now: visible, neither maximized nor full screen."""
        window = self.window
        return (window.isVisible() and not window.isMaximized() and not window.isFullScreen()
                and window.minimumSize() != window.maximumSize())

    def edgesUnder(self, pos, *args):
        """
        The edges under a position of the window, or None when it cannot be resized.

        Args:
            pos (QPointF): The position, in the coordinates of the window.

        Returns:
            Qt.Edge | None: The edges.
        """
        if not self.canResize():
            return None
        return edgesAt(self.window.rect(), pos.toPoint())

    def showCursor(self, edges, *args):
        """
        Shows the resize cursor of `edges` on the window, or removes it for None.

        Args:
            edges (Qt.Edge | None): The edges under the pointer.
        """
        if edges == self.cursorEdges:
            return
        self.cursorEdges = edges
        if edges is None:
            self.window.unsetCursor()
        else:
            self.window.setCursor(edgeCursors[edges])

    def minimumSize(self, *args) -> tuple:
        """
        The smallest size of a resize: the minimum size of the window or of its layout, or
        the default when there is none.

        Returns:
            tuple: The width and the height.
        """
        minimum, hint = self.window.minimumSize(), self.window.minimumSizeHint()
        width = max(minimum.width(), hint.width())
        height = max(minimum.height(), hint.height())
        return (width if width > 0 else defaultMinimumWidth,
                height if height > 0 else defaultMinimumHeight)

    def startResize(self, edges, globalPos, *args):
        """
        Starts a resize from `edges`: by the system when it accepts it, otherwise by LUCK.

        Args:
            edges (Qt.Edge): The edges to move.
            globalPos (QPoint): The position of the press on the screen.
        """
        if self.handle is not None and self.handle.startSystemResize(edges):
            self.systemResizing = True
            return
        self.manualResize = (edges, self.window.geometry(), globalPos)

    def finishResize(self, *args):
        """Ends a resize: removes the cursor and tells the window."""
        resized = self.manualResize is not None or self.systemResizing
        self.manualResize = None
        self.systemResizing = False
        self.showCursor(None)
        if resized and self.onResizeFinished is not None:
            try:
                self.onResizeFinished()
            except Exception as exc:
                logging.warning(f'The end of a window resize was not handled: {exc}')

    def eventFilter(self, watched, event):
        """
        Handles the events of the window and of its native window.

        Args:
            watched (QObject): The window or its native window.
            event (QEvent): The event.

        Returns:
            bool: True when the event is used here and not given to the widgets.
        """
        kind = event.type()
        if watched is self.window:
            if kind in (QEvent.Type.Show, QEvent.Type.WinIdChange):
                self.attachHandle()
            elif kind in (QEvent.Type.Hide, QEvent.Type.WindowStateChange, QEvent.Type.WindowDeactivate):
                if self.manualResize is None:
                    self.showCursor(None)
            elif kind == QEvent.Type.Leave and self.manualResize is None:
                self.showCursor(None)
            return False
        if watched is not self.handle:
            return False

        if kind == QEvent.Type.MouseMove:
            if self.manualResize is not None:
                edges, start, pressPos = self.manualResize
                width, height = self.minimumSize()
                delta = event.globalPosition().toPoint() - pressPos
                self.window.setGeometry(resizedGeometry(start, edges, delta, width, height))
                return True
            if event.buttons() == Qt.MouseButton.NoButton:
                #A system resize ends without a release on some systems (Windows)
                if self.systemResizing:
                    self.finishResize()
                self.showCursor(self.edgesUnder(event.position()))
            return False
        if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            edges = self.edgesUnder(event.position())
            if edges is None:
                return False
            self.showCursor(edges)
            self.startResize(edges, event.globalPosition().toPoint())
            return True
        if kind == QEvent.Type.MouseButtonRelease:
            if self.manualResize is not None:
                self.finishResize()
                return True
            if self.systemResizing:
                self.finishResize()
            return False
        if kind == QEvent.Type.Leave and self.manualResize is None:
            self.showCursor(None)
        return False
