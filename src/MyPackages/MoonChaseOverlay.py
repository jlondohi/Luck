# SPDX-License-Identifier: GPL-3.0-or-later
"""
Moon Chase: the windows that show Luck and the ball over the desktop.

Each one is a small transparent window the size of its frame, moved across the desktop, not a
window that covers every screen: the system only has to compose a few hundred pixels. They have
no frame, no taskbar entry and no focus, stay above the ordinary windows and let the mouse pass
through (``WindowTransparentForInput``); a later game, dragging the ball, only has to remove
that flag from the window of the ball.

Where the desktop does not let an application place its windows (Wayland), ``SpriteView`` is a
child of the window of LUCK instead, and the animation happens inside it.
"""
from PyQt6.QtCore import QPointF, QRect, QRectF, QSizeF, Qt
from PyQt6.QtGui import QGuiApplication, QPainter, QPixmap
from PyQt6.QtWidgets import QWidget


def desktopOverlaySupported(platformName: str | None = None) -> bool:
    """
    Whether windows can be placed anywhere on the desktop and kept above the others.

    Wayland does not let an application choose where its windows go, nor keep them above the
    others: the animation then stays inside the window of LUCK.

    Args:
        platformName (str | None): The Qt platform; the one in use when None.

    Returns:
        bool: False on Wayland.
    """
    name = platformName if platformName is not None else QGuiApplication.platformName()
    return not name.lower().startswith('wayland')


class SpriteView(QWidget):
    """A transparent window, or a child widget, that paints one or more frames."""

    def __init__(self, parent: QWidget | None = None):
        """
        Args:
            parent (QWidget | None): None for a window over the desktop; the window of LUCK to
                show the frames inside it.
        """
        super().__init__(parent)
        if parent is None:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                                | Qt.WindowType.WindowStaysOnTopHint
                                | Qt.WindowType.WindowTransparentForInput
                                | Qt.WindowType.WindowDoesNotAcceptFocus
                                | Qt.WindowType.NoDropShadowWindowHint)
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        #Frames to paint, bottom first: (pixmap, opacity)
        self.layers = []
        self.mirrored = False
        #Horizontal and vertical scale of the frames (the ball squashed by a bounce)
        self.scale = (1.0, 1.0)

    def showFrames(self, layers: list[tuple[QPixmap, float]], topLeft: QPointF, mirrored: bool = False,
                   scale: tuple[float, float] = (1.0, 1.0)):
        """
        Paint frames at a place: the window takes the size of the largest one, scaled.

        Args:
            layers (list[tuple[QPixmap, float]]): The frames and their opacity, bottom first.
            topLeft (QPointF): Top left corner, in desktop coordinates for a window, in the
                coordinates of the parent for a child.
            mirrored (bool): Painted facing left instead of right.
            scale (tuple[float, float]): Horizontal and vertical scale of the frames.
        """
        scale = (round(scale[0], 2), round(scale[1], 2))
        layers = [(pixmap, round(opacity, 2)) for pixmap, opacity in layers if pixmap is not None and opacity > 0]
        if not layers:
            self.layers = []
            self.hide()
            return
        width = max(pixmap.deviceIndependentSize().width() for pixmap, _ in layers) * scale[0]
        height = max(pixmap.deviceIndependentSize().height() for pixmap, _ in layers) * scale[1]
        geometry = QRect(round(topLeft.x()), round(topLeft.y()), max(1, round(width)), max(1, round(height)))
        #Nothing changed (Luck sitting, the ball paused): nothing is painted again
        keys = [(pixmap.cacheKey(), opacity) for pixmap, opacity in layers]
        if (not self.isHidden() and geometry == self.geometry() and mirrored == self.mirrored
                and scale == self.scale and keys == [(pixmap.cacheKey(), opacity) for pixmap, opacity in self.layers]):
            return
        self.layers = layers
        self.mirrored = mirrored
        self.scale = scale
        if geometry != self.geometry():
            self.setGeometry(geometry)
        if self.isHidden():
            self.show()
            if self.parent() is not None:
                self.raise_()
        self.update()

    def paintEvent(self, event):
        """The frames, centred in the view and scaled, mirrored when Luck runs to the left."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.mirrored:
            painter.translate(self.width(), 0)
            painter.scale(-1, 1)
        for pixmap, opacity in self.layers:
            size = pixmap.deviceIndependentSize()
            size = QSizeF(size.width() * self.scale[0], size.height() * self.scale[1])
            painter.setOpacity(opacity)
            painter.drawPixmap(QRectF(QPointF((self.width() - size.width()) / 2, (self.height() - size.height()) / 2),
                                      size), pixmap, QRectF(pixmap.rect()))
        painter.end()
