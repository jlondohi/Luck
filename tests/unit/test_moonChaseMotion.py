# SPDX-License-Identifier: GPL-3.0-or-later
"""The movement of the ball and of Luck, and the states of the wolf (Moon Chase), without a screen."""
import random

import pytest

from MyPackages.MoonChaseMotion import BouncingBall, WolfMotion, WolfStates, areaAt, dropSide, touches

oneScreen = [(0.0, 0.0, 1920.0, 1040.0)]
#A screen on the left at negative coordinates, the main one, and one on the right higher up
sideBySide = [(-1280.0, 100.0, 1280.0, 984.0), (0.0, 0.0, 1920.0, 1040.0), (1920.0, -200.0, 1280.0, 984.0)]
withGap = [(0.0, 0.0, 1920.0, 1040.0), (2000.0, 0.0, 1920.0, 1040.0)]
layouts = [oneScreen, sideBySide, withGap]
step = 1 / 30


def run(seconds, *updates):
    """Call every update with the step for some seconds."""
    for _ in range(int(seconds / step)):
        for update in updates:
            update(step)


def onSomeArea(areas, x, y):
    return any(area[0] <= x <= area[0] + area[2] and area[1] <= y <= area[1] + area[3] for area in areas)


# --- Areas ----------------------------------------------------------------------------------

def testTheAreaUnderAPositionIsFoundAndAGapGivesTheNearest():
    assert areaAt(sideBySide, -10) == sideBySide[0]
    assert areaAt(sideBySide, 0) == sideBySide[1]
    assert areaAt(sideBySide, 2500) == sideBySide[2]
    assert areaAt(withGap, 1930) == withGap[0]
    assert areaAt(withGap, 1990) == withGap[1]


def testScreensSideBySideTouchAndAGapDoesNot():
    assert touches(sideBySide, sideBySide[1], 'left') and touches(sideBySide, sideBySide[1], 'right')
    assert not touches(sideBySide, sideBySide[0], 'left')
    assert not touches(withGap, withGap[0], 'right')


# --- The ball -------------------------------------------------------------------------------

def testTheBallFallsTowardsTheNearerSideAndToTheRightFromTheMiddle():
    assert dropSide(oneScreen, 300) == -1
    assert dropSide(oneScreen, 1700) == 1
    assert dropSide(oneScreen, 960) == 1
    #Near the middle, a little to the left, it still falls to the right
    assert dropSide(oneScreen, 960 - 1920 * 0.02) == 1
    assert dropSide(oneScreen, 960 - 1920 * 0.1) == -1
    #On a screen at negative coordinates, its own sides count
    assert dropSide(sideBySide, -1200) == -1 and dropSide(sideBySide, -100) == 1


def bounces(ball, seconds):
    """The hits of the ball for some seconds: (time, kind, x), and the top of every bounce."""
    hits, tops, top, time = [], [], ball.y, 0.0
    for _ in range(int(seconds / step)):
        ball.update(step)
        time += step
        top = min(top, ball.y)
        if ball.impact is not None:
            hits.append((time, ball.impact[0], ball.x))
            if ball.impact[0] == 'floor':
                tops.append(ball.groundY - ball.radius - top)
                top = ball.y
    return hits, tops


@pytest.mark.parametrize('side', [-1, 1])
def testTheThrownBallHitsTheSideOfTheScreenThenFallsToTheGround(side):
    ball = BouncingBall(oneScreen, 16, random.Random(1))
    ball.throw(960, 15, side)
    assert ball.vx * side > 0 and ball.vy < 0
    hits, tops = bounces(ball, 3)
    #First the side it was thrown to, then the ground
    assert hits[0][1] == 'wall' and hits[0][2] == (16 if side < 0 else 1920 - 16)
    assert hits[1][1] == 'floor'
    #The first bounce on the ground is high: it came from the top of the screen
    assert tops[0] > 900


def testTheBallKeepsBouncingAndNeverRests():
    ball = BouncingBall(oneScreen, 16, random.Random(2))
    ball.throw(960, 15, 1)
    hits, tops = bounces(ball, 120)
    #The bounces get lower, then keep a playful height
    assert tops[0] > tops[1] > tops[2] > tops[3]
    assert min(tops[5:]) > BouncingBall.lowestBounce * 0.8
    assert max(tops[8:]) < BouncingBall.lowestBounce * 1.6
    #It moves along the ground too: it is nudged when it bounces in place
    xs = [x for _, kind, x in hits if kind == 'floor']
    assert max(xs[8:]) - min(xs[8:]) > 200


@pytest.mark.parametrize('areas', layouts)
def testTheBallStaysOnTheScreens(areas):
    ball = BouncingBall(areas, 16, random.Random(7))
    ball.throw(500, 50, dropSide(areas, 500))
    for _ in range(int(300 / step)):
        ball.update(step)
        assert onSomeArea(areas, ball.x, ball.y)
        area = areaAt(areas, ball.x)
        #Never below the ground (the taskbar is below the available area)
        assert ball.y <= area[1] + area[3] - ball.radius + 1e-6
        assert ball.height >= 0


def testTheBallGoesOnIntoAScreenBesideButBouncesOnAGap():
    ball = BouncingBall(sideBySide, 16, random.Random(4))
    ball.throw(1800, 50, 1)
    for _ in range(int(3 / step)):
        ball.update(step)
    #Thrown at the open side, it went on into the screen on the right
    assert ball.x > 1920
    ball = BouncingBall(withGap, 16, random.Random(4))
    ball.throw(1800, 50, 1)
    hits, _ = bounces(ball, 3)
    assert hits[0][1] == 'wall' and hits[0][2] == pytest.approx(1920 - 16)


def testAHitOnTheGroundIsToldWithItsSpeed():
    ball = BouncingBall(oneScreen, 16, random.Random(1))
    ball.placeAt(960, 500)
    speeds = []
    for _ in range(int(2 / step)):
        ball.update(step)
        if ball.impact is not None:
            speeds.append(ball.impact)
    assert speeds[0][0] == 'floor' and speeds[0][1] > 1000


def testAScreenRemovedBringsTheBallBack():
    ball = BouncingBall(sideBySide, 16, random.Random(1))
    ball.placeAt(2500, 0)
    ball.setAreas(oneScreen)
    assert onSomeArea(oneScreen, ball.x, ball.y)


# --- Luck -----------------------------------------------------------------------------------

def testLuckRunsToHisTargetAndStopsThere():
    wolf = WolfMotion(oneScreen, 120)
    wolf.placeAt(300)
    top = 0
    for _ in range(int(10 / step)):
        wolf.update(step, 1500)
        top = max(top, abs(wolf.speed))
    assert top == pytest.approx(WolfMotion.maxSpeed)
    assert wolf.speed == pytest.approx(0, abs=1)
    #He brakes before it and does not run past it
    assert 1500 - WolfMotion.arriveDistance - 60 <= wolf.x <= 1500 + 1
    assert wolf.facing == 1


def testLuckFacesTheWayHeRuns():
    wolf = WolfMotion(oneScreen, 120)
    wolf.placeAt(1500)
    run(1, lambda dt: wolf.update(dt, 200))
    assert wolf.speed < 0 and wolf.facing == -1


def testLuckSlowsDownToAStopWithoutATarget():
    wolf = WolfMotion(oneScreen, 120)
    wolf.placeAt(300)
    run(2, lambda dt: wolf.update(dt, 1800))
    run(2, lambda dt: wolf.update(dt, None))
    assert wolf.speed == 0


@pytest.mark.parametrize('areas', layouts)
def testLuckIsAlwaysWholeOnAScreenAndOnItsGround(areas):
    wolf = WolfMotion(areas, 120)
    wolf.placeAt(0)
    rng = random.Random(5)
    for _ in range(200):
        target = rng.uniform(-3000, 5000)
        for _ in range(30):
            wolf.update(step, target)
            area = areaAt(areas, wolf.x)
            assert area[0] <= wolf.x <= area[0] + area[2]
            assert wolf.groundY == area[1] + area[3]
            #At an outer edge the whole wolf is seen
            if not touches(areas, area, 'left'):
                assert wolf.x >= area[0] + 120
            if not touches(areas, area, 'right'):
                assert wolf.x <= area[0] + area[2] - 120


def testLuckRunsOnIntoAScreenBesideButNotAcrossAGap():
    wolf = WolfMotion(sideBySide, 120)
    wolf.placeAt(1700)
    run(5, lambda dt: wolf.update(dt, 2600))
    assert areaAt(sideBySide, wolf.x) == sideBySide[2]
    assert wolf.groundY == -200 + 984
    wolf = WolfMotion(withGap, 120)
    wolf.placeAt(1700)
    run(5, lambda dt: wolf.update(dt, 2600))
    assert wolf.x == 1920 - 120
    assert wolf.speed == 0


def testTheReachCountsFromTheLastPlaceLuckCanBe():
    wolf = WolfMotion(oneScreen, 120)
    wolf.placeAt(120)
    #The ball above the very edge: he is already as near as he can be
    assert wolf.reach(10) == 0
    assert wolf.reach(500) == 380


# --- The states of Luck ---------------------------------------------------------------------

def testTheBallGoingAwayMakesLuckAttentiveThenHeRunsAndSitsWhenHeArrives():
    states = WolfStates()
    assert states.state == 'idle'
    assert not states.update(100, 0)
    assert states.update(500, 0) and states.state == 'attention'
    #Attention is played to its end before he runs
    assert not states.update(500, 0)
    assert states.update(500, 0, finished=True) and states.state == 'run'
    #Near the ball but still fast: he keeps running
    assert not states.update(50, 200)
    assert states.update(50, 0) and states.state == 'idle'


def testLuckCatchesTheBallAtHisMouthEvenInAJumpButNotJustAfterATap():
    states = WolfStates(random.Random(1))
    #He catches every pass in this test
    states.catchChance = 1.0
    assert states.update(500, 0) and states.state == 'attention'
    assert states.update(500, 0, finished=True) and states.state == 'run'
    #A ball coming down ahead: he jumps; the jump ends without it: he runs again
    assert states.update(300, 250, jumpable=True) and states.state == 'jump'
    assert not states.update(300, 250, jumpable=True)
    assert states.update(300, 250, finished=True) and states.state == 'run'
    assert states.update(300, 250, jumpable=True) and states.state == 'jump'
    assert states.update(0, 250, catchable=True) and states.state == 'catch'
    #He sits with the ball, then plays and taps it away
    assert not states.update(0, 0, dt=1.0)
    assert states.update(0, 0, dt=1.5) and states.state == 'play'
    states.kicked()
    assert states.state == 'idle'
    #Just after the tap the ball is still at his paws: no catch yet
    assert not states.update(0, 0, catchable=True, dt=0.5)
    assert states.update(0, 0, catchable=True, dt=1.0) and states.state == 'catch'


def testAfterPlayingAWhileLuckRestsThenPlaysAgain():
    states = WolfStates(random.Random(2))
    states.catchChance = 1.0
    states.update(0, 0, dt=states.restAfter + 1)
    assert states.state == 'idle' and states.playedSeconds > states.restAfter
    assert states.update(0, 0, catchable=True) and states.state == 'catch'
    assert states.update(0, 0, dt=states.holdSeconds) and states.state == 'rest'
    #Resting does not count as playing
    played = states.playedSeconds
    assert not states.update(0, 0, dt=states.restSeconds - 1)
    assert states.playedSeconds == played and states.restLeft == pytest.approx(1)
    #The rest no longer ends on its time alone: the controller wakes him
    assert not states.update(0, 0, catchable=True, jumpable=True, dt=5.0) and states.state == 'rest'
    rested = states.restSeconds
    states.wake()
    assert states.state == 'idle' and states.playedSeconds == 0 and states.restLeft == 0
    assert states.restSeconds != rested
    assert WolfStates.restRange[0] <= states.restSeconds <= WolfStates.restRange[1]


def testAStillBallStaysAndAKickSendsItAway():
    ball = BouncingBall(oneScreen, 16, random.Random(1))
    ball.restAt(500)
    assert ball.still and ball.y == pytest.approx(1040 - 16) and ball.height == 0
    run(2, ball.update)
    assert (ball.x, ball.y) == (500, pytest.approx(1040 - 16))
    assert ball.predictX(100) == 500
    ball.kick(300, -400)
    run(0.5, ball.update)
    assert not ball.still and ball.x > 550


def testThePlaceWhereTheBallComesDownIsForeseen():
    ball = BouncingBall(oneScreen, 16, random.Random(1))
    ball.placeAt(500, 300)
    ball.vx, ball.vy = 200, -300
    foreseen = ball.predictX(100)
    for _ in range(int(3 / step)):
        ball.update(step)
        if ball.vy > 0 and ball.groundY - ball.y <= 100:
            break
    assert ball.x == pytest.approx(foreseen, abs=10)
    #Beyond a side it is foreseen bounced back
    ball.placeAt(1800, 300)
    ball.vx, ball.vy = 600, -300
    assert ball.predictX(100) < 1920 - 16


def testLuckMissesTheBallNowAndThenOncePerPass():
    states = WolfStates(random.Random(5))
    caught = 0
    for _ in range(400):
        states.enter('idle')
        #The ball comes to his mouth: caught or missed for the whole pass
        first = states.update(0, 0, catchable=True)
        assert states.update(0, 0, catchable=True) is False or first
        caught += states.state == 'catch'
        states.update(0, 0, catchable=False)
    assert 0.5 < caught / 400 < 0.7


def testABallNearLuckDoesNotTurnHimRound():
    wolf = WolfMotion(oneScreen, 150)
    wolf.placeAt(900)
    wolf.facing = 1
    wolf.faceTowards(880, deadZone=40)
    assert wolf.facing == 1
    wolf.faceTowards(850, deadZone=40)
    assert wolf.facing == -1

