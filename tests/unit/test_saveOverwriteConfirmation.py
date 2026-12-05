"""Replacing an existing file whose name was completed with the filter extension (LUCK-068).

The Qt dialog used on Linux only asks before replacing the typed name; when the
name is completed afterwards (LUCK-065), askSaveFileName asks itself. The dialog
and the message box are replaced by mocks; files are written in tmp_path.
"""
from types import MethodType
from unittest.mock import MagicMock

import polars as pl
import pytest
from PyQt6.QtWidgets import QMessageBox

from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, fakeI18n, makeFakeMain

Yes = QMessageBox.StandardButton.Yes
No = QMessageBox.StandardButton.No


@pytest.fixture
def ui(monkeypatch):
    """Mocked save dialog and message box; the message box keeps the real buttons."""
    dialog = MagicMock(name='QFileDialog')
    messageBox = MagicMock(name='QMessageBox')
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    for module in (window_methods, execute_methods):
        monkeypatch.setattr(module, 'QFileDialog', dialog)
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    return dialog, messageBox.return_value


def testExistingCompletedNameIsReplacedAfterConfirmation(ui, tmp_path):
    dialog, question = ui
    (tmp_path / 'query.sql').write_text('old')
    dialog.getSaveFileName.return_value = (str(tmp_path / 'query'), 'SQL file (*.sql)')
    question.exec.return_value = Yes

    assert window_methods.askSaveFileName(makeFakeMain(), 'Save', '', 'SQL file (*.sql)') == (
        str(tmp_path / 'query.sql'), 'SQL file (*.sql)')
    question.setText.assert_called_once_with('save-files.overwrite')
    question.setDefaultButton.assert_called_once_with(No)


def testDecliningReopensTheDialogWithTheCompletedName(ui, tmp_path):
    dialog, question = ui
    (tmp_path / 'query.sql').write_text('old')
    dialog.getSaveFileName.side_effect = [
        (str(tmp_path / 'query'), 'SQL file (*.sql)'),
        (str(tmp_path / 'other'), 'SQL file (*.sql)'),
    ]
    question.exec.return_value = No

    fileName, _ = window_methods.askSaveFileName(makeFakeMain(), 'Save', '', 'SQL file (*.sql)')

    assert fileName == str(tmp_path / 'other.sql')
    reopened = dialog.getSaveFileName.call_args_list[1].args
    assert reopened[2] == str(tmp_path / 'query.sql')
    assert reopened[4] == 'SQL file (*.sql)'


def testDecliningAndCancellingReturnsNothing(ui, tmp_path):
    dialog, question = ui
    (tmp_path / 'query.sql').write_text('old')
    dialog.getSaveFileName.side_effect = [(str(tmp_path / 'query'), 'SQL file (*.sql)'), ('', '')]
    question.exec.return_value = No

    assert window_methods.askSaveFileName(makeFakeMain(), 'Save', '', 'SQL file (*.sql)') == ('', '')
    assert (tmp_path / 'query.sql').read_text() == 'old'


@pytest.mark.parametrize('typedName', ['query', 'query.sql'])
def testNoQuestionWhenNothingIsReplacedOrTheDialogAlreadyAsked(ui, tmp_path, typedName):
    dialog, question = ui
    if typedName == 'query.sql':
        (tmp_path / 'query.sql').write_text('old')  #typed name: the dialog itself asked
    dialog.getSaveFileName.return_value = (str(tmp_path / typedName), 'SQL file (*.sql)')

    fileName, _ = window_methods.askSaveFileName(makeFakeMain(), 'Save', '', 'SQL file (*.sql)')

    assert fileName == str(tmp_path / 'query.sql')
    question.exec.assert_not_called()


@pytest.mark.parametrize(('function', 'extension'), [
    (window_methods.saveFileAs, '.sql'),
    (window_methods.saveFilePAs, '.sqlp'),
])
@pytest.mark.parametrize(('answer', 'expected'), [(Yes, 'name'), (No, '')])
def testSqlDialogsConfirmTheReplacement(ui, tmp_path, function, extension, answer, expected):
    dialog, question = ui
    (tmp_path / f'name{extension}').write_text('old')
    dialog.getSaveFileName.side_effect = [(str(tmp_path / 'name'), f'label (*{extension})'), ('', '')]
    question.exec.return_value = answer

    result = function(makeFakeMain())

    assert result == (str(tmp_path / f'name{extension}') if expected else '')


@pytest.fixture
def exporter(tmp_path, monkeypatch):
    fake = makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path / 'downloads')}))
    (tmp_path / 'downloads').mkdir()
    for name in ('toFile', 'toFile_save', 'toFile_excelError', 'toFile_defaultSave'):
        setattr(fake, name, MethodType(getattr(execute_methods, name), fake))
    monkeypatch.setattr(execute_methods, 'QMessageBox', MagicMock(name='QMessageBox'))
    monkeypatch.setattr(execute_methods.subprocess, 'call', MagicMock())
    monkeypatch.setattr(execute_methods.os, 'startfile', MagicMock(), raising=False)
    return fake


@pytest.mark.parametrize(('answer', 'expectedHeader'), [(Yes, 'id,name'), (No, 'old')])
def testResultsExportConfirmsTheReplacement(ui, exporter, tmp_path, answer, expectedHeader):
    dialog, question = ui
    target = tmp_path / 'r1.csv'
    target.write_text('old')
    commaFilter = f"{fakeI18n('save-files', 'toFile1')} (*.csv)"
    dialog.getSaveFileName.side_effect = [(str(tmp_path / 'r1'), commaFilter), ('', '')]
    question.exec.return_value = answer

    exporter.toFile(pl.DataFrame({'id': [1], 'name': ['Luck']}), saveAs=True)

    assert target.read_text(encoding='utf-8').splitlines()[0] == expectedHeader


@pytest.mark.parametrize(('answer', 'replaced'), [(Yes, True), (No, False)])
def testExcelExportConfirmsTheReplacement(ui, exporter, tmp_path, answer, replaced):
    dialog, question = ui
    target = tmp_path / 'r2.xlsx'
    target.write_text('old')
    excelFilter = f"{fakeI18n('save-files', 'toFile4')} (*.xlsx)"
    dialog.getSaveFileName.side_effect = [(str(tmp_path / 'r2'), excelFilter), ('', '')]
    question.exec.return_value = answer

    exporter.toFile(pl.DataFrame({'id': [1]}), saveAs=True)

    assert (target.read_bytes() != b'old') == replaced


@pytest.mark.parametrize(('answer', 'replaced'), [(Yes, True), (No, False)])
def testLogRecordingConfirmsTheReplacement(ui, tmp_path, monkeypatch, answer, replaced):
    dialog, question = ui
    monkeypatch.setattr(execute_methods.time, 'sleep', lambda seconds: None)
    target = tmp_path / 'session.log'
    target.write_text('old')
    dialog.getSaveFileName.side_effect = [(str(tmp_path / 'session'), 'Log file (*.log)'), ('', '')]
    question.exec.return_value = answer
    window = makeFakeMain(
        recordingLog=False, cfg_app=FakeConfig({'dataPath': str(tmp_path)}),
        user='tester', getFullUsername=lambda: 'Test User', dsn='LUCK_TEST',
        timerRec=MagicMock(), bt_log=MagicMock(), actionRecLog=MagicMock(),
        lbl_status=MagicMock(), recIcon1=None,
    )

    execute_methods.recLog(window)
    if window.recordingLog:
        execute_methods.recLog(window)

    assert (target.read_text(encoding='utf-8') != 'old') == replaced


@pytest.mark.parametrize(('language', 'expected'), [
    ('en-US', '"r1.csv" already exists. Do you want to replace it?'),
    ('es-CO', '"r1.csv" ya existe. ¿Deseas reemplazarlo?'),
])
def testOverwriteMessageNamesTheFile(srcPath, language, expected):
    import yaml
    texts = yaml.safe_load((srcPath / 'i18n' / f'{language}.yaml').read_text(encoding='utf-8'))
    assert texts['save-files']['overwrite'].format('r1.csv') == expected
