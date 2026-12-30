# SPDX-License-Identifier: GPL-3.0-or-later
"""The pause after which the editor processes its text (parameters and parentheses)."""
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

from MyPackages.MyPlainTextEdit import typingPauseMs


def testTheTextIsProcessedOnlyAfterAPause(mainWindow):
    """The timer waited the time that reading the text took plus 10 ms, so the whole text
    was processed between two keys of normal typing."""
    editor = mainWindow.current_etlEditor

    assert editor.typingTimer.interval() >= typingPauseMs
    editor.setPlainText('SELECT 1')
    editor.onTypingStopped()

    assert editor.typingTimer.interval() >= typingPauseMs >= 100


def testSeveralKeysInARowAreProcessedOnce(mainWindow, qtbot):
    editor = mainWindow.current_etlEditor
    ready = []
    editor.textReady.connect(lambda sender, text: ready.append(text))

    for key in 'SELECT {year}':
        editor.insertPlainText(key)
        qtbot.wait(20)
    qtbot.waitUntil(lambda: bool(ready), timeout=10000)
    qtbot.wait(typingPauseMs + 100)

    assert ready == [editor.toPlainText()]
