# SPDX-License-Identifier: GPL-3.0-or-later
"""The Moon Chase animation: its windows, its timer and its steps, with the real frames of LUCK.

The tests run on the ``offscreen`` platform: the windows are created and moved as on a desktop,
without being seen. The time of each step is fixed (``FixedClock``) so that the steps do not
depend on the speed of the computer.
"""
import random
from pathlib import Path

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel, QMainWindow, QWidget

import MyPackages
from MyPackages.AppPaths import AppPaths
from MyPackages import MoonChaseController as controllerModule
from MyPackages.MoonChaseController import MoonChaseController
from MyPackages.MoonChaseMotion import areaAt, dropSide
from MyPackages.MoonChaseOverlay import SpriteView, desktopOverlaySupported

spritesDir = AppPaths(Path(MyPackages.__file__).resolve().parent.parent).moonChaseDir


class FixedClock:
    """A clock whose every step lasts the same time."""

    def __init__(self, milliseconds=100):
        self.milliseconds = milliseconds

    def start(self):
        pass

    def restart(self):
        return self.milliseconds


@pytest.fixture
def host(qtbot):
    window = QMainWindow()
    window.resize(640, 480)
    qtbot.addWidget(window)
    window.show()
    return window


class TitledWindow(QMainWindow):
    """A window with a title bar holding the LUCK logo, as the main window of LUCK."""

    def __init__(self, logoX):
        super().__init__()
        self.resize(640, 480)
        self.fm_title = QWidget(self)
        self.fm_title.setGeometry(0, 0, 640, 40)
        self.fm_title.lbl_title = QLabel(self.fm_title)
        self.fm_title.lbl_title.setGeometry(logoX - 15, 5, 30, 30)


@pytest.fixture
def titled(qtbot):
    window = TitledWindow(305)
    qtbot.addWidget(window)
    window.show()
    return window


#The controllers of the running test
made = []


@pytest.fixture(autouse=True)
def stopped():
    """Every controller of a test is stopped at its end, even when the test fails."""
    yield
    while made:
        made.pop().stop()


def makeController(host, platformName='offscreen'):
    controller = MoonChaseController(spritesDir, host, random.Random(3), platformName)
    controller.clock = FixedClock()
    made.append(controller)
    return controller


def steps(controller, count):
    for _ in range(count):
        controller.tick()


def visibleViews():
    return [widget for widget in QApplication.topLevelWidgets() if isinstance(widget, SpriteView) and widget.isVisible()]


def testWaylandShowsTheAnimationInsideTheWindowOfLuck():
    assert desktopOverlaySupported('windows') and desktopOverlaySupported('xcb')
    assert not desktopOverlaySupported('wayland') and not desktopOverlaySupported('wayland-egl')


def testStartingShowsTheMoonAndLuckInWindowsThatTakeNoInput(host):
    controller = makeController(host)
    assert controller.start()
    assert controller.isRunning
    #The moon fades in from nothing: shown from the next step
    steps(controller, 1)
    assert set(visibleViews()) == {controller.wolfView, controller.ballView}
    for view in (controller.wolfView, controller.ballView):
        flags = view.windowFlags()
        for flag in (Qt.WindowType.WindowTransparentForInput, Qt.WindowType.WindowDoesNotAcceptFocus,
                     Qt.WindowType.Tool, Qt.WindowType.WindowStaysOnTopHint, Qt.WindowType.FramelessWindowHint):
            assert flags & flag
        assert view.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        assert view.focusPolicy() == Qt.FocusPolicy.NoFocus
    assert not controller.wolfView.isActiveWindow()
    controller.stop()


def testStoppingLeavesNoWindowNorTimer(host, qtbot):
    controller = makeController(host)
    for _ in range(5):
        assert controller.start()
        assert controller.screensWatched and controller.screenConnections
        steps(controller, 3)
        controller.stop()
        assert not controller.isRunning
        assert controller.wolfView is None and controller.ballView is None
        #The screens are no longer followed
        assert not controller.screensWatched and controller.screenConnections == []
    qtbot.wait(50)
    QApplication.sendPostedEvents(None, 0)
    assert visibleViews() == []
    assert not [widget for widget in QApplication.topLevelWidgets() if isinstance(widget, SpriteView)]
    controller.stop()


def testStartingTwiceKeepsOneAnimation(host):
    controller = makeController(host)
    controller.start()
    views = (controller.wolfView, controller.ballView)
    assert controller.start()
    assert (controller.wolfView, controller.ballView) == views
    controller.stop()


def testTheMoonComesOutOfTheLogoAndIsThrownTowardsTheNearerSide(titled):
    controller = makeController(titled)
    controller.start()
    assert controller.phase == 'moon'
    logo = titled.fm_title.lbl_title
    centre = logo.mapToGlobal(logo.rect().center().toPointF())
    assert controller.ball.x == pytest.approx(centre.x(), abs=1)
    assert controller.ball.y == pytest.approx(centre.y(), abs=controller.ball.radius)
    #It grows from the size of the logo
    assert controller.ballScale()[0] == pytest.approx(30 / controller.sheet.size('ball-glow').width(), abs=0.05)
    assert controller.ballLayers()[0][0] is controller.sheet.frames('ball-glow')[0]
    steps(controller, 8)
    assert controller.ballScale() == pytest.approx((1.0, 1.0), abs=0.01)
    steps(controller, 1)
    assert controller.phase == 'chase'
    side = dropSide(controller.areas(), centre.x())
    assert controller.ball.vx * side > 0
    #Thrown, its glow fades into the plain ball
    steps(controller, 9)
    assert controller.ballLayers() == [(controller.sheet.frames('ball')[0], 1.0)]


def testWithoutTheLogoTheMoonComesFromTheTopOfTheScreen(host):
    controller = makeController(host)
    controller.start()
    area = areaAt(controller.areas(), host.frameGeometry().center().x())
    assert controller.ball.y == pytest.approx(area[1] + controller.ball.radius)
    assert controller.ball.x == pytest.approx(host.frameGeometry().center().x(), abs=1)


def testLuckSitsBelowTheWindowThenChasesTheBallCatchesItAndPlays(titled):
    controller = makeController(titled)
    seen = []
    controller.wolfStateChanged.connect(seen.append)
    controller.start()
    assert controller.wolf.x == pytest.approx(controller.wolf.inside(titled.frameGeometry().center().x()))
    #He faces the side the moon will fall to
    assert controller.wolf.facing == dropSide(controller.areas(), controller.ball.x)
    steps(controller, 900)
    #He notices the ball, or it falls right to him
    assert seen[0] in ('attention', 'jump', 'catch')
    for state in ('run', 'catch', 'play', 'idle'):
        assert state in seen
    #After a catch he sits with the ball, then plays
    assert seen[seen.index('catch') + 1] in ('play', 'rest')


def testTheBallSquashesOnTheGroundAndItsShadowGrowsAsItComesDown(host):
    controller = makeController(host)
    controller.start()
    steps(controller, 9)
    assert controller.shadowView.isVisible()
    heights, shadows = [], []
    squashed = False
    for _ in range(200):
        controller.tick()
        ground = controller.ball.groundY
        #The shadow lies on the ground under the ball (none while Luck holds it)
        if controller.shadowView.isVisible():
            assert controller.shadowView.geometry().bottom() <= ground
            assert abs(controller.shadowView.geometry().center().x() - controller.ball.x) <= 2
        heights.append(controller.ball.height)
        shadows.append(controller.shadowView.width())
        if controller.squashLeft > 0:
            squashed = True
            scaleX, scaleY = controller.ballScale()
            assert scaleX > 1 > scaleY
            #Squashed, its bottom stays on the ground
            assert controller.ballView.geometry().bottom() == pytest.approx(ground, abs=3)
    assert squashed
    #The lowest ball has the widest shadow
    assert shadows[heights.index(min(heights))] == max(shadows)
    assert shadows[heights.index(max(heights))] == min(shadows)


def testLuckAndTheBallStayOnTheScreens(host):
    controller = makeController(host)
    controller.start()
    areas = controller.areas()
    for _ in range(900):
        controller.tick()
        wolf, ball = controller.wolfView.geometry(), controller.ballView.geometry()
        area = areaAt(areas, controller.wolf.x)
        assert area[0] <= wolf.left() and wolf.right() <= area[0] + area[2] + 1
        #His feet on the bottom of the available area
        assert controller.wolf.groundY == area[1] + area[3]
        assert any(a[0] <= ball.center().x() <= a[0] + a[2] and a[1] <= ball.top() and ball.bottom() <= a[1] + a[3]
                   for a in areas)
        if controller.shadowView.isVisible():
            shadow = controller.shadowView.geometry()
            assert any(a[0] <= shadow.center().x() <= a[0] + a[2] and shadow.bottom() <= a[1] + a[3] for a in areas)
    controller.stop()


def testLuckIsDrawnAtHisSizeAndMirroredWhenHeRunsLeft(host):
    controller = makeController(host)
    controller.start()
    assert controller.wolfView.height() == pytest.approx(controller.sheet.size('idle').height(), abs=1)
    assert controller.sheet.size('idle').height() == pytest.approx(controller.sheet.scale * 372, abs=1)
    controller.wolf.facing = -1
    controller.render()
    assert controller.wolfView.mirrored
    controller.stop()


def testWithoutTheDesktopTheMoonComesOutOfTheLogoInsideTheWindow(titled):
    controller = makeController(titled, 'wayland')
    controller.start()
    assert (controller.ball.x, controller.logoSize) == (pytest.approx(305, abs=1), 30)
    assert controller.ball.y == pytest.approx(20, abs=controller.ball.radius)
    assert controller.shadowView.parent() is titled


def testWithoutTheDesktopTheAnimationHappensInsideTheWindowOfLuck(host):
    controller = makeController(host, 'wayland')
    controller.start()
    assert controller.wolfView.parent() is host and controller.ballView.parent() is host
    assert controller.areas() == [(0.0, 0.0, 640.0, 480.0)]
    host.resize(500, 400)
    steps(controller, 200)
    assert controller.areas() == [(0.0, 0.0, 500.0, 400.0)]
    #His feet on the bottom of the window (the frame keeps a few transparent pixels below them)
    assert controller.wolf.groundY == 400
    assert controller.wolfView.geometry().bottom() <= 400 + 4
    assert 0 <= controller.wolfView.geometry().left() and controller.wolfView.geometry().right() <= 500
    assert controller.wolfView.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    controller.stop()


def testFramesThatCannotBeReadLeaveTheAnimationOff(host, tmp_path, caplog):
    controller = MoonChaseController(tmp_path, host, platformName='offscreen')
    assert not controller.start()
    assert not controller.isRunning
    assert 'Moon Chase cannot be read' in caplog.text or 'cannot be read' in caplog.text


def testAChangeOfTheScreensKeepsLuckAndTheBallOnThem(host, monkeypatch):
    controller = makeController(host)
    controller.start()
    controller.wolf.placeAt(5000)
    controller.ball.placeAt(5000, 100)
    smaller = [(0.0, 0.0, 800.0, 600.0)]
    monkeypatch.setattr(controller, 'areas', lambda: smaller)
    controller.screensChanged()
    assert 0 <= controller.wolf.x <= 800 and 0 <= controller.ball.x <= 800
    controller.stop()


def testTheStepsUseTheTimeThatPassedUpToALimit(host):
    controller = makeController(host)
    controller.start()
    controller.clock = FixedClock(5000)
    controller.tick()
    #A long pause counts as one short step: the moon does not jump to the end of its phase
    assert controller.phaseTime == pytest.approx(controllerModule.longestStep)
    controller.stop()


def enter(controller, state):
    """Put Luck in a state as the controller does."""
    previous = controller.states.state
    controller.states.enter(state)
    controller.enterState(previous)


def testTheJumpLiftsLuckOnAnArcInsideTheScreenAndBringsHimDown(host):
    controller = makeController(host)
    controller.start()
    steps(controller, 9)
    enter(controller, 'jump')
    ground = controller.wolf.groundY
    area = areaAt(controller.areas(), controller.wolf.x)
    lifts = []
    for _ in range(20):
        controller.tick()
        lifts.append(controller.lift())
        assert controller.wolfView.geometry().top() >= area[1]
        assert controller.wolfView.geometry().bottom() <= ground - controller.lift() + 4
    assert max(lifts) == pytest.approx(controllerModule.jumpPeak, rel=0.15)
    #Down on the ground at the end
    assert controller.lift() == 0 and controller.jumpTime is None


def testTheBallCaughtIsDrawnInTheMouthOfLuckThenPutInFrontOfHisPawsAndTappedAway(host):
    controller = makeController(host)
    controller.start()
    steps(controller, 9)
    controller.ball.placeAt(controller.wolf.x + controller.wolf.facing * 300, controller.wolf.groundY - 300)
    start = (controller.ball.x, controller.ball.y)
    enter(controller, 'catch')
    #He opens his mouth and the ball flies into it, without its shadow
    assert controller.wolfPlayer.shown == 'launch' and controller.ball.still
    controller.render()
    assert controller.ballView.isVisible() and not controller.shadowView.isVisible()
    assert controller.ballPoint() == pytest.approx(start)
    controller.wolfPlayer.bridgeElapsed = controller.wolfPlayer.bridgeSeconds * 0.999
    mouth = controller.mouthPoint(controllerModule.mouthAhead, controllerModule.mouthHeight)
    assert controller.ballPoint() == pytest.approx(mouth, abs=1)
    steps(controller, 1)
    #In his mouth: the frames draw it, the ball and its shadow are hidden
    assert controller.wolfPlayer.shown == 'catch'
    assert not controller.ballView.isVisible() and not controller.shadowView.isVisible()
    enter(controller, 'play')
    facing = controller.wolf.facing
    assert controller.ball.still and controller.ball.height == pytest.approx(0, abs=1e-9)
    assert (controller.ball.x - controller.wolf.x) * facing == pytest.approx(controllerModule.playAhead, abs=1)
    #He drops it: it falls from his mouth to its place in front of his paws, without its shadow yet
    assert controller.wolfPlayer.shown == 'release'
    controller.render()
    dropped = controller.mouthPoint(controllerModule.sitMouthAhead, controllerModule.sitMouthHeight)
    assert controller.ballPoint() == pytest.approx(dropped)
    assert controller.ballView.isVisible() and not controller.shadowView.isVisible()
    steps(controller, 1)
    assert controller.flight is None and controller.ballPoint() == (controller.ball.x, controller.ball.y)
    assert controller.shadowView.isVisible()
    #Placed by the middle of his frames: he does not leap forward when he starts to play
    assert abs(controller.wolfView.geometry().center().x() - controller.wolf.x) <= 2
    seen = []
    controller.wolfStateChanged.connect(seen.append)
    for _ in range(40):
        controller.tick()
        if seen:
            break
    #His paw came down on it: the ball goes away the way he faces, and he watches it
    assert seen == ['idle'] and not controller.ball.still
    assert controller.ball.vx * facing > 0 and controller.ball.vy < 0


def lieDown(controller, restSeconds):
    """Luck catches the ball and lies down with it beside him, for restSeconds."""
    controller.start()
    steps(controller, 9)
    enter(controller, 'catch')
    enter(controller, 'rest')
    controller.states.restSeconds = restSeconds
    #He drops the ball beside his nose and lies down
    assert [pose for pose, _ in controller.wolfPlayer.bridges] == ['release', 'lower']
    assert controller.ball.still and controller.ball.height == pytest.approx(0, abs=1e-9)
    assert (controller.ball.x - controller.wolf.x) * controller.wolf.facing == pytest.approx(controllerModule.restAhead, abs=1)


def throwAgain(controller):
    """Step until the moon, faded out and grown again, is thrown; returns the steps taken."""
    count = 0
    while controller.phase != 'chase':
        controller.tick()
        count += 1
        assert count < 100
    return count


def testNearTheEndOfTheRestTheBallFadesOutWithItsShadowAndLuckRests(titled):
    controller = makeController(titled)
    lieDown(controller, controllerModule.fadeSeconds + 2)
    while controller.phase == 'chase':
        assert controller.states.restLeft > controllerModule.fadeSeconds - 0.11
        controller.tick()
    #Three seconds before the end of his rest: the ball fades out where it lies
    assert controller.phase == 'fade' and controller.states.state == 'rest'
    assert controller.states.restLeft == pytest.approx(controllerModule.fadeSeconds, abs=0.11)
    place = (controller.ball.x, controller.ball.y)
    opacities, shadows = [], []
    while controller.phase == 'fade':
        opacities.append(controller.ballLayers()[0][1])
        shadows.append(controller.shadowLayer()[0][1])
        controller.tick()
        assert controller.states.state == 'rest'
    assert opacities == sorted(opacities, reverse=True) and opacities[0] == pytest.approx(1, abs=0.05)
    assert opacities[-1] == pytest.approx(0, abs=0.05)
    assert shadows == sorted(shadows, reverse=True) and shadows[-1] == pytest.approx(0, abs=0.05)
    assert controller.phase == 'moon' and place != (controller.ball.x, controller.ball.y)


def farPlace(controller):
    """A place on the ground of the screen of Luck, as far from him as it can be."""
    area = areaAt(controller.areas(), controller.wolf.x)
    left, right = area[0] + controller.ball.radius, area[0] + area[2] - controller.ball.radius
    return left if controller.wolf.x - left > right - controller.wolf.x else right


def testAfterTheFadeTheMoonComesOutOfTheLogoAndLuckWakesWhenTheBallComesNear(titled):
    controller = makeController(titled)
    seen = []
    controller.wolfStateChanged.connect(seen.append)
    lieDown(controller, 0.5)
    #The ball fades out and the moon comes out of the logo, at the size of the logo
    steps(controller, round(controllerModule.fadeSeconds / 0.1) + 1)
    logo = titled.fm_title.lbl_title
    centre = logo.mapToGlobal(logo.rect().center().toPointF())
    assert controller.phase == 'moon' and controller.states.state == 'rest'
    assert controller.ball.x == pytest.approx(centre.x(), abs=1)
    assert controller.ball.y == pytest.approx(centre.y(), abs=controller.ball.radius)
    assert controller.ballScale()[0] == pytest.approx(30 / controller.sheet.size('ball-glow').width(), abs=0.05)
    throwAgain(controller)
    #The ball rolls towards him from far away, hitting the ground on its way
    far = farPlace(controller)
    controller.ball.placeAt(far, controller.ball.groundY - controller.ball.radius - 60)
    controller.ball.vx, controller.ball.vy = (300.0 if far < controller.wolf.x else -300.0), 0.0
    seen.clear()
    hits = 0
    while controller.states.state == 'rest':
        assert seen == [] and controller.phaseTime < controllerModule.wakeLimit
        controller.tick()
        if controller.states.state == 'rest':
            assert not controller.ballNearLuck()
            hits += controller.ball.impact is not None and controller.ball.impact[0] == 'floor'
    #He rested through its hits far from him, and wakes as it comes near
    assert hits >= 1 and controller.ballNearLuck()
    assert seen == ['idle'] and controller.states.state == 'idle'
    assert [pose for pose, _ in controller.wolfPlayer.bridges] == ['wake', 'rise']
    assert controller.states.playedSeconds <= 0.1


def testABallHighAboveLuckDoesNotWakeHim(titled):
    controller = makeController(titled)
    lieDown(controller, 0.5)
    steps(controller, round(controllerModule.fadeSeconds / 0.1) + 1)
    throwAgain(controller)
    #Right above him, but higher than the distance that wakes him
    controller.ball.placeAt(controller.wolf.x, controller.ball.groundY - controller.ball.radius
                            - controllerModule.wakeDistance - 200)
    assert controller.ball.height > controllerModule.wakeDistance and not controller.ballNearLuck()
    controller.tick()
    assert controller.states.state == 'rest'


def testABallThatKeepsAwayWakesLuckAtTheLimit(titled, monkeypatch):
    controller = makeController(titled)
    lieDown(controller, 0.5)
    steps(controller, round(controllerModule.fadeSeconds / 0.1) + 1)
    throwAgain(controller)
    #A ball that keeps bouncing on the ground far from him
    controller.ball.placeAt(farPlace(controller), controller.ball.groundY - controller.ball.radius)
    assert controller.wolf.reach(controller.ball.x) > controllerModule.wakeDistance
    monkeypatch.setattr(controller.ball, 'update', lambda dt: setattr(controller.ball, 'impact', ('floor', 500.0)))
    count = 0
    while controller.states.state == 'rest':
        controller.tick()
        count += 1
        assert count < 300
    assert controllerModule.wakeLimit == 20.0
    assert controller.phaseTime == pytest.approx(controllerModule.wakeLimit, abs=0.15)


def testTheBallCannotBeCaughtWhileLuckRests(titled, monkeypatch):
    controller = makeController(titled)
    lieDown(controller, 0.5)
    steps(controller, round(controllerModule.fadeSeconds / 0.1) + 1)
    throwAgain(controller)
    controller.states.catchChance = 1.0
    monkeypatch.setattr(controller, 'ballAtMouth', lambda: True)
    monkeypatch.setattr(controller.ball, 'update', lambda dt: setattr(controller.ball, 'impact', None))
    steps(controller, 10)
    assert controller.states.state == 'rest' and not controller.ball.still


@pytest.mark.parametrize('logoX', [305, None])
def testInsideTheWindowTheMoonComesBackFromTheLogoOrTheTop(qtbot, logoX):
    window = TitledWindow(logoX) if logoX else QMainWindow()
    window.resize(640, 480)
    qtbot.addWidget(window)
    window.show()
    controller = makeController(window, 'wayland')
    lieDown(controller, 0.5)
    steps(controller, round(controllerModule.fadeSeconds / 0.1) + 1)
    assert controller.phase == 'moon'
    if logoX:
        assert (controller.ball.x, controller.logoSize) == (pytest.approx(305, abs=1), 30)
        assert controller.ball.y == pytest.approx(20, abs=controller.ball.radius)
    else:
        assert controller.ball.y == pytest.approx(controller.ball.radius)
    throwAgain(controller)
    while controller.states.state == 'rest':
        controller.tick()
    assert controller.states.state == 'idle'


def testFifteenMinutesOfPlayRestAndWakeLeaveNoWindowNorTimer(titled, qtbot):
    controller = makeController(titled)
    seen = []
    controller.wolfStateChanged.connect(seen.append)
    controller.start()
    rests = wakes = 0
    for _ in range(9000):
        before = controller.states.state
        controller.tick()
        state = controller.states.state
        if state == 'rest' and before != 'rest':
            rests += 1
        if before == 'rest' and state != 'rest':
            #He woke as the moon thrown again came near him, or at the limit
            wakes += 1
            assert state == 'idle' and controller.phase == 'chase' and not controller.ball.still
            assert controller.ballNearLuck() or controller.phaseTime >= controllerModule.wakeLimit
        if state == 'rest':
            assert controller.phase in ('chase', 'fade', 'moon')
    assert rests >= 2 and wakes >= 2
    assert 'return' not in seen
    controller.stop()
    qtbot.wait(50)
    QApplication.sendPostedEvents(None, 0)
    assert visibleViews() == [] and not controller.isRunning
    assert not [widget for widget in QApplication.topLevelWidgets() if isinstance(widget, SpriteView)]


def testEveryBridgePoseIsInTheFrames(host):
    controller = makeController(host)
    assert controller.loadSheet()
    poses = {pose for bridges in controllerModule.bridgePoses.values() for pose in bridges}
    for pose in poses | {'quarter', 'front', 'pivot'}:
        assert controller.sheet.has(pose) and len(controller.sheet.frames(pose)) == 1, pose


def testLuckTurnsRoundFacingTheScreenWhenHeSitsAndPivotsWhenHeRuns(host):
    controller = makeController(host)
    controller.start()
    steps(controller, 9)
    enter(controller, 'idle')
    controller.wolfPlayer.advance(1)
    old = controller.wolf.facing
    controller.wolf.facing = -old
    controller.turnRound()
    assert controller.wolfPlayer.bridges == [('quarter', old), ('front', 1), ('quarter', -old)]
    #He faces the old way first: the view is mirrored as the pose says
    controller.render()
    assert controller.wolfView.mirrored == (old < 0)
    controller.wolfPlayer.advance(0.3)
    assert not controller.wolfPlayer.bridging
    enter(controller, 'run')
    controller.wolf.facing = old
    controller.turnRound()
    assert controller.wolfPlayer.bridges == [('pivot', 1)]
    #Not again while a pose is shown
    controller.wolf.facing = -old
    controller.turnRound()
    assert controller.wolfPlayer.bridges == [('pivot', 1)]


def testTheJumpGathersHimOnTheGroundBeforeHeLeavesIt(host):
    controller = makeController(host)
    controller.start()
    steps(controller, 9)
    enter(controller, 'jump')
    assert controller.wolfPlayer.pixmap() is controller.sheet.frames('jump')[0]
    controller.jumpTime = controller.jumpGather * 0.9
    assert controller.lift() == 0
    controller.jumpTime = controller.jumpGather + 0.05
    assert controller.lift() > 0

