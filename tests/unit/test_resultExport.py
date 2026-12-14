"""Tests of MyPackages.ResultExport: writing a result to a file, without Qt."""
import openpyxl
import polars as pl
import pytest

from MyPackages import ResultExport
from MyPackages.ResultExport import ExportOutcome, ExportPlan, exportResult


@pytest.fixture
def data() -> pl.DataFrame:
    return pl.DataFrame({'id': [1, 2], 'name': ['Luck', 'Ñandú; "quoted"'], 'amount': [1.5, None]})


@pytest.fixture
def deniedPath(monkeypatch):
    """Writing to the returned path fails for lack of permission; other paths are written."""
    write = ResultExport.writeResult
    denied = []

    def guardedWrite(data, path, fileType='csv', sep=';'):
        if path in denied:
            raise PermissionError(13, 'Permission denied', path)
        write(data, path, fileType, sep)
    monkeypatch.setattr(ResultExport, 'writeResult', guardedWrite)
    return denied


def testAQuickExportIsWrittenWithItsSeparatorAndOpened(data, tmp_path):
    path = str(tmp_path / 'quick.csv')
    opened = []

    outcome = exportResult(data, ExportPlan('quick', path, sep=';'), opened.append)

    assert outcome == ExportOutcome('opened', path)
    assert opened == [path]
    assert pl.read_csv(path, separator=';').equals(data)


def testAQuickExportThatCannotBeOpenedKeepsItsFile(data, tmp_path):
    path = str(tmp_path / 'quick.csv')

    def failingOpener(target):
        raise OSError('xdg-open ended with code 4')

    outcome = exportResult(data, ExportPlan('quick', path, sep=','), failingOpener)

    assert outcome == ExportOutcome('openFailed', path, error='OSError: xdg-open ended with code 4')
    assert pl.read_csv(path).equals(data)


def testAQuickExportThatCannotBeWrittenFails(data, tmp_path):
    path = str(tmp_path / 'missing folder' / 'quick.csv')
    opened = []

    outcome = exportResult(data, ExportPlan('quick', path), opened.append)

    assert outcome.kind == 'failed' and outcome.path == path and outcome.error
    assert opened == []


@pytest.mark.parametrize('sep', [',', ';', '|'])
def testASavedCsvUsesTheChosenSeparator(data, tmp_path, sep):
    path = str(tmp_path / 'chosen.csv')

    outcome = exportResult(data, ExportPlan('save', path, str(tmp_path / 'fallback.csv'), 'csv', sep))

    assert outcome == ExportOutcome('saved', path)
    assert pl.read_csv(path, separator=sep).equals(data)


def testASavedExcelKeepsTheValues(data, tmp_path):
    path = str(tmp_path / 'chosen.xlsx')

    assert exportResult(data, ExportPlan('save', path, '', 'excel')) == ExportOutcome('saved', path)
    assert list(openpyxl.load_workbook(path).active.values) == [
        ('id', 'name', 'amount'), (1, 'Luck', 1.5), (2, 'Ñandú; "quoted"', None)]


@pytest.mark.parametrize('fileType', ['csv', 'excel'])
def testAFileWithoutPermissionGoesToTheDataFolder(data, tmp_path, deniedPath, fileType):
    path, fallback = str(tmp_path / 'chosen.out'), str(tmp_path / 'fallback.csv')
    deniedPath.append(path)

    outcome = exportResult(data, ExportPlan('save', path, fallback, fileType, ',', 'Title'))

    assert outcome == ExportOutcome('savedDefault', fallback, title='Title')
    assert pl.read_csv(fallback, separator=';').equals(data)


def testAnotherErrorOfTheChosenFileFails(data, tmp_path):
    path = str(tmp_path / 'missing folder' / 'chosen.csv')

    outcome = exportResult(data, ExportPlan('save', path, str(tmp_path / 'fallback.csv')))

    assert outcome.kind == 'failed' and outcome.path == path
    assert not (tmp_path / 'fallback.csv').exists()


def testAnExcelWithTooManyRowsIsSavedAsASemicolonCsv(data, tmp_path):
    path = str(tmp_path / 'big.xlsx')

    outcome = exportResult(data, ExportPlan('excelTooLarge', path, str(tmp_path / 'fallback.csv')))

    assert outcome == ExportOutcome('savedAsCsv', str(tmp_path / 'big.csv'))
    assert not (tmp_path / 'big.xlsx').exists()
    assert pl.read_csv(tmp_path / 'big.csv', separator=';').equals(data)


def testAnExcelWithTooManyRowsWithoutPermissionGoesToTheDataFolder(data, tmp_path, deniedPath):
    fallback = str(tmp_path / 'fallback.csv')
    deniedPath.append(str(tmp_path / 'big.csv'))

    outcome = exportResult(data, ExportPlan('excelTooLarge', str(tmp_path / 'big.xlsx'), fallback,
                                            title='Too many rows'))

    assert outcome == ExportOutcome('savedDefault', fallback, title='Too many rows')


def testTheDefaultSaveWritesASemicolonCsv(data, tmp_path):
    path = str(tmp_path / 'default.csv')

    assert exportResult(data, ExportPlan('default', path, title='Cancelled')) == ExportOutcome(
        'savedDefault', path, title='Cancelled')
    assert pl.read_csv(path, separator=';').equals(data)


def testADefaultSaveThatCannotBeWrittenFails(data, tmp_path):
    path = str(tmp_path / 'missing folder' / 'default.csv')

    outcome = exportResult(data, ExportPlan('default', path, title='Cancelled'))

    assert outcome.kind == 'failed' and outcome.path == path and outcome.error


def testTheExcelRowLimitLeavesRoomForTheHeader():
    assert ResultExport.excelRowLimit < 1_048_576
