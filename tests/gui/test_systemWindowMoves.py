# SPDX-License-Identifier: GPL-3.0-or-later
"""Frameless windows are moved by the system on Wayland.

On Wayland an application cannot place its windows, so LUCK asks the compositor to
move them (``QWindow.startSystemMove``). On Windows and X11 LUCK keeps moving them
itself. The platform name and the window handle are mocked; the real move is checked
by hand. The resize from the edges is tested in ``test_windowEdges.py``.
"""
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent

titleBarModule = importlib.import_module('MyPackages.MyTitleBar')
tooltipModule = importlib.import_module('MyPackages.MyTooltip')


def setPlatform(monkeypatch, name: str):
    monkeypatch.setattr(titleBarModule.QGuiApplication, 'platformName', staticmethod(lambda: name))


def fakeWidget(accepted: bool = True):
    handle = MagicMock(name='windowHandle')
    handle.startSystemMove.return_value = accepted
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


def testOnWaylandTheSystemIsAskedToMove(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget, handle = fakeWidget()
    assert titleBarModule.startSystemMove(widget) is True
    handle.startSystemMove.assert_called_once_with()


def testARefusalOfTheSystemLetsLuckMoveTheWindow(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget, handle = fakeWidget(accepted=False)
    assert titleBarModule.startSystemMove(widget) is False


@pytest.mark.parametrize('name', ['windows', 'xcb'])
def testOutsideWaylandTheSystemIsNotAsked(monkeypatch, name):
    setPlatform(monkeypatch, name)
    widget, handle = fakeWidget()
    assert titleBarModule.startSystemMove(widget) is False
    handle.startSystemMove.assert_not_called()


def testAWindowWithoutAHandleIsMovedByLuck(monkeypatch):
    setPlatform(monkeypatch, 'wayland')
    widget = MagicMock(name='widget')
    widget.window.return_value.windowHandle.return_value = None
    assert titleBarModule.startSystemMove(widget) is False


#Dragging the title bar
#----------------------
def titleBar(dragPosition=QPoint(10, 10)):
    #The bar moves only its own window
    return SimpleNamespace(parentWindow=MagicMock(name='window', **{'isMaximized.return_value': False}),
                           dragPosition=dragPosition)


def testOnWaylandDraggingTheTitleBarIsLeftToTheSystem(monkeypatch):
    system = MagicMock(return_value=True)
    monkeypatch.setattr(titleBarModule, 'startSystemMove', system)
    bar = titleBar()
    titleBarModule.MyTitleBar.mouseMoveEvent(bar, mouseEvent(QEvent.Type.MouseMove))
    system.assert_called_once_with(bar)
    bar.parentWindow.move.assert_not_called()
    assert bar.dragPosition is None


def testOtherwiseDraggingTheTitleBarMovesTheWindowAsBefore(monkeypatch):
    monkeypatch.setattr(titleBarModule, 'startSystemMove', MagicMock(return_value=False))
    bar = titleBar()
    event = mouseEvent(QEvent.Type.MouseMove)
    titleBarModule.MyTitleBar.mouseMoveEvent(bar, event)
    bar.parentWindow.move.assert_called_once_with(event.globalPosition().toPoint() - QPoint(10, 10))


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
