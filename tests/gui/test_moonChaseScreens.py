# SPDX-License-Identifier: GPL-3.0-or-later
"""Moon Chase on two screens of different scales, as a desktop with a laptop and a monitor.

The main screen is at the right, at a scale of 125 %, and the second screen at its left, in
portrait at 100 %. The animation starts at the logo of the window of LUCK, on the screen of
the window, and the ball and Luck may then run from one screen to the other: they never get
lost outside the screens. The screens are a configuration file of the ``offscreen``
platform, in a separate process.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

#Second screen at the left, in portrait; main screen at its right, at 125 %. The path of
##the file cannot hold a drive letter: ':' separates the options of the platform
twoScales = {'screens': [
    {'name': 'Second', 'x': 0, 'y': 0, 'width': 1080, 'height': 1920, 'logicalDpi': 96, 'logicalBaseDpi': 96,
     'dpr': 1},
    {'name': 'Main', 'x': 1080, 'y': 0, 'width': 1920, 'height': 1080, 'logicalDpi': 96, 'logicalBaseDpi': 96,
     'dpr': 1.25}]}

#Steps of 100 ms: five minutes of animation for each screen of the window
stepCount = 3000

chaseScript = r'''
import json, random, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from PyQt6.QtWidgets import QApplication, QLabel, QMainWindow, QWidget
import MyPackages
from MyPackages.AppPaths import AppPaths
from MyPackages.MoonChaseController import MoonChaseController
from MyPackages.MoonChaseMotion import areaAt

class FixedClock:
    def start(self):
        pass

    def restart(self):
        return 100

def inside(area, x, y):
    return area[0] <= x <= area[0] + area[2] and area[1] <= y <= area[1] + area[3]

app = QApplication([])
spritesDir = AppPaths(Path(MyPackages.__file__).resolve().parent.parent).moonChaseDir
results = {}
for name in ('Main', 'Second'):
    screen = next(screen for screen in QApplication.screens() if screen.name() == name)
    #A window with the LUCK logo at the middle of its title bar, at the middle of the screen
    window = QMainWindow()
    window.resize(640, 480)
    window.fm_title = QWidget(window)
    window.fm_title.setGeometry(0, 0, 640, 40)
    window.fm_title.lbl_title = QLabel(window.fm_title)
    window.fm_title.lbl_title.setGeometry(305, 5, 30, 30)
    free = screen.availableGeometry()
    window.move(free.center().x() - 320, free.center().y() - 240)
    window.show()
    app.processEvents()
    logo = window.fm_title.lbl_title
    logoCentre = logo.mapToGlobal(logo.rect().center().toPointF())
    controller = MoonChaseController(spritesDir, window, random.Random(0), 'offscreen')
    controller.clock = FixedClock()
    controller.start()
    areas = controller.areas()
    screenArea = [float(free.x()), float(free.y()), float(free.width()), float(free.height())]
    result = {'windowScreen': window.screen().name(), 'screenArea': screenArea,
              'moon': [controller.ball.x, controller.ball.y], 'logo': [logoCentre.x(), logoCentre.y()],
              'moonArea': list(areaAt(areas, controller.ball.x)), 'ballOutside': 0, 'wolfOutside': 0,
              'ballAreas': [], 'wolfAreas': []}
    for _ in range(int(sys.argv[2])):
        controller.tick()
        ball = controller.ballView.geometry().center()
        if not any(inside(area, ball.x(), ball.y()) for area in areas):
            result['ballOutside'] += 1
        wolfArea = areaAt(areas, controller.wolf.x)
        if not inside(wolfArea, controller.wolf.x, controller.wolf.groundY) \
                or controller.wolf.groundY != wolfArea[1] + wolfArea[3]:
            result['wolfOutside'] += 1
        for key, x in (('ballAreas', controller.ball.x), ('wolfAreas', controller.wolf.x)):
            area = list(areaAt(areas, x))
            if area not in result[key]:
                result[key].append(area)
    controller.stop()
    window.close()
    results[name] = result
print(json.dumps(results))
'''


@pytest.fixture(scope='module')
def sourcesFolder():
    """The folder of the sources, for the module-scoped animation."""
    return Path(__file__).resolve().parents[2] / 'src'


@pytest.fixture(scope='module')
def chase(sourcesFolder, tmp_path_factory):
    """The animation started from a window on each screen, and five minutes of steps."""
    folder = tmp_path_factory.mktemp('screens')
    (folder / 'screens.json').write_text(json.dumps(twoScales), encoding='utf-8')
    environment = dict(os.environ, QT_QPA_PLATFORM='offscreen:configfile=screens.json')
    result = subprocess.run([sys.executable, '-c', chaseScript, str(sourcesFolder), str(stepCount)], cwd=folder,
                            env=environment, capture_output=True, text=True, timeout=110)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize('screen', ['Main', 'Second'])
def testTheMoonComesOutOfTheLogoOnTheScreenOfTheWindow(chase, screen):
    result = chase[screen]
    assert result['windowScreen'] == screen
    assert result['moon'][0] == pytest.approx(result['logo'][0], abs=1)
    assert result['moonArea'] == result['screenArea']


@pytest.mark.parametrize('screen', ['Main', 'Second'])
def testTheBallAndLuckNeverLeaveTheScreens(chase, screen):
    #The screens have different heights: Luck stands on the bottom of the screen under him
    result = chase[screen]
    assert result['ballOutside'] == 0
    assert result['wolfOutside'] == 0


@pytest.mark.parametrize('screen', ['Main', 'Second'])
def testTheBallAndLuckMayRunOnToTheOtherScreen(chase, screen):
    #Decided with the developer: the play follows the ball from one screen to the other
    result = chase[screen]
    assert len(result['ballAreas']) == 2
    assert len(result['wolfAreas']) == 2
