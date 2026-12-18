"""Tests of MyPackages.ResultExport: writing a result to a file, without Qt."""
import datetime as dt
from decimal import Decimal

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


@pytest.mark.parametrize('text, written', [
    ('=1+1', "'=1+1"),
    ('=HYPERLINK("http://x")', '\'=HYPERLINK("http://x")'),
    ('+57 300 1234567', "'+57 300 1234567"),
    ('@SUM(A1)', "'@SUM(A1)"),
    ('-x', "'-x"),
    ('\tdata', "'\tdata"),
    ('-5', '-5'),
    ('+1.5e3', '+1.5e3'),
    ('-0,5', '-0,5'),
    ('Luck', 'Luck'),
    ('a=b', 'a=b'),
    (None, None),
])
def testATextThatExcelWouldRunAsAFormulaIsProtected(text, written):
    data = pl.DataFrame({'text': [text], 'number': [-1]}, schema={'text': pl.String, 'number': pl.Int64})

    assert ResultExport.protectFormulas(data).rows() == [(written, -1)]


def testTheQuickExportProtectsTheFormulas(tmp_path):
    path = str(tmp_path / 'quick.csv')
    data = pl.DataFrame({'id': [-1, 2], 'text': ['=1+1', 'Luck']})

    exportResult(data, ExportPlan('quick', path, sep=';'))

    assert pl.read_csv(path, separator=';').rows() == [(-1, "'=1+1"), (2, 'Luck')]


@pytest.mark.parametrize('fileType', ['csv', 'excel'])
def testASavedFileKeepsTheTextsAsTheyAre(tmp_path, fileType):
    path = str(tmp_path / f'chosen.{"xlsx" if fileType == "excel" else "csv"}')
    data = pl.DataFrame({'text': ['=1+1']})

    exportResult(data, ExportPlan('save', path, str(tmp_path / 'fallback.csv'), fileType, ','))

    if fileType == 'csv':
        assert pl.read_csv(path).rows() == [('=1+1',)]
    else:
        assert list(openpyxl.load_workbook(path).active.values) == [('text',), ('=1+1',)]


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


#The Excel files, written with xlsxwriter (without pandas)
#--------------------------------------------------------
def readSheet(path):
    sheet = openpyxl.load_workbook(path).active
    return sheet, [[cell for cell in row] for row in sheet.iter_rows()]


def testEachTypeIsWrittenAsItsExcelType(tmp_path):
    data = pl.DataFrame({
        'int': [7], 'big': pl.Series([2**70], dtype=pl.Int128), 'float': [2.5],
        'decimal': pl.Series([Decimal('12.345')], dtype=pl.Decimal(10, 3)), 'flag': [True],
        'day': [dt.date(2026, 12, 14)], 'stamp': [dt.datetime(2026, 12, 14, 13, 45, 30)],
        'clock': [dt.time(8, 5, 3)], 'span': [dt.timedelta(hours=30, seconds=5)],
        'text': ['Ñandú'], 'blob': [b'\x00\x01'], 'items': [[1, 2]],
    })
    path = str(tmp_path / 'types.xlsx')

    ResultExport.writeResult(data, path, 'excel')

    sheet, rows = readSheet(path)
    assert [cell.value for cell in rows[0]] == data.columns
    values = {name: cell for name, cell in zip(data.columns, rows[1])}
    assert [values[name].value for name in ('int', 'float', 'decimal', 'flag', 'text')] == [7, 2.5, 12.345, True, 'Ñandú']
    assert values['big'].value == pytest.approx(2.0**70)
    assert (values['day'].value, values['day'].number_format) == (dt.datetime(2026, 12, 14), 'yyyy-mm-dd')
    assert (values['stamp'].value, values['stamp'].number_format) == (dt.datetime(2026, 12, 14, 13, 45, 30), 'yyyy-mm-dd hh:mm:ss')
    assert (values['clock'].value, values['clock'].number_format) == (dt.time(8, 5, 3), 'hh:mm:ss')
    assert values['span'].number_format == '[h]:mm:ss'
    assert (values['blob'].value, values['items'].value) == ("b'\\x00\\x01'", '[1, 2]')
    assert rows[0][0].font.bold


def testATextIsNeverTurnedIntoAFormulaALinkOrANumber(tmp_path):
    texts = ['=1+1', '=HYPERLINK("http://example.com")', 'http://example.com', '+1', '0012']
    path = str(tmp_path / 'texts.xlsx')

    ResultExport.writeResult(pl.DataFrame({'text': texts}), path, 'excel')

    sheet, rows = readSheet(path)
    assert [(row[0].value, row[0].data_type) for row in rows[1:]] == [(text, 's') for text in texts]
    assert sheet._hyperlinks == []


def testNullsNaNAndInfinitiesOfAnExcel(tmp_path):
    data = pl.DataFrame({'number': [None, float('nan'), float('inf'), float('-inf')], 'text': [None, 'a', None, 'b']})
    path = str(tmp_path / 'missing.xlsx')

    ResultExport.writeResult(data, path, 'excel')

    _, rows = readSheet(path)
    assert [[cell.value for cell in row] for row in rows[1:]] == [
        [None, None], [None, 'a'], ['inf', None], ['-inf', 'b']]


def testAnEmptyResultGivesAnExcelWithItsHeader(tmp_path):
    path = str(tmp_path / 'empty.xlsx')

    ResultExport.writeResult(pl.DataFrame({'a': [], 'b': []}, schema={'a': pl.Int64, 'b': pl.String}), path, 'excel')

    _, rows = readSheet(path)
    assert [[cell.value for cell in row] for row in rows] == [['a', 'b']]


def testATimeZoneIsRemovedFromTheDatesOfAnExcel(tmp_path):
    stamps = pl.Series('stamp', [dt.datetime(2026, 1, 1, 12)]).dt.replace_time_zone('UTC')
    path = str(tmp_path / 'zone.xlsx')

    ResultExport.writeResult(stamps.to_frame(), path, 'excel')

    _, rows = readSheet(path)
    assert rows[1][0].value == dt.datetime(2026, 1, 1, 12)


@pytest.mark.parametrize('zone', ['UTC', 'America/Bogota', 'Europe/Madrid'])
def testTheTimeZoneDataIsInstalled(zone):
    """Windows has no time zone data of its own: it comes from the tzdata package."""
    import zoneinfo
    try:
        zoneinfo.ZoneInfo(zone)
    except zoneinfo.ZoneInfoNotFoundError:
        pytest.fail(f'No time zone data for {zone}: install the requirements (tzdata)')


@pytest.mark.parametrize('fileType', ['excel', 'parquet', 'ndjson', 'csv'])
def testAPanicOfPolarsBecomesAnError(tmp_path, monkeypatch, fileType):
    """The panic of polars is not an Exception: the export must still be able to catch it."""
    def panic(*args, **kwargs):
        raise pl.exceptions.PanicException('a panic of polars')
    monkeypatch.setattr(ResultExport, 'writeExcel', panic)
    for method in ('write_parquet', 'write_ndjson', 'write_csv'):
        monkeypatch.setattr(pl.DataFrame, method, panic)

    with pytest.raises(ResultExport.ResultWriteError, match='a panic of polars'):
        ResultExport.writeResult(pl.DataFrame({'id': [1]}), str(tmp_path / 'file'), fileType)


def testAnExportWithAPanicOfPolarsFails(tmp_path, monkeypatch):
    def panic(*args, **kwargs):
        raise pl.exceptions.PanicException('a panic of polars')
    monkeypatch.setattr(ResultExport, 'writeExcel', panic)
    path = str(tmp_path / 'chosen.xlsx')

    outcome = exportResult(pl.DataFrame({'id': [1]}), ExportPlan('save', path, str(tmp_path / 'fallback.csv'), 'excel'))

    assert outcome.kind == 'failed' and 'a panic of polars' in outcome.error


def testTheExcelIsWrittenWithoutPandas(tmp_path, monkeypatch):
    def noPandas(*args, **kwargs):
        raise AssertionError('to_pandas was called')
    monkeypatch.setattr(pl.DataFrame, 'to_pandas', noPandas)
    path = str(tmp_path / 'plain.xlsx')

    ResultExport.writeResult(pl.DataFrame({'a': [1]}), path, 'excel')

    assert ResultExport.excelOptions['constant_memory'] is True
    assert readSheet(path)[1][1][0].value == 1
