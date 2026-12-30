# SPDX-License-Identifier: GPL-3.0-or-later
"""The edges and corners of the frameless windows show the resize cursor and resize them.

The mouse events are sent to the native window (``QWindow``) of the real windows (the
main window of test_MainWindow, a copy of results and the window of the unlinked
results), as the system sends them: ``WindowEdges`` sees them before the widgets. The
offscreen platform refuses the system resize, so LUCK resizes the windows itself; the
system resize is checked with a mock and by hand.
"""
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication

import MyPackages.WindowEdges as edgesModule
from MyPackages.WindowEdges import edgesAt, resizedGeometry
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

Left, Right, Top, Bottom = (Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.TopEdge,
                            Qt.Edge.BottomEdge)


#Edges under a position
#----------------------
@pytest.mark.parametrize('pos, edges', [
    (QPoint(0, 150), Left), (QPoint(4, 150), Left), (QPoint(399, 150), Right),
    (QPoint(200, 0), Top), (QPoint(200, 299), Bottom),
    (QPoint(1, 1), Top | Left), (QPoint(398, 1), Top | Right),
    (QPoint(1, 298), Bottom | Left), (QPoint(398, 298), Bottom | Right),
    #The corner zone runs along each edge
    (QPoint(8, 2), Top | Left), (QPoint(2, 8), Top | Left), (QPoint(391, 297), Bottom | Right),
    (QPoint(12, 2), Top), (QPoint(2, 12), Left),
    #Inside, or outside the window
    (QPoint(5, 150), None), (QPoint(200, 150), None), (QPoint(-1, 150), None), (QPoint(400, 150), None),
])
def testTheEdgesUnderEachPosition(pos, edges):
    assert edgesAt(QRect(0, 0, 400, 300), pos) == edges


@pytest.mark.parametrize('edges, delta, expected', [
    (Right, QPoint(50, 0), QRect(100, 100, 450, 300)),
    (Left, QPoint(-50, 0), QRect(50, 100, 450, 300)),
    (Bottom | Right, QPoint(20, 30), QRect(100, 100, 420, 330)),
    (Top | Left, QPoint(10, 10), QRect(110, 110, 390, 290)),
    #Never below the minimum, and the opposite edges stay
    (Right, QPoint(-1000, 0), QRect(100, 100, 200, 300)),
    (Left, QPoint(1000, 0), QRect(300, 100, 200, 300)),
    (Top, QPoint(0, 1000), QRect(100, 250, 400, 150)),
])
def testTheGeometryAfterAResize(edges, delta, expected):
    assert resizedGeometry(QRect(100, 100, 400, 300), edges, delta, 200, 150) == expected


#The real windows
#----------------
@pytest.fixture(params=['main', 'copy', 'unlinked'])
def window(request, mainWindow, qtbot):
    """Each frameless window of LUCK, shown at a known geometry."""
    if request.param == 'main':
        shown = mainWindow
    elif request.param == 'copy':
        mainWindow.tabWidget.setCurrentIndex(1)
        mainWindow.current_result.loadData(pl.DataFrame({'id': [1]}), 'result', drop_bkp=True)
        shown = mainWindow.copyResultsToWindow()
    else:
        mainWindow.tabWidget.setCurrentIndex(1)
        mainWindow.fm_title.bt_unlink.click()
        shown = mainWindow.unlinkedWindow
    shown.showNormal()
    shown.setGeometry(100, 100, 900, 700)
    qtbot.waitUntil(lambda: shown.windowHandle() is not None and shown.isVisible())
    return shown


def send(window, kind, pos, button=Qt.MouseButton.NoButton, buttons=None):
    """Sends a mouse event at `pos` of the window to its native window."""
    if buttons is None:
        buttons = button if kind == QEvent.Type.MouseButtonPress else Qt.MouseButton.NoButton
    local = QPointF(pos)
    event = QMouseEvent(kind, local, local, QPointF(window.mapToGlobal(pos)), button, buttons,
                        Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(window.windowHandle(), event)


def hover(window, pos):
    send(window, QEvent.Type.MouseMove, pos)


def cursorOf(window):
    """The resize cursor of the window, or None for the normal one (an unset cursor of a
    window is the arrow)."""
    shape = window.cursor().shape()
    return None if shape == Qt.CursorShape.ArrowCursor else shape


def edgePositions(window):
    width, height = window.width(), window.height()
    return [
        (QPoint(1, height // 2), Qt.CursorShape.SizeHorCursor),
        (QPoint(width - 2, height // 2), Qt.CursorShape.SizeHorCursor),
        (QPoint(width // 2, 1), Qt.CursorShape.SizeVerCursor),
        (QPoint(width // 2, height - 2), Qt.CursorShape.SizeVerCursor),
        (QPoint(1, 1), Qt.CursorShape.SizeFDiagCursor),
        (QPoint(width - 2, height - 2), Qt.CursorShape.SizeFDiagCursor),
        (QPoint(width - 2, 1), Qt.CursorShape.SizeBDiagCursor),
        (QPoint(1, height - 2), Qt.CursorShape.SizeBDiagCursor),
    ]


def testEachEdgeAndCornerShowsItsCursorAndAWidgetRemovesIt(window):
    inside = QPoint(window.width() // 2, window.height() // 2)
    assert window.childAt(inside) is not None

    for pos, shape in edgePositions(window):
        hover(window, pos)
        assert cursorOf(window) == shape, pos
        #From the edge into a widget of the window: the cursor goes back to normal
        hover(window, inside)
        assert cursorOf(window) is None, pos


def testLeavingTheWindowRemovesTheCursor(window):
    hover(window, QPoint(1, window.height() // 2))

    QApplication.sendEvent(window.windowHandle(), QEvent(QEvent.Type.Leave))

    assert cursorOf(window) is None


def testAMaximizedWindowHasNoEdges(window, qtbot):
    hover(window, QPoint(1, window.height() // 2))
    window.showMaximized()
    qtbot.waitUntil(window.isMaximized)

    assert cursorOf(window) is None
    hover(window, QPoint(1, window.height() // 2))
    assert cursorOf(window) is None


@pytest.mark.parametrize('index', range(8))
def testAPressOnEachEdgeAsksTheSystemToResize(window, monkeypatch, index):
    pos, _ = edgePositions(window)[index]
    expected = edgesAt(window.rect(), pos)
    system = MagicMock(return_value=True)
    monkeypatch.setattr(window.windowEdges.handle, 'startSystemResize', system)

    send(window, QEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton)

    system.assert_called_once_with(expected)
    assert window.windowEdges.systemResizing


def testASystemResizeEndsWithTheNextMoveWithoutButtons(window, monkeypatch):
    monkeypatch.setattr(window.windowEdges.handle, 'startSystemResize', MagicMock(return_value=True))
    finished = MagicMock(name='onResizeFinished')
    monkeypatch.setattr(window.windowEdges, 'onResizeFinished', finished)
    send(window, QEvent.Type.MouseButtonPress, QPoint(1, window.height() // 2), Qt.MouseButton.LeftButton)

    hover(window, QPoint(window.width() // 2, window.height() // 2))

    finished.assert_called_once_with()
    assert not window.windowEdges.systemResizing
    assert cursorOf(window) is None


def testAPressOnTheTopEdgeIsNotADragOfTheTitleBar(window):
    send(window, QEvent.Type.MouseButtonPress, QPoint(window.width() // 2, 1), Qt.MouseButton.LeftButton)

    assert not window.fm_title.dragPosition
    send(window, QEvent.Type.MouseButtonRelease, QPoint(window.width() // 2, 1), Qt.MouseButton.LeftButton)


def testWhenTheSystemRefusesLuckResizesTheWindow(window):
    start = window.geometry()
    pos = QPoint(window.width() - 2, window.height() // 2)

    send(window, QEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton)
    send(window, QEvent.Type.MouseMove, pos + QPoint(60, 0), buttons=Qt.MouseButton.LeftButton)
    assert cursorOf(window) == Qt.CursorShape.SizeHorCursor
    send(window, QEvent.Type.MouseButtonRelease, pos + QPoint(60, 0), Qt.MouseButton.LeftButton)

    assert window.width() == start.width() + 60
    assert (window.x(), window.y(), window.height()) == (start.x(), start.y(), start.height())
    #The resize ended: the cursor goes back to normal
    assert cursorOf(window) is None


def testAResizeByLuckKeepsTheMinimumSize(window):
    pos = QPoint(window.width() - 2, window.height() - 2)

    send(window, QEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton)
    send(window, QEvent.Type.MouseMove, pos - QPoint(5000, 5000), buttons=Qt.MouseButton.LeftButton)
    send(window, QEvent.Type.MouseButtonRelease, pos - QPoint(5000, 5000), Qt.MouseButton.LeftButton)

    width, height = window.windowEdges.minimumSize()
    assert (window.width(), window.height()) == (width, height)
    assert width >= edgesModule.defaultMinimumWidth or width >= window.minimumSizeHint().width()


def testOnlyTheMainWindowKeepsItsGeometryAfterAResize(mainWindow, window):
    geometry = list(mainWindow.cfg_session.index.get('prede_geo'))
    pos = QPoint(window.width() - 2, window.height() // 2)

    send(window, QEvent.Type.MouseButtonPress, pos, Qt.MouseButton.LeftButton)
    send(window, QEvent.Type.MouseMove, pos + QPoint(40, 0), buttons=Qt.MouseButton.LeftButton)
    send(window, QEvent.Type.MouseButtonRelease, pos + QPoint(40, 0), Qt.MouseButton.LeftButton)

    saved = mainWindow.cfg_session.index.get('prede_geo')
    if window is mainWindow:
        assert saved[2] == min(round(window.width() / mainWindow.screen_width, 4), 0.7)
    else:
        assert saved == geometry
