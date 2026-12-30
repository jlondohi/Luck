# SPDX-License-Identifier: GPL-3.0-or-later
"""The windows of LUCK are placed inside the free area of a screen.

The free area (``QScreen.availableGeometry``) leaves out the taskbar. The main window opens
from fractions of the free area of the screen where it was closed, with its title bar and
its status bar inside it, whatever side the taskbar is on; the unlinked results window and
the copy windows stay inside the free area of the screen of their window. On ``offscreen``
the free area is the whole screen: a taskbar is simulated by replacing
``QScreen.availableGeometry``. The two screens are a configuration file of the
``offscreen`` platform, in a separate process. The real MainWindow of test_MainWindow is
used (temporary user folder, mocked ODBC).
"""
import json
import os
import subprocess
import sys

import polars as pl
import pytest
from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QScreen
from PyQt6.QtWidgets import QApplication, QPushButton

from MyPackages.ResultCopyWindow import ResultCopyWindow
from MyPackages.utils import screen_placement
from MyPackages.utils.screen_placement import (fitToArea, fractionsOfArea, geometryFromFractions,
                                               screenNamed, secondWindowGeometry)
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

#Free area of a screen of 1920 x 1080 with a taskbar of 48 px on each side
taskbarAreas = {
    'bottom': QRect(0, 0, 1920, 1032),
    'top': QRect(0, 48, 1920, 1032),
    'left': QRect(48, 0, 1872, 1080),
    'right': QRect(0, 0, 1872, 1080),
}
#Saved geometries: the default, the largest allowed, the corner and a size larger than any
savedGeometries = [[0.1, 0.1, 0.6, 0.7], [0.3, 0.3, 0.7, 0.7], [0.0, 0.0, 0.3, 0.3], [0.2, 0.25, 1.5, 1.5]]


@pytest.fixture(params=sorted(taskbarAreas))
def taskbarArea(request, monkeypatch):
    """The free area of every screen, with the taskbar on one side."""
    area = taskbarAreas[request.param]
    monkeypatch.setattr(QScreen, 'availableGeometry', lambda screen: QRect(area))
    return area


def testFitToAreaMovesTheRectangleInside():
    area = QRect(0, 48, 800, 752)
    assert fitToArea(QRect(100, 0, 300, 200), area) == QRect(100, 48, 300, 200)
    assert fitToArea(QRect(700, 700, 300, 200), area) == QRect(500, 600, 300, 200)
    assert fitToArea(QRect(-50, 100, 300, 200), area) == QRect(0, 100, 300, 200)
    assert fitToArea(QRect(100, 100, 300, 200), area) == QRect(100, 100, 300, 200)


def testFitToAreaMakesALargerRectangleSmaller():
    area = QRect(48, 0, 752, 800)
    assert fitToArea(QRect(0, 0, 1000, 900), area) == area


def testFractionsAreOfTheFreeAreaFromItsCorner():
    area = QRect(-1280, 40, 1280, 1000)
    rect = geometryFromFractions([0.25, 0.1, 0.5, 0.6], area)
    assert rect == QRect(-960, 140, 640, 600)
    assert fractionsOfArea(rect, area, 0.3, 0.7) == [0.25, 0.1, 0.5, 0.6]


def testFractionsKeepTheirLimits():
    area = QRect(0, 0, 1000, 1000)
    assert fractionsOfArea(QRect(-100, 600, 900, 1000), area, 0.3, 0.7) == [0.0, 0.3, 0.7, 0.7]


def testAPositionOnTheLeftSideLeavesAMargin():
    assert geometryFromFractions([0.0, 0.0, 0.3, 0.3], QRect(48, 0, 752, 800)).x() == 98


def testAnUnknownScreenIsTheMainScreen(qapp):
    assert screenNamed('No such screen') is qapp.primaryScreen()
    assert screenNamed('') is qapp.primaryScreen()
    assert screenNamed(qapp.primaryScreen().name()) is qapp.primaryScreen()


@pytest.mark.parametrize('saved', savedGeometries)
def testTheMainWindowOpensInsideTheFreeArea(mainWindow, taskbarArea, saved):
    mainWindow.cfg_session.index['prede_geo'] = list(saved)
    mainWindow.initWindow()
    geometry = mainWindow.geometry()
    #The whole window is inside: its title bar at the top and its status bar at the bottom
    assert taskbarArea.contains(geometry), (geometry, taskbarArea)
    assert geometry.width() > 0 and geometry.height() > 0


def testAWindowLargerThanTheFreeAreaKeepsItsTitleBarInside(mainWindow, monkeypatch):
    area = QRect(0, 48, 800, 552)
    monkeypatch.setattr(QScreen, 'availableGeometry', lambda screen: QRect(area))
    mainWindow.cfg_session.index['prede_geo'] = [0.3, 0.3, 0.7, 0.7]
    mainWindow.initWindow()
    assert mainWindow.geometry().topLeft() == area.topLeft()


def testTheSavedGeometryIsOfTheFreeArea(mainWindow, taskbarArea):
    mainWindow.cfg_session.index['prede_geo'] = [0.2, 0.1, 0.7, 0.7]
    mainWindow.initWindow()
    mainWindow.rememberGeometry()
    assert mainWindow.cfg_session.index['prede_geo'] == pytest.approx([0.2, 0.1, 0.7, 0.7], abs=0.002)
    assert mainWindow.cfg_session.index['prede_screen'] == mainWindow.screen().name()


def testTheUnlinkedWindowStaysInsideTheFreeArea(mainWindow, taskbarArea):
    #The main window takes the whole free area, as when it is maximized
    mainWindow.setGeometry(taskbarArea)
    window = mainWindow.unlinkResults()
    assert taskbarArea.contains(window.geometry()), (window.geometry(), taskbarArea)


def testASecondWindowOpensBelowTheCornerOfTheFirst():
    area = QRect(0, 0, 1920, 1032)
    assert secondWindowGeometry(QRect(100, 100, 1200, 800), area) == QRect(140, 140, 1200, 800)


def testASecondWindowOverAMaximizedOneIsMadeSmaller():
    #Moving it back inside the free area would cover the first window again
    area = QRect(0, 48, 1920, 1032)
    assert secondWindowGeometry(area, area) == QRect(40, 88, 1880, 992)


def testASecondWindowNearTheEdgeIsMadeSmallerOnlyThere():
    area = QRect(0, 0, 1920, 1032)
    assert secondWindowGeometry(QRect(800, 100, 1120, 800), area) == QRect(840, 140, 1080, 800)


def testWhenTheSystemPlacesTheWindowItIsSmallerOnEverySide():
    #Wayland ignores the position: the first window shows around the second wherever it goes
    area = QRect(0, 0, 1920, 1032)
    assert secondWindowGeometry(area, area, placedBySystem=True) == QRect(40, 40, 1840, 952)


def testTheUnlinkedWindowLeavesTheMaximizedMainWindowVisible(mainWindow, taskbarArea):
    mainWindow.setGeometry(taskbarArea)
    window = mainWindow.unlinkResults()
    assert window.geometry() != mainWindow.geometry()
    assert window.geometry().topLeft() == taskbarArea.topLeft() + QPoint(40, 40)
    assert taskbarArea.contains(window.geometry())


@pytest.mark.parametrize('taskbarArea', ['bottom'], indirect=True)
def testOnWaylandTheUnlinkedWindowIsSmallerThanTheMainWindow(mainWindow, monkeypatch, taskbarArea):
    import MyPackages.UnlinkedResultsWindow as unlinkedModule
    monkeypatch.setattr(unlinkedModule, 'usesSystemWindowMoves', lambda: True)
    mainWindow.setGeometry(QRect(100, 100, 1200, 800))
    window = mainWindow.unlinkResults()
    assert (window.width(), window.height()) == (1120, 720)


def testTheCopyWindowStaysInsideTheFreeArea(mainWindow, taskbarArea):
    mainWindow.setGeometry(taskbarArea)
    copyWindow = ResultCopyWindow(mainWindow, pl.DataFrame({'a': [1, 2]}), 'select', 'Script 1')
    assert taskbarArea.contains(copyWindow.geometry()), (copyWindow.geometry(), taskbarArea)
    copyWindow.close()


#Two screens: the main screen and a second screen at its right. The offscreen platform
#makes the screen at the top left the main screen
twoScreens = {'screens': [
    {'name': 'Main', 'x': 0, 'y': 0, 'width': 1920, 'height': 1080, 'logicalDpi': 96, 'logicalBaseDpi': 96, 'dpr': 1},
    {'name': 'Second', 'x': 1920, 'y': 0, 'width': 1280, 'height': 1024, 'logicalDpi': 96, 'logicalBaseDpi': 96,
     'dpr': 1}]}

twoScreensScript = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QWidget
from MyPackages.utils import window_methods

class Session:
    def __init__(self, index):
        self.index = index

class Window(QWidget):
    initWindow = window_methods.initWindow
    rememberGeometry = window_methods.rememberGeometry

app = QApplication([])
results = {}
for screenName in ('Second', 'Gone', ''):
    window = Window(None, Qt.WindowType.FramelessWindowHint)
    window.parentWindow = window
    window.cfg_session = Session({'prede_geo': [0.25, 0.1, 0.5, 0.6], 'prede_screen': screenName})
    window.initWindow()
    window.show()
    app.processEvents()
    geometry = window.geometry()
    window.rememberGeometry()
    results[screenName] = {'screen': window.screen().name(),
                           'geometry': [geometry.x(), geometry.y(), geometry.width(), geometry.height()],
                           'saved': window.cfg_session.index['prede_geo'],
                           'savedScreen': window.cfg_session.index['prede_screen']}
    window.close()
print(json.dumps(results))
'''


def testTheMainWindowOpensOnTheScreenWhereItWasClosed(srcPath, tmp_path):
    (tmp_path / 'screens.json').write_text(json.dumps(twoScreens), encoding='utf-8')
    #The configuration file is relative: the platform arguments are separated by colons
    environment = dict(os.environ, QT_QPA_PLATFORM='offscreen:configfile=screens.json')
    result = subprocess.run([sys.executable, '-c', twoScreensScript, str(srcPath)], cwd=tmp_path,
                            env=environment, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    results = json.loads(result.stdout.strip().splitlines()[-1])
    second = results['Second']
    assert second['screen'] == 'Second'
    assert second['geometry'] == [1920 + 320, 102, 640, 614]
    #Saved from the corner of its own screen, not limited to the main screen
    assert second['saved'] == pytest.approx([0.25, 0.1, 0.5, 0.6], abs=0.002)
    assert second['savedScreen'] == 'Second'
    #A screen that is no longer connected, or none saved: the main screen
    for screenName in ('Gone', ''):
        assert results[screenName]['screen'] == 'Main'
        assert results[screenName]['geometry'] == [480, 108, 960, 648]
        assert results[screenName]['savedScreen'] == 'Main'


def shiftedRestore(window, monkeypatch, shift=48):
    """Makes the restore of the window move it to the right, as Windows does."""
    showNormal = type(window).showNormal

    def restore():
        showNormal(window)
        window.move(window.x() + shift, window.y())
    monkeypatch.setattr(window, 'showNormal', restore)


def testTheRestoreFromTheTitleBarPutsBackTheGeometry(mainWindow, monkeypatch):
    monkeypatch.setattr(screen_placement, 'restoreKeepsGeometry', True)
    monkeypatch.setattr(sys.modules['MyPackages.MyTitleBar'], 'restoreKeepsGeometry', True)
    mainWindow.show()
    mainWindow.setGeometry(100, 80, 1000, 650)
    normal = mainWindow.geometry()
    shiftedRestore(mainWindow, monkeypatch)
    titleBar = mainWindow.fm_title
    titleBar.maximizeWindow()
    assert mainWindow.isMaximized()
    titleBar.restoreWindow()
    assert not mainWindow.isMaximized()
    assert mainWindow.geometry() == normal
    #The geometry is used once: a later restore leaves the window where the system puts it
    mainWindow.showMaximized()
    titleBar.restoreWindow()
    assert mainWindow.geometry().x() == normal.x() + 48


def testOtherSystemsKeepTheRestoreOfTheSystem(mainWindow, monkeypatch):
    monkeypatch.setattr(sys.modules['MyPackages.MyTitleBar'], 'restoreKeepsGeometry', False)
    mainWindow.show()
    mainWindow.setGeometry(100, 80, 1000, 650)
    shiftedRestore(mainWindow, monkeypatch)
    mainWindow.fm_title.maximizeWindow()
    mainWindow.fm_title.restoreWindow()
    assert mainWindow.geometry().x() == 148


def testTheMainWindowFitsANarrowScreen(mainWindow):
    #A vertical screen of 1080 px, with a taskbar of 48 px at a side
    minimum = mainWindow.minimumSize().expandedTo(mainWindow.minimumSizeHint())
    assert minimum.width() <= 840 and minimum.height() <= 560
    mainWindow.show()
    mainWindow.resize(840, 560)
    QApplication.processEvents()
    assert mainWindow.width() == 840
    #Every button of the title bar and of the status bar is inside the window
    window = mainWindow.geometry()
    for button in mainWindow.findChildren(QPushButton):
        if button.isVisible() and (button.window() is mainWindow):
            rect = QRect(button.mapTo(mainWindow, QPoint(0, 0)), button.size())
            assert rect.right() < window.width() and rect.left() >= 0, (button.objectName(), rect)
