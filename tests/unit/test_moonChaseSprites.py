# SPDX-License-Identifier: GPL-3.0-or-later
"""The frames of Moon Chase (``SpriteSheet``) and the player that goes through them (``FramePlayer``)."""
import logging

import pytest
import yaml
from PyQt6.QtCore import QPointF, QSizeF
from PyQt6.QtGui import QColor, QImage

from MyPackages.MoonChaseSprites import FramePlayer, SpriteSheet


def writeFrames(folder, name, count, size=(40, 20)):
    """Write `count` frames of one colour each and return their paths, as sprites.yaml names them."""
    (folder / name).mkdir(parents=True, exist_ok=True)
    files = []
    for number in range(count):
        image = QImage(size[0], size[1], QImage.Format.Format_ARGB32)
        image.fill(QColor(number * 40, 0, 0))
        image.save(str(folder / name / f'{name}_{number:02d}.png'))
        files.append(f'{name}/{name}_{number:02d}.png')
    return files


@pytest.fixture
def sheetDir(qapp, tmp_path):
    """
    A sheet with a loop of 4 frames at 10 fps, a state of 3 frames played once at 10 fps and two
    bridge poses of one frame.
    """
    states = {
        'idle': {'frames': writeFrames(tmp_path, 'idle', 4), 'size': [40, 20], 'anchor': [20, 18], 'fps': 10,
                 'loop': True},
        'attention': {'frames': writeFrames(tmp_path, 'attention', 3), 'size': [40, 20], 'anchor': [10, 20],
                      'fps': 10, 'loop': False},
        'quarter': {'frames': writeFrames(tmp_path, 'quarter', 1), 'size': [40, 20], 'anchor': [20, 20],
                    'fps': 10, 'loop': False},
        'front': {'frames': writeFrames(tmp_path, 'front', 1), 'size': [40, 20], 'anchor': [20, 20],
                  'fps': 10, 'loop': False},
    }
    (tmp_path / 'sprites.yaml').write_text(yaml.safe_dump({'states': states}), encoding='utf-8')
    return tmp_path


def testTheSheetReadsTheStatesAndScalesTheirMeasures(sheetDir):
    sheet = SpriteSheet(sheetDir, scale=0.5)
    assert sheet.has('idle') and not sheet.has('run')
    assert sheet.size('idle') == QSizeF(20, 10)
    assert sheet.anchor('attention') == QPointF(5, 10)
    assert sheet.fps('idle') == 10 and sheet.loops('idle') and not sheet.loops('attention')


def testTheFramesAreLoadedOnceWithTheirDetailKept(sheetDir):
    sheet = SpriteSheet(sheetDir, scale=0.5)
    frames = sheet.frames('idle')
    assert len(frames) == 4
    assert sheet.frames('idle') is frames
    #All their pixels, drawn in half the room
    assert frames[0].width() == 40 and frames[0].devicePixelRatio() == 2
    assert frames[0].deviceIndependentSize() == QSizeF(20, 10)


def testAFrameThatCannotBeReadIsLeftOutAndLogged(sheetDir, caplog):
    (sheetDir / 'idle' / 'idle_01.png').write_bytes(b'not a png')
    with caplog.at_level(logging.WARNING):
        frames = SpriteSheet(sheetDir).frames('idle')
    assert len(frames) == 3
    assert 'idle/idle_01.png' in caplog.text


def testAMissingIndexIsAnError(qapp, tmp_path):
    with pytest.raises(OSError):
        SpriteSheet(tmp_path)


def testALoopGoesRoundAtItsSpeed(sheetDir):
    player = FramePlayer(SpriteSheet(sheetDir))
    assert player.pixmap() is None
    player.play('idle')
    shown = []
    for _ in range(6):
        shown.append(player.index)
        player.advance(0.1)
    assert shown == [0, 1, 2, 3, 0, 1]
    assert player.pixmap() is player.sheet.frames('idle')[player.index]


def testAStatePlayedOnceStopsOnItsLastFrameAndSaysSoOnce(sheetDir, qtbot):
    player = FramePlayer(SpriteSheet(sheetDir))
    ended = []
    player.finished.connect(ended.append)
    player.play('attention')
    player.advance(0.25)
    assert player.index == 2 and ended == []
    player.advance(0.06)
    assert ended == ['attention']
    player.advance(1)
    assert player.index == 2 and ended == ['attention']
    #Played again, it ends again
    player.play('attention')
    assert player.index == 0
    player.advance(0.3)
    assert ended == ['attention', 'attention']


def testBridgePosesAreShownFirstThenTheStateStarts(sheetDir, qtbot):
    sheet = SpriteSheet(sheetDir)
    player = FramePlayer(sheet)
    ended = []
    player.finished.connect(ended.append)
    player.play('attention', [('quarter', -1), ('front', None), ('missing', None)])
    #A pose the sheet does not have is left out
    assert player.bridging and [pose for pose, _ in player.bridges] == ['quarter', 'front']
    assert player.shown == 'quarter' and player.shownFacing == -1
    assert player.pixmap() is sheet.frames('quarter')[0]
    player.advance(0.05)
    assert player.bridgeShare == pytest.approx(0.5)
    player.advance(0.06)
    assert player.shown == 'front' and player.shownFacing is None
    #The state waited: it starts when the last pose has had its time
    player.advance(0.09)
    assert not player.bridging and player.shown == 'attention' and player.index == 0
    assert player.elapsed == pytest.approx(0.0, abs=1e-9)
    player.advance(0.3)
    assert ended == ['attention']


def testBridgePosesInsertedInALoopLetItGoOnAfterThem(sheetDir):
    sheet = SpriteSheet(sheetDir)
    player = FramePlayer(sheet)
    player.play('idle')
    player.advance(0.25)
    assert player.index == 2
    player.insert([('front', 1)])
    assert player.shown == 'front' and player.index == 2
    player.advance(0.1)
    #The loop goes on where it was
    assert player.shown == 'idle' and player.index == 2

