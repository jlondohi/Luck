"""The LUCK icon of the title bar is at the center of every window (LUCK-119).

In the layout, between two equal spacers, the icon was centered between the last menu
and the first button, which have different widths on each side. The real MainWindow of
test_MainWindow is used (temporary user folder, mocked ODBC), with its title bar and
those of the copy and unlinked results windows.
"""
import polars as pl
import pytest
from PyQt6.QtWidgets import QApplication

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
    covered = [button for button in titleBar.findChildren(type(titleBar.bt_close))
               if button.isVisible() and button.geometry().intersects(icon.geometry())]
    assert icon.isHidden() == bool(covered)
