"""Extension of the names chosen in the save dialogs (LUCK-065).

The native Windows dialog appends the extension of the selected filter, but the
Qt dialog used on Linux does not. The dialogs are replaced by mocks.
"""
from unittest.mock import MagicMock

import pytest

from MyPackages.utils import execute_methods, window_methods
from MyPackages.utils.window_methods import ensureFileExtension
from helpers.fakes import FakeConfig, makeFakeMain


@pytest.mark.parametrize(('fileName', 'selectedFilter', 'expected'), [
    ('/home/luck/query', 'SQL file (*.sql)', '/home/luck/query.sql'),
    ('/home/luck/query', 'SQL parameter files (*.sqlp)', '/home/luck/query.sqlp'),
    ('/home/luck/data', 'CSV files comma-delimited (*.csv)', '/home/luck/data.csv'),
    ('/home/luck/data', 'Excel file (*.xlsx)', '/home/luck/data.xlsx'),
    ('/home/luck/Luck Log-2026-12-05 11-03-51', 'Log file (*.log)', '/home/luck/Luck Log-2026-12-05 11-03-51.log'),
])
def testNameWithoutExtensionGetsTheOneOfTheFilter(fileName, selectedFilter, expected):
    assert ensureFileExtension(fileName, selectedFilter) == expected


@pytest.mark.parametrize(('fileName', 'selectedFilter'), [
    ('/home/luck/query.sql', 'SQL file (*.sql)'),
    ('/home/luck/notes.txt', 'SQL file (*.sql)'),
    ('/home/luck/data.xlsx', 'CSV files comma-delimited (*.csv)'),
    ('C:/Users/luck/data.CSV', 'Excel file (*.xlsx)'),
])
def testExistingExtensionIsKept(fileName, selectedFilter):
    assert ensureFileExtension(fileName, selectedFilter) == fileName


def testDottedFolderDoesNotCountAsExtension():
    assert ensureFileExtension('/home/luck/v1.2/query', 'SQL file (*.sql)') == '/home/luck/v1.2/query.sql'


@pytest.mark.parametrize('selectedFilter', ['', None, 'All files (*)'])
def testFilterWithoutExtensionLeavesTheName(selectedFilter):
    assert ensureFileExtension('/home/luck/query', selectedFilter) == '/home/luck/query'


def testCancelledDialogStaysEmpty():
    assert ensureFileExtension('', 'SQL file (*.sql)') == ''


@pytest.fixture
def fileDialog(monkeypatch):
    dialog = MagicMock(name='QFileDialog')
    monkeypatch.setattr(window_methods, 'QFileDialog', dialog)
    monkeypatch.setattr(execute_methods, 'QFileDialog', dialog)
    return dialog


@pytest.mark.parametrize(('function', 'extension'), [
    (window_methods.saveFileAs, '.sql'),
    (window_methods.saveFilePAs, '.sqlp'),
])
def testSqlDialogsAppendTheExtension(fileDialog, function, extension):
    fileDialog.getSaveFileName.return_value = ('/home/luck/query', f'label (*{extension})')

    assert function(makeFakeMain()) == f'/home/luck/query{extension}'


@pytest.mark.parametrize('function', [window_methods.saveFileAs, window_methods.saveFilePAs])
def testSqlDialogsCancelledReturnEmpty(fileDialog, function):
    fileDialog.getSaveFileName.return_value = ('', '')

    assert function(makeFakeMain()) == ''


def testLogRecordingAppendsTheExtension(fileDialog, tmp_path, monkeypatch):
    monkeypatch.setattr(execute_methods.time, 'sleep', lambda seconds: None)
    fileDialog.getSaveFileName.return_value = (str(tmp_path / 'session'), 'save-files.toFile5 (*.log)')
    window = makeFakeMain(
        recordingLog=False, cfg_app=FakeConfig({'dataPath': str(tmp_path)}),
        user='tester', getFullUsername=lambda: 'Test User', dsn='LUCK_TEST',
        timerRec=MagicMock(), bt_log=MagicMock(), actionRecLog=MagicMock(),
        lbl_status=MagicMock(), recIcon1=None,
    )

    execute_methods.recLog(window)
    execute_methods.recLog(window)

    assert (tmp_path / 'session.log').is_file()
    assert not (tmp_path / 'session').exists()
