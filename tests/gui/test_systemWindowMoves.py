"""Frameless windows are moved and resized by the system on Wayland (LUCK-045).

On Wayland an application cannot place its windows, so LUCK asks the compositor to
move or resize them (``QWindow.startSystemMove`` / ``startSystemResize``). On Windows
and X11 LUCK keeps moving them itself. The platform name and the window handle are
mocked; the real move is checked by hand.
"""
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QWidget

from MyPackages.utils import window_methods

titleBarModule = importlib.import_module('MyPackages.MyTitleBar')
tooltipModule = importlib.import_module('MyPackages.MyTooltip')


def setPlatform(monkeypatch, name: str):
    monkeypatch.setattr(titleBarModule.QGuiApplication, 'platformName', staticmethod(lambda: name))


def fakeWidget(accepted: bool = True):
    handle = MagicMock(name='windowHandle')
    handle.startSystemMove.return_value = accepted
    handle.startSystemResize.return_value = accepted
    widget = MagicMock(name='widget')
    widget.window.return_value.windowHandle.return_value = handle
    return widget, handle


def mouseEvent(kind, pos=QPoint(100, 100), button=Qt.MouseButton.LeftButton):
    buttons = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else button
    return QMouseEvent(kind, QPointF(pos), QPointF(pos + QPoint(500, 300)), button, buttons,
                       Qt.KeyboardModifier.NoModifier)


#The helpers
#-----------
@pytest.mark.parametrize('name, expected', [('wayland', True), ('wayland-egl', True),
                                            ('windows', False), ('xcb', False), ('offscreen', False)])
def testOnlyWaylandMovesTheWindowsThroughTheSystem(monkeypatch, name, expected):
    setPlatform(monkeypatch, name)
    assert titleBarModule.usesSystemWindowMoves() is expected


def testOnWaylandTheSystemIsAskedToMoveAndResize(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget, handle = fakeWidget()
    assert titleBarModule.startSystemMove(widget) is True
    edges = Qt.Edge.BottomEdge | Qt.Edge.RightEdge
    assert titleBarModule.startSystemResize(widget, edges) is True
    handle.startSystemMove.assert_called_once_with()
    handle.startSystemResize.assert_called_once_with(edges)


def testARefusalOfTheSystemLetsLuckMoveTheWindow(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget, handle = fakeWidget(accepted=False)
    assert titleBarModule.startSystemMove(widget) is False
    assert titleBarModule.startSystemResize(widget, Qt.Edge.LeftEdge) is False


@pytest.mark.parametrize('name', ['windows', 'xcb'])
def testOutsideWaylandTheSystemIsNotAsked(monkeypatch, name):
    setPlatform(monkeypatch, name)
    widget, handle = fakeWidget()
    assert titleBarModule.startSystemMove(widget) is False
    assert titleBarModule.startSystemResize(widget, Qt.Edge.LeftEdge) is False
    handle.startSystemMove.assert_not_called()
    handle.startSystemResize.assert_not_called()


def testAWindowWithoutAHandleIsMovedByLuck(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget = MagicMock(name='widget')
    widget.window.return_value.windowHandle.return_value = None
    assert titleBarModule.startSystemMove(widget) is False


#Dragging the title bar
#----------------------
def titleBar(dragPosition=QPoint(10, 10)):
    return SimpleNamespace(parentWindow=MagicMock(**{'isMaximized.return_value': False}),
                           parent=MagicMock(name='window'), dragPosition=dragPosition)


def testOnWaylandDraggingTheTitleBarIsLeftToTheSystem(monkeypatch):
    system = MagicMock(return_value=True)
    monkeypatch.setattr(titleBarModule, 'startSystemMove', system)
    bar = titleBar()
    titleBarModule.MyTitleBar.mouseMoveEvent(bar, mouseEvent(QEvent.Type.MouseMove))
    system.assert_called_once_with(bar)
    bar.parent.move.assert_not_called()
    assert bar.dragPosition is None


def testOtherwiseDraggingTheTitleBarMovesTheWindowAsBefore(monkeypatch):
    monkeypatch.setattr(titleBarModule, 'startSystemMove', MagicMock(return_value=False))
    bar = titleBar()
    event = mouseEvent(QEvent.Type.MouseMove)
    titleBarModule.MyTitleBar.mouseMoveEvent(bar, event)
    bar.parent.move.assert_called_once_with(event.globalPosition().toPoint() - QPoint(10, 10))


#Resizing from the edges
#-----------------------
class EdgeWindow(QWidget):
    """Window with the resize handlers of MainWindow."""
    getResizingEdge = window_methods.getResizingEdge
    mousePressEvent = window_methods.mousePressEvent


@pytest.fixture
def edgeWindow(qtbot):
    window = EdgeWindow()
    qtbot.addWidget(window)
    window.resize(400, 300)
    window.onResizing = False
    window.resizing_edge = None
    return window


@pytest.mark.parametrize('pos, edges', [
    (QPoint(1, 150), Qt.Edge.LeftEdge),
    (QPoint(398, 150), Qt.Edge.RightEdge),
    (QPoint(200, 1), Qt.Edge.TopEdge),
    (QPoint(200, 298), Qt.Edge.BottomEdge),
    (QPoint(398, 298), Qt.Edge.BottomEdge | Qt.Edge.RightEdge),
])
def testOnWaylandAnEdgeIsResizedByTheSystem(monkeypatch, edgeWindow, pos, edges):
    system = MagicMock(return_value=True)
    monkeypatch.setattr(window_methods, 'startSystemResize', system)
    edgeWindow.mousePressEvent(mouseEvent(QEvent.Type.MouseButtonPress, pos))
    system.assert_called_once_with(edgeWindow, edges)
    assert edgeWindow.onResizing is False


def testOtherwiseAnEdgeIsResizedByLuckAsBefore(monkeypatch, edgeWindow):
    monkeypatch.setattr(window_methods, 'startSystemResize', MagicMock(return_value=False))
    edgeWindow.mousePressEvent(mouseEvent(QEvent.Type.MouseButtonPress, QPoint(1, 150)))
    assert edgeWindow.onResizing is True
    assert edgeWindow.resizing_edge == Qt.Edge.LeftEdge


def testEveryEdgeOrCornerHasItsSystemEdges():
    corners = [Qt.Corner.TopLeftCorner, Qt.Corner.TopRightCorner,
               Qt.Corner.BottomLeftCorner, Qt.Corner.BottomRightCorner]
    edges = [Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.TopEdge, Qt.Edge.BottomEdge]
    assert set(window_methods.systemResizeEdges) == set(corners + edges)


#Dragging the cell tooltip
#-------------------------
def tooltip():
    return SimpleNamespace(clickPosition=QPoint(50, 50), move=MagicMock(name='move'),
                           pos=MagicMock(return_value=QPoint(0, 0)))


def testOnWaylandDraggingTheTooltipIsLeftToTheSystem(monkeypatch):
    monkeypatch.setattr(tooltipModule, 'startSystemMove', MagicMock(return_value=True))
    window = tooltip()
    tooltipModule.MyTooltip.mouseMoveEvent_fm(window, mouseEvent(QEvent.Type.MouseMove))
    window.move.assert_not_called()
    assert window.clickPosition is None


def testOtherwiseDraggingTheTooltipMovesItAsBefore(monkeypatch):
    monkeypatch.setattr(tooltipModule, 'startSystemMove', MagicMock(return_value=False))
    window = tooltip()
    tooltipModule.MyTooltip.mouseMoveEvent_fm(window, mouseEvent(QEvent.Type.MouseMove))
    window.move.assert_called_once()
