# SPDX-License-Identifier: GPL-3.0-or-later
"""
The label of the messages of the status bar (``MyStatusLabel``): it takes the free width of the
bar, and a message longer than that width scrolls to show what is missing.
"""
from PyQt6.QtCore import QEvent, QTimer, Qt
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QLabel, QSizePolicy, QToolTip

#Milliseconds between two steps of the scroll, and pixels of each step
scrollStepMs = 30
scrollStepPx = 1
#Milliseconds the message stays still at its start and at its end
scrollPauseMs = 1500
#Pixels kept free at the right of a message that does not fit, so that it does not touch
##what follows the label
scrollEndMarginPx = 12


class MyStatusLabel(QLabel):
    """
    A label whose text, when it is wider than the label, scrolls from right to left: it stays
    still a moment at its start, moves until its end is shown, stays still again and starts over.
    It stops while the pointer is over it, and its tooltip then shows the whole message (with
    the tooltip given to the label). A message that fits is shown as a ``QLabel`` shows it.

    Attributes:
        offset (int): Pixels the text is moved to the left.
        scrollTimer (QTimer): Moves the text one step.
        pauseTimer (QTimer): The pause at the start and at the end.
        hovered (bool): Whether the pointer is over the label.
    """

    def __init__(self, parent=None):
        """
        Initializes the label, expanding in width, without a message.

        Args:
            parent (QWidget, optional): Parent widget. Defaults to None.
        """
        super().__init__(parent)
        self.offset = 0
        self.hovered = False
        self.scrollTimer = QTimer(self)
        self.scrollTimer.setInterval(scrollStepMs)
        self.scrollTimer.timeout.connect(self.scrollStep)
        self.pauseTimer = QTimer(self)
        self.pauseTimer.setSingleShot(True)
        self.pauseTimer.setInterval(scrollPauseMs)
        self.pauseTimer.timeout.connect(self.endPause)
        policy = self.sizePolicy()
        policy.setHorizontalPolicy(QSizePolicy.Policy.Expanding)
        self.setSizePolicy(policy)

    @classmethod
    def replacing(cls, label):
        """
        Returns a new label that takes the place of `label` in its layout, with its name, sizes,
        alignment, indent, text and tooltip, and deletes `label`. The new label takes the free
        width of the layout (stretch 1).

        Args:
            label (QLabel): The label of the interface file.
        """
        parent = label.parentWidget()
        new = cls(parent)
        new.setObjectName(label.objectName())
        new.setMinimumSize(label.minimumSize())
        new.setMaximumSize(label.maximumSize())
        new.setAlignment(label.alignment())
        new.setIndent(label.indent())
        new.setLineWidth(label.lineWidth())
        new.setText(label.text())
        new.setToolTip(label.toolTip())
        layout = parent.layout()
        layout.replaceWidget(label, new)
        layout.setStretchFactor(new, 1)
        label.deleteLater()
        return new

    #Function to tell how far the text can move
    def overflow(self, *args) -> int:
        """
        Pixels the text moves to show its end, with ``scrollEndMarginPx`` free after it; 0 when
        it fits.
        """
        textWidth = self.fontMetrics().horizontalAdvance(self.text()) + self.textIndent()
        width = self.contentsRect().width()
        if textWidth <= width:
            return 0
        return textWidth + scrollEndMarginPx - width

    #Function to read the indent of the text
    def textIndent(self, *args) -> int:
        """The indent of the text in pixels (none when the indent is not set)."""
        return max(self.indent(), 0)

    #Functions that start and stop the scroll
    def restartScroll(self, *args):
        """Shows the start of the text and, when it does not fit, waits before scrolling."""
        self.offset = 0
        self.scrollTimer.stop()
        self.pauseTimer.stop()
        if self.overflow() > 0:
            self.pauseTimer.start()
        self.update()

    def endPause(self, *args):
        """
        At the end of a pause: at the start of the text, the scroll begins; at its end, the
        text goes back to its start and pauses again.
        """
        if self.overflow() == 0:
            self.restartScroll()
        elif self.offset >= self.overflow():
            self.restartScroll()
        elif not self.hovered:
            self.scrollTimer.start()

    def scrollStep(self, *args):
        """Moves the text one step; at its end, stops and pauses."""
        if self.hovered:
            return
        limit = self.overflow()
        self.offset = min(self.offset + scrollStepPx, limit)
        if self.offset >= limit:
            self.scrollTimer.stop()
            self.pauseTimer.start()
        self.update()

    #Function linked to every message
    def setText(self, text, *args):
        """
        Shows `text` from its start; it scrolls when it does not fit.

        Args:
            text (str): The message.
        """
        super().setText(text)
        self.restartScroll()

    #Events
    def resizeEvent(self, event, *args):
        """Shows the text from its start after a resize: it may fit now, or no longer."""
        super().resizeEvent(event)
        self.restartScroll()

    def enterEvent(self, event, *args):
        """Stops the scroll while the pointer is over the label."""
        self.hovered = True
        super().enterEvent(event)

    def leaveEvent(self, event, *args):
        """Goes on with the scroll when the pointer leaves the label."""
        self.hovered = False
        super().leaveEvent(event)
        if self.overflow() > 0 and not self.scrollTimer.isActive() and not self.pauseTimer.isActive():
            self.pauseTimer.start()

    def event(self, event, *args):
        """
        Shows, as the tooltip of a message that does not fit, the whole message followed by the
        tooltip given to the label.
        """
        if event.type() == QEvent.Type.ToolTip and self.overflow() > 0:
            text = '\n\n'.join(part for part in (self.text(), self.toolTip()) if part)
            QToolTip.showText(event.globalPos(), text, self)
            return True
        return super().event(event)

    def paintEvent(self, event, *args):
        """Paints the text moved by ``offset`` when it does not fit; else as a ``QLabel``."""
        if self.overflow() == 0:
            super().paintEvent(event)
            return
        painter = QPainter(self)
        rect = self.contentsRect()
        painter.setClipRect(rect.adjusted(0, 0, -scrollEndMarginPx, 0))
        painter.setPen(self.palette().color(self.foregroundRole()))
        rect.setLeft(rect.left() + self.textIndent() - self.offset)
        rect.setWidth(self.fontMetrics().horizontalAdvance(self.text()) + 1)
        painter.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.text())
        painter.end()
