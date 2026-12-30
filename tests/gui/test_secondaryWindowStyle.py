# SPDX-License-Identifier: GPL-3.0-or-later
"""The copy and unlinked results windows take the style of the main window.

The theme styles the main window by the names of its frames: a bordered
'centralFrame' with the title bar 'fm_title', the work area 'fm_principal' and the
status bar 'fm_bar' as siblings. The secondary windows had the title bar inside
'fm_principal', so the rule '#fm_principal QFrame' gave it the background of the work
area, and they had no 'centralFrame' nor 'fm_bar'. The colors painted by Qt are
compared with those of the main window. The real MainWindow of test_MainWindow is used
(temporary user folder, mocked ODBC).
"""
import polars as pl
import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QApplication, QFrame, QLabel

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def openCopyWindow(window):
    window.tabWidget.setCurrentIndex(1)
    window.current_result.loadData(pl.DataFrame({'id': [1]}), 'result')
    return window.copyResultsToWindow()


def openUnlinkedWindow(window):
    return window.unlinkResults()


def frame(window, name):
    return window.findChild(QFrame, name)


def backgroundColor(widget):
    """
    Color painted by Qt at the first point of the widget where no child is drawn: a label
    without text paints nothing (the label of the messages of the main window takes the free
    width of its status bar).
    """
    QApplication.processEvents()
    image = widget.grab().toImage()
    y = widget.height() // 2
    for x in range(2, widget.width() - 2):
        child = widget.childAt(QPoint(x, y))
        if child is None or (isinstance(child, QLabel) and not child.text()):
            return image.pixelColor(x, y).name()
    raise AssertionError(f'{widget.objectName()} has no point without children')


@pytest.mark.parametrize('openWindow, withStatusBar', [(openCopyWindow, False), (openUnlinkedWindow, True)])
def testTheFramesAreThoseOfTheMainWindow(mainWindow, openWindow, withStatusBar):
    secondary = openWindow(mainWindow)

    centralFrame = secondary.centralWidget()
    assert centralFrame.objectName() == 'centralFrame'
    assert secondary.fm_title.parentWidget() is centralFrame
    assert frame(secondary, 'fm_principal').parentWidget() is centralFrame
    #The title bar is not inside the work area (the cause of the wrong background)
    assert frame(frame(secondary, 'fm_principal'), 'fm_title') is None
    assert (frame(secondary, 'fm_bar') is not None) == withStatusBar


@pytest.mark.parametrize('openWindow', [openCopyWindow, openUnlinkedWindow])
def testTheTitleBarAndTheFramesHaveTheColorsOfTheMainWindow(mainWindow, openWindow):
    secondary = openWindow(mainWindow)
    secondary.resize(800, 600)

    assert backgroundColor(secondary.fm_title) == backgroundColor(mainWindow.fm_title)
    assert backgroundColor(frame(secondary, 'fm_principal')) == backgroundColor(mainWindow.fm_principal)
    assert backgroundColor(secondary.fm_title) != backgroundColor(frame(secondary, 'fm_principal'))
    statusBar = frame(secondary, 'fm_bar')
    if statusBar is not None:
        #Without a message, the label of the messages shows the color of the bar
        mainWindow.lbl_status.setText('')
        assert backgroundColor(statusBar) == backgroundColor(mainWindow.fm_bar)
