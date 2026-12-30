# SPDX-License-Identifier: GPL-3.0-or-later
"""The resizable frameless windows of LUCK get their frame from ``WindowFrame``.

The main window, the window of the unlinked results and the copy windows have the flags of a
frameless window with the system menu and the minimize and maximize of the system, their
edges (``WindowEdges``) and their title bar attached to the frame. A copy window keeps the
flags when its pin changes its parent. The real MainWindow of test_MainWindow is used
(temporary user folder, mocked ODBC).
"""
import polars as pl
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMainWindow

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.WindowEdges import WindowEdges
from MyPackages.WindowFrame import WindowFrame, frameFlags
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def framedWindow(kind, mainWindow):
    """The window of the given kind."""
    if kind == 'main':
        return mainWindow
    if kind == 'unlinked':
        return mainWindow.unlinkResults()
    return ResultCopyWindow(mainWindow, pl.DataFrame({'a': [1, 2]}), 'select', 'Script 1')


def hasFrameFlags(window):
    """Whether the window has every flag of the frame."""
    return (window.windowFlags() & frameFlags) == frameFlags


@pytest.mark.parametrize('kind', ['main', 'unlinked', 'copy'])
def testTheWindowsHaveTheFrameOfLuck(mainWindow, kind):
    window = framedWindow(kind, mainWindow)
    frame = window.windowFrame
    assert isinstance(frame, WindowFrame)
    assert frame.window is window
    assert hasFrameFlags(window)
    assert isinstance(frame.edges, WindowEdges)
    assert window.windowEdges is frame.edges
    assert frame.titleBar is window.fm_title


def testTheCopyKeepsTheFrameWhenItsPinChangesItsParent(mainWindow):
    copyWindow = framedWindow('copy', mainWindow)
    copyWindow.show()
    copyWindow.bt_pin.setChecked(True)
    QApplication.processEvents()
    assert copyWindow.parentWidget() is mainWindow
    assert hasFrameFlags(copyWindow)
    copyWindow.bt_pin.setChecked(False)
    QApplication.processEvents()
    assert copyWindow.parentWidget() is None
    assert hasFrameFlags(copyWindow)
    copyWindow.close()


def testAFrameGivesTheFlagsAndTheEdges(qapp):
    window = QMainWindow()
    finished = []
    frame = WindowFrame(window, onResizeFinished=lambda: finished.append(True))
    assert hasFrameFlags(window)
    assert window.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert frame.edges.onResizeFinished is not None
    assert frame.titleBar is None
    frame.edges.onResizeFinished()
    assert finished == [True]
    window.deleteLater()
