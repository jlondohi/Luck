"""PyQt6 widget tests for MyPackages.MyTooltip (floating cell/error viewer).

The real ``Tooltip.ui`` file and icons are loaded from src/Guis (read-only).
"""
import pytest
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication

from MyPackages.MyTooltip import MyTooltip
from helpers.fakes import fakeI18n, makeFakeMain


@pytest.fixture
def tooltip(qtbot, srcPath):
    owner = makeFakeMain(parent=makeFakeMain(guisPath=srcPath / 'Guis'), tl_3='#ff0000')
    widget = MyTooltip(owner)
    qtbot.addWidget(widget)
    yield widget
    widget.showTimer.stop()
    widget.blinkTimer.stop()


def testButtonsUseTranslatedTooltips(tooltip):
    assert tooltip.bt_copiar.toolTip() == fakeI18n('tooltips', 'ttp1')
    assert tooltip.bt_fijar.toolTip() == fakeI18n('tooltips', 'ttp2')


def testSetTextShowsPlainValue(tooltip):
    tooltip.setText('Value 123\nsecond line')

    assert tooltip.isVisible()
    assert tooltip.textContent.toPlainText() == 'Value 123\nsecond line'


def testCopyButtonCopiesTheValue(tooltip, qtbot):
    tooltip.setText('Value 123')

    tooltip.toClipBoard()

    assert QApplication.clipboard().text() == 'Value 123'


def testSetTextShowsHtmlSpecialCharactersLiterally(tooltip):
    """LUCK-021: values with <, > or & were read as HTML."""
    tooltip.setText('<a & b>')

    assert tooltip.textContent.toPlainText() == '<a & b>'


def testCopyButtonCopiesHtmlSpecialCharactersIntact(tooltip):
    tooltip.setText('<a & b>')

    tooltip.toClipBoard()

    assert QApplication.clipboard().text() == '<a & b>'


def testMultilineValueIsShownAndCopiedWithLineBreaks(tooltip):
    """LUCK-021: the copy had <br> instead of the line breaks."""
    tooltip.setText('first < line\nsecond & line')

    tooltip.toClipBoard()

    assert tooltip.textContent.toPlainText() == 'first < line\nsecond & line'
    assert QApplication.clipboard().text() == 'first < line\nsecond & line'


def testConsecutiveSpacesAreKept(tooltip):
    tooltip.setText('a   b')

    assert tooltip.textContent.toPlainText() == 'a   b'


def testMovingTheMouseBeforeAClickDoesNotFail(tooltip):
    """LUCK-021: clickPosition did not exist until the first click."""
    position = tooltip.pos()
    event = QMouseEvent(QEvent.Type.MouseMove, QPointF(5, 5), QPointF(5, 5),
                        Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier)

    tooltip.mouseMoveEvent_fm(event)

    assert tooltip.pos() == position
