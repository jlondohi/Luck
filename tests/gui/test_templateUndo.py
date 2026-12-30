# SPDX-License-Identifier: GPL-3.0-or-later
"""A template inserted from the Templates menu is one undo step of its own.

The real window: after typing, a template is inserted with its menu action; the first undo
removes the template and leaves the text typed before it.
"""
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def testUndoAfterATemplateLeavesTheTextTypedBefore(mainWindow):
    mainWindow.newScriptTab()
    editor = mainWindow.current_etlEditor
    editor.setPlainText('select 1;')
    editor.moveCursor(QTextCursor.MoveOperation.End)
    editor.setFocus()
    QTest.keyClicks(editor, ' -- ')
    action = next(action for action in mainWindow.menuTemplates.actions() if not action.isSeparator())
    template = mainWindow.list_tmplts.index[action.text()]

    action.trigger()
    assert editor.toPlainText() == 'select 1; -- ' + template
    editor.undo()

    assert editor.toPlainText() == 'select 1; -- '
