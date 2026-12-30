# SPDX-License-Identifier: GPL-3.0-or-later
"""
Moon Chase: the controller that starts, plays and stops the animation.

While the computer is kept awake (Settings > Keep computer awake) and Settings > Show Luck is
checked, the blue moon comes out of the LUCK logo of the title bar and falls towards the nearer
side of the screen, losing its glow; it bounces there and down to the bottom edge of the screen,
and keeps bouncing. Luck, sitting on that edge below the window of LUCK, notices it and chases it
to where it comes down; he catches it at his mouth, jumping for it when it comes down within his
reach, sits with it, drops it in front of his paws and taps it away to chase it again. After a
few minutes he lies down with the ball beside him. A few seconds before he wakes up, the ball
fades out where it lies, the moon comes out of the logo again and falls; Luck gets up when it
comes near him.

Bridge poses join the states (``bridgePoses``): Luck opens his mouth as the ball comes to it, drops
it, lies down and gets up; he turns round through a pose facing the screen when he sits, and
through a quick pivot when he runs.

One timer moves everything, about 30 times a second, and only while the animation is shown;
``stop`` stops it, closes the windows and leaves nothing behind. The phases of the ball:

- ``moon``: the glowing moon grows out of the logo;
- ``chase``: the ball is thrown, its glow fades, it bounces and Luck plays with it;
- ``fade``: near the end of the rest of Luck, the ball beside him fades out, then the moon comes
  out of the logo again.

The ball squashes when it hits the ground and stretches when it falls fast, and its shadow on
the ground grows and darkens as it comes down: it looks like a ball, not a disc in the air.

Over the desktop the screens are read from Qt and followed when they change. Where windows
cannot be placed on the desktop (``desktopOverlaySupported``) the animation is shown inside the
window of LUCK, whose inside is then the only area.
"""
import logging
import math
import random
from pathlib import Path

from PyQt6.QtCore import QElapsedTimer, QObject, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QWidget

from MyPackages.MoonChaseMotion import BouncingBall, WolfMotion, WolfStates, areaAt, clamp, dropSide, touches
from MyPackages.MoonChaseOverlay import SpriteView, desktopOverlaySupported
from MyPackages.MoonChaseSprites import FramePlayer, SpriteSheet

#Height of Luck sitting, as drawn on the screen (logical pixels)
wolfHeight = 160
tickInterval = 33               #ms, about 30 frames a second
moonSeconds = 0.8               #the moon grows out of the logo
glowSeconds = 0.8               #the glow of the thrown moon fades: the ball remains
squashSeconds = 0.09            #the ball squashed by a hit on the ground
squashDepth = 0.25              #share of its height lost by the hardest squash
hardestHit = 1400.0             #px/s: a hit this fast squashes the ball the most
#The shadow: its sizes (shares of the width of the ball, from high to low) and darkness
shadowSizes = [0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15]
shadowFade = 600.0              #px: higher than this, the shadow is the faintest
#Where Luck catches the ball, from the frames: the centre of the ball ahead of the centre of Luck
##and above the ground, and how near it has to be
mouthAhead = 165.0
mouthHeight = 100.0
catchReach = 45.0
catchTolerance = 45.0
jumpPeak = 110.0                #px: the highest point of a jump
jumpRange = 260.0               #px ahead of his mouth: a ball coming down there is jumped for
#Where the ball leaves his mouth when he sits with it (the last frames of catch)
sitMouthAhead = 50.0
sitMouthHeight = 114.0
playAhead = 100.0               #the ball in front of his paws while he plays (his tap reaches 130)
restAhead = 151.0               #the ball beside his nose while he rests
tapFrame = 2                    #the frame of play where his paw comes down on the ball
tapAfter = 0.6                  #s of play before the tap: one round of the frames first
tapSpeedX = (350.0, 650.0)      #px/s: the ball tapped away
tapSpeedY = (300.0, 800.0)
fadeSeconds = 3.0               #the ball beside Luck fades out before the end of his rest
#Luck wakes up when the ball thrown again is this near him, along the ground and above it: the
##distance at which he watches it without running, so he does not run off as he gets up
wakeDistance = WolfStates.startDistance
wakeLimit = 20.0                #s after the throw: Luck wakes up even if the ball never came near
#A ball nearer than this to Luck, ahead or behind, does not turn him round while he sits
turnDeadZone = 40.0
#The bridge poses shown when Luck goes from one state to another, in order
bridgePoses = {
    ('idle', 'catch'): ['launch'],
    ('run', 'catch'): ['launch'],
    ('jump', 'catch'): ['launch'],
    ('catch', 'play'): ['release'],
    ('catch', 'rest'): ['release', 'lower'],
    ('rest', 'idle'): ['wake', 'rise'],
}
#A frame whose time is longer than this (a paused computer, a busy LUCK) counts as this
longestStep = 0.1


class MoonChaseController(QObject):
    """Starts, plays and stops the animation of Luck and the ball."""

    #The state of Luck changed (idle, attention, run)
    wolfStateChanged = pyqtSignal(str)

    def __init__(self, spritesDir: Path, host: QWidget, rng: random.Random | None = None,
                 platformName: str | None = None):
        """
        Args:
            spritesDir (Path): Folder of ``sprites.yaml`` and the frames.
            host (QWidget): The window of LUCK: its screen is where the animation starts, and
                its inside where it happens when the desktop cannot be used.
            rng (random.Random | None): Source of randomness; a seeded one in the tests.
            platformName (str | None): The Qt platform; the one in use when None.
        """
        super().__init__(host)
        self.spritesDir = Path(spritesDir)
        self.host = host
        self.rng = rng or random.Random()
        self.onDesktop = desktopOverlaySupported(platformName)
        self.sheet = None
        self.timer = QTimer(self)
        self.timer.setInterval(tickInterval)
        self.timer.timeout.connect(self.tick)
        self.clock = QElapsedTimer()
        self.wolfView = self.ballView = self.shadowView = None
        self.wolfPlayer = None
        self.shadowFrames = []
        self.phase = None
        self.phaseTime = 0.0
        self.screensWatched = False
        self.screenConnections = []
        self.states = None

    @property
    def isRunning(self) -> bool:
        """Whether the animation is shown."""
        return self.timer.isActive()

    def loadSheet(self) -> bool:
        """Read the frames the first time; False (logged) when they cannot be read."""
        if self.sheet is None:
            try:
                sheet = SpriteSheet(self.spritesDir)
                sheet.scale = wolfHeight / sheet.states['idle']['size'][1]
                for state in ('idle', 'attention', 'run', 'jump', 'catch', 'play', 'rest', 'ball', 'ball-glow'):
                    if not sheet.has(state) or not sheet.frames(state):
                        raise KeyError(state)
            except (OSError, ValueError, KeyError, TypeError) as error:
                logging.warning('The frames of Moon Chase cannot be read from %s: %r', self.spritesDir, error)
                return False
            self.sheet = sheet
            self.shadowFrames = [shadowFrame(sheet.size('ball').width() * share) for share in shadowSizes]
        return True

    def areas(self) -> list[tuple[float, float, float, float]]:
        """Where the animation can happen: the available area of every screen, or the window of LUCK."""
        if not self.onDesktop:
            return [(0.0, 0.0, float(self.host.width()), float(self.host.height()))]
        areas = []
        for screen in QGuiApplication.screens():
            rect = screen.availableGeometry()
            areas.append((float(rect.x()), float(rect.y()), float(rect.width()), float(rect.height())))
        return areas or [(0.0, 0.0, 800.0, 600.0)]

    def logoPoint(self) -> tuple[float, float, float]:
        """
        Where the moon comes from: the centre of the LUCK logo of the title bar and its size.

        Over the desktop the point is on the desktop; inside the window of LUCK, in the window.
        When the logo is not shown (a minimized window, a very narrow one, a window without it),
        the moon comes from the top of the screen above the middle of the window.

        Returns:
            tuple[float, float, float]: x, y and the size of the logo.
        """
        titleBar = getattr(self.host, 'fm_title', None)
        logo = getattr(titleBar, 'lbl_title', None)
        if logo is not None and logo.isVisible() and not self.host.isMinimized():
            centre = QPointF(logo.rect().center())
            point = logo.mapToGlobal(centre) if self.onDesktop else logo.mapTo(self.host, centre)
            return point.x(), point.y(), float(logo.width())
        if self.onDesktop:
            x = float(self.host.frameGeometry().center().x())
            area = areaAt(self.areas(), x)
            x = clamp(x, area[0], area[0] + area[2])
        else:
            area = self.areas()[0]
            x = area[2] / 2
        return x, area[1], 0.0

    def start(self) -> bool:
        """
        Show the animation: the moon coming out of the logo of LUCK and Luck sitting below the
        window.

        Returns:
            bool: False when the frames cannot be read (the animation is not shown).
        """
        if self.isRunning:
            return True
        if not self.loadSheet():
            return False
        parent = None if self.onDesktop else self.host
        #The shadow first: the wolf and the ball are shown above it
        self.shadowView = SpriteView(parent)
        self.wolfView = SpriteView(parent)
        self.ballView = SpriteView(parent)
        self.wolfPlayer = FramePlayer(self.sheet, self)
        self.wolfPlayer.finished.connect(self.wolfFinished)
        self.stateFinished = False
        self.jumpTime = None
        #The ball carried by a bridge pose: (pose, start, end), or None
        self.flight = None
        areas = self.areas()
        wolfSize = self.sheet.size('run')
        ballSize = self.sheet.size('ball')
        self.ball = BouncingBall(areas, ballSize.width() / 2, self.rng)
        self.wolf = WolfMotion(areas, wolfSize.width() / 2)
        #The moon on the logo; Luck below the middle of the window, facing where it will fall
        logoX, logoY, self.logoSize = self.logoPoint()
        self.ball.placeAt(logoX, logoY)
        self.dropSide = dropSide(areas, self.ball.x)
        self.wolf.placeAt(float(self.host.frameGeometry().center().x()) if self.onDesktop else areas[0][2] / 2)
        self.wolf.facing = self.dropSide
        self.lastFacing = self.wolf.facing
        self.squashLeft, self.squashStrength = 0.0, 0.0
        self.states = WolfStates(self.rng)
        self.wolfPlayer.play('idle')
        self.jumpSeconds = len(self.sheet.frames('jump')) / self.sheet.fps('jump')
        #The first frame of the jump gathers him on the ground: the arc starts after it
        self.jumpGather = 1 / self.sheet.fps('jump')
        self.phase, self.phaseTime = 'moon', 0.0
        self.watchScreens(True)
        self.clock.start()
        self.timer.start()
        self.render()
        return True

    def stop(self):
        """Hide the animation, stop the timer and remove the windows."""
        self.timer.stop()
        self.watchScreens(False)
        for view in (self.shadowView, self.wolfView, self.ballView):
            if view is not None:
                view.hide()
                view.deleteLater()
        self.wolfView = self.ballView = self.shadowView = None
        if self.wolfPlayer is not None:
            self.wolfPlayer.deleteLater()
            self.wolfPlayer = None
        self.phase = None

    def watchScreens(self, watch: bool):
        """Follow the screens added, removed or changed (only over the desktop)."""
        if not self.onDesktop or watch == self.screensWatched:
            return
        app = QGuiApplication.instance()
        if watch:
            #The connections are kept: a screen added later was never connected, and one removed
            ##is gone with its connection
            self.screenConnections = [app.screenAdded.connect(self.screensChanged),
                                      app.screenRemoved.connect(self.screensChanged)]
            for screen in QGuiApplication.screens():
                self.screenConnections.append(screen.availableGeometryChanged.connect(self.screensChanged))
        else:
            for connection in self.screenConnections:
                QObject.disconnect(connection)
            self.screenConnections = []
        self.screensWatched = watch

    def screensChanged(self, *args):
        """The screens changed: Luck and the ball stay on the screens there are now."""
        if not self.isRunning:
            return
        if self.onDesktop:
            self.watchScreens(False)
            self.watchScreens(True)
        self.ball.setAreas(self.areas())
        self.wolf.setAreas(self.areas())

    def wolfFinished(self, state: str):
        """The frames of a state played once ended (attention, jump)."""
        if self.states is not None and state == self.states.state:
            self.stateFinished = True

    def lift(self) -> float:
        """
        How high Luck is above the ground in a jump: a parabola over the frames of the jump, after
        the first one, which gathers him on the ground.
        """
        if self.jumpTime is None:
            return 0.0
        share = clamp((self.jumpTime - self.jumpGather) / (self.jumpSeconds - self.jumpGather), 0.0, 1.0)
        return 4 * jumpPeak * share * (1 - share)

    def onGroundOfLuck(self) -> bool:
        """Whether the ball is over the same ground as Luck (not on a screen at another height)."""
        return abs(self.ball.groundY - self.wolf.groundY) < 1

    def ballAtMouth(self) -> bool:
        """Whether the ball is at the mouth of Luck, where he catches it."""
        if self.ball.still or self.phase != 'chase' or not self.onGroundOfLuck():
            return False
        mouthX = self.wolf.x + self.wolf.facing * mouthAhead
        height = self.ball.groundY - self.ball.y
        return abs(self.ball.x - mouthX) < catchReach and abs(height - mouthHeight - self.lift()) < catchTolerance

    def ballToJumpFor(self) -> bool:
        """Whether the ball comes down ahead of Luck, higher than his mouth but within a jump."""
        if self.ball.still or self.phase != 'chase' or self.ball.vy <= 0 or not self.onGroundOfLuck():
            return False
        ahead = (self.ball.x - self.wolf.x - self.wolf.facing * mouthAhead) * self.wolf.facing
        height = self.ball.groundY - self.ball.y
        return -20 <= ahead <= jumpRange and mouthHeight + catchTolerance <= height <= mouthHeight + jumpPeak + 2 * catchTolerance

    def catchPlace(self) -> float:
        """
        Where Luck runs: his mouth under the place where the ball comes down to it, from the side
        he is on, or from the other side when the edge of the screen leaves no room.
        """
        landing = self.ball.predictX(mouthHeight)
        side = 1 if self.wolf.x < landing else -1
        place = landing - side * mouthAhead
        if abs(self.wolf.inside(place) - place) > 20:
            place = landing + side * mouthAhead
        return place

    def mouthPoint(self, ahead: float, height: float) -> tuple[float, float]:
        """A point ahead of Luck and above the ground, on the screen (his mouth)."""
        return self.wolf.x + self.wolf.facing * ahead, self.wolf.groundY - height - self.lift()

    def enterState(self, previous: str):
        """Luck entered a new state: play its bridge poses and its frames, and do what it starts."""
        state = self.states.state
        bridges = bridgePoses.get((previous, state), [])
        self.stateFinished = False
        self.flight = None
        if state == 'jump':
            self.jumpTime = 0.0
        elif state == 'catch':
            #In his mouth: the frames draw it; while he opens it, the ball flies into it
            if 'launch' in bridges:
                self.flight = ('launch', (self.ball.x, self.ball.y), self.mouthPoint(mouthAhead, mouthHeight))
            self.ball.still = True
        elif state in ('play', 'rest'):
            self.ball.restAt(self.wolf.x + self.wolf.facing * (playAhead if state == 'play' else restAhead))
            self.tapped = False
            if 'release' in bridges:
                #He drops it: it falls from his mouth to its place on the ground
                self.flight = ('release', self.mouthPoint(sitMouthAhead, sitMouthHeight), (self.ball.x, self.ball.y))
        self.wolfPlayer.play(state, [(pose, None) for pose in bridges])
        self.wolfStateChanged.emit(state)

    def ballNearLuck(self) -> bool:
        """Whether the ball is within ``wakeDistance`` of Luck, along the ground and above it."""
        return math.hypot(self.wolf.reach(self.ball.x), self.ball.height) <= wakeDistance

    def wakeUp(self):
        """Luck gets up after resting, through the bridge poses that wake and raise him."""
        self.states.wake()
        self.enterState('rest')

    def turnRound(self):
        """
        Luck faces the other way: a bridge pose shows him turning, facing the screen while he sits,
        in a quick pivot while he runs or jumps. Not during another bridge pose.
        """
        old, new = self.lastFacing, self.wolf.facing
        self.lastFacing = new
        if old == new or self.wolfPlayer.bridging:
            return
        state = self.states.state
        if state in ('idle', 'attention'):
            self.wolfPlayer.insert([('quarter', old), ('front', 1), ('quarter', new)])
        elif state in ('run', 'jump'):
            self.wolfPlayer.insert([('pivot', 1)])

    def tick(self):
        """One step of the animation: the phases of the ball, the moves and the frames."""
        dt = min(self.clock.restart() / 1000, longestStep)
        #The frames first, for the time that passed: a state entered in this step then starts
        ##with its first bridge pose shown, not with part of its time already gone
        self.wolfPlayer.advance(dt)
        if self.flight is not None and self.wolfPlayer.shown != self.flight[0]:
            self.flight = None
        if not self.onDesktop:
            #The window of LUCK may have been resized
            self.ball.setAreas(self.areas())
            self.wolf.setAreas(self.areas())
        self.phaseTime += dt
        if self.phase == 'moon' and self.phaseTime >= moonSeconds:
            #The moon is thrown towards the nearer side of the screen
            self.phase, self.phaseTime = 'chase', 0.0
            self.dropSide = dropSide(self.ball.areas, self.ball.x)
            self.ball.throw(self.ball.x, self.ball.y, self.dropSide)
        elif self.phase == 'fade' and self.phaseTime >= fadeSeconds:
            #Faded out beside Luck: the moon comes out of the logo again, as at the start
            logoX, logoY, self.logoSize = self.logoPoint()
            self.ball.placeAt(logoX, logoY)
            self.phase, self.phaseTime = 'moon', 0.0
        elif self.phase == 'chase':
            self.ball.update(dt)
            self.squashLeft = max(0.0, self.squashLeft - dt)
            hitFloor = self.ball.impact is not None and self.ball.impact[0] == 'floor'
            if hitFloor:
                self.squashLeft = squashSeconds
                self.squashStrength = min(1.0, self.ball.impact[1] / hardestHit)
            if self.states.state == 'rest':
                if self.ball.still and self.flight is None and self.states.restLeft <= fadeSeconds:
                    #His rest ends soon: the ball beside him fades out where it lies
                    self.phase, self.phaseTime = 'fade', 0.0
                elif not self.ball.still and (self.ballNearLuck() or self.phaseTime >= wakeLimit):
                    #The ball thrown again came near him, or kept away for too long
                    self.wakeUp()
        place = self.catchPlace() if self.phase == 'chase' else self.ball.x
        if self.phase == 'chase':
            previous = self.states.state
            if self.states.update(self.wolf.reach(place), self.wolf.speed, self.stateFinished,
                                  self.ballAtMouth(), self.ballToJumpFor(), dt):
                self.enterState(previous)
        state = self.states.state
        if state in ('run', 'jump'):
            self.wolf.update(dt, place)
        else:
            self.wolf.update(dt, None)
            if state in ('idle', 'attention') and not self.ball.still:
                self.wolf.faceTowards(self.ball.x, turnDeadZone)
        self.turnRound()
        if state == 'play' and not self.tapped and self.states.stateTime >= tapAfter and self.wolfPlayer.index == tapFrame:
            #His paw comes down on the ball: it goes away and he chases it again
            self.tapped = True
            self.ball.kick(self.wolf.facing * self.rng.uniform(*tapSpeedX), -self.rng.uniform(*tapSpeedY))
            self.states.kicked()
            self.enterState('play')
        if self.jumpTime is not None:
            self.jumpTime += dt
            if self.jumpTime >= self.jumpSeconds:
                self.jumpTime = None
        self.render()

    def ballPoint(self) -> tuple[float, float]:
        """
        Where the centre of the ball is drawn: where it is, or on its way while a bridge pose carries
        it (into his mouth in a straight line, falling from it to the ground).
        """
        if self.flight is None:
            return self.ball.x, self.ball.y
        pose, (fromX, fromY), (toX, toY) = self.flight
        share = self.wolfPlayer.bridgeShare
        fall = share * share if pose == 'release' else share
        return fromX + (toX - fromX) * share, fromY + (toY - fromY) * fall

    def ballLayers(self):
        """The ball as it is shown now: the glow of the moon, fading into the plain ball as it falls."""
        glow, plain = self.sheet.frames('ball-glow')[0], self.sheet.frames('ball')[0]
        if self.phase == 'chase' and self.states.state == 'catch':
            #In the mouth of Luck: the frames draw it, once it has flown into it
            return [(plain, 1.0)] if self.flight is not None else []
        if self.phase == 'fade':
            return [(plain, max(0.0, 1 - self.phaseTime / fadeSeconds))]
        if self.phase == 'moon':
            return [(glow, min(1.0, 0.3 + self.phaseTime / moonSeconds))]
        if self.phaseTime < glowSeconds:
            share = self.phaseTime / glowSeconds
            return [(plain, share), (glow, 1 - share)]
        return [(plain, 1.0)]

    def ballScale(self) -> tuple[float, float]:
        """
        The horizontal and vertical scale of the ball: the moon growing out of the logo, the ball
        squashed by a hit on the ground, then stretched when it falls or rises fast.
        """
        if self.phase == 'moon':
            start = min(1.0, self.logoSize / self.sheet.size('ball-glow').width())
            share = min(1.0, self.phaseTime / moonSeconds)
            #It grows fast first, then settles at its size
            grown = start + (1 - start) * (1 - (1 - share) ** 2)
            return grown, grown
        if self.phase == 'fade' or self.ball.still:
            return 1.0, 1.0
        if self.squashLeft > 0:
            depth = squashDepth * self.squashStrength * self.squashLeft / squashSeconds
            return 1 + depth, 1 - depth
        #In steps of 0.02: the ball is painted again only when the stretch changes visibly
        stretch = round(min(0.12, abs(self.ball.vy) / 10000) * 50) / 50
        return 1 - stretch / 2, 1 + stretch

    def shadowLayer(self):
        """The shadow of the ball on the ground: bigger and darker as the ball comes down."""
        if self.phase not in ('chase', 'fade') or self.states.state == 'catch' or self.flight is not None:
            return []
        near = clamp(1 - self.ball.height / shadowFade, 0.0, 1.0)
        frame = self.shadowFrames[round(near * (len(self.shadowFrames) - 1))]
        darkness = 0.15 + 0.4 * near
        if self.phase == 'fade':
            #It fades out with the ball
            darkness *= max(0.0, 1 - self.phaseTime / fadeSeconds)
        #In steps of 0.05: the shadow is painted again only when it changes visibly
        return [(frame, round(darkness * 20) / 20)]

    def render(self):
        """Put the views where Luck and the ball are."""
        if self.wolfView is None:
            return
        shown = self.wolfPlayer.shown
        anchor = self.sheet.anchor(shown)
        width = self.sheet.size(shown).width()
        #The frames of play are held by the hind paws, far on the left: Luck is placed by their
        ##middle, as in the other states, so that he does not leap forward when he starts to play
        anchorX = width / 2 if shown == 'play' else anchor.x()
        facing = self.wolfPlayer.shownFacing or self.wolf.facing
        mirrored = facing < 0
        if mirrored:
            anchorX = width - anchorX
        self.wolfView.showFrames([(self.wolfPlayer.pixmap(), 1.0)],
                                 QPointF(self.wolf.x - anchorX, self.wolf.groundY - anchor.y() - self.lift()), mirrored)
        layers = self.ballLayers()
        if not layers:
            self.ballView.showFrames([], QPointF())
            self.shadowView.showFrames([], QPointF())
            return
        size = max(pixmap.deviceIndependentSize().width() for pixmap, _ in layers)
        scaleX, scaleY = self.ballScale()
        halfWidth, halfHeight = size * scaleX / 2, size * scaleY / 2
        ballX, ballY = self.ballPoint()
        #A squashed ball keeps its bottom on the ground
        centreY = ballY + size / 2 * (1 - scaleY) if self.squashLeft > 0 else ballY
        #Squashed or stretched, it stays on the screen (open towards a screen beside)
        area = areaAt(self.ball.areas, ballX)
        centreY = clamp(centreY, area[1] + halfHeight, area[1] + area[3] - halfHeight)
        centreX = ballX
        if not touches(self.ball.areas, area, 'left'):
            centreX = max(centreX, area[0] + halfWidth)
        if not touches(self.ball.areas, area, 'right'):
            centreX = min(centreX, area[0] + area[2] - halfWidth)
        self.ballView.showFrames(layers, QPointF(centreX - halfWidth, centreY - halfHeight), scale=(scaleX, scaleY))
        shadow = self.shadowLayer()
        if shadow:
            frame = shadow[0][0].deviceIndependentSize()
            appears = self.shadowView.isHidden()
            self.shadowView.showFrames(shadow, QPointF(self.ball.x - frame.width() / 2,
                                                       self.ball.groundY - frame.height()))
            if appears:
                #Shown last, it would cover them
                self.wolfView.raise_()
                self.ballView.raise_()
        else:
            self.shadowView.showFrames([], QPointF())


def shadowFrame(width: float) -> QPixmap:
    """
    A soft dark ellipse, the shadow of the ball on the ground, drawn at twice its size for
    screens with a high density.

    Args:
        width (float): Width of the shadow, in logical pixels.

    Returns:
        QPixmap: The shadow.
    """
    ratio = 2
    width = max(4.0, width)
    height = max(2.0, width * 0.3)
    pixmap = QPixmap(round(width * ratio), round(height * ratio))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect = QRectF(pixmap.rect())
    gradient = QRadialGradient(rect.center(), rect.width() / 2)
    gradient.setColorAt(0.0, QColor(0, 0, 0, 255))
    gradient.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    #The gradient is round: the ellipse is drawn squeezed from a circle
    painter.scale(1.0, height / width)
    painter.drawEllipse(QRectF(0, 0, rect.width(), rect.width()))
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap
