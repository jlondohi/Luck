# SPDX-License-Identifier: GPL-3.0-or-later
"""The messages of the status bar take its free width, and a long one scrolls.

``MyStatusLabel`` is tested alone with short pauses and steps, and in the real window: it
takes the place of the label of the interface file and the width the spacer took.
"""
import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF
from PyQt6.QtGui import QEnterEvent, QHelpEvent
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages import MyStatusLabel as statusLabelModule
from MyPackages.MyStatusLabel import MyStatusLabel

longText = 'The scheduled run 3 of Script 1 finished: its log is in the downloads folder of LUCK ' * 3


@pytest.fixture
def label(qtbot, monkeypatch):
    """A label 200 px wide that scrolls fast: steps of 1 ms and pauses of 40 ms."""
    monkeypatch.setattr(statusLabelModule, 'scrollStepMs', 1)
    monkeypatch.setattr(statusLabelModule, 'scrollStepPx', 20)
    monkeypatch.setattr(statusLabelModule, 'scrollPauseMs', 40)
    label = MyStatusLabel()
    qtbot.addWidget(label)
    label.setFixedWidth(200)
    label.setToolTip('Current status')
    #Away from the pointer, which would stop the scroll
    label.move(400, 400)
    label.show()
    qtbot.waitExposed(label)
    return label


def hover(label, inside: bool):
    if inside:
        QApplication.sendEvent(label, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(label.mapToGlobal(QPoint(5, 5)))))
    else:
        QApplication.sendEvent(label, QEvent(QEvent.Type.Leave))


def testAMessageThatFitsDoesNotScroll(label, qtbot):
    label.setText('Connected')
    qtbot.wait(100)

    assert label.overflow() == 0
    assert label.offset == 0
    assert not label.scrollTimer.isActive() and not label.pauseTimer.isActive()


def testALongMessageWaitsThenScrollsToItsEndAndStartsOver(label, qtbot):
    label.setText(longText)
    assert label.overflow() > 0
    assert label.offset == 0 and label.pauseTimer.isActive()

    qtbot.waitUntil(lambda: label.offset == label.overflow(), timeout=10000)
    #At its end it stays still, then shows the start again
    assert label.pauseTimer.isActive() and not label.scrollTimer.isActive()
    qtbot.waitUntil(lambda: label.offset == 0, timeout=10000)
    assert label.pauseTimer.isActive()


def testTheScrollShowsAnotherPartOfTheMessage(label, qtbot):
    label.setText(longText)
    start = label.grab().toImage()

    qtbot.waitUntil(lambda: label.offset == label.overflow(), timeout=10000)

    assert label.grab().toImage() != start


def testANewMessageStartsFromItsStart(label, qtbot):
    label.setText(longText)
    qtbot.waitUntil(lambda: label.offset > 0, timeout=10000)

    label.setText(longText + ' again')

    assert label.offset == 0 and label.pauseTimer.isActive() and not label.scrollTimer.isActive()


def testTheMouseOverTheMessageStopsTheScroll(label, qtbot):
    label.setText(longText)
    qtbot.waitUntil(lambda: label.offset > 0, timeout=10000)
    hover(label, True)
    stopped = label.offset

    qtbot.wait(150)
    assert label.offset == stopped

    hover(label, False)
    qtbot.waitUntil(lambda: label.offset != stopped, timeout=10000)


def testAMessageThatFitsAfterAResizeStopsScrolling(label, qtbot):
    label.setText(longText)
    qtbot.waitUntil(lambda: label.offset > 0, timeout=10000)

    label.setFixedWidth(label.fontMetrics().horizontalAdvance(longText) + 40)
    qtbot.wait(100)

    assert label.offset == 0
    assert not label.scrollTimer.isActive() and not label.pauseTimer.isActive()


def testTheTooltipOfACutMessageShowsItWhole(label, monkeypatch):
    shown = []
    monkeypatch.setattr(statusLabelModule.QToolTip, 'showText', lambda position, text, *args: shown.append(text))
    tooltipEvent = QHelpEvent(QEvent.Type.ToolTip, QPoint(5, 5), label.mapToGlobal(QPoint(5, 5)))

    label.setText(longText)
    QApplication.sendEvent(label, tooltipEvent)
    label.setText('Connected')
    QApplication.sendEvent(label, tooltipEvent)

    #Only the cut message: one that fits shows the tooltip of the label as a QLabel does
    assert shown == [f'{longText}\n\nCurrent status']
    assert label.toolTip() == 'Current status'


def testTheStatusBarOfTheWindowGivesItsFreeWidthToTheMessages(mainWindow, qtbot):
    label = mainWindow.lbl_status
    bar = label.parentWidget()
    layout = bar.layout()
    mainWindow.resize(2000, 700)
    qtbot.waitUntil(lambda: bar.width() > 1900, timeout=10000)

    assert isinstance(label, MyStatusLabel)
    assert label.objectName() == 'lbl_status'
    assert label.toolTip() == mainWindow.i18nNes('tooltips', 'sb5')
    others = sum(layout.itemAt(index).geometry().width() for index in range(layout.count())
                 if layout.itemAt(index).widget() is not label)
    #The label takes what the buttons and the frame of the right side leave
    assert label.width() >= bar.width() - others - 2 * layout.spacing() * layout.count()
    assert label.width() > 1000


def testALongMessageOfTheWindowScrolls(mainWindow, qtbot):
    mainWindow.resize(900, 700)
    label = mainWindow.lbl_status

    label.setText(longText)

    assert label.overflow() > 0
    assert label.pauseTimer.isActive()
