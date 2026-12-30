# SPDX-License-Identifier: GPL-3.0-or-later
"""
Placing the windows of LUCK inside the free area of a screen.

The free area of a screen (``QScreen.availableGeometry``) leaves out the taskbar, wherever
it is. A window placed with the whole size of the screen can open under a taskbar at the
bottom (its status bar hidden) or at the top (its title bar hidden, so it cannot be
dragged). These functions keep a window inside the free area, and find the screen where
the main window was closed.

On Windows the system maximizes the windows of LUCK to the free area of their monitor, as
their native frame (``NativeFrame``) makes them resizable windows with a caption. Windows
moves a restored frameless window by the size of the taskbar, so the title bar puts back
the geometry it had before it was maximized (``restoreKeepsGeometry``).
"""
import sys

from PyQt6.QtCore import QRect
from PyQt6.QtGui import QGuiApplication, QScreen
from PyQt6.QtWidgets import QWidget

#Distance from the left side of the free area when the saved position is that side
defaultLeftMargin = 50
#Distance of a second window from the corner of the window that opens it
secondWindowOffset = 40
#Whether the title bar puts back the geometry of a window after it was maximized (Windows)
restoreKeepsGeometry = sys.platform == 'win32'


def fitToArea(rect: QRect, area: QRect) -> QRect:
    """
    Returns the rectangle moved, and made smaller when needed, so that it lies inside the
    area.

    Each side longer than the area is reduced to the side of the area; then the rectangle
    is moved the least that puts it inside.

    Args:
        rect (QRect): The geometry of a window.
        area (QRect): The free area of a screen.

    Returns:
        QRect: The geometry inside the area.
    """
    width = min(rect.width(), area.width())
    height = min(rect.height(), area.height())
    x = max(area.left(), min(rect.x(), area.left() + area.width() - width))
    y = max(area.top(), min(rect.y(), area.top() + area.height() - height))
    return QRect(x, y, width, height)


def secondWindowGeometry(main: QRect, area: QRect, placedBySystem: bool = False,
                         offset: int = secondWindowOffset) -> QRect:
    """
    Returns the geometry of a window opened over another, such as the unlinked results over
    the main window, so that the window below stays visible and the user sees two windows.

    The window is moved by ``offset`` from the corner of the other one, and made smaller
    where it would leave the free area: a maximized window leaves no room below it, and
    moving the window back inside would cover it again. When the system places the windows
    itself (Wayland, where the position of a window is ignored), the window is made smaller
    by ``offset`` on each side instead, so that the other one shows around it wherever it
    is placed.

    Args:
        main (QRect): The geometry of the window below.
        area (QRect): The free area of its screen.
        placedBySystem (bool, optional): Whether the system chooses the position.
        offset (int, optional): The distance in pixels.

    Returns:
        QRect: The geometry wanted; ``keepInsideScreen`` applies the minimum size.
    """
    if placedBySystem:
        return QRect(main.x() + offset, main.y() + offset, main.width() - 2 * offset, main.height() - 2 * offset)
    x, y = main.x() + offset, main.y() + offset
    width = min(main.width(), area.left() + area.width() - x)
    height = min(main.height(), area.top() + area.height() - y)
    return QRect(x, y, width, height)


def screenNamed(name: str) -> QScreen:
    """
    Returns the screen with that name, or the main screen when no screen has it (the
    screen was disconnected, or no name was saved).

    Args:
        name (str): The name of the screen (``QScreen.name``).

    Returns:
        QScreen: The screen.
    """
    for screen in QGuiApplication.screens():
        if name and screen.name() == name:
            return screen
    return QGuiApplication.primaryScreen()


def geometryFromFractions(fractions: list, area: QRect) -> QRect:
    """
    Returns the geometry described by fractions of the free area of a screen, inside it.

    Args:
        fractions (list): The position and the size (x, y, width, height) as fractions of
            the free area, from its top left corner. A position of 0 on the left side
            becomes a small margin.
        area (QRect): The free area of the screen.

    Returns:
        QRect: The geometry inside the area.
    """
    x = int(area.width() * fractions[0]) if fractions[0] > 0 else defaultLeftMargin
    y = int(area.height() * fractions[1])
    width = int(area.width() * fractions[2])
    height = int(area.height() * fractions[3])
    return fitToArea(QRect(area.left() + x, area.top() + y, width, height), area)


def fractionsOfArea(rect: QRect, area: QRect, maxPosition: float, maxSize: float) -> list:
    """
    Returns the position and the size of a geometry as fractions of the free area of its
    screen, from its top left corner, within the limits.

    Args:
        rect (QRect): The geometry of the window.
        area (QRect): The free area of the screen of the window.
        maxPosition (float): The largest fraction of the position.
        maxSize (float): The largest fraction of the size.

    Returns:
        list: The fractions x, y, width and height, rounded to four decimals.
    """
    def fraction(value, total, limit):
        """The value as a fraction of the total, between 0 and the limit."""
        return min(max(round(value / total, 4), 0.0), limit)
    return [fraction(rect.x() - area.left(), area.width(), maxPosition),
            fraction(rect.y() - area.top(), area.height(), maxPosition),
            fraction(rect.width(), area.width(), maxSize),
            fraction(rect.height(), area.height(), maxSize)]


def keepInsideScreen(window: QWidget, rect: QRect, screen: QScreen | None = None):
    """
    Gives the window the geometry, kept inside the free area of a screen.

    The size counts the minimum size of the window, which Qt would apply after the
    geometry. A window whose minimum size is larger than the free area is placed at its
    top left corner, so that its title bar stays inside.

    Args:
        window (QWidget): The window.
        rect (QRect): The geometry wanted.
        screen (QScreen | None, optional): The screen; the screen of the window when None.
    """
    screen = screen if screen is not None else window.screen()
    minimum = window.minimumSize().expandedTo(window.minimumSizeHint())
    wanted = QRect(rect.topLeft(), rect.size().expandedTo(minimum))
    window.setGeometry(fitToArea(wanted, screen.availableGeometry()))
