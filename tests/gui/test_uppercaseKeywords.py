# SPDX-License-Identifier: GPL-3.0-or-later
"""Edit > Convert keywords to uppercase writes in the text what the editor shows in uppercase.

The real MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC) with
the editor of its script tab and the highlighter of the profile in use, whose command
and function groups are shown in uppercase.
"""
import copy

import pytest
from PyQt6.QtGui import QTextCursor

from MyPackages.utils import plain_text_edit_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

script = ("select count(id) as total from sales -- select from comment\n"
          "where name = 'select from' and year = {select}\n"
          "/* from\n   where */ group by Straße")
#Only the keywords outside strings, comments and parameters change
converted = ("SELECT COUNT(id) AS total FROM sales -- select from comment\n"
             "WHERE name = 'select from' AND YEAR = {select}\n"
             "/* from\n   where */ GROUP BY Straße")


@pytest.fixture
def editor(mainWindow):
    mainWindow.tabWidget.setCurrentIndex(1)
    textEditor = mainWindow.current_etlEditor
    textEditor.setPlainText(script)
    textEditor.highlighter.rehighlight()
    return textEditor


def select(editor, start: int, end: int):
    cursor = editor.textCursor()
    cursor.setPosition(start)
    cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)


def testTheWholeScriptIsConvertedWithoutASelection(mainWindow, editor):
    select(editor, 10, 10)

    mainWindow.actionUppercase.trigger()

    assert editor.toPlainText() == converted
    assert (editor.textCursor().anchor(), editor.textCursor().position()) == (10, 10)


def testOnlyTheSelectionIsConvertedAndKeptSelected(mainWindow, editor):
    #From "count" to the middle of "from" on the first line
    start, end = script.index('count'), script.index('from') + 2
    select(editor, end, start)

    mainWindow.convertKeywordsToUppercase()

    expected = script[:start] + 'COUNT(id) AS total FR' + script[end:]
    assert editor.toPlainText() == expected
    assert (editor.textCursor().anchor(), editor.textCursor().position()) == (end, start)


def testOneUndoRestoresTheScript(mainWindow, editor):
    mainWindow.convertKeywordsToUppercase()
    assert editor.toPlainText() == converted

    editor.undo()

    assert editor.toPlainText() == script


def testAConvertedScriptMarksTheTabAsChanged(mainWindow, editor):
    tabName = mainWindow.tabWidget.currentWidget().objectName()
    mainWindow.tabInfo[tabName]['saved'] = True

    mainWindow.convertKeywordsToUppercase()

    assert mainWindow.tabInfo[tabName]['saved'] is False


def testAScriptAlreadyInUppercaseIsNotChanged(mainWindow, editor):
    editor.setPlainText(converted)
    undoSteps = editor.document().availableUndoSteps()

    assert mainWindow.convertKeywordsToUppercase() == 0
    assert editor.toPlainText() == converted
    #No empty step is left to undo
    assert editor.document().availableUndoSteps() == undoSteps


def testAProfileWithoutUppercaseChangesNothing(mainWindow, editor):
    profile = copy.deepcopy(mainWindow.dict_profiles[mainWindow.cfg_session.index['internal_profile']])
    for values in profile['other_colors'].values():
        if isinstance(values, list) and len(values) > 2:
            values[2] = False
    mainWindow.dict_profiles['WithoutUppercase'] = profile
    editor.highlighter.updateSettings('WithoutUppercase')
    editor.highlighter.rehighlight()

    assert mainWindow.convertKeywordsToUppercase() == 0
    assert editor.toPlainText() == script


@pytest.mark.parametrize('text, expected', [('select', 'SELECT'), ('straße', 'STRAßE'), ('', '')])
def testTheUppercaseKeepsTheLength(text, expected):
    assert plain_text_edit_methods.upperKeepingLength(text) == expected


def testTheActionIsInTheEditMenu(mainWindow):
    assert mainWindow.actionUppercase in mainWindow.menuEdit.actions()
    assert mainWindow.actionUppercase.text() == mainWindow.i18nNes('edit', 'uppercase')
