"""CSV and Excel export tests for MyPackages.utils.execute_methods.toFile*.

Files are written to pytest's temporary folder and read back. Dialogs, message
boxes, the system locale and the "open folder" call are replaced with mocks.
"""
from types import MethodType
from unittest.mock import MagicMock

import openpyxl
import polars as pl
import pytest

from MyPackages.AppPaths import AppPaths
from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import FakeConfig, fakeI18n, makeFakeMain

exportFunctions = ('toFile', 'toFile_save', 'toFile_excelError', 'toFile_defaultSave')


@pytest.fixture
def sampleData() -> pl.DataFrame:
    return pl.DataFrame({'id': [1, 2], 'name': ['Luck', 'Ñandú; "quoted"'], 'amount': [1.5, None]})


@pytest.fixture
def uiMocks(monkeypatch):
    """Replace every interactive or system call used by the export functions."""
    mocks = {
        'messageBox': MagicMock(name='QMessageBox'),
        'fileDialog': MagicMock(name='QFileDialog'),
        'openFolder': MagicMock(name='openFolder'),
    }
    monkeypatch.setattr(execute_methods, 'QMessageBox', mocks['messageBox'])
    monkeypatch.setattr(execute_methods, 'QFileDialog', mocks['fileDialog'])
    monkeypatch.setattr(window_methods, 'QFileDialog', mocks['fileDialog'])  #askSaveFileName
    monkeypatch.setattr(execute_methods.locale, 'setlocale', lambda *args: None)
    monkeypatch.setattr(execute_methods.os, 'startfile', mocks['openFolder'], raising=False)
    monkeypatch.setattr(execute_methods.subprocess, 'call', mocks['openFolder'])
    return mocks


@pytest.fixture
def exporter(tmp_path, uiMocks):
    """Fake MainWindow with the export functions bound as methods."""
    fake = makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path)}))
    for name in exportFunctions:
        setattr(fake, name, MethodType(getattr(execute_methods, name), fake))
    return fake


def testSaveCsvWithChosenSeparator(exporter, sampleData, tmp_path):
    target = tmp_path / 'out.csv'

    exporter.toFile_save(sampleData, str(target), str(tmp_path / 'default.csv'), file_type='csv', sep='|')

    assert pl.read_csv(target, separator='|').equals(sampleData)
    exporter.app.restoreOverrideCursor.assert_called_once()


def testSaveExcelKeepsValues(exporter, sampleData, tmp_path):
    target = tmp_path / 'out.xlsx'

    exporter.toFile_save(sampleData, str(target), str(tmp_path / 'default.csv'), file_type='excel')

    sheet = openpyxl.load_workbook(target).active
    assert list(sheet.values) == [('id', 'name', 'amount'), (1, 'Luck', 1.5), (2, 'Ñandú; "quoted"', None)]


def testSaveAsDialogDispatchesToExcel(exporter, sampleData, tmp_path, uiMocks):
    target = tmp_path / 'chosen.xlsx'
    excelFilter = f"{fakeI18n('save-files', 'toFile4')} (*.xlsx)"
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(target), excelFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert openpyxl.load_workbook(target).active.max_row == 3


def testExcelRowLimitFallsBackToSemicolonCsv(exporter, sampleData, tmp_path):
    target = tmp_path / 'big.xlsx'

    exporter.toFile_excelError(sampleData, str(target), str(tmp_path / 'default.csv'))

    assert not target.exists()
    assert pl.read_csv(tmp_path / 'big.csv', separator=';').equals(sampleData)


@pytest.mark.parametrize(('decimalPoint', 'separator'), [('.', ','), (',', ';')])
def testQuickExportUsesLocaleSeparatorAndOpensTheFile(exporter, sampleData, tmp_path, uiMocks,
                                                      monkeypatch, decimalPoint, separator):
    monkeypatch.setattr(execute_methods.locale, 'localeconv', lambda: {'decimal_point': decimalPoint})

    exporter.toFile(sampleData, saveAs=False)

    [exported] = list(tmp_path.glob('*.csv'))
    assert pl.read_csv(exported, separator=separator).equals(sampleData)
    uiMocks['openFolder'].assert_called_once()


# --- "Save as" CSV filters (LUCK-066) ---------------------------------------------------------

@pytest.mark.parametrize(('labelKey', 'separator'), [('toFile1', ','), ('toFile2', ';'), ('toFile3', '|')])
def testSaveAsCsvFilterWritesTheSeparatorOfItsLabel(exporter, sampleData, tmp_path, uiMocks,
                                                    labelKey, separator):
    target = tmp_path / 'chosen.csv'
    chosenFilter = f"{fakeI18n('save-files', labelKey)} (*.csv)"
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(target), chosenFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert target.read_text(encoding='utf-8').splitlines()[0] == separator.join(sampleData.columns)
    assert pl.read_csv(target, separator=separator).equals(sampleData)


def testCommaFilterIsTheDefault(exporter, sampleData, uiMocks):
    uiMocks['fileDialog'].getSaveFileName.return_value = ('', '')

    exporter.toFile(sampleData, saveAs=True)

    fileFilter = uiMocks['fileDialog'].getSaveFileName.call_args.args[3]
    assert fileFilter.split(';;') == [
        f"{fakeI18n('save-files', key)} ({pattern})"
        for key, pattern in (('toFile1', '*.csv'), ('toFile2', '*.csv'), ('toFile3', '*.csv'), ('toFile4', '*.xlsx'))
    ]


@pytest.mark.parametrize(('language', 'expected'), [
    ('en-US', {'toFile1': 'comma-delimited', 'toFile2': 'semicolon-delimited', 'toFile3': 'pipe-delimited'}),
    ('es-CO', {'toFile1': 'por coma', 'toFile2': 'por punto y coma', 'toFile3': 'por pipe'}),
])
def testLabelsNameTheSeparatorTheyWrite(srcPath, language, expected):
    """toFile1/2/3 are mapped to ',' / ';' / '|' in toFile: their texts must say so."""
    import yaml
    labels = yaml.safe_load((AppPaths(srcPath).i18nDir / f'{language}.yaml').read_text(encoding='utf-8'))['save-files']

    for key, ending in expected.items():
        assert labels[key].endswith(ending), (key, labels[key])


#Extension typed in the save dialog (LUCK-065)
csvFilter = f"{fakeI18n('save-files', 'toFile2')} (*.csv)"
excelFilter = f"{fakeI18n('save-files', 'toFile4')} (*.xlsx)"


@pytest.mark.parametrize(('typedName', 'selectedFilter', 'savedName'), [
    ('noExtension', csvFilter, 'noExtension.csv'),
    ('noExtension', excelFilter, 'noExtension.xlsx'),
])
def testSaveAsAppendsTheExtensionOfTheFilter(exporter, sampleData, tmp_path, uiMocks,
                                             typedName, selectedFilter, savedName):
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(tmp_path / typedName), selectedFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert sorted(path.name for path in tmp_path.iterdir()) == [savedName]


def testTypedXlsxWithCsvFilterSavesExcel(exporter, sampleData, tmp_path, uiMocks):
    target = tmp_path / 'test.xlsx'
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(target), csvFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert openpyxl.load_workbook(target).active.max_row == 3


def testTypedCsvWithExcelFilterSavesCommaCsv(exporter, sampleData, tmp_path, uiMocks):
    target = tmp_path / 'data.csv'
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(target), excelFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert pl.read_csv(target, separator=',').equals(sampleData)


def testTypedOtherExtensionFollowsTheFilter(exporter, sampleData, tmp_path, uiMocks):
    target = tmp_path / 'data.txt'
    uiMocks['fileDialog'].getSaveFileName.return_value = (str(target), csvFilter)

    exporter.toFile(sampleData, saveAs=True)

    assert pl.read_csv(target, separator=';').equals(sampleData)
