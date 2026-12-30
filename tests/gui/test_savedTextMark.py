# SPDX-License-Identifier: GPL-3.0-or-later
"""The unsaved mark of a script tab follows its text, in the real window.

A change marks the tab as unsaved at once; after a pause in the typing (``textReady``, sent
here by calling ``onTypingStopped``) the text is compared with the fingerprint of the saved
text, so undoing or deleting what was written marks the tab as saved again.
"""
import pytest
from PyQt6.QtGui import QTextCursor

from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, fakeDsn, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.core.sqlText import sameText, textFingerprint


def write(editor, text):
    """Writes `text` at the end of the editor, as typing does, and pauses."""
    cursor = editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    editor.setTextCursor(cursor)
    editor.insertPlainText(text)
    editor.onTypingStopped()


def deleteLast(editor, count):
    """Deletes the last `count` characters by hand, and pauses."""
    cursor = editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    for _ in range(count):
        cursor.deletePreviousChar()
    editor.onTypingStopped()


@pytest.fixture
def opened(mainWindow, tmp_path):
    """A script file opened in a tab: the editor, its tab data and the file."""
    script = tmp_path / 'query.sql'
    script.write_text('SELECT 1 AS a;', encoding='utf-8')
    mainWindow.openFile(dialog=False, fileNames=[str(script)])
    name = mainWindow.tabWidget.currentWidget().objectName()
    data = mainWindow.tabInfo[name]
    return data['text_editor'], data, script


def tabTooltip(window, data):
    """The tooltip of the tab of `data`."""
    for index in range(window.tabWidget.count()):
        name = window.tabWidget.widget(index).objectName()
        if window.tabInfo.get(name) is data:
            return window.tabWidget.tabToolTip(index)
    return None


def testTheFingerprintComparesTheText():
    saved = textFingerprint('SELECT 1')

    assert sameText(saved, 'SELECT 1') is True
    assert sameText(saved, 'SELECT 2') is False
    assert sameText(saved, 'SELECT 10') is False
    assert sameText(None, 'SELECT 1') is None
    assert textFingerprint('') != textFingerprint(' ')


def testAnOpenedFileIsSaved(opened):
    _, data, _ = opened

    assert data['saved'] is True
    assert data['savedFingerprint'] == textFingerprint('SELECT 1 AS a;')


def testWritingAndUndoingLeavesTheTabSaved(opened):
    editor, data, _ = opened

    write(editor, '\nSELECT 2;')
    assert data['saved'] is False
    editor.undo()
    editor.onTypingStopped()

    assert editor.toPlainText() == 'SELECT 1 AS a;'
    assert data['saved'] is True


def testWritingAndDeletingByHandLeavesTheTabSaved(opened):
    editor, data, _ = opened

    write(editor, 'xyz')
    assert data['saved'] is False
    deleteLast(editor, 3)

    assert data['saved'] is True


def testARealChangeLeavesTheTabUnsaved(opened, mainWindow):
    editor, data, _ = opened

    write(editor, ' -- note')

    assert data['saved'] is False
    assert 'False' in tabTooltip(mainWindow, data)


def testSavingMarksTheNewTextAsSaved(opened, mainWindow):
    editor, data, script = opened
    write(editor, ' -- note')

    assert mainWindow.savingChanges('', 'save') is True

    assert data['saved'] is True
    assert 'True' in tabTooltip(mainWindow, data)
    deleteLast(editor, len(' -- note'))
    assert data['saved'] is False
    write(editor, ' -- note')
    assert data['saved'] is True
    assert script.read_text(encoding='utf-8').endswith('-- note')


def testANewTabIsComparedWithTheEmptyText(mainWindow):
    name = mainWindow.tabWidget.currentWidget().objectName()
    data = mainWindow.tabInfo[name]
    editor = data['text_editor']

    write(editor, 'SELECT')
    assert data['saved'] is False
    deleteLast(editor, len('SELECT'))

    assert data['saved'] is True


def testReloadingTheFileMarksTheTabSaved(opened, mainWindow, monkeypatch):
    editor, data, _ = opened
    #The user confirms that the changes are lost
    monkeypatch.setattr(window_methods, 'confirmReload', lambda *args: True)
    write(editor, ' -- note')

    mainWindow.reloadETL()

    assert editor.toPlainText() == 'SELECT 1 AS a;'
    assert data['saved'] is True


def testARestoredSessionKeepsTheStateOfItsTabs(opened, mainWindow, qtbot, srcPath, userDataDir, connectCalls):
    from MyPackages.MainWindow import MainWindow
    editor, data, script = opened
    write(editor, ' -- note')
    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    mainWindow.close()

    restored = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: restored.asyncConnMan.isFinished(), timeout=5000)
    try:
        tab = next(tabData for tabData in restored.tabInfo.values() if tabData['origin'] == str(script).replace('\\', '/')
                   or tabData['origin'] == str(script))
        restoredEditor = tab['text_editor']
        restoredEditor.onTypingStopped()
        assert tab['saved'] is False
        deleteLast(restoredEditor, len(' -- note'))
        assert tab['saved'] is True
    finally:
        restored.close()


def testASessionOfAnEarlierVersionKeepsItsMarks(opened, mainWindow, qtbot, srcPath, userDataDir, connectCalls):
    """Without a fingerprint, a saved tab takes its text as the saved one; an unsaved tab keeps its mark."""
    import json
    from MyPackages.MainWindow import MainWindow
    editor, _, script = opened
    write(editor, ' -- note')
    mainWindow.actualSession.saveSession(mainWindow.tabInfo)
    mainWindow.close()
    sessionFile = userDataDir / 'Sessions' / 'session.json'
    stored = json.loads(sessionFile.read_text(encoding='utf-8'))
    for tab in stored['tabs']:
        tab.pop('savedFingerprint')
        tab['saved'] = not tab['origin']
    sessionFile.write_text(json.dumps(stored), encoding='utf-8')

    restored = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: restored.asyncConnMan.isFinished(), timeout=5000)
    try:
        tabs = list(restored.tabInfo.values())
        unsaved = next(tab for tab in tabs if tab['origin'])
        saved = next(tab for tab in tabs if not tab['origin'])
        assert unsaved['savedFingerprint'] is None
        deleteLast(unsaved['text_editor'], len(' -- note'))
        assert unsaved['saved'] is False
        assert saved['savedFingerprint'] == textFingerprint(saved['text_editor'].toPlainText())
        write(saved['text_editor'], 'x')
        assert saved['saved'] is False
        deleteLast(saved['text_editor'], 1)
        assert saved['saved'] is True
    finally:
        restored.close()
