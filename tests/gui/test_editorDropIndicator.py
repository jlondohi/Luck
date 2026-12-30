# SPDX-License-Identifier: GPL-3.0-or-later
"""Files dropped on the editor leave no drop indicator.

While something is dragged over a QPlainTextEdit, Qt draws a drop indicator (a caret
that does not blink) and stops drawing the text cursor; only Qt's own drop or leave
handling removes it. The editor's drop is handled by LUCK, so a file dropped on it left
the indicator for good and the cursor was no longer drawn. These tests use the real
window and compare the painted editor before and after the drop, without the focus, so
the text cursor itself is not painted.
"""
from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDragMoveEvent, QDropEvent
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def fileMimeData(path):
    """Mime data of a file dragged from the file explorer: its link, also as text."""
    data = QMimeData()
    url = QUrl.fromLocalFile(str(path))
    data.setUrls([url])
    data.setText(url.toString())
    return data


def dragAndDrop(editor, data, point, end='drop'):
    """Drag `data` over the editor to `point` and end the drag: 'drop' or 'leave' (cancelled).

    Returns whether the editor accepted the drag when it entered.
    """
    viewport = editor.viewport()
    actions = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction
    buttons, modifiers = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    enter = QDragEnterEvent(point, actions, data, buttons, modifiers)
    QApplication.sendEvent(viewport, enter)
    QApplication.sendEvent(viewport, QDragMoveEvent(point, actions, data, buttons, modifiers))
    if end == 'drop':
        QApplication.sendEvent(viewport, QDropEvent(QPointF(point), actions, data, buttons, modifiers))
    else:
        QApplication.sendEvent(viewport, QDragLeaveEvent())
    return enter.isAccepted()


def paintedEditor(editor):
    QApplication.processEvents()
    return editor.viewport().grab().toImage()


def preparedEditor(window):
    editor = window.current_etlEditor
    editor.setPlainText('select 1;\nselect 2;\nselect 3;')
    editor.clearFocus()
    window.setFocus()
    return editor


def dropPoint(editor):
    """A point on the text of the second line."""
    return QPoint(30, editor.fontMetrics().height() + 4)


def testAFileDroppedOnTheEditorLeavesNoIndicator(mainWindow, tmp_path):
    path = tmp_path / 'params.sqlp'
    path.write_text('year: 2024\n', encoding='utf-8')
    editor = preparedEditor(mainWindow)
    before = paintedEditor(editor)
    tabs = mainWindow.tabWidget.count()

    dragAndDrop(editor, fileMimeData(path), dropPoint(editor))

    assert mainWindow.tabWidget.count() == tabs
    assert paintedEditor(editor) == before


def testASqlFileDroppedOnTheEditorOpensAndLeavesNoIndicator(mainWindow, tmp_path):
    path = tmp_path / 'query.sql'
    path.write_text('select 4;', encoding='utf-8')
    editor = preparedEditor(mainWindow)
    before = paintedEditor(editor)
    tabs, tabIndex = mainWindow.tabWidget.count(), mainWindow.tabWidget.currentIndex()

    dragAndDrop(editor, fileMimeData(path), dropPoint(editor))

    assert mainWindow.tabWidget.count() == tabs + 1
    #The new tab is current: the tab where the file was dropped is shown again
    mainWindow.tabWidget.setCurrentIndex(tabIndex)
    editor.clearFocus()
    mainWindow.setFocus()
    assert paintedEditor(editor) == before


def testADraggedTextIsRefusedAndChangesNothing(mainWindow):
    #Text dragged inside the editor, with one cursor or after several (a click stops them)
    editor = preparedEditor(mainWindow)
    before, text = paintedEditor(editor), editor.toPlainText()
    data = QMimeData()
    data.setText('select 2;')

    accepted = dragAndDrop(editor, data, dropPoint(editor))

    assert not accepted
    assert editor.toPlainText() == text
    assert paintedEditor(editor) == before


def testACancelledFileDragLeavesNoIndicator(mainWindow, tmp_path):
    path = tmp_path / 'params.sqlp'
    path.write_text('year: 2024\n', encoding='utf-8')
    editor = preparedEditor(mainWindow)
    before = paintedEditor(editor)
    tabs = mainWindow.tabWidget.count()

    dragAndDrop(editor, fileMimeData(path), dropPoint(editor), end='leave')

    assert mainWindow.tabWidget.count() == tabs
    assert paintedEditor(editor) == before


def testWithoutADropThePaintedEditorDoesNotChange(mainWindow):
    #Control: the comparison only sees what the drop leaves
    editor = preparedEditor(mainWindow)

    assert paintedEditor(editor) == paintedEditor(editor)
