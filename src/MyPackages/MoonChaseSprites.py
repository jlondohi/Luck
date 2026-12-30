# SPDX-License-Identifier: GPL-3.0-or-later
"""
Moon Chase: the frames of the animation and the player that goes through them.

The frames are PNG files prepared from the drawings and described
by ``sprites.yaml`` in ``resources/images/moon-chase``: for each state its frames, their size,
the anchor (the point between the feet on the ground), the frames per second and whether the
state loops.

- ``SpriteSheet`` reads that index and loads the frames of a state the first time they are
  needed, then keeps them. The frames are drawn at a smaller size than they have (``scale``):
  their device pixel ratio says so, which keeps all their detail on screens with a high density.
- ``FramePlayer`` plays one state from the time that passed: in a loop, or once, after which
  it sends ``finished`` with the name of the state. Bridge poses (one-frame states) can be shown
  before the state or in the middle of it, such as Luck turning round.
"""
import logging
from pathlib import Path

import yaml
from PyQt6.QtCore import QObject, QPointF, QSizeF, pyqtSignal
from PyQt6.QtGui import QPixmap


class SpriteSheet:
    """The states of the animation, read from ``sprites.yaml``, with their frames loaded on demand."""

    def __init__(self, folder: Path, scale: float = 1.0):
        """
        Args:
            folder (Path): Folder of ``sprites.yaml`` and of the frames.
            scale (float): Size at which the frames are drawn, 0.5 for half their pixels.

        Raises:
            OSError, yaml.YAMLError, KeyError: The index cannot be read.
        """
        self.folder = Path(folder)
        self.scale = scale
        index = yaml.safe_load((self.folder / 'sprites.yaml').read_text(encoding='utf-8'))
        self.states = index['states']
        self.cache = {}

    def has(self, name: str) -> bool:
        """Whether the sheet has a state."""
        return name in self.states

    def frames(self, name: str) -> list[QPixmap]:
        """
        The frames of a state, loaded the first time and then kept.

        Args:
            name (str): The state.

        Returns:
            list[QPixmap]: Its frames; a frame that cannot be read is left out (and logged).
        """
        if name not in self.cache:
            pixmaps = []
            for file in self.states[name]['frames']:
                pixmap = QPixmap(str(self.folder / file))
                if pixmap.isNull():
                    logging.warning('The frame %s of Moon Chase cannot be read', file)
                    continue
                #Its pixels drawn in less room: the same detail, a smaller wolf
                pixmap.setDevicePixelRatio(1 / self.scale)
                pixmaps.append(pixmap)
            self.cache[name] = pixmaps
        return self.cache[name]

    def size(self, name: str) -> QSizeF:
        """The size of the frames of a state as drawn, in logical pixels."""
        width, height = self.states[name]['size']
        return QSizeF(width * self.scale, height * self.scale)

    def anchor(self, name: str) -> QPointF:
        """The anchor of a state as drawn: the point between the feet, on the ground."""
        x, y = self.states[name]['anchor']
        return QPointF(x * self.scale, y * self.scale)

    def fps(self, name: str) -> float:
        """Frames per second of a state."""
        return float(self.states[name].get('fps', 12))

    def loops(self, name: str) -> bool:
        """Whether a state loops; otherwise it is played once."""
        return bool(self.states[name].get('loop', True))


class FramePlayer(QObject):
    """
    Plays one state of a sheet from the time that passes.

    Bridge poses can be shown before the frames of the state, one after the other, each for
    ``bridgeSeconds`` (a one-frame state of the sheet: Luck turning round, lying down...). While
    they are shown the state waits: its frames start when the last pose has had its time. Each
    pose can face one way whatever the way Luck faces (a turn shows him facing the old way first).
    """

    #The state played once has shown its last frame
    finished = pyqtSignal(str)

    #How long each bridge pose is shown, s
    bridgeSeconds = 0.1

    def __init__(self, sheet: SpriteSheet, parent: QObject | None = None):
        """
        Args:
            sheet (SpriteSheet): The frames.
            parent (QObject | None): The Qt parent.
        """
        super().__init__(parent)
        self.sheet = sheet
        self.state = None
        self.elapsed = 0.0
        self.done = False
        #Bridge poses still to show: (name, facing: 1 right, -1 left, None the way Luck faces)
        self.bridges = []
        self.bridgeElapsed = 0.0

    def play(self, name: str, bridges: list[tuple[str, int | None]] | None = None):
        """
        Start a state from its first frame, after its bridge poses.

        Args:
            name (str): The state.
            bridges (list[tuple[str, int | None]] | None): Poses shown first, with their facing.
        """
        self.state = name
        self.elapsed = 0.0
        self.done = False
        self.bridges = [pose for pose in bridges or [] if self.sheet.has(pose[0])]
        self.bridgeElapsed = 0.0

    def insert(self, bridges: list[tuple[str, int | None]]):
        """
        Show bridge poses now, without starting the state again: its frames go on after them.

        Args:
            bridges (list[tuple[str, int | None]]): The poses, with their facing.
        """
        self.bridges = [pose for pose in bridges if self.sheet.has(pose[0])]
        self.bridgeElapsed = 0.0

    @property
    def bridging(self) -> bool:
        """Whether a bridge pose is shown."""
        return bool(self.bridges)

    @property
    def shown(self) -> str | None:
        """The name of what is shown: the bridge pose, or the state."""
        return self.bridges[0][0] if self.bridges else self.state

    @property
    def shownFacing(self) -> int | None:
        """The way the bridge pose shown faces, or None for the way Luck faces."""
        return self.bridges[0][1] if self.bridges else None

    @property
    def bridgeShare(self) -> float:
        """How much of the bridge pose shown has had its time, from 0 to 1."""
        return min(1.0, self.bridgeElapsed / self.bridgeSeconds) if self.bridges else 1.0

    @property
    def index(self) -> int:
        """The frame of the state shown now (the first one while a bridge pose is shown)."""
        count = len(self.sheet.frames(self.state))
        if not count:
            return 0
        frame = int(self.elapsed * self.sheet.fps(self.state))
        if self.sheet.loops(self.state):
            return frame % count
        return min(frame, count - 1)

    def advance(self, seconds: float):
        """
        Let time pass; a state played once sends ``finished`` when its last frame has had its time.

        Args:
            seconds (float): Seconds since the last call.
        """
        if self.state is None:
            return
        while self.bridges and seconds > 0:
            used = min(seconds, self.bridgeSeconds - self.bridgeElapsed)
            self.bridgeElapsed += used
            seconds -= used
            if self.bridgeElapsed >= self.bridgeSeconds - 1e-9:
                self.bridges.pop(0)
                self.bridgeElapsed = 0.0
        self.elapsed += seconds
        count = len(self.sheet.frames(self.state))
        if (not self.done and not self.sheet.loops(self.state)
                and self.elapsed * self.sheet.fps(self.state) >= count):
            self.done = True
            self.finished.emit(self.state)

    def pixmap(self) -> QPixmap | None:
        """The frame to show now, or None before any state is played."""
        if self.state is None:
            return None
        if self.bridges:
            frames = self.sheet.frames(self.bridges[0][0])
            return frames[0] if frames else None
        frames = self.sheet.frames(self.state)
        return frames[self.index] if frames else None
