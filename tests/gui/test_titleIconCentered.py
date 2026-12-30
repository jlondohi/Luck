# SPDX-License-Identifier: GPL-3.0-or-later
"""The LUCK icon of the title bar is at the center of every window.

In the layout, between two equal spacers, the icon was centered between the last menu
and the first button, which have different widths on each side. The real MainWindow of
test_MainWindow is used (temporary user folder, mocked ODBC), with its title bar and
those of the copy and unlinked results windows.
"""
import polars as pl
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QPushButton

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def iconCenterOffset(window):
    """Horizontal distance between the center of the icon and the center of the window."""
    QApplication.processEvents()
    icon = window.fm_title.lbl_title
    iconCenter = icon.mapTo(window, icon.rect().center()).x()
    return iconCenter - window.rect().center().x()


def copyWindow(window):
    window.tabWidget.setCurrentIndex(1)
    window.current_result.loadData(pl.DataFrame({'id': [1]}), 'result')
    return window.copyResultsToWindow()


@pytest.mark.parametrize('width', [900, 1200, 1600])
def testTheIconIsAtTheCenterOfTheMainWindow(mainWindow, width):
    mainWindow.resize(width, 700)

    assert mainWindow.fm_title.lbl_title.isVisible()
    assert abs(iconCenterOffset(mainWindow)) <= 2


@pytest.mark.parametrize('openWindow', [copyWindow, lambda window: window.unlinkResults()])
def testTheIconIsAtTheCenterOfTheSecondaryWindows(mainWindow, openWindow):
    secondary = openWindow(mainWindow)
    for width in (1100, 1400):
        secondary.resize(width, 500)
        assert secondary.fm_title.lbl_title.isVisible(), width
        assert abs(iconCenterOffset(secondary)) <= 2, width


def testTheIconIsHiddenWhenItWouldCoverAButton(mainWindow):
    titleBar = mainWindow.fm_title
    mainWindow.resize(300, 400)
    QApplication.processEvents()
    titleBar.resize(300, titleBar.height())
    titleBar.centerTitleIcon()

    icon = titleBar.lbl_title
    #Any button of the bar: the window buttons, the menus and the button of the hidden menus
    covered = [button for button in titleBar.findChildren(QPushButton, options=Qt.FindChildOption.FindDirectChildrenOnly)
               if button.isVisible() and button.geometry().intersects(icon.geometry())]
    assert icon.isHidden() == bool(covered)


def testTheIconDoesNotCoverAButtonShownAfterTheResize(mainWindow):
    #The unlinked results window shows the buttons of the main window after its size is set:
    #the layout moves the buttons without a resize of the bar, and the icon follows
    window = mainWindow.unlinkResults()
    titleBar = window.fm_title
    for width in range(700, 1000, 20):
        titleBar.bt_downloads.hide()
        window.resize(width, 560)
        QApplication.processEvents()
        titleBar.bt_downloads.show()
        QApplication.processEvents()
        icon = titleBar.lbl_title
        covered = [button.objectName() for button in
                   titleBar.findChildren(QPushButton, options=Qt.FindChildOption.FindDirectChildrenOnly)
                   if button.isVisible() and button.geometry().intersects(icon.geometry())]
        assert icon.isHidden() or not covered, (width, covered)
    window.close()
