# SPDX-License-Identifier: GPL-3.0-or-later
"""The custom title bar keeps its window actions after removing its dead code.

``nativeEvent`` never ran (Qt only calls it for widgets with a native window, and the bar
is a child widget) and ``event`` only called the base class, so both were removed. The
actions they aimed at are done by the Qt handlers checked here, with a fake bar.
"""
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent

titleBarModule = importlib.import_module('MyPackages.MyTitleBar')
MyTitleBar = titleBarModule.MyTitleBar


def mouseEvent(kind, button=Qt.MouseButton.LeftButton, pos=QPoint(40, 10)):
    return QMouseEvent(kind, QPointF(pos), QPointF(pos + QPoint(300, 200)), button, button,
                       Qt.KeyboardModifier.NoModifier)


def fakeBar(maximized=False):
    #The bar acts only on its own window
    return SimpleNamespace(parentWindow=MagicMock(**{'isMaximized.return_value': maximized,
                                                     'frameGeometry.return_value.topLeft.return_value': QPoint(300, 200)}),
                           dragPosition=None, showSystemMenu=MagicMock(name='showSystemMenu'),
                           restoreWindow=MagicMock(name='restoreWindow'),
                           maximizeWindow=MagicMock(name='maximizeWindow'))


def testTheDeadNativeHandlersAreGone():
    assert 'nativeEvent' not in vars(MyTitleBar)
    assert 'event' not in vars(MyTitleBar)


def testALeftPressPreparesTheDrag():
    bar = fakeBar()
    MyTitleBar.mousePressEvent(bar, mouseEvent(QEvent.Type.MouseButtonPress))
    assert bar.dragPosition == QPoint(40, 10)


def testARightPressShowsTheSystemMenu():
    bar = fakeBar()
    MyTitleBar.mousePressEvent(bar, mouseEvent(QEvent.Type.MouseButtonPress, Qt.MouseButton.RightButton))
    bar.showSystemMenu.assert_called_once_with(QPoint(340, 210))


@pytest.mark.parametrize('maximized, action', [(False, 'maximizeWindow'), (True, 'restoreWindow')])
def testADoubleClickMaximizesOrRestores(maximized, action):
    bar = fakeBar(maximized)
    MyTitleBar.mouseDoubleClickEvent(bar, mouseEvent(QEvent.Type.MouseButtonDblClick))
    getattr(bar, action).assert_called_once_with()
