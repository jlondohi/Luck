"""PyQt6 widget tests for MyPackages.MyTooltip (floating cell/error viewer).

The real ``Tooltip.ui`` file and icons are loaded from src/resources (read-only).
"""
import pytest
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QFontDatabase, QFontInfo, QFontMetrics, QMouseEvent, QTextCursor
from PyQt6.QtWidgets import QApplication

from MyPackages.AppPaths import AppPaths
from MyPackages.MyTooltip import MyTooltip
from helpers.fakes import fakeI18n, makeFakeMain


@pytest.fixture
def tooltip(qtbot, srcPath):
    owner = makeFakeMain(parent=makeFakeMain(paths=AppPaths(srcPath)), tl_3='#ff0000')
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


def shownFont(tooltip):
    """Font of the first character shown in the tooltip."""
    cursor = QTextCursor(tooltip.textContent.document())
    cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)
    return cursor.charFormat().font()


def systemFixedFont():
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)


@pytest.fixture
def needsFonts(qapp):
    """Skips where the widths cannot be measured.

    The offscreen plugin of Qt on Windows has no font database: every font is reported
    without family and without fixed pitch. It is checked once the QApplication exists.
    """
    if not QFontInfo(systemFixedFont()).fixedPitch():
        pytest.skip('the Qt platform plugin has no font database')


def testTextUsesTheSystemFixedFontFamily(tooltip):
    """LUCK-087: the proportional font moved the ^ of the SQL errors."""
    tooltip.setText('abc')

    assert tooltip.fixedFamily == systemFixedFont().family()
    assert shownFont(tooltip).families()[0] == tooltip.fixedFamily


def testFixedFamilyWinsOverTheProfileStyleSheetAndKeepsItsSize(tooltip):
    """The profile style sheet sets a proportional font on the QTextEdit; its size is kept."""
    tooltip.setStyleSheet("QTextEdit { font: 13pt 'Segoe UI'; }")
    tooltip.setText("select 'linea 1' char\n                 ^")

    cursor = QTextCursor(tooltip.textContent.document())
    cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)

    assert cursor.charFormat().fontFamilies()[0] == tooltip.fixedFamily
    assert cursor.charFormat().fontPointSize() == 0
    assert tooltip.textContent.font().pointSize() == 13


def testTextFontHasAFixedPitch(tooltip, needsFonts):
    tooltip.setText('abc')

    font = shownFont(tooltip)

    assert QFontInfo(font).fixedPitch()
    metrics = QFontMetrics(font)
    assert metrics.horizontalAdvance('iiii') == metrics.horizontalAdvance('MMMM')


def testCaretOfASqlErrorIsUnderTheRightWord(tooltip, needsFonts):
    """The ^ keeps its column: the text before it is as wide as the spaces that align it."""
    tooltip.setText("select 'linea 1' char\n                 ^")

    metrics = QFontMetrics(shownFont(tooltip))

    assert metrics.horizontalAdvance("select 'linea 1' ") == metrics.horizontalAdvance(' ' * 17)
    assert tooltip.textContent.toPlainText().endswith('\n                 ^')


def testFontFamilyIsUsableInTheHtml(tooltip):
    assert tooltip.fixedFamily
    assert '"' not in tooltip.fixedFamily and "'" not in tooltip.fixedFamily
