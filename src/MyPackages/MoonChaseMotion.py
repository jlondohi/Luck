# SPDX-License-Identifier: GPL-3.0-or-later
"""
Moon Chase: the movement of the ball and of Luck, and the choice of the state of the wolf.

Plain logic, without widgets, so that it can be tested without a screen. Every position is in
the coordinates of the areas it receives: the available geometry of the screens (global
coordinates, which can be negative) or the inside of the window of LUCK. An area is a tuple
``(x, y, width, height)``.

- ``BouncingBall``: the ball is thrown towards a side of the screen (``dropSide``), falls and
  bounces on the ground and on the sides of the screens, and keeps bouncing. The movement
  depends on the time that passed, not on the number of frames.
- ``WolfMotion``: Luck runs on the bottom edge of the screen he is on, accelerates towards the
  ball, brakes before reaching it and faces the way he runs.
- ``WolfStates``: idle while the ball is near, attention when it goes away, then run; a jump
  for a ball coming down ahead, a catch when it is at his mouth, then play (he taps it away)
  or, after a while, rest.
"""
import math
import random

Area = tuple[float, float, float, float]


def areaAt(areas: list[Area], x: float) -> Area:
    """
    The area under the horizontal position x, or the nearest one when x falls between screens.

    Args:
        areas (list[Area]): The areas, ``(x, y, width, height)``.
        x (float): A horizontal position.

    Returns:
        Area: The area that holds x, or the one whose edge is nearest.
    """
    for area in areas:
        if area[0] <= x < area[0] + area[2]:
            return area
    return min(areas, key=lambda area: min(abs(x - area[0]), abs(x - (area[0] + area[2]))))


def touches(areas: list[Area], area: Area, side: str) -> bool:
    """
    Whether another area starts where this one ends, on its left or right side (screens side
    by side, which Luck and the ball cross).
    """
    edge = area[0] if side == 'left' else area[0] + area[2]
    return any(abs((other[0] + other[2] if side == 'left' else other[0]) - edge) < 2
               for other in areas if other != area)


def clamp(value: float, low: float, high: float) -> float:
    """Value limited to [low, high]; the middle when the range is empty."""
    if low > high:
        return (low + high) / 2
    return max(low, min(high, value))


def dropSide(areas: list[Area], x: float) -> int:
    """
    The side the ball falls to from x: towards the nearer side of the screen under x, to the
    right when x is near the middle.

    Args:
        areas (list[Area]): The areas.
        x (float): Where the ball starts.

    Returns:
        int: -1 for the left side, 1 for the right side.
    """
    area = areaAt(areas, x)
    toLeft, toRight = x - area[0], area[0] + area[2] - x
    #Near the middle (5% of the width) it falls to the right
    if toLeft - toRight > -area[2] * 0.05:
        return 1
    return -1


class BouncingBall:
    """
    The ball, thrown from a point, falling and bouncing on the ground of the screens.

    Gravity pulls it down; it bounces on the bottom edge of the area under it (the taskbar
    stays below) and on the outer sides of the screens, losing part of its speed at each hit;
    between screens side by side it goes on into the next one. It never comes to rest: a bounce
    lower than ``lowestBounce`` gets back some height and a nudge to a side, so that it keeps
    bouncing until Luck catches it.
    """

    gravity = 2000.0            #px/s²
    floorBounce = 0.78          #share of the speed kept by a bounce on the ground
    wallBounce = 0.8            #share of the speed kept by a bounce on a side
    floorFriction = 0.75        #share of the speed along the ground kept by a bounce
    airDrag = 0.1               #share of the speed along the ground lost each second
    lowestBounce = 90.0         #px: a lower bounce gets back between this and 1.5 times it
    nudgeRange = (80.0, 220.0)  #px/s: a ball bouncing nearly in place is nudged to a side
    #The throw reaches the side of the screen in about this time
    throwSeconds = 0.8
    throwSpeedRange = (200.0, 1200.0)
    throwLift = 250.0           #px/s upwards at the start: a small arc

    def __init__(self, areas: list[Area], radius: float, rng: random.Random | None = None):
        """
        Args:
            areas (list[Area]): The areas where the ball can be.
            radius (float): Radius of the ball, in px.
            rng (random.Random | None): The source of randomness; a seeded one in the tests.
        """
        self.areas = list(areas)
        self.radius = radius
        self.rng = rng or random.Random()
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        #The last hit of an update: ('floor' or 'wall', speed of the hit), or None
        self.impact = None
        #Lying still on the ground (in front of Luck playing or resting) or held in his mouth
        self.still = False

    def bounds(self, x: float) -> tuple[float, float, float, float]:
        """
        Where the centre of the ball can be over x: left, top, right and bottom. The sides of a
        screen that touches another one are open.
        """
        area = areaAt(self.areas, x)
        left = area[0] if touches(self.areas, area, 'left') else area[0] + self.radius
        right = area[0] + area[2] if touches(self.areas, area, 'right') else area[0] + area[2] - self.radius
        return left, area[1] + self.radius, right, area[1] + area[3] - self.radius

    @property
    def groundY(self) -> float:
        """The y of the ground under the ball: the bottom of the available area it is over."""
        area = areaAt(self.areas, self.x)
        return area[1] + area[3]

    @property
    def height(self) -> float:
        """How high the bottom of the ball is above the ground, px."""
        return max(0.0, self.groundY - self.y - self.radius)

    def placeAt(self, x: float, y: float):
        """Put the ball still at (x, y), kept inside the screens."""
        left, top, right, bottom = self.bounds(x)
        self.x = clamp(x, left, right)
        self.y = clamp(y, top, bottom)
        self.vx = self.vy = 0.0
        self.impact = None
        self.still = False

    def restAt(self, x: float):
        """Put the ball still on the ground at x (in front of Luck)."""
        self.placeAt(x, self.bounds(x)[3])
        self.still = True

    def kick(self, vx: float, vy: float):
        """Send the still ball away: a tap of the paw of Luck."""
        self.still = False
        self.vx, self.vy = vx, vy

    def predictX(self, centreHeight: float, horizon: float = 2.0) -> float:
        """
        Where the ball will be when it next comes down to a height above the ground: where Luck
        has to be to catch it. The sides bounce it back; a ball that reaches the ground first
        gives the place where it lands.

        Args:
            centreHeight (float): Height of the centre of the ball above the ground, px.
            horizon (float): The longest time looked ahead, s.

        Returns:
            float: The horizontal position.
        """
        x, y, vx, vy = self.x, self.y, self.vx, self.vy
        if self.still:
            return x
        step = 1 / 60
        for _ in range(int(horizon / step)):
            vy += self.gravity * step
            x += vx * step
            y += vy * step
            left, _, right, bottom = self.bounds(x)
            if x < left or x > right:
                x = clamp(x, left, right)
                vx = -vx * self.wallBounce
            ground = bottom + self.radius
            if vy > 0 and (ground - y <= centreHeight or y >= bottom):
                break
        return x

    def throw(self, x: float, y: float, side: int):
        """
        Throw the ball from (x, y) towards a side of its screen: it reaches it in about
        ``throwSeconds``, with a small arc upwards first.

        Args:
            x (float): Where it starts.
            y (float): Where it starts.
            side (int): -1 to the left, 1 to the right (``dropSide``).
        """
        self.placeAt(x, y)
        area = areaAt(self.areas, self.x)
        distance = (area[0] + area[2] - self.x) if side > 0 else (self.x - area[0])
        self.vx = side * clamp(distance / self.throwSeconds, *self.throwSpeedRange)
        self.vy = -self.throwLift

    def setAreas(self, areas: list[Area]):
        """The screens changed: keep the ball inside the new areas."""
        self.areas = list(areas)
        left, top, right, bottom = self.bounds(self.x)
        self.x = clamp(self.x, left, right)
        self.y = clamp(self.y, top, bottom)

    def update(self, dt: float):
        """
        Move the ball for dt seconds: it falls, bounces on the ground and on the sides, and keeps
        bouncing. ``impact`` tells the hit of this step, if any.

        Args:
            dt (float): Seconds since the last update.
        """
        self.impact = None
        if self.still:
            return
        self.vy += self.gravity * dt
        self.vx *= max(0.0, 1 - self.airDrag * dt)
        x = self.x + self.vx * dt
        y = self.y + self.vy * dt
        left, top, right, bottom = self.bounds(x)
        if x < left or x > right:
            self.impact = ('wall', abs(self.vx))
            x = clamp(x, left, right)
            self.vx = -self.vx * self.wallBounce
        if y > bottom and self.vy > 0:
            self.impact = ('floor', self.vy)
            y = bottom
            speed = self.vy * self.floorBounce
            lowest = math.sqrt(2 * self.gravity * self.lowestBounce)
            if speed < lowest:
                #Too low: it gets back some height, and goes to a side if it bounces in place
                speed = lowest * self.rng.uniform(1.0, math.sqrt(1.5))
                if abs(self.vx) < self.nudgeRange[0]:
                    self.vx = self.rng.choice((-1, 1)) * self.rng.uniform(*self.nudgeRange)
            self.vy = -speed
            self.vx *= self.floorFriction
        elif y < top and self.vy < 0:
            y = top
            self.vy = -self.vy * self.wallBounce
        self.x = x
        self.y = clamp(y, top, bottom)


class WolfMotion:
    """
    Luck on the ground: his feet on the bottom edge of the area he is on, his centre at x.

    He accelerates towards a target, brakes so that he stops at it, and faces the way he runs.
    Between screens with a gap he stops at the edge of the screen he leaves.
    """

    maxSpeed = 300.0        #px/s
    acceleration = 420.0    #px/s²
    deceleration = 520.0    #px/s²
    arriveDistance = 50.0   #he is there when the target is this close

    def __init__(self, areas: list[Area], halfWidth: float):
        """
        Args:
            areas (list[Area]): The areas he can run on.
            halfWidth (float): Half the width of the wolf, to keep him whole on the screen.
        """
        self.areas = list(areas)
        self.halfWidth = halfWidth
        self.x = 0.0
        self.speed = 0.0        #signed: positive to the right
        self.facing = 1         #1 right, -1 left

    def placeAt(self, x: float):
        """Put Luck still at x, kept on a screen."""
        self.x = self.inside(x)
        self.speed = 0.0

    def setAreas(self, areas: list[Area]):
        """The screens changed: keep Luck on one of them."""
        self.areas = list(areas)
        self.x = self.inside(self.x)

    def inside(self, x: float) -> float:
        """
        x kept on the area under it, the whole wolf visible at an outer edge; where a screen
        touches the next one he runs on into it.
        """
        area = areaAt(self.areas, x)
        left, right = area[0], area[0] + area[2]
        return clamp(x, left if touches(self.areas, area, 'left') else left + self.halfWidth,
                     right if touches(self.areas, area, 'right') else right - self.halfWidth)

    @property
    def groundY(self) -> float:
        """The y of the ground under Luck: the bottom of the available area he is on."""
        area = areaAt(self.areas, self.x)
        return area[1] + area[3]

    def reach(self, targetX: float) -> float:
        """How far Luck has to run to be under targetX, or as near as he can get to it."""
        return abs(self.inside(targetX) - self.x)

    def faceTowards(self, targetX: float, deadZone: float = 1.0):
        """
        Turn towards a target while standing (attention).

        Args:
            targetX (float): Where to look.
            deadZone (float): A target nearer than this to Luck, ahead or behind, does not turn
                him: a ball bouncing right above him would turn him at every bounce.
        """
        if abs(targetX - self.x) > deadZone:
            self.facing = 1 if targetX > self.x else -1

    def update(self, dt: float, targetX: float | None):
        """
        Move Luck for dt seconds towards targetX, or slow him down to a stop when it is None.

        Args:
            dt (float): Seconds since the last update.
            targetX (float | None): Where to run; None to stop.
        """
        if targetX is None:
            wanted = 0.0
        else:
            #As near as he can get: the whole wolf stays on the screen
            dx = self.inside(targetX) - self.x
            #Braking distance at the current speed
            braking = self.speed * self.speed / (2 * self.deceleration)
            if abs(dx) <= self.arriveDistance or (abs(dx) <= braking + self.arriveDistance and dx * self.speed > 0):
                wanted = 0.0
            else:
                wanted = math.copysign(self.maxSpeed, dx)
        change = wanted - self.speed
        #Slowing down, or turning round, uses the braking rate
        rate = self.acceleration if wanted * self.speed > 0 and abs(wanted) > abs(self.speed) else self.deceleration
        self.speed += clamp(change, -rate * dt, rate * dt)
        moved = self.x + self.speed * dt
        self.x = self.inside(moved)
        if abs(self.x - moved) > 0.5:
            #Stopped by the edge of a screen
            self.speed = 0.0
        if abs(self.speed) > 5:
            self.facing = 1 if self.speed > 0 else -1


class WolfStates:
    """
    The state of Luck: what he does with the ball.

    - idle → attention: the ball is farther than ``startDistance``;
    - attention → run: when the attention frames have been played (``finished``);
    - run → idle: Luck stopped near where the ball comes down (closer than ``stopDistance``);
    - idle or run → jump: the ball comes down ahead of him, within the reach of a jump
      (``jumpable``); jump → run when the jump ends;
    - idle, run or jump → catch: the ball is at his mouth (``catchable``); he misses it now and
      then (``catchChance`` for each time it comes to his mouth), and not for a moment after he
      sent it away;
    - catch → play: after he sat for a while with the ball in his mouth; → rest instead when he
      has played for ``restAfter`` seconds;
    - play → idle: he tapped the ball away (``kicked``);
    - rest → idle: when the controller wakes him (``wake``): near the end of ``restSeconds`` the
      ball fades out and falls again from the logo, and he gets up when it hits the ground.

    The distance is the one Luck can run (``WolfMotion.reach``): a place beyond the last place
    where the whole wolf is seen counts from that place.
    """

    startDistance = 220.0
    stopDistance = 90.0
    holdSeconds = 2.2           #catching (0.5 s) and sitting with the ball in his mouth
    restAfterRange = (150.0, 240.0)     #s of play before he lies down
    restRange = (45.0, 90.0)            #s lying down
    catchPause = 1.2            #s after a tap before he can catch the ball again
    catchChance = 0.6           #he catches the ball this share of the times it comes to his mouth

    def __init__(self, rng: random.Random | None = None):
        """
        Luck starts sitting.

        Args:
            rng (random.Random | None): The source of randomness; a seeded one in the tests.
        """
        self.rng = rng or random.Random()
        self.state = 'idle'
        self.stateTime = 0.0
        self.playedSeconds = 0.0
        self.pause = 0.0
        #This pass of the ball at his mouth: None while it is away, else whether he catches it
        self.catching = None
        self.newRound()

    def newRound(self):
        """Choose how long Luck plays before he rests, and how long he rests."""
        self.restAfter = self.rng.uniform(*self.restAfterRange)
        self.restSeconds = self.rng.uniform(*self.restRange)

    def enter(self, state: str):
        """Change the state and count its time from zero."""
        self.state = state
        self.stateTime = 0.0

    def kicked(self):
        """Luck tapped the ball away while playing: he watches it go, then chases it."""
        self.enter('idle')
        self.pause = self.catchPause

    def update(self, distance: float, wolfSpeed: float, finished: bool = False, catchable: bool = False,
               jumpable: bool = False, dt: float = 0.0) -> bool:
        """
        Choose the state from the ball and from the frames played.

        Args:
            distance (float): How far Luck has to run to catch the ball (``WolfMotion.reach``), px.
            wolfSpeed (float): Speed of Luck, px/s (signed).
            finished (bool): The frames of the current state, played once, have all been played.
            catchable (bool): The ball is at the mouth of Luck.
            jumpable (bool): The ball comes down ahead of Luck, within the reach of a jump.
            dt (float): Seconds since the last update.

        Returns:
            bool: True when the state changed.
        """
        before = self.state
        self.stateTime += dt
        self.pause = max(0.0, self.pause - dt)
        if self.state != 'rest':
            self.playedSeconds += dt
        #Each pass of the ball at his mouth is caught or missed once
        if not catchable:
            self.catching = None
        elif self.catching is None:
            self.catching = self.rng.random() < self.catchChance
        canCatch = catchable and self.catching and self.pause <= 0
        if self.state in ('idle', 'run', 'jump') and canCatch:
            self.enter('catch')
        elif self.state == 'jump' and finished:
            self.enter('run')
        elif self.state in ('idle', 'run') and jumpable:
            self.enter('jump')
        elif self.state == 'idle' and distance > self.startDistance:
            self.enter('attention')
        elif self.state == 'attention' and finished:
            self.enter('run')
        elif self.state == 'run' and distance < self.stopDistance and abs(wolfSpeed) < 20:
            self.enter('idle')
        elif self.state == 'catch' and self.stateTime >= self.holdSeconds:
            self.enter('rest' if self.playedSeconds >= self.restAfter else 'play')
        return self.state != before

    @property
    def restLeft(self) -> float:
        """Seconds of rest left to Luck (``restSeconds`` less the time he has rested)."""
        return self.restSeconds - self.stateTime if self.state == 'rest' else 0.0

    def wake(self):
        """Luck gets up after resting: he sits, and a new round of play starts."""
        self.enter('idle')
        self.playedSeconds = 0.0
        self.newRound()
