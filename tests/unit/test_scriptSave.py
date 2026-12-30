# SPDX-License-Identifier: GPL-3.0-or-later
"""Saving a script writes its file atomically.

"Save" and the save before closing wrote the user's script in place: a write that failed
partway (full disk, network share, removed drive) lost the original script. The script
is now written through a temporary file that replaces it.
"""
import os
from unittest.mock import MagicMock

import pytest

from MyPackages.utils import file_methods, tabs_methods
from helpers.fakes import makeFakeMain


def makeWindow(origin, text, saveAs=''):
    editor = MagicMock()
    editor.toPlainText.return_value = text
    tabData = {'origin': str(origin), 'text_editor': editor, 'saved': False}
    window = makeFakeMain(tabWidget=MagicMock(), tabInfo={'tab': tabData},
                          saveFileAs=lambda: str(saveAs))
    for name in ('updateTabIcons', 'updateTabTooltips', 'autosaveSession'):
        setattr(window, name, MagicMock(name=name))
    return window, tabData


@pytest.fixture
def messageBox(monkeypatch):
    box = MagicMock()
    monkeypatch.setattr(tabs_methods, 'QMessageBox', box)
    return box


def testAFailedWriteLeavesTheOriginalScriptIntact(tmp_path, monkeypatch, messageBox):
    script = tmp_path / 'q.sql'
    script.write_bytes(b'SELECT original')
    window, tabData = makeWindow(script, 'SELECT new\nFROM t')

    def diskFull(*args):
        raise OSError(28, 'No space left on device')
    monkeypatch.setattr(file_methods.os, 'fsync', diskFull)

    assert tabs_methods.savingChanges(window, 'tab', 'save') is False

    assert script.read_bytes() == b'SELECT original'
    assert [path.name for path in tmp_path.iterdir()] == ['q.sql']   #no temporary file left
    assert tabData['saved'] is False
    messageBox.return_value.exec.assert_called_once()


def testSaveWritesTheTextWithTheLineEndingsOfTheSystem(tmp_path, messageBox):
    script = tmp_path / 'q.sql'
    script.write_bytes(b'old')
    window, tabData = makeWindow(script, 'SELECT ñ\nFROM t')

    assert tabs_methods.savingChanges(window, 'tab', 'save') is True

    assert script.read_bytes() == f'SELECT ñ{os.linesep}FROM t'.encode('utf-8')
    assert tabData['saved'] is True
    window.autosaveSession.assert_called_once()
    messageBox.return_value.exec.assert_not_called()


def testSaveAsWritesTheChosenFileAndMakesItTheFileOfTheTab(tmp_path, messageBox):
    target = tmp_path / 'new.sql'
    window, tabData = makeWindow('', 'SELECT 1', saveAs=target.as_posix())   #as Qt dialogs give it
    window.tabWidget.count.return_value = 2
    window.tabWidget.widget.side_effect = lambda index: MagicMock(objectName=lambda: ('other', 'tab')[index])

    assert tabs_methods.savingChanges(window, 'tab', 'saveAs') is True

    assert target.read_text(encoding='utf-8') == 'SELECT 1'
    assert tabData['origin'] == target.as_posix()
    window.tabWidget.setTabText.assert_called_once_with(1, 'new.sql')
