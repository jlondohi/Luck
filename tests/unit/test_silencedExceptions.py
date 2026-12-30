# SPDX-License-Identifier: GPL-3.0-or-later
"""Exceptions that were silenced without logging.

Every ``except`` block of ``src`` that neither logs, raises, uses the exception nor
tells the user must be in the inventory of justified blocks below. The blocks that
were changed now log the reason or tell the user; the main cases are tested here.
Dialogs, the file opener and the input dialogs are mocked.
"""
import ast
import logging
from pathlib import Path
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.utils import (execute_methods, plain_text_edit_methods, results_table_methods,
                              tabs_methods, window_methods)
from helpers.fakes import FakeConfig, bindExportFunctions, makeFakeMain

#Silent blocks that are correct as they are: (file, function, caught exception) and why
justifiedSilentBlocks = {
    ('AdminPolicy.py', 'load', 'FileNotFoundError'): 'no administrator policy is the normal case',
    ('Luck.py', 'readUserAppSettings', 'FileNotFoundError'): 'first start: the built-in log limits are used',
    ('Luck.py', 'readAppliedOptions', '(OSError, UnicodeError, yaml.YAMLError, AttributeError)'):
        'read before the debug log exists; the synchronization reads it again and logs what is wrong',
    ('SilentRun.py', 'hasConsole', '(AttributeError, ValueError)'): 'no standard streams (Luck.exe) or closed ones: nobody can answer',
    ('SilentRun.py', 'readAppSettings', 'FileNotFoundError'): 'no settings yet: the built-in login timeout is used',
    ('queryRows.py', 'typedSeries', '(TypeError, OverflowError)'):
        'values of several types in one column are built again with their common type',
    ('packCheck.py', 'checkPack', '(OSError, UnicodeError)'): 'reading the same file already gave its problem',
    ('settingPacks.py', 'readInherited', 'FileNotFoundError'): 'first start: nothing was inherited yet',
    ('AsyncTree.py', 'downloadTree', 'Exception'):
        'the statistics query is no longer run, so nothing can fail there',
    ('MyParamsManager.py', 'actionPaste', 'json.JSONDecodeError'): 'the clipboard holds no JSON',
    ('MyResultTable.py', 'headerMenuH', 'TypeError'): 'disconnect() without a previous connection',
    ('MyResultTable.py', 'filterNumColumn', 'ValueError'): 'the user is told with showInvalidNumber',
    ('MyTreeView.py', 'showMenu', 'TypeError'): 'disconnect() without a previous connection',
    ('execute_methods.py', 'toFile_save', 'PermissionError'): 'saved in Downloads and the user is told',
    ('execute_methods.py', 'toFile_excelError', 'PermissionError'): 'saved in Downloads and the user is told',
    ('execute_methods.py', 'getFullUsername', 'KeyError'): 'unknown account: the default name is used',
    ('execute_methods.py', 'abandonQuery', 'TypeError'): 'disconnect() without a previous connection',
    ('file_methods.py', 'writeAtomically', 'FileNotFoundError'): 'a new file has no permissions to keep',
    ('open_with_methods.py', 'offeredExecutable', 'OSError'): 'LUCK is not offered for the .sql files: the usual case',
    ('plain_text_edit_methods.py', 'changeSpacePerTab', 'ValueError'): 'the user is told (warnInvalidNumber)',
    ('plain_text_edit_methods.py', 'goToLineBlock', 'ValueError'): 'the user is told (warnInvalidNumber)',
    ('results_table_methods.py', 'changeFetch', 'ValueError'): 'the user is told (warnInvalidNumber)',
    ('window_methods.py', 'isUpdateCheckDue', 'ValueError'): 'no valid date of the last check: the check is due',
}


def silentBlocks(srcDir):
    """(file, function, exception) of the except blocks that do nothing visible with the error."""
    found = set()
    for path in srcDir.rglob('*.py'):
        if '__pycache__' in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding='utf-8'))
        owner = {}
        for function in ast.walk(tree):
            if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for node in ast.walk(function):
                    owner[id(node)] = function.name
        for handler in ast.walk(tree):
            if not isinstance(handler, ast.ExceptHandler):
                continue
            nodes = [node for statement in handler.body for node in ast.walk(statement)]
            calls = {ast.unparse(node.func) for node in nodes if isinstance(node, ast.Call)}
            #print: the message of the command line (runSilent)
            logs = any(name.startswith('logging.') or 'QMessageBox' in name or name == 'print' for name in calls)
            raises = any(isinstance(node, ast.Raise) for node in nodes)
            usesError = handler.name and any(isinstance(node, ast.Name) and node.id == handler.name
                                             for node in nodes)
            if not (logs or raises or usesError):
                kind = ast.unparse(handler.type) if handler.type else 'bare'
                found.add((path.name, owner.get(id(handler), '<module>'), kind))
    return found


def testEverySilentExceptBlockIsJustified(srcPath):
    unexplained = silentBlocks(srcPath) - set(justifiedSilentBlocks)

    assert sorted(unexplained) == []


#Number inputs: a value that is not a whole number is reported, a cancel is not
@pytest.fixture
def inputDialog(monkeypatch):
    def answer(module, text, ok):
        dialog = MagicMock()
        dialog.getText.return_value = (text, ok)
        monkeypatch.setattr(module, 'QInputDialog', dialog)
    return answer


@pytest.fixture
def warning(monkeypatch):
    warn = MagicMock(name='warnInvalidNumber')
    monkeypatch.setattr(plain_text_edit_methods, 'warnInvalidNumber', warn)
    monkeypatch.setattr(results_table_methods, 'warnInvalidNumber', warn)
    return warn


def testANonNumericFetchLimitIsReportedAndNotSaved(inputDialog, warning):
    inputDialog(results_table_methods, 'abc', True)
    window = makeFakeMain(cfg_session=FakeConfig({'fetch-limit': 500}))

    results_table_methods.changeFetch(window)

    warning.assert_called_once()
    assert warning.call_args.args[2] == 'status-bar.invalid-integer'
    assert warning.call_args.args[3] == 'abc'
    assert window.cfg_session.index['fetch-limit'] == 500
    assert window.fetch == 100


def testACancelledFetchLimitIsNotReported(inputDialog, warning):
    inputDialog(results_table_methods, '', False)
    window = makeFakeMain(cfg_session=FakeConfig({'fetch-limit': 500}))

    results_table_methods.changeFetch(window)

    warning.assert_not_called()
    assert window.cfg_session.index['fetch-limit'] == 500


def testANumericFetchLimitIsStillSaved(inputDialog, warning):
    inputDialog(results_table_methods, '2000', True)
    window = makeFakeMain(cfg_session=FakeConfig({'fetch-limit': 500}))
    window.cfg_session.save = MagicMock(name='save')

    results_table_methods.changeFetch(window)

    warning.assert_not_called()
    assert window.cfg_session.index['fetch-limit'] == 2000


@pytest.mark.parametrize('text, ok, reported', [('four', True, True), ('', False, False)])
def testSpacesPerTabReportOnlyAnAcceptedInvalidValue(inputDialog, warning, text, ok, reported):
    inputDialog(plain_text_edit_methods, text, ok)
    window = makeFakeMain(cfg_session=FakeConfig({'tab-spaces': 4}))

    plain_text_edit_methods.changeSpacePerTab(window)

    assert warning.called is reported
    assert window.cfg_session.index['tab-spaces'] == 4


@pytest.mark.parametrize('text, ok, reported', [('ten', True, True), ('3,x', True, True),
                                                ('1,2,3', True, True), ('', False, False)])
def testGoToLineReportsOnlyAnAcceptedInvalidValue(inputDialog, warning, text, ok, reported):
    inputDialog(plain_text_edit_methods, text, ok)
    editor = MagicMock(multiCursorEnabled=False)
    window = makeFakeMain(current_etlEditor=editor)

    plain_text_edit_methods.goToLineBlock(window)

    assert warning.called is reported
    if reported:
        assert warning.call_args.args[2] == 'status-bar.goto-invalid'
    editor.setTextCursor.assert_not_called()


def testTheInvalidNumberWarningShowsTheTypedValue(monkeypatch):
    messageBox = MagicMock()
    monkeypatch.setattr(plain_text_edit_methods, 'QMessageBox', messageBox)

    plain_text_edit_methods.warnInvalidNumber(makeFakeMain(), 'Go to', 'Write a number', 'ten')

    msg = messageBox.return_value
    msg.setWindowTitle.assert_called_once_with('Go to')
    msg.setText.assert_called_once_with('Write a number')
    msg.setInformativeText.assert_called_once_with('ten')
    msg.exec.assert_called_once()


#Saving a script with "Save as" to a place that cannot be written
def testAFailedSaveAsIsLoggedAndShown(monkeypatch, tmp_path, caplog):
    messageBox = MagicMock()
    monkeypatch.setattr(tabs_methods, 'QMessageBox', messageBox)
    target = tmp_path / 'missing folder' / 'q.sql'
    editor = MagicMock()
    editor.toPlainText.return_value = 'SELECT 1'
    tabData = {'origin': '', 'text_editor': editor, 'saved': False}
    window = makeFakeMain(tabWidget=MagicMock(), tabInfo={'tab': tabData},
                          saveFileAs=lambda: str(target))

    with caplog.at_level(logging.WARNING):
        saved = tabs_methods.savingChanges(window, 'tab', 'saveAs')

    assert saved is False
    assert tabData['origin'] == ''
    assert f'Unable to save the script {target}: FileNotFoundError' in caplog.text
    messageBox.return_value.exec.assert_called_once()


def testAnUnreadableOriginalScriptIsLogged(monkeypatch, tmp_path, caplog):
    original = tmp_path / 'q.sql'
    original.write_text('SELECT 1', encoding='utf-8')
    editor = MagicMock()
    editor.toPlainText.return_value = 'SELECT 1'
    window = makeFakeMain(tabInfo={'tab': {'origin': str(original), 'text_editor': editor}})

    def failingOpen(*args, **kwargs):
        raise PermissionError('denied')
    monkeypatch.setattr(tabs_methods, 'readScript', failingOpen)

    with caplog.at_level(logging.WARNING):
        changed = tabs_methods.unsavedChanges(window, 'tab')

    assert changed is True
    assert f'Unable to read {original} to compare it with the tab: PermissionError: denied' in caplog.text


#Quick export (F5): the CSV is saved, but the system cannot open it
@pytest.fixture
def quickExport(monkeypatch, tmp_path):
    messageBox = MagicMock()
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    window = bindExportFunctions(makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path)})))

    def run(system):
        monkeypatch.setattr(execute_methods.platform, 'system', lambda: system)
        execute_methods.toFile(window, pl.DataFrame({'id': [1, 2]}), saveAs=False)
        return messageBox.return_value
    return run


def testAnExportThatCannotBeOpenedOnWindowsIsReported(quickExport, monkeypatch, tmp_path, caplog):
    def failingStartfile(path):
        raise OSError('no application is associated')
    monkeypatch.setattr(execute_methods.os, 'startfile', failingStartfile, raising=False)

    with caplog.at_level(logging.WARNING):
        msg = quickExport('Windows')

    assert len(list(tmp_path.glob('*.csv'))) == 1
    assert 'Unable to open the exported file' in caplog.text
    msg.setText.assert_called_once_with('open-file.file-error')
    msg.exec.assert_called_once()


def testAnExportThatCannotBeOpenedOnLinuxIsReported(quickExport, monkeypatch, tmp_path, caplog):
    #xdg-open is installed but fails (code 4: no application found)
    monkeypatch.setattr(execute_methods.subprocess, 'call', lambda command, **options: 4)

    with caplog.at_level(logging.WARNING):
        msg = quickExport('Linux')

    assert len(list(tmp_path.glob('*.csv'))) == 1
    assert 'xdg-open ended with code 4' in caplog.text
    [path] = msg.setInformativeText.call_args.args
    assert Path(path).parent == tmp_path


def testAnExportWithoutXdgOpenIsReported(quickExport, monkeypatch, caplog):
    def missingOpener(command, **options):
        raise FileNotFoundError(2, 'No such file or directory', command[0])
    monkeypatch.setattr(execute_methods.subprocess, 'call', missingOpener)

    with caplog.at_level(logging.WARNING):
        msg = quickExport('Linux')

    assert 'FileNotFoundError' in caplog.text
    msg.exec.assert_called_once()


def testAnExportThatOpensShowsNoMessage(quickExport, monkeypatch, caplog):
    monkeypatch.setattr(execute_methods.subprocess, 'call', lambda command, **options: 0)

    with caplog.at_level(logging.WARNING):
        msg = quickExport('Linux')

    msg.exec.assert_not_called()
    assert 'Unable to open' not in caplog.text


def testTheDownloadsFallbackIsLogged(monkeypatch, tmp_path, caplog):
    def failingMakedirs(*args, **kwargs):
        raise PermissionError('read-only home')
    monkeypatch.setattr(window_methods.os.path, 'expanduser', lambda path: str(tmp_path / 'home'))
    monkeypatch.setattr(window_methods.os, 'makedirs', failingMakedirs)
    monkeypatch.setattr(window_methods.platform, 'system', lambda: 'Linux')
    window = makeFakeMain(cfg_app=FakeConfig({}))

    with caplog.at_level(logging.WARNING):
        try:
            window_methods.prepareFramework(window)
        except Exception:
            pass  #what prepareFramework does after the folder is not part of this test

    assert 'Unable to use the Downloads folder (PermissionError: read-only home)' in caplog.text


@pytest.mark.parametrize('language', ['en-US', 'es-CO'])
def testTheNewMessagesExistInEveryLanguage(srcPath, language):
    import yaml
    texts = yaml.safe_load((srcPath / 'resources' / 'i18n' / f'{language}.yaml').read_text(encoding='utf-8'))

    assert texts['open-file']['file-error']
    assert texts['status-bar']['invalid-integer']
    assert texts['status-bar']['goto-invalid']
