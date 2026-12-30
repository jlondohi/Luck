# SPDX-License-Identifier: GPL-3.0-or-later
"""The session is saved while LUCK is used, not only on a few events.

The real window: a few seconds after typing stops, every few minutes, when a tab is
created, when LUCK stops being the active application, and when the system ends the
user's session. Nothing is saved while the previous session is restored.
"""
import json

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from MyPackages import SessionHandler
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def savedTexts(userDataDir):
    """Texts of the tabs in the session file, as a new start would read them (none yet)."""
    sessionFile = userDataDir / 'Sessions' / 'session.json'
    if not sessionFile.exists():
        return []
    stored = json.loads(sessionFile.read_text(encoding='utf-8'))
    return [tab['text_editor'] for tab in stored['tabs']]


def scriptEditor(window):
    for index in range(window.tabWidget.count()):
        if window.tabWidget.widget(index).objectName().startswith('scriptTab'):
            window.tabWidget.setCurrentIndex(index)
            return window.current_etlEditor
    window.newScriptTab()
    return window.current_etlEditor


def testTheAutosaveStartsWithTheWindow(mainWindow):
    assert mainWindow.autosaveEnabled
    assert mainWindow.autosavePeriodicTimer.isActive()
    assert mainWindow.autosaveTimer.isSingleShot()
    assert mainWindow.autosaveTimer.interval() == 3000
    assert mainWindow.autosavePeriodicTimer.interval() == 2 * 60 * 1000


def testTheSessionIsSavedAfterTypingStops(mainWindow, qtbot, userDataDir):
    editor = scriptEditor(mainWindow)
    mainWindow.autosaveTimer.setInterval(50)

    editor.setPlainText('SELECT 42 AS answer')

    assert mainWindow.autosaveTimer.isActive()
    qtbot.waitUntil(lambda: 'SELECT 42 AS answer' in savedTexts(userDataDir), timeout=10000)


def testThePeriodicSaveWritesOnlyChanges(mainWindow, monkeypatch):
    editor = scriptEditor(mainWindow)
    editor.setPlainText('SELECT 1')
    mainWindow.autosavePeriodicTimer.timeout.emit()
    writes = []
    original = mainWindow.actualSession.writeAtomically
    monkeypatch.setattr(mainWindow.actualSession, 'writeAtomically',
                        lambda path, writer: (writes.append(path), original(path, writer))[1])

    mainWindow.autosavePeriodicTimer.timeout.emit()
    assert writes == []

    editor.setPlainText('SELECT 2')
    mainWindow.autosavePeriodicTimer.timeout.emit()
    assert len(writes) == 1


def scriptTabCount(window):
    return sum(window.tabWidget.widget(index).objectName().startswith('scriptTab')
               for index in range(window.tabWidget.count()))


def testANewTabIsSavedAtOnce(mainWindow, userDataDir):
    mainWindow.newScriptTab()

    assert len(savedTexts(userDataDir)) == scriptTabCount(mainWindow)
    mainWindow.newScriptTab()
    assert len(savedTexts(userDataDir)) == scriptTabCount(mainWindow)


def testTheSessionIsSavedWhenLuckStopsBeingTheActiveApplication(mainWindow, userDataDir):
    scriptEditor(mainWindow).setPlainText('SELECT 7')

    QApplication.instance().applicationStateChanged.emit(Qt.ApplicationState.ApplicationInactive)

    assert 'SELECT 7' in savedTexts(userDataDir)


def testTheSessionIsSavedWhenTheSystemEndsTheUserSession(mainWindow, userDataDir):
    scriptEditor(mainWindow).setPlainText('SELECT 8')

    #commitDataRequest carries a QSessionManager, which cannot be created here: the slot is
    ##called as the signal would call it. That it is connected is checked when the window
    ##closes: stopAutosave disconnects it, which raises when it is not connected
    mainWindow.autosaveSession(None)

    assert 'SELECT 8' in savedTexts(userDataDir)


def testTheTextIsRestoredAfterAForcedEnd(mainWindow, userDataDir):
    scriptEditor(mainWindow).setPlainText('SELECT 9 -- typed, never executed')
    mainWindow.autosaveTimer.timeout.emit()

    #The window is not closed (no closeEvent): a new start reads what the autosave wrote
    restored = SessionHandler(mainWindow).session

    texts = [tab['text_editor'] for key, tab in restored.items() if key != 'version']
    assert 'SELECT 9 -- typed, never executed' in texts


def testNothingIsSavedWhileThePreviousSessionIsRestored(mainWindow, qtbot, userDataDir,
                                                       srcPath, monkeypatch):
    from MyPackages.MainWindow import MainWindow

    scriptEditor(mainWindow).setPlainText('SELECT 10')
    mainWindow.newScriptTab()
    scriptEditor(mainWindow)
    mainWindow.autosaveTimer.timeout.emit()
    saved = savedTexts(userDataDir)
    saves = []
    monkeypatch.setattr(SessionHandler, 'saveSession', lambda self, *args: saves.append(args))

    second = MainWindow(srcPath, userDataDir)
    try:
        qtbot.waitUntil(second.asyncConnMan.isFinished, timeout=5000)
        assert saves == []
        assert second.autosaveEnabled
        assert savedTexts(userDataDir) == saved
    finally:
        second.close()


def testClosingTheWindowStopsTheAutosave(mainWindow):
    mainWindow.close()

    assert not mainWindow.autosaveEnabled
    assert not mainWindow.autosaveTimer.isActive()
    assert not mainWindow.autosavePeriodicTimer.isActive()


def testTheSessionIsSavedWhenAScriptIsSaved(mainWindow, userDataDir, tmp_path):
    editor = scriptEditor(mainWindow)
    script = tmp_path / 'q.sql'
    mainWindow.tabInfo[mainWindow.tabWidget.currentWidget().objectName()]['origin'] = str(script)
    editor.setPlainText('SELECT 11')

    assert mainWindow.savingChanges('', 'save') is True

    assert script.read_text(encoding='utf-8') == 'SELECT 11'
    stored = json.loads((userDataDir / 'Sessions' / 'session.json').read_text(encoding='utf-8'))
    [tab] = [tab for tab in stored['tabs'] if tab['text_editor'] == 'SELECT 11']
    assert tab['saved'] is True and tab['origin'] == str(script)
